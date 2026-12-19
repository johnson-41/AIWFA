#!/usr/bin/env python3
"""AIWFA 原子取号与建档脚本（防多会话撞号与写覆盖）。

功能：
1. 使用跨平台文件锁（macOS/Linux `fcntl.flock`；Windows `msvcrt.locking`；
   其余环境回退独占锁文件）保护取号与台账写入。`--dry-run` 不加锁、不落盘。
2. 同时扫描 `项目的台账.md`、`Workspace/Project/` 与 `Workspace/Project/Archive/`，
   取最大 Project-NNN + 1，绝不复用或撞号。
3. 校验核心短名合规性：
   - 禁止非法路径字符（/ \\ : * ? " < > | 与空白字符）；
   - 纯中文必须严格 6 个汉字；含必要数字/英文缩写时允许总长 4–8 字符。
4. 创建 `Workspace/Project/Project-NNN-短名/` 与带隐私级别、多 Agent 分工、
   八段模板及跨会话「状态锚点」的 `背景情况.md`。
5. 原子追加登记到 `项目的台账.md` 并更新「下一个可用编号」。
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import os
import re
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from aiwfa_config import VERSION  # noqa: E402

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:
    msvcrt = None  # type: ignore[assignment]

ILLEGAL_CHARS_RE = re.compile(r'[/\\:*?"<>|\s]')
PURE_CJK_RE = re.compile(r"^[\u4e00-\u9fff]+$")
ALNUM_MIX_RE = re.compile(r"^[\u4e00-\u9fffA-Za-z0-9]+$")
PROJECT_NUM_RE = re.compile(r"Project-(\d{3,})")


def validate_short_name(name: str) -> tuple[bool, str]:
    if not name:
        return False, "项目短名不能为空"
    if ILLEGAL_CHARS_RE.search(name):
        return False, f"项目短名 `{name}` 含非法路径字符或空白"
    if not ALNUM_MIX_RE.match(name):
        return False, f"项目短名 `{name}` 仅允许汉字、英文字母与数字"
    if PURE_CJK_RE.match(name):
        if len(name) != 6:
            return False, f"纯中文短名 `{name}` 长度为 {len(name)}，须严格 6 个汉字"
        return True, "校验通过（纯中文严格 6 字）"
    if not (4 <= len(name) <= 8):
        return False, f"中英数混排短名 `{name}` 长度为 {len(name)}，须在 4–8 字符内"
    return True, f"校验通过（含英数专有名词，{len(name)} 字符）"


def _lock_exclusive_file(lock_path: Path, timeout_s: float = 30.0) -> int:
    """无 fcntl/msvcrt 时，用 O_EXCL 独占锁文件实现互斥。"""
    deadline = time.time() + timeout_s
    flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
    while True:
        try:
            return os.open(str(lock_path), flags, 0o644)
        except FileExistsError:
            if time.time() >= deadline:
                raise TimeoutError(f"等待工作区锁超时: {lock_path}")
            time.sleep(0.05)


@contextlib.contextmanager
def workspace_lock(lock_path: Path):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    if fcntl is None and msvcrt is None:
        fd = _lock_exclusive_file(lock_path)
        try:
            yield
        finally:
            os.close(fd)
            with contextlib.suppress(FileNotFoundError):
                lock_path.unlink()
        return

    with lock_path.open("a+", encoding="utf-8") as fh:
        if fcntl is not None:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        else:
            fh.seek(0)
            if fh.read(1) == "":
                fh.write("0")
                fh.flush()
            fh.seek(0)
            while True:
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            else:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)


def scan_max_project_num(workspace_root: Path) -> int:
    max_num = 0
    ledger = workspace_root / "项目的台账.md"
    if ledger.is_file():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if "下一个可用编号" in line:
                continue
            for m in PROJECT_NUM_RE.finditer(line):
                max_num = max(max_num, int(m.group(1)))

    for base in (
        workspace_root / "Workspace" / "Project",
        workspace_root / "Workspace" / "Project" / "Archive",
        workspace_root / "Workspace" / "LedgerArchive",
    ):
        if not base.is_dir():
            continue
        for entry in base.iterdir():
            m = PROJECT_NUM_RE.search(entry.name)
            if m:
                max_num = max(max_num, int(m.group(1)))
            if base.name == "LedgerArchive" and entry.is_file() and entry.suffix == ".md":
                for line in entry.read_text(encoding="utf-8").splitlines():
                    if "下一个可用编号" in line:
                        continue
                    for mm in PROJECT_NUM_RE.finditer(line):
                        max_num = max(max_num, int(mm.group(1)))
    return max_num


def build_background_template(
    project_id: str,
    short_name: str,
    project_type: str,
    mode: str,
    privacy: str,
    raw_desc: str,
    today: str,
) -> str:
    status = "长期运营" if project_type == "长期运营型" else "需求收敛中"
    return f"""# 背景情况 — {project_id}-{short_name}

**创建日期**：{today}
**项目形态**：{project_type}
**执行模式**：{mode}
**隐私级别**：{privacy}
**状态**：{status}

## 一、用户原始描述
{raw_desc or '（原话照录，不改写）'}

## 二、目标与成功标准
（这个项目做成什么样算完成，可验证的写法）

## 三、范围
（做什么、明确不做什么；登记命中的负面清单编号与豁免编号，见 `agent.md` 第 4.8 节）

## 四、交付物与格式
（文件类型、数量、交付位置；涉及视觉/PPT/HTML 时先执行设计技能策展）

## 五、约束与分工（模型中立）
- 时间 / 预算 / 环境限制：
- 多 Agent 分工（可选，按需填写）：

## 六、已确认的决定
| 项 | 决定 | 日期 |
|---|---|---|

## 七、技能策展结果
- 已装可用：
- 已用（含设计呈现审美类技能）：
- 未匹配 / 外部检索引入：

## 八、待确认
（尚未拍板的边界或前提）

---

## 状态锚点（跨会话断点续传 · 每次收尾 5 行更新）
- **更新时间**：{today}
- **当前进度**：已完成建档，待背景收敛
- **最新定稿文件**：无
- **下一步动作**：进入框架提问或方案推演
- **阻塞 / 风险点**：无
"""


def append_to_ledger(
    ledger_path: Path,
    project_id: str,
    short_name: str,
    project_type: str,
    mode: str,
    privacy: str,
    note: str,
    today: str,
    next_id: str,
) -> None:
    if not ledger_path.is_file():
        ledger_path.write_text(
            f"""# 项目的台账

> 工作区根目录：`{ledger_path.parent}` ｜ 框架版本：AIWFA {VERSION}
>
> 规则：交付型与长期运营型项目统一建在 `Workspace/Project/Project-NNN-六字短名/`；编号连续自增不复用。L3 高敏项目在本文档仅写脱敏摘要。

## 项目总表

| 编号 | 项目名称 | 形态 | 隐私 | 模式 | 状态 | 当前步骤 | 交付日期 | 修订截止 | 归档日期 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|

## 编号分配记录

- 下一个可用编号：`{project_id}`
""",
            encoding="utf-8",
        )

    text = ledger_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    # 检测现有表格列数，兼容 9 列旧表与 11 列新表
    header_cols = 9
    table_end_idx = -1
    in_table = False
    for idx, line in enumerate(lines):
        if line.strip().startswith("| 编号 |"):
            in_table = True
            header_cols = len([c for c in line.strip().strip("|").split("|")])
            continue
        if in_table:
            if line.strip().startswith("|"):
                table_end_idx = idx
            else:
                if table_end_idx == -1:
                    table_end_idx = idx - 1
                break

    status = "长期运营" if project_type == "长期运营型" else "未开始"
    step = "步骤 1 建档登记"
    safe_note = note.replace("|", "｜").strip()
    if privacy == "L3" and "L3" not in safe_note:
        safe_note = f"[L3高敏·仅存脱敏摘要] {safe_note}".strip()

    if header_cols >= 11:
        new_row = f"| {project_id} | {short_name} | {project_type} | {privacy} | {mode} | {status} | {step} | — | — | — | {safe_note} |"
    else:
        meta_prefix = f"[{project_type}/{privacy}] "
        new_row = f"| {project_id} | {short_name} | {mode} | {status} | {step} | — | — | — | {meta_prefix}{safe_note} |"

    if table_end_idx >= 0:
        lines.insert(table_end_idx + 1, new_row)
    else:
        lines.append(new_row)

    updated = "\n".join(lines)
    if re.search(r"下一个可用编号：`Project-\d+`", updated):
        updated = re.sub(
            r"下一个可用编号：`Project-\d+`",
            f"下一个可用编号：`{next_id}`",
            updated,
        )
    else:
        updated += f"\n- {today}：分配 `{project_id}`（{short_name}，{project_type}/{privacy}/{mode}）\n- 下一个可用编号：`{next_id}`\n"

    tmp = ledger_path.with_suffix(".md.tmp")
    tmp.write_text(updated.rstrip("\n") + "\n", encoding="utf-8")
    os.replace(tmp, ledger_path)


def parse_args(argv: list[str]) -> argparse.Namespace:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="AIWFA 原子取号与项目建档工具。")
    parser.add_argument("short_name", help="经用户确认的核心短名（纯中文严格 6 字；含英数 4–8 字符）")
    parser.add_argument("--workspace", type=Path, default=default_root, help="工作区根目录")
    parser.add_argument("--type", dest="project_type", choices=["交付型", "长期运营型"], default="交付型", help="项目形态")
    parser.add_argument("--mode", choices=["简单", "阶梯", "思考"], default="阶梯", help="执行模式")
    parser.add_argument("--privacy", choices=["L1", "L2", "L3"], default="L2", help="隐私级别（L1 公开 / L2 内部 / L3 高敏）")
    parser.add_argument("--desc", default="", help="用户原始描述")
    parser.add_argument("--note", default="", help="台账备注（L3 高敏项目仅填脱敏摘要）")
    parser.add_argument("--dry-run", action="store_true", help="仅预演输出将分配的编号与路径，不写入磁盘")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    ok, reason = validate_short_name(args.short_name)
    if not ok:
        print(f"[命名校验失败] {reason}", file=sys.stderr)
        return 2

    ws_root = args.workspace.expanduser().resolve()
    lock_file = ws_root / "Workspace" / ".aiwfa.lock"
    today = dt.date.today().isoformat()

    def allocate_and_maybe_create() -> int:
        max_num = scan_max_project_num(ws_root)
        new_num = max_num + 1
        project_id = f"Project-{new_num:03d}"
        next_id = f"Project-{new_num + 1:03d}"
        folder_name = f"{project_id}-{args.short_name}"
        project_dir = ws_root / "Workspace" / "Project" / folder_name

        if project_dir.exists():
            print(f"[错误] 目标目录已存在: {project_dir}", file=sys.stderr)
            return 3

        if args.dry_run:
            print(f"[预演通过] {reason}")
            print(f"将创建项目: {folder_name}")
            print(f"目录路径: {project_dir}")
            print(f"形态/隐私/模式: {args.project_type} / {args.privacy} / {args.mode}")
            print(f"下一可用编号: {next_id}")
            return 0

        project_dir.mkdir(parents=True, exist_ok=False)
        return _finish_create(
            project_dir=project_dir,
            project_id=project_id,
            next_id=next_id,
            folder_name=folder_name,
            args=args,
            today=today,
            ws_root=ws_root,
        )

    if args.dry_run:
        return allocate_and_maybe_create()

    with workspace_lock(lock_file):
        return allocate_and_maybe_create()


def _finish_create(
    project_dir: Path,
    project_id: str,
    next_id: str,
    folder_name: str,
    args: argparse.Namespace,
    today: str,
    ws_root: Path,
) -> int:
    bg_path = project_dir / "背景情况.md"
    bg_path.write_text(
        build_background_template(
            project_id=project_id,
            short_name=args.short_name,
            project_type=args.project_type,
            mode=args.mode,
            privacy=args.privacy,
            raw_desc=args.desc,
            today=today,
        ),
        encoding="utf-8",
    )
    append_to_ledger(
        ledger_path=ws_root / "项目的台账.md",
        project_id=project_id,
        short_name=args.short_name,
        project_type=args.project_type,
        mode=args.mode,
        privacy=args.privacy,
        note=args.note,
        today=today,
        next_id=next_id,
    )
    print(f"[已完成] 已建档 {folder_name}")
    print(f"项目目录: {project_dir}")
    print(f"背景文件: {bg_path}")
    print(f"下一可用编号: {next_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
