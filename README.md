<h1 align="center">AIWFA</h1>
<p align="center">（AI Workspace Framework Agent 工作区框架规范）</p>
<p align="center"><b>v1.6 · 2026-12-01</b> — 新增「项目自动命名模块」（启动接入后递增取号 + 提炼严格 6 字核心短名 + 建档前确认）</p>

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Works with](https://img.shields.io/badge/Works%20with-Claude%20%C2%B7%20Codex%20%C2%B7%20GPT%20%C2%B7%20Gemini-blue)
![Language](https://img.shields.io/badge/Language-%E4%B8%AD%E6%96%87-red)

> **六份文档，把任何 AI 助手变成「有规矩」的工作搭档；也提供 `lite/` 轻量分层版，按需吸收不背重包袱。**
>
> 一套文件夹规范 + 一套项目流程 + 一条汇报标准 + 两份账本 + 一套同步脚本，开箱即用。
> 适用于 Claude、Codex、GPT、Gemini、Antigravity 等任何能读取文件的 AI Agent（智能体）。

---

## 🎯 它解决什么问题

| 没有框架时 | 有了框架后 |
|---|---|
| 文档散落各处，找不到上次的产出 | 交付型产出强制归入 `Workspace/Project/Project-NNN-名称/` |
| Agent 不读规则就动手，方向偏航 | 复杂任务先读规则并复核理解；简单小任务走快通道不拖慢 |
| 同样的坑反复踩，经验不沉淀 | 遇到真实坑点与可复用方法时沉淀到「复利与踩坑」（只增不删） |
| 汇报啰嗦、抓不住重点 | 汇报统一遵循 STE 规范：关键信息先行、状态词固定、如实写验证 |
| 方案沿惯例堆砌、盲区上线才爆雷 | 盲点排查内置「第一性原理 + 六大要素 + 逆向事前验尸 + 贝叶斯反证收口」 |
| 交付没有边界 | 交付型项目先出预览再出完整版，交付后 48 小时免费修订一轮 |
| 持续研发被重流程卡死 | 明确区分「交付型」与「持续迭代研发」，并提供 `lite/` 轻量分层版 |
| 多会话撞项目编号 | `项目台账.md` 统一登记编号，编号不复用 |
| Agent 理解偏差无人发现 | `理解日志.md` 用数字选项（1–4）复核理解，确认后才执行 |
| 规则互相冲突，不知先听谁 | 六级规则层级：同级取更严，无法判定就提问 |
| 多副本靠手工维护、易漂移 | `scripts/sync_aiwfa.py` 单真源自动同步 + `--check` 校验 + 脱敏保护 |

## 🧭 选型指南：完整版 vs 轻量分层版（`lite/`）

| 维度 | 完整工作区版（`workspace/` + `skill/aiwfa/`） | 轻量分层版（`lite/`，推荐日常研发） |
|---|---|---|
| **最适合场景** | 咨询方案、研究报告、外包交付、多项目独立归档 | 持续迭代软件工程（Git 仓库）、日常低 Token 高频协作 |
| **常驻上下文** | 六份核心文档 + 双账本（简单模式走快通道） | 仅 1 份 `aiwfa-core.md`（~2.8 KB）常驻，其余按需触发 |
| **包含机制** | 全套 8 步 SOP、双账本、48h 修订窗、归档只读 | 规则层级 + STE 汇报 + 工程 7 原则（常驻）；理解复核 + 增强盲点排查 + 轻量踩坑（Skill 按需） |
| **接入方式** | 见下方「三步接入」 | 见 [`lite/README.md`](lite/README.md) |

## 🏗️ 框架长什么样

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/aiwfa-structure-light.png">
  <img alt="AIWFA v1.5 结构规范图：用户 → AI 助手 → 项目工作区；Workspace/ 规则中枢含六份核心文档；交付型项目存放于 Workspace/Project/，收尾归档并回写经验；根目录放项目台账、理解日志与 sync_aiwfa.py" src="assets/aiwfa-structure-dark.png">
</picture>

```
<WORKSPACE_ROOT>/　　　　← 你自选的工作区根目录（如 ~/work）
├── Workspace/　　　　   ← 规则中枢（六份核心文档 + 备份，不存项目产出）
│   ├── agent.md　　　　 ← Agent 最高优先级指令（含简单模式快通道）
│   ├── 全局工作台.md　　 ← 总体规则、行为铁律（13 条）、命名规范、规则层级
│   ├── 复利与踩坑.md　　 ← 经验资产库，只增不删（复利沉淀承载体）
│   ├── 新项目流程.md　　 ← 项目执行 SOP（场景对照 + 三档模式 + 增强盲点闭环）
│   ├── 工程的原则.md　　 ← 代码/工程任务执行基线（7 条原则）
│   ├── 方法论日志.md　　 ← 规则版本演变，可回退
│   │
│   └── Project/　　　　 ← 交付型项目与归档（唯一存放位置）
│       ├── Project-001-名称/
│       │   ├── 背景情况.md　　　 ← 必填，按模板八项填写
│       │   ├── Token成本核算.md ← 可选，支持统计时收尾记录
│       │   └── ...　　　　　　　 ← 该项目全部产出
│       ├── Project-002-名称/
│       └── Archive/　　　　　　 ← 已归档交付型项目，只读
│
├── 项目台账.md　　　　  ← 编号登记 + 项目状态总表
├── 理解日志.md　　　　  ← 复杂需求理解复核记录（数字选项确认）
└── scripts/
    └── sync_aiwfa.py　　← 单真源副本同步、脱敏与备份脚本
```

本仓库还额外提供 [`lite/`](lite/)（轻量分层版：常驻精简 Rule + 按需触发 `aiwfa-lite` Skill）与 [`skill/aiwfa/`](skill/aiwfa/)（完整工作区 Skill）。

## 🚀 三步接入（完整工作区版）

**第一步：确定工作区位置** — 选定（或创建）你的工作区根目录 `<WORKSPACE_ROOT>`（如 `~/work`），并在其下**同时创建两个目录**：`Workspace/` 与 `Workspace/Project/`。此后交付型项目一律建在 `Workspace/Project/` 内（已有独立 Git 仓库的持续迭代代码库按原仓库管理）。

**第二步：放置文档与脚本，按需安装技能** — 把本仓库 `workspace/` 下的六份核心文档放入 `<WORKSPACE_ROOT>/Workspace/`，把 `scripts/sync_aiwfa.py` 放入 `<WORKSPACE_ROOT>/scripts/`；按需安装三个技能：`aiwfa`（本框架）、`ste`（STE 汇报规范）、`blindspot-audit`（盲点扫描）。缺少后两个时，框架会按内置降级规则执行。

**第三步：执行文档，发送启动提示词** — 把下面这段提示词发给你的 AI 助手（`<WORKSPACE_ROOT>` 替换为第一步确定的实际路径）：

```
你是我的工作助手。启动任何任务前，先读取 <WORKSPACE_ROOT>/Workspace/ 下的六份核心文档：
agent.md、全局工作台.md、复利与踩坑.md、新项目流程.md、工程的原则.md、方法论日志.md。
同时读取 <WORKSPACE_ROOT>/项目台账.md 与 <WORKSPACE_ROOT>/理解日志.md。
确认理解后，先根据我提供的内容执行「项目自动命名模块」（查台账从 Project-001 起自增编号，提炼严格 6 字核心短名，如 Project-001-项目财务预算，展示给我确认后再建目录并写入项目台账），随后按「新项目流程」执行（简单任务走简单模式快通道），向我的汇报遵循 STE 规范。
```

## 🧩 作为 Skill / 分层规则使用

- **轻量分层版（推荐给 Antigravity / Claude Code / Cursor 研发用户）**：见 [`lite/README.md`](lite/README.md)，包含：
  - `lite/rules/aiwfa-core.md`：常驻精简规则（规则层级 + 工程 7 原则 + STE 汇报）。
  - `lite/skills/aiwfa-lite/`：按需触发技能（需求理解复核 + 思维模型增强盲点排查 + 复利边界与轻量踩坑模板）。
- **完整工作区 Skill 版**（[`skill/aiwfa/`](skill/aiwfa/)）：复制到助手技能目录即可在「建立工作系统／初始化工作区」时自动触发。

## 📚 六份核心文档

| 文档 | 职责 |
|------|------|
| [`agent.md`](workspace/agent.md) | Agent 最高优先级指令：分层解析流、简单模式快通道、STE 汇报规范 |
| [`全局工作台.md`](workspace/全局工作台.md) | 规则层级、目录规范、行为铁律（13 条）、两份账本、归档与单真源同步 |
| [`复利与踩坑.md`](workspace/复利与踩坑.md) | 记录真实错误、教训与可复用方法，只增不删 |
| [`新项目流程.md`](workspace/新项目流程.md) | 项目 SOP：场景对照 + 三档模式 + 8 步流程 + 八段背景模板 + 思维模型增强盲点清单 |
| [`工程的原则.md`](workspace/工程的原则.md) | 代码/工程任务执行基线（7 条原则，可独立常驻） |
| [`方法论日志.md`](workspace/方法论日志.md) | 方法论的版本演变记录 |

## ⚙️ 三种执行模式

| 模式 | 定义 | 冷启动策略 | 适用场景 |
|------|------|------|----------|
| 简单模式（快通道） | 一句话确认背景 + 直接执行汇报 | 免全量读文档、免理解日志、免技能策展 | 需求明确的小任务：改文件、修明确 Bug、查信息 |
| 阶梯模式（默认） | 背景 + 各环节可跳跃 | 读取核心文档与双账本，开工前一次确认跳过项 | 中等复杂度的项目或跨模块需求 |
| 思考模式 | 背景 + 流程完整执行 | 读取核心文档与双账本，严格逐环推进（含复利边界判断） | 战略级、高风险或需求模糊的项目 |

## ✨ 特色机制

- **项目自动命名模块**：启动接入提示词接收需求后，自动查 `项目台账.md` 分配递增编号（从 `Project-001` 起不复用），并提炼**严格 6 字、不含非法路径字符**的核心短名（如 `Project-001-项目财务预算`），建目录与登记台账前向用户展示确认（支持微调）。
- **思维模型分层融入**：
  - **盲点排查闭环**：前置 **第一性原理**（本质盲点） → 六大要素点检 → **逆向思维**（事前验尸找 3 个最致命死因） → **贝叶斯思维**（区分事实与先验猜测，给出反证更新触发器）。
  - **复利思维解耦**：不塞进排雷清单以防过度工程，放在「思考模式方案选型（区分复用资产 vs 一次性最小实现）」与「`复利与踩坑.md` 收尾沉淀」。
- **STE 汇报规范**：源自 `ste` 技能（ASD-STE100 简化技术中文，MIT），关键信息先行、固定 10 个状态词、工作状态与验证状态分离、不叙述过程、不编造；无技能时按内置降级写法执行。
- **交付型 vs 持续迭代研发解耦**：明确 48 小时免费修订窗、3 份 HTML 预览与只读归档仅约束交付型项目，不束缚持续迭代的代码仓库。
- **Token 成本核算（可选）**：支持精确用量统计时收尾记录；环境不支持时标注「未统计」或略过，不编造估算值。
- **双账本 + 六级规则层级**：`项目台账.md` 管编号与状态，`理解日志.md` 管理解与确认；冲突同级取更严。
- **单真源同步脚本（`scripts/sync_aiwfa.py`）**：零第三方依赖，一键同步 `workspace/`、`skill/aiwfa/references/` 与合并版 `AIWFA.md`；支持 `--source`、`--installed-skill-dir`、`--backup` 与 `--check`；脱敏仅剥离独占整行的 `<!-- personal -->` ... `<!-- /personal -->` 区块，不误伤代码块与反引号示例。

## ❓ FAQ

**支持哪些 Agent？**
任何能读取文件的 AI 助手（Claude、Codex、GPT、Gemini、Antigravity、DeepSeek 等）。日常研发推荐用 `lite/` 分层接入；完整工作区治理可用 `workspace/` 或 `skill/aiwfa/`。

**每次会话会忘掉规则怎么办？**
完整版采用「文件即记忆」：跨会话、跨 Agent 一致生效；若使用支持 Rules + Skills 机制的助手，推荐用 `lite/` 常驻精简规则 + 按需技能，既不忘规矩又省 Token。

**改完核心文档后怎么同步所有副本？**
运行 `python3 scripts/sync_aiwfa.py`（从私有工作区同步加 `--source ~/work/Workspace --backup`；只检查差异不写入加 `--check`）。

## 🙏 致谢

- 感谢 dualface 开发的 [ste-zh](https://github.com/dualface/ste-zh)（ASD-STE100 简化技术中文，MIT 许可）——本框架的 STE 汇报规范来源。
- 感谢 MJL-ren 开发的 [blindspot-audit](https://github.com/MJL-ren/blindspot-audit)——本框架的盲点扫描方法来源。

## 📄 License

[MIT](LICENSE)

---

*本框架由实际工作迭代而来（原名 SIWFA，v1.5 正式更名为 AIWFA），欢迎 Star、Fork、提 Issue 一起改进。*
