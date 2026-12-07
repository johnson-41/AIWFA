<h1 align="center">AIWFA</h1>
<p align="center">（AI Workspace Framework Agent 工作区框架规范）</p>
<p align="center"><b>v2.2 · 2026-12-07</b> — 一规一源 + 7 项脚本硬门禁 + 实证上下文瘦身（4 核心文档冷启动 + 账本 10 条滚动归档）+ 独立多智能体按需 Skill</p>

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Works with](https://img.shields.io/badge/Works%20with-Claude%20%C2%B7%20Codex%20%C2%B7%20GPT%20%C2%B7%20Gemini-blue)
![Language](https://img.shields.io/badge/Language-%E4%B8%AD%E6%96%87-red)

> **六份核心文档（一规一源）+ 四套零依赖硬门禁脚本 + 轻量分层版（`lite/`），把任何 AI 助手变成「有规矩、防撞号、可接力、可回滚」的工作搭档。**
>
> 核心规则完全**模型中立**，适用于 Claude、Codex、GPT、Gemini、Antigravity 等任何能读写文件的 AI Agent。

---

## 🎯 v2.0 解决的核心工程痛点

| 没有框架或早期纯软规则时 | AIWFA v2.0 落地后 |
|---|---|
| 多窗口/多工具并行建档撞号覆盖 | `scripts/new_project.py` 文件锁原子取号 + 建目录 + 填台账 |
| 账本日渐膨胀吃掉冷启动 Token | `scripts/archive_ledgers.py` 按季度将历史记录归档至只读 `LedgerArchive/` |
| 同一条规则在 4 份文档复述易漂移 | **一规一源 + 指针引用**：每条细则只在主责文档写全文，其余只写 1 行指针 |
| 公众号/族谱这类长期项目被 48h 封存割裂 | 三类形态分治：**交付型 / 长期运营型（Ongoing）/ 持续迭代研发** |
| PPT/HTML 视觉交付靠 AI 裸写粗糙默认样 | **视觉设计审美技能策展**：本地与仓库无合适时强制查 GitHub/技能市场择优引入 |
| 跨会话续做重读全目录、找不清最新版 | `背景情况.md` 底部 5 行 **「状态锚点」**，新窗口 10 秒接力 |
| 公开通用与高敏私人信息混放账本 | **L1 公开 / L2 内部 / L3 高敏**三级隐私标注，L3 根目录账本只写脱敏摘要 |
| 经验库只增不删最终变成只写不读墓地 | **经验毕业机制（代码 > 文字）**：顶部 ≤10 条红线置顶；同类坑 ≥2 次优先固化为脚本/lint，长案迁入 `LedgerArchive/踩坑案例库.md` |
| 批量改文件或主数据覆写无路可退 | 工程**原则八**：批改 ≥5 文件或覆写主数据前必留 Git commit / 时间戳回滚快照 |
| 靠人工检查规范是否被遗忘 | `scripts/check_workspace.py` 七项一键硬门禁体检（含冷启动体积门禁 + 根目录 L3 防泄露拦截） |

## 🧭 选型指南：完整版 vs 轻量分层版（`lite/`）

| 维度 | 完整工作区版（`workspace/` + `scripts/` + `skill/aiwfa/`） | 轻量分层版（`lite/`，推荐日常研发） |
|---|---|---|
| **最适合场景** | 交付型项目、长期运营型项目、多项目统一建档与归档 | 持续迭代软件工程（独立 Git 仓库）、日常低 Token 高频协作 |
| **常驻上下文** | 4 份活跃核心文档 + 活跃双账本（最近 10 条）；`工程的原则` 按需读、`方法论日志` 免冷启动 | 仅 1 份 `aiwfa-core.md`（~3.3 KB）常驻，其余按需触发 |
| **包含机制** | 原子取号建档、季度账本归档、七项硬门禁体检、三类形态、设计技能策展、增强盲点闭环 | 5 级裁决 + 工程 8 原则（含反作弊红线与回滚点）+ STE（常驻）；`aiwfa-lite` 与可选 `agy-multi-agent`（按需） |
| **接入方式** | 见下方「三步接入」 | 见 [`lite/README.md`](lite/README.md) |

## 🏗️ 框架长什么样

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/aiwfa-structure-light.png">
  <img alt="AIWFA v2.0 结构规范图：用户 → AI 助手 → 三类项目形态；Workspace/ 一规一源规则中枢 + LedgerArchive/；根目录活跃双账本与 4 个零依赖脚本" src="assets/aiwfa-structure-dark.png">
</picture>

```
<WORKSPACE_ROOT>/　　　　← 你自选的工作区根目录（如 ~/work）
├── Workspace/　　　　   ← 规则中枢（六份核心文档 + 备份，一规一源）
│   ├── agent.md　　　　 ← 最高指令 · 解析流展开契约 · STE 规范全文
│   ├── 全局工作台.md　　 ← 6 级裁决 · 13 铁律 · 9 原则 · L1/L2/L3 隐私 · 命名
│   ├── 复利与踩坑.md　　 ← 高频红线置顶（≤10）+ 活跃踩坑 + 已固化归档区
│   ├── 新项目流程.md　　 ← 三类形态 · 自动命名 · 设计技能策展 · 8 步 SOP · 增强盲点
│   ├── 工程的原则.md　　 ← 代码与工程 8 条基线（代码/高风险按需加载）
│   ├── 方法论日志.md　　 ← 规则版本演变（v1.3 → v2.2，冷启动免读）
│   ├── LedgerArchive/　 ← 双账本与长踩坑案例按季度只读归档
│   └── Project/　　　　 ← 交付型与长期运营型项目唯一存放位置
│       ├── Project-001-项目财务预算/
│       │   ├── 背景情况.md　　　 ← 必填（八段 + 隐私级别 + 5 行状态锚点）
│       │   ├── Token成本核算.md ← 可选，支持统计时收尾记录
│       │   └── ...
│       └── Archive/　　　　　　 ← 已归档项目（只读）
│
├── 项目的台账.md　　　　  ← 活跃项目编号、形态、隐私级别与状态总表
├── 理解的日志.md　　　　  ← 活跃需求理解复核记录（保留最近 10 条，超限归档）
└── scripts/　　　　　　 ← 4 套零第三方依赖 Python 硬门禁与运维脚本
    ├── new_project.py　　　 ← 文件锁原子取号 + 命名校验 + 建档
    ├── archive_ledgers.py　 ← 双账本按季度滚动只读归档
    ├── check_workspace.py　 ← 7 大项工作区一键体检（含体积与 L3 防泄露）
    └── sync_aiwfa.py　　　　← 单真源同步、脱敏与备份
```

## 🚀 三步接入（完整工作区版）

**第一步：创建工作区目录** — 选定 `<WORKSPACE_ROOT>`，创建 `Workspace/`、`Workspace/Project/`、`Workspace/Project/Archive/`、`Workspace/LedgerArchive/`、`scripts/`。

**第二步：放置文档与脚本，按需安装技能** — 将 `workspace/` 下六份文档放入 `Workspace/`，`scripts/` 下四个脚本放入 `scripts/`；按需安装 `aiwfa`（本框架）、`blindspot-audit` 技能（STE 汇报规范已内置于 `agent.md §4.7` 无需重复安装，缺失 `blindspot-audit` 时自动按内置降级规则执行）。

**第三步：发送精简启动提示词**（路径替换为实际位置；由 `agent.md §4.2` 自动展开完整链路）：

```
你是我的工作助手。启动复杂任务前，先读取 <WORKSPACE_ROOT>/Workspace/ 下的活跃核心文档：
agent.md、全局工作台.md、复利与踩坑.md、新项目流程.md（涉及代码或高风险改动再读工程的原则.md；方法论日志.md 冷启动免读）。
同时读取 <WORKSPACE_ROOT>/项目的台账.md 与 <WORKSPACE_ROOT>/理解的日志.md。
确认理解后，随后按「新项目流程」执行，向我的汇报遵循 STE 规范。
```

## 🛠️ 常用运维命令

```bash
# 1. 预演并原子创建新项目（自动校验纯中文严格 6 字 / 含英数 4–8 字符 + 文件锁防撞号）
python3 scripts/new_project.py "项目财务预算" --type 交付型 --mode 思考 --privacy L2 --dry-run
python3 scripts/new_project.py "项目财务预算" --type 交付型 --mode 思考 --privacy L2

# 2. 工作区七项一键体检（台账目录对齐、命名合规、背景八项、体积阈值、L3 防泄露、脱敏、副本一致）
python3 scripts/check_workspace.py

# 3. 账本按季度滚动归档（保持根目录轻快低 Token）
python3 scripts/archive_ledgers.py --dry-run
python3 scripts/archive_ledgers.py

# 4. 单真源同步六份核心文档到仓库/技能/合并版并生成当日备份
python3 scripts/sync_aiwfa.py --source <WORKSPACE_ROOT>/Workspace --backup
```

## 📚 六份核心文档（一规一源分工）

| 文档 | 唯一主责范围 |
|------|------|
| [`agent.md`](workspace/agent.md) | 最高指令、模型中立声明、解析流完整展开契约、技能收录流、**STE 汇报规范全文** |
| [`全局工作台.md`](workspace/全局工作台.md) | **6 级冲突裁决**、目录规范、双账本与 L1/L2/L3 隐私分级、**13 条行为铁律**、命名/归档、**9 条原则**、同步与体检 |
| [`复利与踩坑.md`](workspace/复利与踩坑.md) | **经验毕业机制**（≤10 条高频红线置顶 + 活跃踩坑 + 已固化归档区） |
| [`新项目流程.md`](workspace/新项目流程.md) | **三类项目形态**、**自动命名模块**、三档模式、**视觉设计技能策展**、8 步 SOP、八段模板与状态锚点、**0+6+1 增强盲点闭环** |
| [`工程的原则.md`](workspace/工程的原则.md) | **代码与工程 8 条基线**（含高风险前留回滚点） |
| [`方法论日志.md`](workspace/方法论日志.md) | 规则版本演变记录（`v1.3` → `v2.2`，冷启动免读） |

## 🙏 致谢与许可

- 感谢 dualface 开发的 [ste-zh](https://github.com/dualface/ste-zh)（ASD-STE100 简化技术中文，MIT）与 MJL-ren 开发的 [blindspot-audit](https://github.com/MJL-ren/blindspot-audit)。
- 许可协议：[MIT](LICENSE)（原名 SIWFA，v1.5 更名为 AIWFA，v2.0 完成一规一源与脚本硬门禁升级）。
