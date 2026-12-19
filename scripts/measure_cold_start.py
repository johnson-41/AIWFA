#!/usr/bin/env python3
"""实测 AIWFA 冷启动读取字节数（完整版 vs lite，未归档 vs 保留 10 条）。

在临时目录真实初始化工作区并写入标准示例数据，输出可复现对照结果。
禁止把未运行的估计值写入文档。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from aiwfa_config import LOG_KEEP_ROWS, VERSION  # noqa: E402

FULL_COLD_START_DOCS = [
    "Workspace/agent.md",
    "Workspace/全局工作台.md",
    "Workspace/复利与踩坑.md",
    "Workspace/新项目流程.md",
    "项目的台账.md",
    "理解的日志.md",
]


def file_bytes(path: Path) -> int:
    return path.stat().st_size if path.is_file() else 0


def measure_full(ws: Path) -> dict[str, int]:
    parts = {rel: file_bytes(ws / rel) for rel in FULL_COLD_START_DOCS}
    parts["total"] = sum(parts.values())
    return parts


def create_sample_projects(ws: Path) -> None:
    samples = [
        ("项目财务预算", "交付型", "思考", "L2", "示例：整理年度预算口径与交付表。"),
        ("公众号运营记", "长期运营型", "阶梯", "L1", "示例：长期运营型内容排期。"),
    ]
    for short_name, project_type, mode, privacy, desc in samples:
        res = subprocess.run(
            [
                sys.executable,
                str(ws / "scripts" / "new_project.py"),
                short_name,
                "--workspace",
                str(ws),
                "--type",
                project_type,
                "--mode",
                mode,
                "--privacy",
                privacy,
                "--desc",
                desc,
                "--note",
                "冷启动实测示例项目",
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(res.stdout + res.stderr)


def write_sample_log(ws: Path, rows: int) -> None:
    log = ws / "理解的日志.md"
    lines = [
        "# 理解的日志",
        "",
        "> 活跃需求理解复核记录。根目录保留最近 10 条，超出后运行 `scripts/archive_ledgers.py` 按季度归档。",
        "",
        "| 日期 | 项目 | 条目 | 我的理解 | 用户确认 | 结论或修正 |",
        "|---|---|---|---|---|---|",
    ]
    for i in range(1, rows + 1):
        day = f"{(i % 28) + 1:02d}"
        month = "11" if i <= 15 else "12"
        lines.append(
            f"| 2026-{month}-{day} | Project-001 | 复核-{i:02d} | "
            f"示例理解条目 {i:02d}：确认范围、交付物与验收口径，不含高敏明细。 | 1 准确 | 按此推进 |"
        )
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_check(ws: Path) -> dict[str, object]:
    cmd = [
        sys.executable,
        str(ws / "scripts" / "check_workspace.py"),
        "--workspace",
        str(ws),
        "--skip-repo",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "returncode": res.returncode,
        "stdout": res.stdout,
        "stderr": res.stderr,
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=f"AIWFA {VERSION} 冷启动读取字节数实测。")
    parser.add_argument("--rows", type=int, default=25, help="未归档场景写入的理解日志条数（默认 25）")
    parser.add_argument("--json", action="store_true", help="仅输出 JSON")
    parser.add_argument("--keep-dir", type=Path, default=None, help="可选：保留实测工作区目录")
    args = parser.parse_args(argv)

    tmp_ctx = tempfile.TemporaryDirectory(prefix="aiwfa-cold-")
    ws = Path(args.keep_dir).expanduser().resolve() if args.keep_dir else Path(tmp_ctx.name)
    ws.mkdir(parents=True, exist_ok=True)

    init = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "init_workspace.py"), "--target", str(ws), "--source-repo", str(REPO_ROOT)],
        capture_output=True,
        text=True,
    )
    if init.returncode != 0:
        print(init.stdout)
        print(init.stderr, file=sys.stderr)
        return 1

    create_sample_projects(ws)
    write_sample_log(ws, args.rows)

    before = measure_full(ws)
    check_before = run_check(ws)

    archive = subprocess.run(
        [sys.executable, str(ws / "scripts" / "archive_ledgers.py"), "--workspace", str(ws)],
        capture_output=True,
        text=True,
    )
    if archive.returncode != 0:
        print(archive.stdout)
        print(archive.stderr, file=sys.stderr)
        return 1

    after = measure_full(ws)
    check_after = run_check(ws)
    lite_core = file_bytes(REPO_ROOT / "lite" / "rules" / "aiwfa-core.md")
    lite_skill = file_bytes(REPO_ROOT / "lite" / "skills" / "aiwfa-lite" / "SKILL.md")

    result = {
        "version": VERSION,
        "workspace": str(ws),
        "unarchived_log_rows": args.rows,
        "keep_rows": LOG_KEEP_ROWS,
        "full_unarchived_bytes": before,
        "full_archived_bytes": after,
        "lite_core_bytes": lite_core,
        "lite_skill_bytes": lite_skill,
        "check_unarchived": {
            "returncode": check_before["returncode"],
            "stdout": check_before["stdout"],
        },
        "check_archived": {
            "returncode": check_after["returncode"],
            "stdout": check_after["stdout"],
        },
        "archive_stdout": archive.stdout,
        "saved_bytes_after_archive": before["total"] - after["total"],
        "full_vs_lite_archived_delta": after["total"] - lite_core,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"=== AIWFA {VERSION} 冷启动读取字节数实测 ===")
        print(f"工作区: {ws}")
        print(f"未归档日志条数: {args.rows} | 归档后保留: {LOG_KEEP_ROWS}")
        print("")
        print("[完整版 · 未滚动归档]")
        for key, value in before.items():
            print(f"  {key}: {value} B")
        print(f"  体检退出码: {check_before['returncode']}")
        print(check_before["stdout"].rstrip())
        print("")
        print("[完整版 · 滚动归档保留 10 条]")
        for key, value in after.items():
            print(f"  {key}: {value} B")
        print(f"  归档输出: {archive.stdout.strip()}")
        print(f"  体检退出码: {check_after['returncode']}")
        print(check_after["stdout"].rstrip())
        print("")
        print("[lite]")
        print(f"  lite/rules/aiwfa-core.md: {lite_core} B")
        print(f"  lite/skills/aiwfa-lite/SKILL.md: {lite_skill} B")
        print("")
        print(f"归档节省: {result['saved_bytes_after_archive']} B")
        print(f"完整版归档后相对 lite 常驻规则多读: {result['full_vs_lite_archived_delta']} B")
        print("")
        print("复现命令: python3 scripts/measure_cold_start.py")

    if args.keep_dir is None:
        tmp_ctx.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
