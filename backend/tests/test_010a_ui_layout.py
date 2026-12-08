"""010a 考卷：外层导航折叠 / 已登录 Header 精简 / 工作台左侧面板折叠与溢出防护。

静态源码契约校验（不启动服务、不触数据库），
对应 docs/backlog/010a-ui-collapsible-layout-and-header.md 第 4 节 TC-01 ~ TC-03。
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
APP_VUE = ROOT / "frontend" / "src" / "App.vue"
STUDIO_VUE = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.exists(), f"缺少被测文件: {path}"
    return path.read_text(encoding="utf-8")


def _style_rule(src: str, selector: str) -> str:
    match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", src)
    return match.group(1) if match else ""


def test_tc01_app_sidebar_collapsible() -> None:
    """TC-01：App.vue 定义 sidebarCollapsed、折叠按钮与 .sidebar.collapsed 收窄样式。"""
    src = _read(APP_VUE)
    assert "const sidebarCollapsed = ref(false)" in src
    assert ':class="{ collapsed: sidebarCollapsed }"' in src
    assert 'class="sidebar-collapse-btn"' in src
    assert 'title="收起/展开导航"' in src
    assert "sidebarCollapsed ? '▶' : '◀'" in src
    collapsed_rule = _style_rule(src, ".sidebar.collapsed")
    assert collapsed_rule, ".sidebar.collapsed 样式缺失"
    assert "width: 64px" in collapsed_rule, ".sidebar.collapsed 应收窄至 64px"
    # 折叠态隐藏分组标题与菜单文字，仅保留图标，且菜单项带 title 提示
    assert ':title="m.title"' in src
    assert ".sidebar.collapsed .grp-title" in src
    assert ".sidebar.collapsed .nav-text" in src


def test_tc02_app_header_login_button_gated() -> None:
    """TC-02：「登录/注册」受 !currentUser 控制，已登录仅显示次级「切换账号/退出」。"""
    src = _read(APP_VUE)
    login_btn = re.search(r"<button[^>]*v-if=\"!currentUser\"[^>]*>\s*登录/注册", src)
    assert login_btn, "「登录/注册」按钮未受 v-if=\"!currentUser\" 条件控制"
    assert 'class="btn btn-primary"' in login_btn.group(0), "「登录/注册」应为蓝色主按钮"
    assert ">切换账号<" in src, "已登录态缺少「切换账号」次级按钮"
    assert ">退出<" in src, "已登录态缺少「退出」按钮"


def test_tc03_studio_left_panel_collapse_and_overflow() -> None:
    """TC-03：leftSidebarCollapsed 控制页面树显隐，且主列样式含 min-width: 0。"""
    src = _read(STUDIO_VUE)
    assert "const leftSidebarCollapsed = ref(false)" in src
    assert 'class="sidebar-toggle-btn"' in src
    assert '@click.stop="leftSidebarCollapsed = !leftSidebarCollapsed"' in src
    assert "leftSidebarCollapsed ? '» 页面树' : '« 收起'" in src
    assert re.search(r"<PageMenuSidebar\s+v-show=\"!leftSidebarCollapsed\"", src), (
        "PageMenuSidebar 未受 leftSidebarCollapsed 控制显隐"
    )
    for selector in (".main-area", ".canvas-col"):
        rule = _style_rule(src, selector)
        assert rule, f"{selector} 样式缺失"
        assert "min-width: 0" in rule, f"{selector} 缺少 min-width: 0 溢出防护"
    assert "flex-wrap: wrap" in _style_rule(src, ".studio-topbar"), (
        ".studio-topbar 应支持换行/弹性收缩而不撑破视口"
    )
