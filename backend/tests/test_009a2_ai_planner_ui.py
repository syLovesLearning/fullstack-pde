"""009a2 考卷自动化：AI 建模块弹窗 SSE 消费与增量落库接线。

覆盖范围（对应 docs/backlog/009a2-ai-module-planner-modal.md 第 4 节，不可篡改）：
- TC-01: AiModulePlannerModal.vue 存在且 <= 200 行，消费 /ai-plan-module SSE 并提供表/字典/页面三类勾选。
- TC-02: 落库逻辑先 GET /models 读回再增量合并 PUT，PdeStudioView.vue 挂载弹窗并处理 @committed 刷新。
- TC-03: python scripts/verify.py 全绿由执行链路直接运行保证；此处校验考卷行数红线。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODAL_VUE = ROOT / "frontend" / "src" / "components" / "AiModulePlannerModal.vue"
STUDIO_VUE = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def _line_cnt(path: Path, limit: int) -> int:
    cnt = len(path.read_text(encoding="utf-8").splitlines())
    assert cnt <= limit, f"{path.name} 应 <= {limit} 行，实际 {cnt} 行"
    return cnt


def test_tc01_modal_sse_and_three_selections() -> None:
    """TC-01：弹窗存在、<=200 行、fetch 消费 /ai-plan-module SSE 并提供三类勾选。"""
    _line_cnt(MODAL_VUE, 200)
    text = _read(MODAL_VUE)
    for kw in ("ai-plan-module", "getReader", "开始规划", "确认落库"):
        assert kw in text, f"AiModulePlannerModal.vue 应包含: {kw}"
    assert text.count('type="checkbox"') >= 3, "应提供表/字典/页面三类勾选控制"
    for kw in ("tables", "dicts", "pages", "readonly", "firstPageId"):
        assert kw in text, f"弹窗应包含规划草案要素: {kw}"


def test_tc02_commit_merge_and_studio_wiring() -> None:
    """TC-02：先 GET /models 读回再增量合并 PUT；工作台已挂载弹窗并处理 @committed 刷新。"""
    text = _read(MODAL_VUE)
    models_pos = text.find("/models")
    put_pos = text.find("'PUT'")
    assert models_pos != -1, "弹窗应调用 /models 接口"
    assert text.count("/models") >= 2, "应分别 GET 读回与 PUT 保存 /models"
    assert put_pos != -1 and put_pos > models_pos, "必须先 GET 已有模型再 PUT 增量合并（红线）"
    for kw in ("upsertProjectDict", "savePdePage", "emit('committed'"):
        assert kw in text, f"落库链路应包含: {kw}"
    studio = _read(STUDIO_VUE)
    for kw in ("import AiModulePlannerModal", "AI 建模块", "@committed", "loadProjectPages"):
        assert kw in studio, f"PdeStudioView.vue 应包含: {kw}"


def test_tc03_line_limit_and_studio_mount() -> None:
    """TC-03：verify.py 全绿由门禁链路保证；此处校验考卷 <= 90 行与工作台挂载点存在。"""
    _line_cnt(Path(__file__).resolve(), 90)
    studio = _read(STUDIO_VUE)
    assert "AiModulePlannerModal" in studio and 'v-if="showAiPlannerModal"' in studio
    assert "readonly" in _read(MODAL_VUE), "弹窗落库前应校验 readonly 角色"
