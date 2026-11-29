#!/usr/bin/env python3
"""SIWFA 单真源同步与备份脚本。

功能：
1. 从真源目录（默认本仓库 workspace/，或通过 --source 指定本地 <WORKSPACE_ROOT>/Workspace）
   读取六份核心文档。
2. 对外同步时，仅剥离独占整行的个人内容区块（<!-- personal --> ... <!-- /personal -->
   或 <!-- personal:start --> ... <!-- personal:end -->），不误伤代码块或反引号中的示例。
3. 同步至：
   - 仓库副本：workspace/ 与 skill/siwfa/references/
   - 合并版：SIWFA.md（按严格章节映射拼接，防止标题错位）
   - 可选：--installed-skill-dir 指定的本地已装技能 references/
4. 可选 --backup 在指定备份目录（或真源目录）生成保留全文的日期备份：
   YYYY-MM-DD+SIWFA工作区行为规范备份.md（同日多次追加 -2、-3...）。
5. 支持 --check 只比对不写入，发现不一致时返回退出码 1。
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

DOC_SPECS: list[tuple[str, str]] = [
    ("agent.md", "一、Agent 核心准则与指令"),
    ("全局工作台.md", "二、全局工作台"),
    ("复利与踩坑.md", "三、复利与踩坑"),
    ("新项目流程.md", "四、新项目流程"),
    ("工程的原则.md", "五、工程的原则"),
    ("方法论日志.md", "六、方法论日志"),
]

PERSONAL_START_RE = re.compile(r"^\s*<!--\s*personal(?::start)?\s*-->\s*$")
PERSONAL_END_RE = re.compile(r"^\s*<!--\s*(?:/personal|personal:end)\s*-->\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
VERSION_LINE_RE = re.compile(
    r"^>\s*版本\s*(v[0-9.]+)\s*[｜|]\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\s*[｜|]\s*变更[：:]\s*(.+)$",
    re.MULTILINE,
)


def strip_personal_blocks(text: str) -> str:
    """移除独占整行的 personal 注释块，跳过围栏代码块与行内反引号示例。"""
    lines = text.splitlines(keepends=True)
    result: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    in_personal = False

    for line in lines:
        if not in_personal:
            fence_match = FENCE_RE.match(line)
            if fence_match:
                marker = fence_match.group(1)
                if not in_fence:
                    in_fence = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                elif marker[0] == fence_char and len(marker) >= fence_len:
                    in_fence = False
                result.append(line)
                continue

        if not in_fence:
            if not in_personal and PERSONAL_START_RE.match(line):
                in_personal = True
                continue
            if in_personal:
                if PERSONAL_END_RE.match(line):
                    in_personal = False
                continue

        result.append(line)

    cleaned = "".join(result)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.rstrip("\n") + "\n"


def extract_version_meta(workbench_text: str) -> tuple[str, str, str]:
    match = VERSION_LINE_RE.search(workbench_text)
    if match:
        return match.group(1), match.group(2), match.group(3).strip()
    today = dt.date.today().isoformat()
    return "v1.4", today, "单真源同步更新"


def build_combined_markdown(docs: dict[str, str]) -> str:
    version, date_str, summary = extract_version_meta(docs["全局工作台.md"])
    header = f"""# SIWFA

> 版本 {version} ｜ {date_str} ｜ 变更：{summary}
>
> SIWFA 工作区行为规范，这是可移植的 Agent 工作框架，适用于任何 SI 助手（Claude、Codex、GPT、Gemini 等）。
> 把专属路径与账号全部换成占位符，其余规则与成型版完全一致。
>
> **位置变量 `<WORKSPACE_ROOT>`**：你自选的工作区根目录，例如 `~/work` 或 `D:\\work`。
> 目录结构：`Workspace/`（六份核心文档与备份）+ `Workspace/Project/`（全部项目与归档）
> + 根目录 `项目台账.md`、`理解日志.md`、`scripts/`。
>
> **两种接入方式**：
> - **完整工作区版**：按下方三步初始化 `Workspace/`、`Workspace/Project/` 与双账本，适合项目交付、研究报告与多任务长期协作。
> - **轻量分层版（`lite/`）**：仅吸收「常驻精简规则（规则层级 + STE 汇报 + 工程原则）+ 按需触发技能（理解复核 + 六问盲点清单 + 轻量复利踩坑）」，适合持续迭代软件工程与日常低 Token 协作。
>
> **初始化步骤（三步）**：
> 1. **确定工作区位置**：选定（或创建）工作区根目录 `<WORKSPACE_ROOT>`，并在其下**同时**创建 `Workspace/` 与 `Workspace/Project/` 两个目录。
> 2. **放置文档与安装技能**：把六份核心文档放入 `<WORKSPACE_ROOT>/Workspace/`，并安装 `siwfa`、`ste`、`blindspot-audit` 三个技能（见「初始化检查」）。
> 3. **执行文档，发送启动提示词**：给 SI 助手发「启动接入提示词」（见文末），并把提示词中的路径替换为第 1 步确定的实际位置。
>
> **关于 STE 汇报规范**：该规范源自开源技能 `ste`（原名 ste-zh，ASD-STE100 简化技术中文，MIT 许可）。有 skill 机制则安装；没有，就按「Agent 指令·4.7 节」的降级写法执行。
>
> **本文件由 `scripts/sync_siwfa.py` 自动生成，请勿手工编辑。**

---
"""

    sections: list[str] = [header.rstrip("\n")]
    for filename, section_title in DOC_SPECS:
        body = docs[filename].strip()
        sections.append(f"\n\n## {section_title}\n\n{body}\n\n---")

    footer = """

## 初始化检查

| 检查项 | 命令或方法 | 缺失时的处理 |
|---|---|---|
| 六份核心文档齐全 | 列出 `Workspace/` 中的文件 | 从本仓库 `workspace/` 下载 |
| 两份账本存在 | 检查 `项目台账.md`、`理解日志.md` | 调用 `siwfa` 技能初始化 |
| 同步脚本存在 | 检查 `scripts/sync_siwfa.py` | 从本仓库 `scripts/` 复制 |
| `siwfa` 技能 | 查本地技能库 | 复制本仓库 `skill/siwfa/` |
| `ste` 技能 | 查本地技能库 | 从 ste-zh 仓库安装；未装则按降级写法执行 |
| `blindspot-audit` 技能 | 查本地技能库 | 从 MJL-ren/blindspot-audit 安装；未装则用内置盲点清单 |

## 附：启动接入提示词

接入按三步执行：① 确定工作区位置（`<WORKSPACE_ROOT>`）→ ② 放置六份核心文档并安装技能 → ③ 把下面这段发给你的 SI 助手（提示词中的路径替换为实际位置）：

```
你是我的工作助手。启动任何任务前，先读取 <WORKSPACE_ROOT>/Workspace/ 下的六份核心文档：
agent.md、全局工作台.md、复利与踩坑.md、新项目流程.md、工程的原则.md、方法论日志.md。
同时读取 <WORKSPACE_ROOT>/项目台账.md 与 <WORKSPACE_ROOT>/理解日志.md。
确认理解后，按「新项目流程」执行（简单任务走简单模式快通道），向我的汇报遵循 STE 规范。
```

---

*本框架为通用版，把 `<WORKSPACE_ROOT>` 替换成你的实际路径，即可在任何 SI 助手下初始化。持续迭代型代码研发也可直接使用 `lite/` 轻量分层版。*
"""

    return "".join(sections) + footer


def next_backup_path(backup_dir: Path, today: dt.date | None = None) -> Path:
    date_str = (today or dt.date.today()).isoformat()
    base = backup_dir / f"{date_str}+SIWFA工作区行为规范备份.md"
    if not base.exists():
        return base
    idx = 2
    while True:
        candidate = backup_dir / f"{date_str}-{idx}+SIWFA工作区行为规范备份.md"
        if not candidate.exists():
            return candidate
        idx += 1


def sync_file(target: Path, content: str, check_only: bool) -> tuple[bool, str]:
    existing = target.read_text(encoding="utf-8") if target.exists() else None
    if existing == content:
        return False, f"一致: {target}"
    if check_only:
        return True, f"存在差异: {target}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return True, f"已更新: {target}"


def parse_args(argv: list[str]) -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="同步 SIWFA 单真源核心文档与合并版。")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=repo_root,
        help="SIWFA 仓库根目录（默认自动定位脚本上级目录）",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="私有工作区真源目录（如 ~/work/Workspace）；省略时默认以仓库 workspace/ 为真源",
    )
    parser.add_argument(
        "--installed-skill-dir",
        type=Path,
        default=None,
        help="可选：已安装本地 siwfa 技能目录（同步至其 references/ 子目录）",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="生成当日全文备份（保留 personal 区块）到 --backup-dir 或真源目录",
    )
    parser.add_argument(
        "--backup-dir",
        type=Path,
        default=None,
        help="备份输出目录（默认与真源目录相同）",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查差异不写入；若存在未同步文件则以退出码 1 结束",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    repo_root = args.repo_root.resolve()
    workspace_dir = repo_root / "workspace"
    source_dir = args.source.resolve() if args.source else workspace_dir
    skill_ref_dir = repo_root / "skill" / "siwfa" / "references"
    combined_path = repo_root / "SIWFA.md"

    missing = [name for name, _ in DOC_SPECS if not (source_dir / name).is_file()]
    if missing:
        print(f"[错误] 真源目录 {source_dir} 缺少核心文档: {', '.join(missing)}", file=sys.stderr)
        return 2

    raw_docs: dict[str, str] = {}
    public_docs: dict[str, str] = {}
    for filename, _ in DOC_SPECS:
        raw_text = (source_dir / filename).read_text(encoding="utf-8")
        raw_docs[filename] = raw_text.rstrip("\n") + "\n"
        public_docs[filename] = strip_personal_blocks(raw_text)

    diffs: list[str] = []
    targets: list[tuple[Path, str]] = []

    if source_dir != workspace_dir:
        for filename, content in public_docs.items():
            targets.append((workspace_dir / filename, content))
    else:
        for filename, content in public_docs.items():
            targets.append((workspace_dir / filename, content))

    for filename, content in public_docs.items():
        targets.append((skill_ref_dir / filename, content))

    if args.installed_skill_dir:
        installed_refs = args.installed_skill_dir.expanduser().resolve() / "references"
        for filename, content in public_docs.items():
            targets.append((installed_refs / filename, content))

    combined_content = build_combined_markdown(public_docs)
    targets.append((combined_path, combined_content))

    for target, content in targets:
        changed, msg = sync_file(target, content, check_only=args.check)
        print(msg)
        if changed:
            diffs.append(str(target))

    if args.backup and not args.check:
        backup_dir = (args.backup_dir or source_dir).expanduser().resolve()
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_file = next_backup_path(backup_dir)
        backup_content = build_combined_markdown(raw_docs)
        backup_file.write_text(backup_content, encoding="utf-8")
        print(f"已生成备份: {backup_file}")

    if args.check:
        if diffs:
            print(f"[检查失败] 共 {len(diffs)} 个文件未同步。", file=sys.stderr)
            return 1
        print("[检查通过] 所有副本与合并版均已同步。")
        return 0

    print(f"[完成] 同步结束，共更新 {len(diffs)} 个文件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
