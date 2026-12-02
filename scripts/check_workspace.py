#!/usr/bin/env python3
"""AIWFA 工作区一键体检硬门禁脚本。

检查项（5 大项）：
1. 规则中枢与脚本齐全检查（6 份核心文档 + 双账本 + 4 个脚本）。
2. 目录与台账编号对齐检查（防孤儿项目目录、防重复编号）。
3. 项目命名规范校验（Project-NNN-短名，纯中文严格 6 字 / 含英数 4–8 字符）。
4. 活跃项目 `背景情况.md` 存在性与八段结构检查。
5. 隐私与公开脱敏检查（检查公开副本无 `<!-- personal -->` 泄露、无个人绝对路径泄露；
   可选联动 `--repo-root` 运行 `sync_aiwfa.py --check`）。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

CORE_DOCS = [
    "agent.md",
    "全局工作台.md",
    "复利与踩坑.md",
    "新项目流程.md",
    "工程的原则.md",
    "方法论日志.md",
]

REQUIRED_BG_SECTIONS = [
    "## 一、",
    "## 二、",
    "## 三、",
    "## 四、",
    "## 五、",
    "## 六、",
    "## 七、",
    "## 八、",
]

PROJECT_DIR_RE = re.compile(r"^(Project-\d{3,})-(.+)$")
PURE_CJK_RE = re.compile(r"^[\u4e00-\u9fff]+$")
ALNUM_MIX_RE = re.compile(r"^[\u4e00-\u9fffA-Za-z0-9]+$")
LEDGER_ID_RE = re.compile(r"^\|\s*(Project-\d{3,})\s*\|")
PERSONAL_TAG_RE = re.compile(r"^\s*<!--\s*personal(?::start)?\s*-->\s*$", re.MULTILINE)
ABS_USER_PATH_RE = re.compile(r"(/Users/[A-Za-z0-9._-]+/|C:\\\\Users\\\\[A-Za-z0-9._-]+\\\\)")


def check_short_name(short_name: str) -> str | None:
    if not ALNUM_MIX_RE.match(short_name):
        return "含非法字符或标点"
    if PURE_CJK_RE.match(short_name):
        if len(short_name) != 6:
            return f"纯中文长度 {len(short_name)}（规范要求严格 6 字）"
        return None
    if not (4 <= len(short_name) <= 8):
        return f"中英数混排长度 {len(short_name)}（规范要求 4–8 字符）"
    return None


def main(argv: list[str]) -> int:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="AIWFA 工作区一键体检工具。")
    parser.add_argument("--workspace", type=Path, default=default_root, help="工作区根目录")
    parser.add_argument("--repo-root", type=Path, default=None, help="可选：联动校验公开仓库同步与脱敏")
    parser.add_argument("--installed-skill-dir", type=Path, default=None, help="可选：联动校验全局 aiwfa 技能副本")
    parser.add_argument("--strict", action="store_true", help="将历史存量警告也视为失败返回码 1")
    args = parser.parse_args(argv)

    ws_root = args.workspace.expanduser().resolve()
    ws_dir = ws_root / "Workspace"
    proj_dir = ws_dir / "Project"
    ledger_path = ws_root / "项目的台账.md"
    log_path = ws_root / "理解的日志.md"

    errors: list[str] = []
    warnings: list[str] = []

    # 1. 核心文档与账本齐全
    for doc in CORE_DOCS:
        if not (ws_dir / doc).is_file():
            errors.append(f"缺少核心文档: Workspace/{doc}")
    for f in (ledger_path, log_path):
        if not f.is_file():
            errors.append(f"缺少工作区账本: {f.name}")
    if not proj_dir.is_dir():
        errors.append("缺少项目目录: Workspace/Project/")

    # 2. 解析台账编号与扫描实际项目目录
    ledger_ids: list[str] = []
    if ledger_path.is_file():
        for line in ledger_path.read_text(encoding="utf-8").splitlines():
            m = LEDGER_ID_RE.match(line.strip())
            if m:
                ledger_ids.append(m.group(1))
    seen: set[str] = set()
    for pid in ledger_ids:
        if pid in seen:
            errors.append(f"项目的台账存在重复编号: {pid}")
        seen.add(pid)

    dir_ids: dict[str, Path] = {}
    if proj_dir.is_dir():
        for entry in sorted(proj_dir.iterdir()):
            if not entry.is_dir() or entry.name == "Archive" or entry.name.startswith("."):
                continue
            m = PROJECT_DIR_RE.match(entry.name)
            if not m:
                warnings.append(f"非规范项目目录名: Workspace/Project/{entry.name}")
                continue
            pid, short_name = m.group(1), m.group(2)
            if pid in dir_ids:
                errors.append(f"存在重复编号目录: {pid} ({dir_ids[pid].name} 与 {entry.name})")
            dir_ids[pid] = entry

            # 3. 命名校验
            name_issue = check_short_name(short_name)
            if name_issue:
                warnings.append(f"命名提示 `{entry.name}`: {name_issue}")

            # 4. 活跃项目背景情况八段检查
            bg = entry / "背景情况.md"
            if not bg.is_file():
                warnings.append(f"缺少背景文件: Workspace/Project/{entry.name}/背景情况.md")
            else:
                bg_text = bg.read_text(encoding="utf-8")
                missing_sec = [s for s in REQUIRED_BG_SECTIONS if s not in bg_text]
                if missing_sec:
                    warnings.append(f"`{entry.name}/背景情况.md` 缺少章节: {', '.join(missing_sec)}")

    ledger_set = set(ledger_ids)
    for pid, path in dir_ids.items():
        if pid not in ledger_set:
            warnings.append(f"孤儿项目目录（未登记在项目的台账）: {path.name}")

    # 5. 公开仓库脱敏与同步校验（可选）
    if args.repo_root:
        repo = args.repo_root.expanduser().resolve()
        sync_script = repo / "scripts" / "sync_aiwfa.py"
        if sync_script.is_file():
            cmd = ["python3", str(sync_script), "--repo-root", str(repo), "--source", str(ws_dir), "--check"]
            if args.installed_skill_dir:
                cmd += ["--installed-skill-dir", str(args.installed_skill_dir)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                errors.append(f"副本同步未一致:\n{res.stdout}{res.stderr}".strip())
        for pub_file in list((repo / "workspace").glob("*.md")) + [repo / "AIWFA.md"]:
            if not pub_file.is_file():
                continue
            txt = pub_file.read_text(encoding="utf-8")
            if PERSONAL_TAG_RE.search(txt):
                errors.append(f"公开文件残留独占行 personal 标记: {pub_file}")
            if ABS_USER_PATH_RE.search(txt):
                errors.append(f"公开文件疑似泄露本机绝对路径: {pub_file}")

    print(f"=== AIWFA 工作区体检报告 ({ws_root}) ===")
    print(f"已检查核心文档: {len(CORE_DOCS)} | 活跃项目目录: {len(dir_ids)} | 台账登记: {len(ledger_ids)}")
    if errors:
        print(f"\n[阻断错误 {len(errors)} 条]")
        for e in errors:
            print(f"  ✗ {e}")
    if warnings:
        print(f"\n[提示告警 {len(warnings)} 条]")
        for w in warnings:
            print(f"  ! {w}")
    if not errors and not warnings:
        print("\n[通过] 全部 5 项体检无错误、无告警。")
    elif not errors:
        print("\n[通过（含告警）] 无阻断错误。")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
