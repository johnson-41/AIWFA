#!/usr/bin/env python3
"""AIWFA 一键初始化工作区（零第三方依赖）。

在目标目录创建标准结构，复制核心文档与运维脚本，写入双账本初始模板。
不覆盖已有文件；支持 --dry-run；完成后默认可自动运行 check_workspace.py。
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from aiwfa_config import (  # noqa: E402
    CORE_DOCS,
    ON_DEMAND_DOCS,
    OPS_SCRIPTS,
    REQUIRED_WORKSPACE_DIRS,
    VERSION,
)

LEDGER_TEMPLATE = """# 项目的台账

> 工作区根目录：`{root}` ｜ 框架版本：AIWFA {version}

> 规则：交付型与长期运营型项目统一建在 `Workspace/Project/Project-NNN-六字短名/`；编号连续自增不复用。L3 高敏项目在本文档仅写脱敏摘要。

## 项目总表

| 编号 | 项目名称 | 形态 | 隐私 | 模式 | 状态 | 当前步骤 | 交付日期 | 修订截止 | 归档日期 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|

## 编号分配记录

- 下一个可用编号：`Project-001`
"""

LOG_TEMPLATE = """# 理解的日志

> 活跃需求理解复核记录。根目录保留最近 10 条，超出后运行 `scripts/archive_ledgers.py` 按季度归档。

| 日期 | 项目 | 条目 | 我的理解 | 用户确认 | 结论或修正 |
|---|---|---|---|---|---|
"""


def plan_actions(target: Path, source_docs: Path, source_scripts: Path) -> list[tuple[str, Path]]:
    actions: list[tuple[str, Path]] = []
    for rel in REQUIRED_WORKSPACE_DIRS:
        path = target / rel
        if not path.exists():
            actions.append(("mkdir", path))
    for name in CORE_DOCS + ON_DEMAND_DOCS:
        dest = target / "Workspace" / name
        if not dest.exists():
            actions.append(("copy", dest))
    for name in OPS_SCRIPTS:
        dest = target / "scripts" / name
        if not dest.exists():
            actions.append(("copy", dest))
    for name in ("项目的台账.md", "理解的日志.md"):
        dest = target / name
        if not dest.exists():
            actions.append(("write", dest))
    return actions


def copy_if_missing(src: Path, dest: Path, dry_run: bool) -> str:
    if dest.exists():
        return f"保留已有: {dest}"
    if not src.is_file():
        raise FileNotFoundError(f"缺少源文件: {src}")
    if dry_run:
        return f"将复制: {src} -> {dest}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return f"已复制: {dest}"


def write_if_missing(dest: Path, content: str, dry_run: bool) -> str:
    if dest.exists():
        return f"保留已有: {dest}"
    if dry_run:
        return f"将写入: {dest}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    return f"已写入: {dest}"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=f"AIWFA {VERSION} 一键初始化工作区。")
    parser.add_argument("--target", type=Path, required=True, help="目标工作区根目录")
    parser.add_argument("--source-repo", type=Path, default=REPO_ROOT, help="AIWFA 仓库根目录（默认脚本上级）")
    parser.add_argument("--dry-run", action="store_true", help="只预演，不创建目录或写入文件")
    parser.add_argument("--skip-check", action="store_true", help="初始化后不自动运行 check_workspace.py")
    args = parser.parse_args(argv)

    target = args.target.expanduser().resolve()
    repo = args.source_repo.expanduser().resolve()
    source_docs = repo / "workspace"
    source_scripts = repo / "scripts"

    missing_docs = [name for name in CORE_DOCS + ON_DEMAND_DOCS if not (source_docs / name).is_file()]
    missing_scripts = [name for name in OPS_SCRIPTS if not (source_scripts / name).is_file()]
    if missing_docs or missing_scripts:
        if missing_docs:
            print(f"[错误] 源仓库缺少文档: {', '.join(missing_docs)}", file=sys.stderr)
        if missing_scripts:
            print(f"[错误] 源仓库缺少脚本: {', '.join(missing_scripts)}", file=sys.stderr)
        return 2

    print(f"=== AIWFA {VERSION} 初始化 {'预演' if args.dry_run else '执行'} ({target}) ===")
    actions = plan_actions(target, source_docs, source_scripts)
    if not actions:
        print("目标工作区已具备标准结构与文件，无需写入。")
    for kind, path in actions:
        if kind == "mkdir":
            print(f"{'将创建目录' if args.dry_run else '已创建目录'}: {path}")
            if not args.dry_run:
                path.mkdir(parents=True, exist_ok=True)
        elif kind == "copy":
            if path.parent.name == "scripts" or path.parent == target / "scripts":
                src = source_scripts / path.name
            else:
                src = source_docs / path.name
            print(copy_if_missing(src, path, args.dry_run))
        elif kind == "write":
            if path.name == "项目的台账.md":
                content = LEDGER_TEMPLATE.format(root=target, version=VERSION)
            else:
                content = LOG_TEMPLATE
            print(write_if_missing(path, content, args.dry_run))

    if args.dry_run:
        print("[预演完成] 未写入任何文件。")
        return 0

    if args.skip_check:
        print("[完成] 已初始化，已跳过体检。")
        return 0

    check_script = target / "scripts" / "check_workspace.py"
    cmd = [sys.executable, str(check_script), "--workspace", str(target), "--skip-repo"]
    print("运行初始化体检:", " ".join(cmd))
    res = subprocess.run(cmd, text=True)
    if res.returncode != 0:
        print("[错误] 初始化后体检未通过。", file=sys.stderr)
        return 1
    print("[完成] 工作区已初始化且体检通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
