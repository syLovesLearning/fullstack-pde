"""003a 考卷自动化：版本弹窗快捷里程碑标签 + 语义摘要徽标 + 快照自动递增版本号。

覆盖范围（对应 docs/backlog/003a-version-semantic-summary.md 第 4 节，不可篡改）：
- TC-01: VersionDiffModal.vue 包含「初稿 / 评审定稿 / AI改前备份」快捷标签及 create-snapshot 传参。
- TC-02: VersionDiffModal.vue 左侧版本项展示字段/区块统计摘要，模式标签为「变更清单 (推荐)」/「Vue3 源码对比」/「DDL 源码对比」。
- TC-03: PdeStudioView.vue 的 handleCreateSnapshot 支持接收 customNote 并递增版本号。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODAL_PATH = ROOT / "frontend" / "src" / "components" / "VersionDiffModal.vue"
STUDIO_PATH = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"考卷目标文件缺失: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_modal_quick_tags_and_snapshot_param() -> None:
    """TC-01：快捷标签「初稿 / 评审定稿 / AI改前备份」齐全，create-snapshot 携带 snapshotNote 传参。"""
    src = _read(MODAL_PATH)
    for tag in ("初稿", "评审定稿", "AI改前备份"):
        assert tag in src, f"VersionDiffModal 缺少快捷里程碑标签: {tag}"
    assert "snapshotNote" in src, "缺少 snapshotNote 快捷备注状态"
    assert "create-snapshot', snapshotNote" in src, "「+ 保存当前为新快照」未携带 snapshotNote 传参 emit"
    assert "create-snapshot', note?: string" in src, "emit 声明未支持 create-snapshot 可选备注参数"


def test_tc02_modal_summary_and_mode_labels() -> None:
    """TC-02：左侧版本项展示字段/区块统计摘要，模式标签为「变更清单 (推荐)」/「Vue3 源码对比」/「DDL 源码对比」。"""
    src = _read(MODAL_PATH)
    assert "versionSummary" in src, "缺少 versionSummary 语义摘要计算"
    assert "versionSummary(vIdx)" in src, "左侧版本项未渲染语义摘要"
    assert "fields:" in src and "blocks:" in src, "语义摘要未包含字段/区块统计"
    assert "变更清单 (推荐)" in src, "patches 模式标签未标注「变更清单 (推荐)」"
    assert "Vue3 源码对比" in src, "vue 模式标签未标注「Vue3 源码对比」"
    assert "DDL 源码对比" in src, "sql 模式标签未标注「DDL 源码对比」"
    assert "ref<'patches' | 'vue' | 'sql'>('patches')" in src, "默认 viewMode 未选中 patches"


def test_tc03_studio_snapshot_custom_note_and_version_bump() -> None:
    """TC-03：handleCreateSnapshot 支持接收 customNote，并按 meta.version 递增 patch 版本号作为新快照版本。"""
    src = _read(STUDIO_PATH)
    assert "handleCreateSnapshot(customNote?: string)" in src, "handleCreateSnapshot 未支持可选 customNote 参数"
    assert "bumpPatchVersion" in src, "缺少 patch 版本号递增逻辑 bumpPatchVersion"
    assert "parts[2] += 1" in src, "未递增 patch 位版本号"
    assert "version: nextVersion" in src, "新快照未使用递增后的版本号 nextVersion"
