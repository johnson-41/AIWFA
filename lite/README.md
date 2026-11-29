# AIWFA Lite · 分层吸收版

> 面向**持续迭代软件工程**与**日常高频开发**的轻量方案：保留 AIWFA 投入产出比最高的纪律，去掉重仪式感流程，把常驻上下文压到 ~2.8 KB。

## 为什么做分层吸收？

完整版 AIWFA（六份文档 + 双账本 + 48 小时修订窗 + 归档只读）非常适合**方案咨询、研究报告、外包交付、多项目独立归档**；但在持续迭代的代码仓库里，全套铺开会带来两点摩擦：
1. 每次启动读取多份文档与双账本，冷启动 Token 开销偏高；
2. 48 小时修订窗、3 份 HTML 预览、每任务新建 `Project-NNN` 目录与 Git 分支/Issue 研发节奏冲突。

因此将 AIWFA 拆成两层：

| 层级 | 文件 | 加载方式 | 内容 |
|---|---|---|---|
| **常驻精简层（Rule）** | `rules/aiwfa-core.md` | 每次对话自动加载（~2.8 KB） | 规则冲突裁决（5 级）+ 工程 7 原则 + STE 精简汇报规范 |
| **按需触发层（Skill）** | `skills/aiwfa-lite/SKILL.md` | 仅在复杂/模糊需求、盲点排查、踩坑复盘时加载 | 1–4 数字理解复核 + 框架提问 + 思维模型增强盲点排查（第一性原理/六大要素/逆向事前验尸/贝叶斯假设收口）+ 复利边界与轻量踩坑模板 |

## 快速接入

### 1. Antigravity（推荐：全局生效）

```bash
mkdir -p ~/.gemini/config/rules ~/.gemini/config/skills
cp lite/rules/aiwfa-core.md ~/.gemini/config/rules/aiwfa-core.md
cp -R lite/skills/aiwfa-lite ~/.gemini/config/skills/aiwfa-lite
```

仅在单个项目试点时，放到项目根目录 `.agents/rules/` 与 `.agents/skills/` 即可。

### 2. Claude Code / Codex / Cursor / 其他支持 Rules + Skills 的助手

- **常驻规则**：将 `lite/rules/aiwfa-core.md` 合并进你的全局指令（如 `~/.claude/CLAUDE.md`）或项目根目录 `AGENTS.md` / `CLAUDE.md`。
- **按需技能**：将 `lite/skills/aiwfa-lite/` 复制进对应助手的 skills 目录。
