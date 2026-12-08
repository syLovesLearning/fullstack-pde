"""010c 考卷：审批流引导提示 / 非 UUID 项目 ID 守卫 / AI 规划计时与取消。

静态源码契约校验（不启动服务、不触数据库），
对应 docs/backlog/010c-ui-guides-uuid-guard-and-ai-timer.md 第 4 节 TC-01 ~ TC-03。
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
META_VUE = ROOT / "frontend" / "src" / "components" / "panels" / "PageMetaPanel.vue"
SQL_SIDEBAR_VUE = ROOT / "frontend" / "src" / "components" / "SqlModelsSidebar.vue"
PLANNER_VUE = ROOT / "frontend" / "src" / "components" / "AiModulePlannerModal.vue"
PLAN_STREAM_TS = ROOT / "frontend" / "src" / "composables" / "useAiPlanStream.ts"

UUID_RE_LITERAL = (
    "const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;"
)


def _read(path: Path) -> str:
    assert path.exists(), f"缺少被测文件: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_page_meta_workflow_guide() -> None:
    """TC-01：未绑定审批流时保留禁用态推导按钮，并展示绑定审批流引导提示。"""
    src = _read(META_VUE)
    m = re.search(r"<button[^>]*class=\"bump-btn sync-btn\"[^>]*>⚡\s*一键推导状态字典</button>", src, re.S)
    assert m, "缺少「⚡ 一键推导状态字典」按钮"
    btn = m.group(0)
    assert ":disabled=\"!schema.meta.boundWorkflowPageId\"" in btn, (
        "按钮需绑定 :disabled=\"!schema.meta.boundWorkflowPageId\""
    )
    assert "v-if" in btn and "pageKind !== 'flow'" in btn, "非 flow 页面必须始终渲染该按钮"
    assert "boundWorkflowPageId &&" not in btn, "不得再以 boundWorkflowPageId 作为 v-if 隐藏条件"
    hint = re.search(r"<(p|div)[^>]*class=\"workflow-hint\"[^>]*>(.*?)</\1>", src, re.S)
    assert hint, "缺少 .workflow-hint 引导提示"
    assert "请先在页面树新建并绑定审批流页面，方可使用状态字典推导" in hint.group(2), "引导文案不符"
    assert "!schema.meta.boundWorkflowPageId" in hint.group(0), "引导提示应仅在未绑定审批流时显示"


def test_tc02_sql_models_uuid_guard() -> None:
    """TC-02：先校验 UUID_RE 再请求 /models，非 UUID 占位 ID 不发远端请求。"""
    src = _read(SQL_SIDEBAR_VUE)
    assert UUID_RE_LITERAL in src, "缺少 UUID_RE 常量定义"
    load_block = re.search(r"async function load\(\).*?\n}", src, re.S)
    assert load_block, "缺少 load() 函数"
    body = load_block.group(0)
    guard_pos = body.find("UUID_RE.test(props.projectId || '')")
    assert guard_pos != -1, "load() 必须先做 UUID_RE 守卫"
    assert guard_pos < body.find("/models"), "UUID 校验必须先于 /models 远端请求"
    assert "tables.value = []" in body and "relations.value = []" in body, "非 UUID 时需清空表/关系状态并返回"
    save_block = re.search(r"async function save\(\).*?\n}", src, re.S)
    assert save_block, "缺少 save() 函数"
    assert "UUID_RE.test(props.projectId || '')" in save_block.group(0), "save()（PUT /models）同样需要 UUID 守卫"


def test_tc03_ai_plan_stream_composable() -> None:
    """TC-03：useAiPlanStream 使用 AbortController 与 elapsedSec 计时，弹窗渲染「取消生成」。"""
    ts = _read(PLAN_STREAM_TS)
    line_cnt = len(ts.splitlines())
    assert line_cnt <= 100, f"useAiPlanStream.ts 超出 100 行契约: {line_cnt}/100"
    assert "export function useAiPlanStream" in ts, "缺少 useAiPlanStream 导出"
    assert "new AbortController()" in ts and ".abort()" in ts, "必须使用 AbortController 支持取消"
    assert "cancelPlan" in ts, "缺少 cancelPlan 中断入口"
    assert "elapsedSec" in ts, "缺少 elapsedSec 计时状态"
    assert "setInterval" in ts and "clearInterval" in ts, "计时需 setInterval 实现并在结束时清理"
    assert "onBeforeUnmount" in ts, "卸载时需清理定时器与未完成请求"

    vue = _read(PLANNER_VUE)
    vue_cnt = len(vue.splitlines())
    assert vue_cnt <= 200, f"AiModulePlannerModal.vue 超出 200 行契约: {vue_cnt}/200"
    assert "useAiPlanStream" in vue, "弹窗必须复用 useAiPlanStream"
    assert "已用时 {{ elapsedSec }}s" in vue, "进度区缺少「已用时 Xs」计时展示"
    assert "取消生成" in vue and re.search(r"@click=\"cancelPlan\"", vue), "缺少「取消生成」按钮 @click=\"cancelPlan\""
