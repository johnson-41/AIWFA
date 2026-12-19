#!/usr/bin/env python3
"""AIWFA 账本滚动归档脚本（控制冷启动上下文体积）。

规则：
1. `项目的台账.md`：仅迁移状态为「已完成」且归档日期非空（且非 `—`）的历史项目行，
   按归档日期（YYYY-MM-DD）归入 `Workspace/LedgerArchive/项目的台账_YYYY-QN.md`。
   活跃项目、长期运营型项目与「下一个可用编号」始终保留在根目录。
2. `理解的日志.md`：根目录仅保留最近 `--keep` 条（默认 10 条）；
   超出条数（且满足 `--days`，默认 0 即不再死等 30 天）立即按记录日期归入
   `Workspace/LedgerArchive/理解的日志_YYYY-QN.md`（只读）。
3. 支持 `--dry-run` 预览不写入。
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import stat
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from aiwfa_config import LOG_KEEP_ROWS, VERSION  # noqa: E402

DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
ARCHIVE_READONLY_MODE = stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH


def make_writable(path: Path) -> None:
    if path.exists():
        path.chmod(path.stat().st_mode | stat.S_IWUSR)


def make_readonly(path: Path) -> None:
    path.chmod(ARCHIVE_READONLY_MODE)


def quarter_key(date_str: str) -> str:
    m = DATE_RE.search(date_str)
    if not m:
        today = dt.date.today()
        q = (today.month - 1) // 3 + 1
        return f"{today.year}-Q{q}"
    year, month = int(m.group(1)), int(m.group(2))
    q = (month - 1) // 3 + 1
    return f"{year}-Q{q}"


def append_archive_rows(archive_path: Path, title: str, header_lines: list[str], rows: list[str]) -> None:
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    if not archive_path.is_file():
        content = (
            f"# {title}（只读归档）\n\n"
            f"> 本文件由 `scripts/archive_ledgers.py`（AIWFA {VERSION}）自动归档，只读留存。\n\n"
        )
        content += "\n".join(header_lines) + "\n" + "\n".join(rows) + "\n"
    else:
        make_writable(archive_path)
        existing = archive_path.read_text(encoding="utf-8").rstrip("\n")
        content = existing + "\n" + "\n".join(rows) + "\n"
    archive_path.write_text(content, encoding="utf-8")
    make_readonly(archive_path)


def archive_project_ledger(ws_root: Path, dry_run: bool) -> int:
    ledger = ws_root / "项目的台账.md"
    if not ledger.is_file():
        return 0
    lines = ledger.read_text(encoding="utf-8").splitlines()
    out_lines: list[str] = []
    header_lines: list[str] = []
    archived_by_q: dict[str, list[str]] = defaultdict(list)

    in_table = False
    status_idx = -1
    archive_idx = -1

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("| 编号 |"):
            in_table = True
            cols = [c.strip() for c in stripped.strip("|").split("|")]
            status_idx = cols.index("状态") if "状态" in cols else -1
            archive_idx = cols.index("归档日期") if "归档日期" in cols else -1
            header_lines = [line]
            out_lines.append(line)
            continue
        if in_table and stripped.startswith("|---"):
            header_lines.append(line)
            out_lines.append(line)
            continue
        if in_table and stripped.startswith("|"):
            cols = [c.strip() for c in stripped.strip("|").split("|")]
            is_done = status_idx >= 0 and status_idx < len(cols) and cols[status_idx] == "已完成"
            arch_date = cols[archive_idx] if (archive_idx >= 0 and archive_idx < len(cols)) else ""
            has_arch_date = bool(DATE_RE.search(arch_date))
            if is_done and has_arch_date:
                archived_by_q[quarter_key(arch_date)].append(line)
                continue
            out_lines.append(line)
            continue
        if in_table and not stripped.startswith("|"):
            in_table = False
        out_lines.append(line)

    moved = sum(len(v) for v in archived_by_q.values())
    if moved and not dry_run:
        arch_dir = ws_root / "Workspace" / "LedgerArchive"
        for q, rows in sorted(archived_by_q.items()):
            append_archive_rows(arch_dir / f"项目的台账_{q}.md", f"项目的台账 {q}", header_lines, rows)
        tmp = ledger.with_suffix(".md.tmp")
        tmp.write_text("\n".join(out_lines).rstrip("\n") + "\n", encoding="utf-8")
        os.replace(tmp, ledger)
    print(f"项目的台账: {'预计归档' if dry_run else '已归档'} {moved} 条已完成记录")
    return moved


def archive_understanding_log(ws_root: Path, keep: int, days: int, dry_run: bool) -> int:
    log_path = ws_root / "理解的日志.md"
    if not log_path.is_file():
        return 0
    lines = log_path.read_text(encoding="utf-8").splitlines()
    prefix: list[str] = []
    header_lines: list[str] = []
    data_rows: list[str] = []
    suffix: list[str] = []

    state = "prefix"
    for line in lines:
        stripped = line.strip()
        if state == "prefix" and stripped.startswith("| 日期 |"):
            state = "header"
            header_lines.append(line)
            continue
        if state == "header":
            if stripped.startswith("|---"):
                header_lines.append(line)
                state = "rows"
                continue
        if state == "rows":
            if stripped.startswith("|"):
                data_rows.append(line)
                continue
            state = "suffix"
        if state == "prefix":
            prefix.append(line)
        else:
            suffix.append(line)

    if len(data_rows) <= keep:
        print(f"理解的日志: 当前 {len(data_rows)} 条 ≤ 保留阈值 {keep} 条，无需归档")
        return 0

    cutoff = dt.date.today() - dt.timedelta(days=days) if days > 0 else None
    overflow_count = len(data_rows) - keep
    candidates = data_rows[:overflow_count]
    kept_tail = data_rows[overflow_count:]
    kept_head: list[str] = []
    archived_by_q: dict[str, list[str]] = defaultdict(list)

    for row in candidates:
        m = DATE_RE.search(row)
        if cutoff is None:
            q = quarter_key(m.group(0) if m else "")
            archived_by_q[q].append(row)
            continue
        if m:
            row_date = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if row_date < cutoff:
                archived_by_q[quarter_key(m.group(0))].append(row)
                continue
        kept_head.append(row)

    moved = sum(len(v) for v in archived_by_q.values())
    if moved and not dry_run:
        arch_dir = ws_root / "Workspace" / "LedgerArchive"
        for q, rows in sorted(archived_by_q.items()):
            append_archive_rows(arch_dir / f"理解的日志_{q}.md", f"理解的日志 {q}", header_lines, rows)
        rebuilt = prefix + header_lines + kept_head + kept_tail + suffix
        tmp = log_path.with_suffix(".md.tmp")
        tmp.write_text("\n".join(rebuilt).rstrip("\n") + "\n", encoding="utf-8")
        os.replace(tmp, log_path)
    print(f"理解的日志: {'预计归档' if dry_run else '已归档'} {moved} 条历史记录（保留 {len(kept_head) + len(kept_tail)} 条）")
    return moved


def main(argv: list[str]) -> int:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="AIWFA 账本滚动只读归档工具。")
    parser.add_argument("--workspace", type=Path, default=default_root, help="工作区根目录")
    parser.add_argument(
        "--keep",
        type=int,
        default=LOG_KEEP_ROWS,
        help=f"理解的日志根目录保留最新条数（默认 {LOG_KEEP_ROWS}）",
    )
    parser.add_argument("--days", type=int, default=0, help="可选天数门槛（默认 0：超出保留条数即归档）")
    parser.add_argument("--dry-run", action="store_true", help="只预览不修改文件")
    args = parser.parse_args(argv)

    ws_root = args.workspace.expanduser().resolve()
    archive_project_ledger(ws_root, dry_run=args.dry_run)
    archive_understanding_log(ws_root, keep=args.keep, days=args.days, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
