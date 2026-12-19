#!/usr/bin/env python3
"""AIWFA 工作区一键体检硬门禁脚本（8 大项校验 + 可选历史欠账基线）。

检查项：
1. 规则中枢、标准目录与双账本齐全检查。
2. 目录与台账编号对齐检查（防孤儿目录、防重号）。
3. 项目命名规范校验（纯中文严格 6 字 / 含英数 4–8 字符）。
4. 活跃项目 `背景情况.md` 存在性与八段结构检查。
5. 上下文体积门禁（`理解的日志.md` 超 12 KB 或超过保留条数、`复利与踩坑.md` 超 5.5 KB 触发瘦身告警）。
6. 根目录双账本 L3 高敏明文防泄露扫描（18 位身份证 / 11 位大陆手机号）。
7. 公开仓库脱敏、副本一致与 lite 原则编号对齐（`--repo-root`；在框架仓库内默认自动启用）。
8. v2.4 契约条文存在性（确认边界、改前搜旧词、盲审派活、三轮优化与验收红线）。

可选历史欠账基线（baseline / ratchet，只减不增）：
- `--write-baseline PATH` 把当前阻断错误写入基线；`--dry-run` 只预演不落盘。
- `--baseline PATH` 允许基线内旧债继续存在，新增违规失败；旧债减少时告警并提示收紧。
- `--tighten-baseline` 在旧债减少后把基线改写为当前剩余项。

默认语义：
- 第 1–4、6–8 项结构性/安全/契约违规记为错误，退出码 1。
- 第 5 项体积超限记为告警；仅 `--strict` 时告警也导致退出码 1。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from aiwfa_config import (  # noqa: E402
    CORE_DOCS,
    ENGINEERING_PRINCIPLE_TITLES,
    LOG_KEEP_ROWS,
    LOG_SIZE_WARN_BYTES,
    ON_DEMAND_DOCS,
    PITFALLS_SIZE_WARN_BYTES,
    PUBLIC_SCAN_GLOBS,
    VERSION,
)

REQUIRED_BG_SECTIONS = [
    "## 一、", "## 二、", "## 三、", "## 四、",
    "## 五、", "## 六、", "## 七、", "## 八、",
]

PROJECT_DIR_RE = re.compile(r"^(Project-\d{3,})-(.+)$")
PURE_CJK_RE = re.compile(r"^[\u4e00-\u9fff]+$")
ALNUM_MIX_RE = re.compile(r"^[\u4e00-\u9fffA-Za-z0-9]+$")
LEDGER_ID_RE = re.compile(r"^\|\s*(Project-\d{3,})\s*\|")
PERSONAL_TAG_RE = re.compile(r"^\s*<!--\s*personal(?::start)?\s*-->\s*$", re.MULTILINE)
ABS_USER_PATH_RE = re.compile(r"(/Users/[A-Za-z0-9._-]+/|C:\\\\Users\\\\[A-Za-z0-9._-]+\\\\)")
CN_ID_RE = re.compile(r"(?<!\d)[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)")
CN_PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
PRINCIPLE_HEADING_RE = re.compile(r"^###\s*原则([一二三四五六七八])：\s*(.+)$")
LITE_PRINCIPLE_RE = re.compile(r"^(\d+)\.\s*\*\*(.+?)\*\*")
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8}
BASELINE_SCHEMA = "aiwfa-check-baseline/v1"
V24_CONTRACTS: list[tuple[str, tuple[str, ...]]] = [
    ("agent.md", ("必须先问", "明确豁免", "负面清单优先")),
    ("新项目流程.md", ("搜旧词", "一次改全")),
    ("工程的原则.md", ("三轮深度优化", "前后实证")),
    ("多Agent协作.md", ("盲审", "接口清晰")),
    ("复利与踩坑.md", ("历史欠账基线", "已下沉")),
]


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


def looks_like_framework_repo(path: Path) -> bool:
    return (path / "workspace").is_dir() and (path / "AIWFA.md").is_file() and (path / "scripts" / "sync_aiwfa.py").is_file()


def looks_like_user_workspace(path: Path) -> bool:
    return (path / "Workspace").is_dir() or (path / "项目的台账.md").is_file()


def iter_scan_files(root: Path, patterns: list[str]) -> list[Path]:
    files: list[Path] = []
    seen: set[Path] = set()
    for pattern in patterns:
        for path in sorted(root.glob(pattern)):
            if path.is_file() and path not in seen:
                seen.add(path)
                files.append(path)
    return files


def scan_public_text(path: Path, errors: list[str]) -> None:
    txt = path.read_text(encoding="utf-8")
    if PERSONAL_TAG_RE.search(txt):
        errors.append(f"公开文件残留独占行 personal 标记: {path}")
    if ABS_USER_PATH_RE.search(txt):
        errors.append(f"公开文件疑似泄露本机绝对路径: {path}")


def extract_full_principles(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for line in text.splitlines():
        m = PRINCIPLE_HEADING_RE.match(line.strip())
        if m:
            found.append((CN_NUM[m.group(1)], m.group(2).split("（")[0].strip()))
    return found


def extract_lite_principles(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    in_section = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## 二、"):
            in_section = True
            continue
        if in_section and stripped.startswith("## "):
            break
        if in_section:
            m = LITE_PRINCIPLE_RE.match(stripped)
            if m:
                found.append((int(m.group(1)), m.group(2).strip()))
    return found


def check_lite_alignment(repo: Path, errors: list[str]) -> None:
    full_path = repo / "workspace" / "工程的原则.md"
    lite_path = repo / "lite" / "rules" / "aiwfa-core.md"
    if not full_path.is_file() or not lite_path.is_file():
        errors.append("缺少完整版工程原则或 lite 常驻规则，无法做原则编号对齐检查")
        return
    full = extract_full_principles(full_path.read_text(encoding="utf-8"))
    lite = extract_lite_principles(lite_path.read_text(encoding="utf-8"))
    expected = list(enumerate(ENGINEERING_PRINCIPLE_TITLES, start=1))
    if full != expected:
        errors.append(f"完整版工程原则编号/标题与配置源不一致: {full}")
    if lite != expected:
        errors.append(f"lite 工程原则编号/标题与完整版不一致: lite={lite} expected={expected}")


def check_repo_publication(repo: Path, ws_dir: Path | None, installed_skill_dir: Path | None, errors: list[str]) -> None:
    sync_script = repo / "scripts" / "sync_aiwfa.py"
    source_dir = ws_dir if ws_dir and (ws_dir / "agent.md").is_file() else repo / "workspace"
    if sync_script.is_file():
        cmd = ["python3", str(sync_script), "--repo-root", str(repo), "--source", str(source_dir), "--check"]
        if installed_skill_dir:
            cmd += ["--installed-skill-dir", str(installed_skill_dir)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            errors.append(f"副本同步未一致:\n{res.stdout}{res.stderr}".strip())
    for pub_file in iter_scan_files(repo, PUBLIC_SCAN_GLOBS):
        scan_public_text(pub_file, errors)
    check_lite_alignment(repo, errors)

    for doc in CORE_DOCS:
        path = repo / "workspace" / doc
        if not path.is_file():
            errors.append(f"仓库缺少核心文档: workspace/{doc}")
            continue
        text = path.read_text(encoding="utf-8")
        if VERSION not in text:
            errors.append(f"仓库核心文档未校准到 {VERSION}: workspace/{doc}")
    check_v24_contracts(repo / "workspace", errors)


def check_user_workspace(
    ws_root: Path,
    errors: list[str],
    warnings: list[str],
) -> tuple[int, int]:
    ws_dir = ws_root / "Workspace"
    proj_dir = ws_dir / "Project"
    archive_dir = proj_dir / "Archive"
    ledger_archive_dir = ws_dir / "LedgerArchive"
    ledger_path = ws_root / "项目的台账.md"
    log_path = ws_root / "理解的日志.md"

    for doc in CORE_DOCS:
        if not (ws_dir / doc).is_file():
            errors.append(f"缺少核心文档: Workspace/{doc}")
    for doc in ON_DEMAND_DOCS:
        if not (ws_dir / doc).is_file():
            warnings.append(f"缺少按需文档: Workspace/{doc}")
    for f in (ledger_path, log_path):
        if not f.is_file():
            errors.append(f"缺少工作区账本: {f.name}")
    if not proj_dir.is_dir():
        errors.append("缺少项目目录: Workspace/Project/")
    if not archive_dir.is_dir():
        errors.append("缺少归档目录: Workspace/Project/Archive/")
    if not ledger_archive_dir.is_dir():
        errors.append("缺少账本归档目录: Workspace/LedgerArchive/")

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
                errors.append(f"非规范项目目录名: Workspace/Project/{entry.name}")
                continue
            pid, short_name = m.group(1), m.group(2)
            if pid in dir_ids:
                errors.append(f"存在重复编号目录: {pid} ({dir_ids[pid].name} 与 {entry.name})")
            dir_ids[pid] = entry

            name_issue = check_short_name(short_name)
            if name_issue:
                errors.append(f"命名不合规 `{entry.name}`: {name_issue}")

            bg = entry / "背景情况.md"
            if not bg.is_file():
                errors.append(f"缺少背景文件: Workspace/Project/{entry.name}/背景情况.md")
            else:
                bg_text = bg.read_text(encoding="utf-8")
                missing_sec = [s for s in REQUIRED_BG_SECTIONS if s not in bg_text]
                if missing_sec:
                    errors.append(f"`{entry.name}/背景情况.md` 缺少章节: {', '.join(missing_sec)}")

    ledger_set = set(ledger_ids)
    for pid, path in dir_ids.items():
        if pid not in ledger_set:
            errors.append(f"孤儿项目目录（未登记在项目的台账）: {path.name}")
    for pid in ledger_ids:
        if pid not in dir_ids and archive_dir.is_dir():
            archived = any(p.is_dir() and p.name.startswith(pid + "-") for p in archive_dir.iterdir())
            if not archived:
                errors.append(f"台账登记但未见项目目录: {pid}")

    if log_path.is_file():
        log_size = log_path.stat().st_size
        log_rows = sum(
            1 for ln in log_path.read_text(encoding="utf-8").splitlines()
            if ln.strip().startswith("|") and not ln.strip().startswith("| 日期") and not ln.strip().startswith("|---")
        )
        if log_size > LOG_SIZE_WARN_BYTES or log_rows > LOG_KEEP_ROWS:
            warnings.append(
                f"理解的日志体积偏大（{log_size:,} B / {log_rows} 条，保留门槛 {LOG_KEEP_ROWS} 条），"
                "建议运行 scripts/archive_ledgers.py 瘦身"
            )
    pitfalls_path = ws_dir / "复利与踩坑.md"
    if pitfalls_path.is_file() and pitfalls_path.stat().st_size > PITFALLS_SIZE_WARN_BYTES:
        warnings.append(
            f"复利与踩坑.md 体积偏大（{pitfalls_path.stat().st_size:,} B），建议将长案例迁入 LedgerArchive/踩坑案例库.md"
        )

    for f in (ledger_path, log_path):
        if not f.is_file():
            continue
        txt = f.read_text(encoding="utf-8")
        if CN_ID_RE.search(txt):
            errors.append(f"高敏防泄露阻断：{f.name} 疑似含 18 位身份证号明文")
        if CN_PHONE_RE.search(txt):
            errors.append(f"高敏防泄露阻断：{f.name} 疑似含 11 位手机号明文")

    if ledger_archive_dir.is_dir():
        for archived in sorted(ledger_archive_dir.glob("*.md")):
            scan_public_text(archived, errors)
            txt = archived.read_text(encoding="utf-8")
            if CN_ID_RE.search(txt):
                errors.append(f"高敏防泄露阻断：LedgerArchive/{archived.name} 疑似含 18 位身份证号明文")
            if CN_PHONE_RE.search(txt):
                errors.append(f"高敏防泄露阻断：LedgerArchive/{archived.name} 疑似含 11 位手机号明文")

    check_v24_contracts(ws_dir, errors)
    return len(dir_ids), len(ledger_ids)


def check_v24_contracts(docs_dir: Path, errors: list[str]) -> None:
    if not docs_dir.is_dir():
        return
    for filename, phrases in V24_CONTRACTS:
        path = docs_dir / filename
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        missing = [phrase for phrase in phrases if phrase not in text]
        if missing:
            errors.append(f"v2.4 契约缺失 `{filename}`: {', '.join(missing)}")


def load_baseline(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("items", [])
    messages: list[str] = []
    for item in items:
        if isinstance(item, dict) and "message" in item:
            messages.append(str(item["message"]))
        else:
            messages.append(str(item))
    return messages


def dump_baseline(errors: list[str]) -> str:
    payload = {
        "schema": BASELINE_SCHEMA,
        "version": VERSION,
        "items": [{"message": msg} for msg in sorted(set(errors))],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def write_baseline_file(path: Path, errors: list[str], dry_run: bool) -> None:
    content = dump_baseline(errors)
    if dry_run:
        print(f"[预演] 将写入基线 {path}（{len(set(errors))} 条），未落盘。")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"[基线] 已写入 {path}（{len(set(errors))} 条）。")


def apply_baseline(
    errors: list[str],
    warnings: list[str],
    baseline_path: Path,
    tighten: bool,
    dry_run: bool,
) -> list[str]:
    if not baseline_path.is_file():
        errors.append(f"缺少历史欠账基线文件: {baseline_path}")
        return errors
    baseline = set(load_baseline(baseline_path))
    current = set(errors)
    new_errors = sorted(current - baseline)
    resolved = sorted(baseline - current)
    remaining = sorted(current & baseline)
    if remaining:
        warnings.append(f"历史欠账仍在基线内（{len(remaining)} 条），只减不增。")
    if resolved:
        warnings.append(
            f"历史欠账已减少 {len(resolved)} 条，请运行 --tighten-baseline 收紧基线。"
        )
        if tighten:
            write_baseline_file(baseline_path, remaining, dry_run)
    return new_errors


def main(argv: list[str]) -> int:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=f"AIWFA {VERSION} 工作区一键体检工具（8 大项）。")
    parser.add_argument("--workspace", type=Path, default=default_root, help="工作区根目录")
    parser.add_argument("--repo-root", type=Path, default=None, help="联动校验公开仓库同步与脱敏；框架仓库内默认可自动识别")
    parser.add_argument("--installed-skill-dir", type=Path, default=None, help="可选：联动校验全局 aiwfa 技能副本")
    parser.add_argument("--strict", action="store_true", help="将提示告警也视为失败返回码 1")
    parser.add_argument("--skip-repo", action="store_true", help="跳过第 7 项公开仓库脱敏与副本一致检查")
    parser.add_argument("--baseline", type=Path, default=None, help="历史欠账基线文件；基线内旧债放行，新增违规失败")
    parser.add_argument("--write-baseline", type=Path, default=None, help="把当前阻断错误写入基线文件")
    parser.add_argument("--tighten-baseline", action="store_true", help="旧债减少后把 --baseline 收紧为当前剩余项")
    parser.add_argument("--dry-run", action="store_true", help="预演基线写入或收紧，不落盘")
    args = parser.parse_args(argv)

    ws_root = args.workspace.expanduser().resolve()
    repo_root = args.repo_root.expanduser().resolve() if args.repo_root else None
    if repo_root is None and not args.skip_repo and looks_like_framework_repo(default_root):
        repo_root = default_root

    errors: list[str] = []
    warnings: list[str] = []
    dir_count = 0
    ledger_count = 0

    user_workspace = looks_like_user_workspace(ws_root)
    repo_only = (not user_workspace) and repo_root is not None and ws_root == repo_root

    if user_workspace:
        dir_count, ledger_count = check_user_workspace(ws_root, errors, warnings)
    elif not repo_only:
        errors.append(f"未识别为已初始化工作区: {ws_root}")

    if repo_root is not None and not args.skip_repo:
        ws_dir = ws_root / "Workspace" if user_workspace else None
        check_repo_publication(repo_root, ws_dir, args.installed_skill_dir, errors)
        workspace_ledger_archive = (repo_root / "Workspace" / "LedgerArchive")
        if workspace_ledger_archive.is_dir():
            for archived in sorted(workspace_ledger_archive.glob("*.md")):
                scan_public_text(archived, errors)

    if args.write_baseline:
        write_baseline_file(args.write_baseline.expanduser().resolve(), errors, args.dry_run)
        if args.dry_run:
            return 0 if not errors else 1
        print(f"=== AIWFA {VERSION} 工作区体检报告 ({ws_root}) ===")
        print(f"[基线写入] 已记录 {len(set(errors))} 条当前阻断错误。")
        return 0

    if args.baseline:
        errors = apply_baseline(
            errors,
            warnings,
            args.baseline.expanduser().resolve(),
            args.tighten_baseline,
            args.dry_run,
        )

    print(f"=== AIWFA {VERSION} 工作区体检报告 ({ws_root}) ===")
    if repo_only:
        print("模式: 框架仓库发布校验（同步 / 脱敏 / lite 对齐）")
    else:
        print(f"已检查核心文档: {len(CORE_DOCS)} | 活跃项目目录: {dir_count} | 台账登记: {ledger_count}")
    if errors:
        print(f"\n[阻断错误 {len(errors)} 条]")
        for e in errors:
            print(f"  ✗ {e}")
    if warnings:
        print(f"\n[提示告警 {len(warnings)} 条]")
        for w in warnings:
            print(f"  ! {w}")
    if not errors and not warnings:
        print("\n[通过] 全部 8 项体检无错误、无告警。")
    elif not errors:
        print("\n[通过（含告警）] 无阻断错误。使用 --strict 可将告警视为失败。")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
