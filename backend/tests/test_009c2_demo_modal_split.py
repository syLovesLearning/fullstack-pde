"""009c2 考卷：验证 DemoPreviewModal.vue 拆分后 4 个 Vue 文件均 <= 200 行且移出豁免表。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VUE_FILES = [
    ROOT / "frontend" / "src" / "components" / "DemoPreviewModal.vue",
    ROOT / "frontend" / "src" / "components" / "demo" / "DemoMockDrawer.vue",
    ROOT / "frontend" / "src" / "components" / "demo" / "DemoSubpageModal.vue",
    ROOT / "frontend" / "src" / "components" / "demo" / "DemoBlockStage.vue",
]


def test_tc01_demo_modal_split_within_200_lines() -> None:
    for fp in VUE_FILES:
        assert fp.is_file(), f"缺少拆分文件: {fp}"
        lines = len(fp.read_text(encoding="utf-8").splitlines())
        assert lines <= 200, f"{fp.name} 超出 200 行: {lines}"


def test_tc02_demo_modal_removed_from_legacy_exempt() -> None:
    verify_py = (ROOT / "scripts" / "verify.py").read_text(encoding="utf-8")
    assert '"frontend/src/components/DemoPreviewModal.vue"' not in verify_py
