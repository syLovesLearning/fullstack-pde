#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(SCRIPT_DIR, "pde_sync.config.json")


def load_config(config_path: str) -> dict:
    default_cfg = {
        "downloads_dir": os.path.expanduser("~/Downloads"),
        "zip_patterns": ["biz-workbench-safe-sync", "pde-frontend-scaffold", "biz-workbench-scaffold", "pde-sync"],
        "frontend_target_dir": "/Users/shenyang/Desktop/Ai study/biz-workbench/frontend",
        "backend_target_dir": "/Users/shenyang/Desktop/Ai study/biz-workbench/backend",
    }
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            default_cfg.update({k: v for k, v in loaded.items() if v})
    return default_cfg


def find_latest_zip(downloads_dir: str, patterns: list[str], explicit_zip: str | None) -> str:
    downloads_dir = os.path.abspath(os.path.expanduser(downloads_dir))
    if explicit_zip:
        p = os.path.abspath(os.path.expanduser(explicit_zip))
        if not os.path.isfile(p):
            raise FileNotFoundError(f"指定的 zip 不存在: {p}")
        return p
    if not os.path.isdir(downloads_dir):
        raise FileNotFoundError(f"下载目录不存在: {downloads_dir}")

    candidates: list[tuple[float, str]] = []
    for fname in os.listdir(downloads_dir):
        if not fname.endswith(".zip"):
            continue
        full = os.path.join(downloads_dir, fname)
        if not os.path.isfile(full):
            continue
        score = 1 if any(pat in fname for pat in patterns) else 0
        mtime = os.path.getmtime(full)
        candidates.append((score * 1e12 + mtime, full))

    if not candidates:
        raise FileNotFoundError(f"在 {downloads_dir} 下未找到任何 .zip 文件")
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def fname_is_protected_logic(path: str) -> bool:
    norm = path.replace("\\", "/")
    if norm.endswith(".logic.ts"):
        return True
    if "/src/services/" in norm and "/generated/" not in norm and norm.endswith("_service.py"):
        return True
    return False


def copy_safe(src_file: str, dst_file: str, stats: dict[str, int], label: str) -> None:
    os.makedirs(os.path.dirname(dst_file), exist_ok=True)
    if fname_is_protected_logic(dst_file) and os.path.exists(dst_file):
        print(f"[SKIP 保护已有逻辑] {label}")
        stats["skipped"] += 1
        return
    shutil.copy2(src_file, dst_file)
    if fname_is_protected_logic(dst_file):
        print(f"[INIT 初始化逻辑]   {label}")
        stats["created_logic"] += 1
    else:
        print(f"[SYNC 覆盖更新]     {label}")
        stats["updated"] += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="从下载目录获取 PDE zip 并按配置安全同步到本地维护目录")
    parser.add_argument("--zip", dest="zip_path", default=None, help="指定 zip 文件路径（默认自动取 ~/Downloads 最新匹配包）")
    parser.add_argument("--config", dest="config_path", default=DEFAULT_CONFIG_PATH, help="配置文件路径（默认 pde_sync.config.json）")
    args = parser.parse_args()

    cfg = load_config(args.config_path)
    zip_file = find_latest_zip(cfg["downloads_dir"], cfg["zip_patterns"], args.zip_path)
    fe_target = os.path.abspath(os.path.expanduser(cfg["frontend_target_dir"]))
    if os.path.isfile(os.path.join(fe_target, "frontend", "package.json")):
        fe_target = os.path.join(fe_target, "frontend")
    be_target = os.path.abspath(os.path.expanduser(cfg["backend_target_dir"]))

    print(f"使用压缩包: {zip_file}")
    print(f"前端维护目录: {fe_target}")
    print(f"后端维护目录: {be_target}\n")

    extract_tmp = "/tmp/pde_download_sync_extract"
    if os.path.exists(extract_tmp):
        shutil.rmtree(extract_tmp)
    os.makedirs(extract_tmp, exist_ok=True)

    with zipfile.ZipFile(zip_file, "r") as zf:
        zf.extractall(extract_tmp)

    entries = [os.path.join(extract_tmp, x) for x in os.listdir(extract_tmp)]
    root_dir = entries[0] if len(entries) == 1 and os.path.isdir(entries[0]) and not os.path.exists(os.path.join(extract_tmp, "src")) and not os.path.exists(os.path.join(extract_tmp, "backend")) else extract_tmp

    stats = {"updated": 0, "created_logic": 0, "skipped": 0}

    src_dir = os.path.join(root_dir, "src")
    if os.path.isdir(src_dir):
        for r, _, files in os.walk(src_dir):
            for fn in files:
                sf = os.path.join(r, fn)
                rel = os.path.relpath(sf, src_dir)
                df = os.path.join(fe_target, "src", rel)
                copy_safe(sf, df, stats, f"FE:src/{rel}")

    logic_stubs_dir = os.path.join(root_dir, "_logic_stubs")
    if os.path.isdir(logic_stubs_dir):
        for r, _, files in os.walk(logic_stubs_dir):
            for fn in files:
                sf = os.path.join(r, fn)
                rel = os.path.relpath(sf, logic_stubs_dir)
                df = os.path.join(fe_target, "src", "views", rel)
                copy_safe(sf, df, stats, f"FE:src/views/{rel}")

    be_src_dir = os.path.join(root_dir, "backend")
    if os.path.isdir(be_src_dir):
        for r, _, files in os.walk(be_src_dir):
            for fn in files:
                sf = os.path.join(r, fn)
                rel = os.path.relpath(sf, be_src_dir)
                df = os.path.join(be_target, rel)
                copy_safe(sf, df, stats, f"BE:{rel}")

    svc_stubs_dir = os.path.join(root_dir, "_service_stubs")
    if os.path.isdir(svc_stubs_dir):
        for r, _, files in os.walk(svc_stubs_dir):
            for fn in files:
                sf = os.path.join(r, fn)
                rel = os.path.relpath(sf, svc_stubs_dir)
                df = os.path.join(be_target, "src", "services", rel)
                copy_safe(sf, df, stats, f"BE:src/services/{rel}")

    print(f"\n同步完成：覆盖更新 {stats['updated']} 个文件，初始化 {stats['created_logic']} 个业务钩子，保护跳过 {stats['skipped']} 个已有手写逻辑文件。")


if __name__ == "__main__":
    main()
