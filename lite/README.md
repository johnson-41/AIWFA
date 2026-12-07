# AIWFA Lite v2.1 · 分层吸收版

> 面向**持续迭代软件工程**与**日常高频开发**的轻量方案：保留 AIWFA v2.1 投入产出比最高的纪律，去掉交付型重仪式感流程，把常驻上下文压到 ~3.3 KB。

## 分层设计

| 层级 | 文件 | 加载方式 | 内容 |
|---|---|---|---|
| **常驻精简层（Rule）** | `rules/aiwfa-core.md` | 每次对话自动加载（~3.3 KB） | 5 级冲突裁决 + 工程 **8 原则**（含验收反作弊红线、两轮熔断与回滚点）+ STE 精简汇报规范 |
| **按需触发层（Skill）** | `skills/aiwfa-lite/SKILL.md` | 复杂/模糊/高风险/视觉呈现任务时加载 | 1–4 数字理解复核 + 视觉设计技能策展 + 0+6+1 增强盲点闭环 + 跨会话状态锚点 + 经验毕业与单向抽炼进 Obsidian |
| **多智能体扩展（可选 Skill）** | `skills/agy-multi-agent/SKILL.md` | 仅在大型多模块代码库启用 `/swarm` `/boost` `/teamwork` 时加载（平时 0 占用） | Antigravity 协作方式路由（防烧配额）+ 两轮只读→并发写入法 + 跨模型 `@verifier` 验收清单 + 修正工具名的 `AGENTS.md` / `never.md` 模板 |

## 快速接入

### 1. Antigravity（推荐：全局生效）

```bash
mkdir -p ~/.gemini/config/rules ~/.gemini/config/skills
cp lite/rules/aiwfa-core.md ~/.gemini/config/rules/aiwfa-core.md
cp -R lite/skills/aiwfa-lite ~/.gemini/config/skills/aiwfa-lite
```

### 2. Claude Code / Codex / Cursor / 其他支持 Rules + Skills 的助手

- **常驻规则**：将 `lite/rules/aiwfa-core.md` 合并进全局指令（如 `~/.claude/CLAUDE.md`）或项目根目录 `AGENTS.md` / `CLAUDE.md`。
- **按需技能**：将 `lite/skills/aiwfa-lite/` 复制进对应助手的 skills 目录。
