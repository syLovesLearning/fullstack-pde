"""008a2 考卷自动化：反向同步前端弹窗、Hook 下拉回填与合入前自动备份接线。

覆盖范围（对应 docs/backlog/008a2-reverse-sync-ui-and-hooks.md 第 4 节，不可篡改）：
- TC-01: ReverseSyncModal.vue 存在且 <=200 行，调用 reverse-sync-from-local 并复用
  diffPageSchemas / applySelectedPatches，含 close / hooks-loaded / apply-local-schema 事件。
- TC-02: BlockConfigPanel.vue 支持 availableHooks 候选选择；
  PdeStudioView.vue 合入本地 Schema 前先 createPageVersion 创建「反向同步前自动备份」快照。
- TC-03: python scripts/verify.py 全绿（由统一门禁执行，不在 pytest 内重复跑）。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODAL_VUE = ROOT / "frontend" / "src" / "components" / "ReverseSyncModal.vue"
PANEL_VUE = ROOT / "frontend" / "src" / "components" / "panels" / "BlockConfigPanel.vue"
STUDIO_VUE = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def test_tc01_modal_contract_diff_reuse_and_events() -> None:
    """TC-01：弹窗存在、行数达标、调用扫描接口并复用 Diff/合入工具与事件契约。"""
    text = _read(MODAL_VUE)
    cnt = len(text.splitlines())
    assert cnt <= 200, f"ReverseSyncModal.vue 应 <= 200 行，实际 {cnt} 行"
    assert "/api/v1/pde/reverse-sync-from-local" in text, "应调用 008a1 扫描接口"
    assert "diffPageSchemas" in text, "应复用 diffPageSchemas 计算差异补丁"
    assert "applySelectedPatches" in text, "应复用 applySelectedPatches 合入选中补丁"
    for kw in ("close", "hooks-loaded", "apply-local-schema", "扫描本地工程", "确认合入选中变更", "readonly"):
        assert kw in text, f"ReverseSyncModal.vue 应包含: {kw}"


def test_tc02_hook_candidates_and_backup_before_apply() -> None:
    """TC-02：按钮面板提供 availableHooks 候选；合入前先建备份快照再替换当前页。"""
    panel = _read(PANEL_VUE)
    assert "availableHooks" in panel, "BlockConfigPanel 应声明 availableHooks 可选 prop"
    assert "datalist" in panel, "应提供 hook 候选 datalist/下拉（仍兼容手动输入）"

    studio = _read(STUDIO_VUE)
    assert "ReverseSyncModal" in studio, "工作台应挂载 ReverseSyncModal"
    assert "@apply-local-schema" in studio, "应接线 apply-local-schema 事件"
    assert "scannedHooks" in studio, "应维护 scannedHooks 并传入 BlockConfigPanel"
    assert "⇄ 反向同步" in studio, "顶栏应有反向同步入口"
    assert "反向同步前自动备份" in studio, "合入前快照备注缺失（红线）"
    note_pos = studio.index("反向同步前自动备份")
    replace_pos = studio.index("pages[idx] = nextSchema", note_pos)
    assert note_pos < replace_pos, "必须先 createPageVersion 备份快照，再替换当前页 Schema"
