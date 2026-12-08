"""010b 考卷：工作台顶栏「工程工具」分组收口 / 弹窗组错误边界隔离。

静态源码契约校验（不启动服务、不触数据库），
对应 docs/backlog/010b-studio-topbar-grouping-and-error-boundary.md 第 4 节 TC-01 ~ TC-03。
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
BOUNDARY_VUE = ROOT / "frontend" / "src" / "components" / "StudioErrorBoundary.vue"
STUDIO_VUE = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"

MODAL_COMPONENTS = (
    "DemoPreviewModal",
    "CodegenPreviewModal",
    "VersionDiffModal",
    "ReverseSyncModal",
    "PermissionMatrixModal",
    "AiModulePlannerModal",
)


def _read(path: Path) -> str:
    assert path.exists(), f"缺少被测文件: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_studio_error_boundary_component() -> None:
    """TC-01：StudioErrorBoundary.vue 存在、<=80 行，onErrorCaptured 返回 false 并含「重试」按钮。"""
    src = _read(BOUNDARY_VUE)
    line_cnt = len(src.splitlines())
    assert line_cnt <= 80, f"StudioErrorBoundary.vue 超出 80 行契约: {line_cnt}/80"
    assert "onErrorCaptured" in src, "必须使用 onErrorCaptured 捕获子组件异常"
    assert "return false" in src, "onErrorCaptured 必须返回 false 阻止异常向上冒泡"
    assert "errMsg = ref('')" in src, "必须用 errMsg = ref('') 记录错误摘要"
    assert "<slot v-if=\"!errMsg\"" in src, "无错时应渲染默认插槽 <slot v-if=\"!errMsg\" />"
    assert "errMsg.value = ''" in src, "缺少 resetError 清空 errMsg 逻辑"
    assert re.search(r"<button[^>]*@click=\"resetError\"[^>]*>重试</button>", src), (
        "错误卡片缺少「重试」按钮 @click=\"resetError\""
    )


def test_tc02_studio_modals_isolated_by_boundary() -> None:
    """TC-02：PdeStudioView.vue 用 <StudioErrorBoundary> 包裹六大弹窗组件实现异常隔离。"""
    src = _read(STUDIO_VUE)
    assert "import StudioErrorBoundary from '../components/StudioErrorBoundary.vue'" in src, (
        "PdeStudioView 未引入 StudioErrorBoundary"
    )
    match = re.search(r"<StudioErrorBoundary>(.*?)</StudioErrorBoundary>", src, re.S)
    assert match, "模板中缺少 <StudioErrorBoundary> 错误边界包裹"
    inner = match.group(1)
    for comp in MODAL_COMPONENTS:
        assert comp in inner, f"弹窗 {comp} 未被 StudioErrorBoundary 包裹隔离"


def test_tc03_topbar_tools_grouping() -> None:
    """TC-03：定义 showToolsMenu，低频工程按钮收口至「工程工具 ▾」下拉菜单。"""
    src = _read(STUDIO_VUE)
    assert "const showToolsMenu = ref(false)" in src, "缺少 showToolsMenu 状态定义"
    assert "showBlockPicker = false; showToolsMenu = false" in src, (
        "外层点击事件需与 showBlockPicker 一并关闭 showToolsMenu"
    )
    tools_block = re.search(
        r"<div class=\"tools-dropdown-wrap\".*?class=\"tools-menu\">(.*?)</div>", src, re.S
    )
    assert tools_block, "缺少 .tools-dropdown-wrap / .tools-menu 工程工具下拉菜单"
    assert "工程工具 ▾" in tools_block.group(0), "下拉入口应展示「工程工具 ▾」"
    for label in ("权限矩阵", "反向同步", "版本 / Diff", "导出 HTML"):
        assert label in tools_block.group(1), f"「{label}」未收口进工程工具下拉菜单"
