---
name: aiwfa
description: "进入 AIWFA v2.4 工作区框架（工作区初始化、原子建档、项目流程 SOP、硬门禁体检、STE 汇报）。触发：/aiwfa、初始化工作区、按新项目流程做项目、项目的台账、理解的日志、复利与踩坑。"
version: 2.4.0
author: Johnson (johnson-41)
license: MIT
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [workspace, framework, sop, workflow, ste, project-management, chinese]
    homepage: https://github.com/johnson-41/AIWFA
---

# AIWFA v2.4 · AI Workspace Framework（工作区框架规范）

六份核心文档（一规一源）+ 按需文档 `多Agent协作.md` + 双账本（季度归档 + L1/L2/L3 隐私分级）+ 零依赖运维脚本 + STE 汇报规范，把任何 AI 助手变成「有规矩」的工作搭档。
核心规则保持**完全模型中立**；持续迭代软件工程亦可改用本仓库 `lite/` 轻量分层版（`aiwfa-core.md` + `aiwfa-lite`）。

**框架仓库**：https://github.com/johnson-41/AIWFA （MIT）

## 使用方式（三种）

**1. 初始化工作区**（用户要「建立工作系统 / 初始化工作区 / 立规矩」时）：
1. 确认工作区根目录 `<WORKSPACE_ROOT>`（未指定时建议 `~/work` 并询问用户）
2. 优先运行 `python3 scripts/init_workspace.py --target <WORKSPACE_ROOT>`（可先 `--dry-run`）。手工时创建 `Workspace/`、`Workspace/Project/`、`Workspace/Project/Archive/`、`Workspace/LedgerArchive/`、`scripts/`
3. 将本技能 `references/` 下六份核心文档与 `多Agent协作.md` 复制到 `Workspace/`，并从仓库 `scripts/` 复制运维脚本与 `aiwfa_config.py` 到 `scripts/`
4. 在根目录创建活跃双账本 `项目的台账.md` 与 `理解的日志.md`（字段见 `references/全局工作台.md §1.3`）；一键初始化已包含此步
5. 运行 `python3 scripts/check_workspace.py --workspace <WORKSPACE_ROOT>` 完成初始化体检。STE 汇报规范已内置于 `agent.md §4.7`，无需重复安装；缺 `blindspot-audit` 时按内置降级规则执行
6. 输出精简「启动接入提示词」（见文末）

**2. 会话内遵守**：直接按下方「速查契约」与 `references/` 对应主责文档执行。

**3. 项目运行**：先区分三类项目形态（交付型 / 长期运营型 Ongoing / 持续迭代研发），再按解析流与新项目流程推进。

## 核心契约速查（遵循「一规一源」，完整条文读对应主责文档）

- **规则冲突裁决（主责：`references/全局工作台.md §0.2`）**：用户当次指令 ＞ 项目内约定 ＞ `agent.md` ＞ `全局工作台.md` ＞ `新项目流程.md` / `工程的原则.md` ＞ `复利与踩坑.md`（同级取更严）。
- **三类项目形态（主责：`references/新项目流程.md §3.0`）**：
  - **交付型**：`Workspace/Project/Project-NNN-核心短名/`，48h 免费修订一轮，关闭后迁入 `Archive/` 只读。
  - **长期运营型（Ongoing）**：同目录与台账（状态标「长期运营」），跳过 48h 修订窗与封存，按期次滚动，停运再归档。
  - **持续迭代研发**：沿用原独立 Git 仓库分支 / Issue / PR，推荐配合 `lite/` 分层版。
- **精简提示词完整展开契约（主责：`references/agent.md §4.2`）**：
  1. 读 4 份活跃核心文档（`agent.md`、`全局工作台.md`、`复利与踩坑.md`、`新项目流程.md`）与根目录活跃双账本（最近 10 条；涉代码/高风险再读 `工程的原则.md`，`方法论日志.md` 与 `多Agent协作.md` 冷启动免读；续做先读 `背景情况.md` 底部 5 行状态锚点）；
  2. 确认需求理解（复杂任务写入 `理解的日志.md` 并用 `1/2/3/4` 数字选项复核；简单小任务 1–2 句确认）；
  3. **确认理解后第一步——项目自动命名与原子建档**（`references/新项目流程.md §3.0.5`）：纯中文严格 6 汉字，含必要英数缩写允许 4–8 字符；展示确认后调 `python3 scripts/new_project.py` 文件锁原子建档（无脚本降级手工取最大号 +1）；
  4. **视觉设计审美技能策展**（`references/新项目流程.md §3.2`）：凡涉 PPT/HTML/信息图/UI 呈现审美，先查本地技能库，本地与仓库无合适时必查 GitHub/技能市场择优引入，禁止裸写默认粗糙样式；
  5. 按三档模式推进（明确小任务自动走简单模式快通道）；收尾更新状态锚点、按需单向抽炼通用知识进 Obsidian（标 `Source: Project-NNN`）并运行 `scripts/check_workspace.py`；
  6. 全程遵循 STE 汇报规范（主责：`references/agent.md §4.7`）。
- **确认边界（主责：`references/agent.md §4.8`）**：负面清单必须先问；明确豁免可直接推进；冲突时负面清单优先。
- **改前搜旧词（主责：`references/agent.md §4.9`）**：修改规则、数量、列举或名称前按旧说法全仓搜索，同类入口一次改全。
- **多 Agent 协作（主责：`references/多Agent协作.md`）**：路径隔离、独立验证者、重大方案盲审、按接口清晰度派活、连续两轮驳回升级用户裁决。平台专属集群命令不写入核心文档。轻量适配层只引用共有规则，不复制。
- **隐私分级与高风险保护**：项目分 `L1 公开 / L2 内部 / L3 高敏`（`L3` 敏感明细禁入根目录双账本）；批量改 ≥5 文件、覆写主数据或删迁目录前必先留回滚点（主责：`references/工程的原则.md · 原则八`）。
- **零依赖脚本（`scripts/`）**：`init_workspace.py`（一键初始化）、`new_project.py`（原子取号建档）、`archive_ledgers.py`（季度滚动归档，日志留最近 10 条）、`check_workspace.py`（八项一键硬门禁体检，可选历史欠账基线）、`sync_aiwfa.py`（单真源同步、脱敏与备份）、`aiwfa_config.py`（版本与门槛单源）。

## references/（核心文档 · 一规一源分工）
| 文件 | 唯一主责范围 |
|---|---|
| `references/agent.md` | 核心信条/边界、确认边界、分层启动、解析流展开契约、技能收录流、**STE 汇报规范全文** |
| `references/全局工作台.md` | **6 级裁决**、目录规范、双账本与隐私分级、**15 条铁律**、命名/归档、**9 条原则**、同步与体检 |
| `references/复利与踩坑.md` | **经验毕业机制**（已下沉检查索引、历史欠账基线、活经验） |
| `references/新项目流程.md` | **三类项目形态**、**自动命名模块**、三档模式、**设计技能策展**、8 步 SOP、八段契约与状态锚点、**增强盲点清单** |
| `references/工程的原则.md` | **代码与工程 8 条基线**、按需三轮深度优化（涉代码/高风险按需加载） |
| `references/方法论日志.md` | 规则版本演变记录（v1.3 → v2.4，冷启动免读） |
| `references/多Agent协作.md` | 路径隔离、独立验证者、盲审、按接口清晰度派活、两轮驳回升级（按需加载） |

## 启动接入提示词（模板，路径替换后发给任意 AI 助手）
```
你是我的工作助手。启动复杂任务前，先读取 <WORKSPACE_ROOT>/Workspace/ 下的活跃核心文档：
agent.md、全局工作台.md、复利与踩坑.md、新项目流程.md（涉及代码或高风险改动再读工程的原则.md；方法论日志.md 冷启动免读）。
同时读取 <WORKSPACE_ROOT>/项目的台账.md 与 <WORKSPACE_ROOT>/理解的日志.md。
确认理解后，随后按「新项目流程」执行，向我的汇报遵循 STE 规范。
```

## 许可与致谢
- 框架：MIT · https://github.com/johnson-41/AIWFA
- STE 汇报规范来源：ste（原名 ste-zh，dualface，MIT）
- 盲点扫描方法来源：blindspot-audit（MJL-ren）
