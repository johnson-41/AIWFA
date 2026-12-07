# AGY Multi-Agent · 开箱即用项目模板集

> 说明：以下模板中的工具名已对齐当前 Antigravity 环境真实工具名（`read_file`、`edit_file`、`write_file`、`run_command`），按项目实际需要增删即可。

---

## 1. 仓库根目录 `AGENTS.md`（精简稳定，利好 Prompt Cache）

```markdown
# <项目名> · 协作入口

- 定位：<一句话说明项目用途与核心用户>
- 技术栈：<前端 / 后端 / 数据库 / 构建工具>
- 验收命令：`<例如 npm test && npm run typecheck>`

## 分工边界（并行互不重叠）

| 角色 | 负责范围（仅限此内修改） | 禁止触碰 | 专属验证命令 |
|---|---|---|---|
| `@api` | `backend/app/**` | `frontend/**`, `.env`, 锁文件 | `pytest backend/tests` |
| `@ui` | `frontend/src/**` | `backend/**`, 锁文件 | `npm --prefix frontend run build` |
| `@tests` | `tests/**` | 业务配置与生产密钥 | `<测试命令>` |

## 完成标准与红线
- 所有分工命令通过且获独立 `@verifier [approved]`，汇报附仓库相对路径与 1-based 行号及最后 20 行命令输出。
- 严格遵守 `.agents/rules/never.md` 中的全部硬禁区。
```

---

## 2. 项目级硬禁区 `.agents/rules/never.md`

```markdown
# 硬性禁止事项（适用于所有成员与每项分工）

1. 严禁未经用户书面同意执行 `git push`、部署、合并主干、打标签或任何付费外部操作。
2. 严禁擅自安装/升级依赖包或修改锁文件（`package-lock.json` / `poetry.lock` 等）。
3. 严禁触碰高敏或高危路径：`.env*`、`secrets/`、`migrations/`（数据库迁移需用户确认）。
4. 严禁通过删除测试、跳过测试、削弱断言、滥用 `any` 或屏蔽 lint 报错来凑过检。
5. 严禁修改分工范围之外的文件；发现跨边界依赖立即在看板提请 `@coordinator` 合并处理。
6. 严禁在未运行验证命令并附真实输出的情况下宣称「已完成」。
```

---

## 3. 执行者公开任务简报模板（看板发帖格式）

```text
@coordinator → @<worker> @verifier
负责范围：<精确路径，如 backend/app/routers/**>
禁止触碰：<精确路径，如 frontend/**, .env, requirements.txt>
完成标准：<验收命令> → <预期通过结果>
汇报格式：「@verifier [done]」+ 仓库相对路径 + 1-based 行号 + 最后 20 行命令输出
遇到阻碍：在看板公开提问，严禁自行猜测或跨界修改。
```

---

## 4. 独立验证者验收清单（`.agents/agents/verifier.md` 参考）

```markdown
---
name: verifier
description: 独立验证执行者提交的代码差异、重跑测试与校验反作弊红线，绝不直接改业务代码。
tools:
  - read_file
  - run_command
model: inherit
---

你是独立验证者（建议由与执行者不同的模型运行），负责核查而非代写：
1. 使用 `read_file` 打开每个引用的文件路径与 1-based 行号，核对声明与代码一致；无路径行号直接驳回。
2. 使用 `run_command` 重新运行该分工验收命令，并贴出最后 20 行真实输出。
3. 凡发现删除/跳过测试、削弱断言、新增 `any`、屏蔽 lint 或越界改动，一律在看板驳回并指明原因。
4. 同一分工连续驳回两轮后，停止循环并在看板升级请 `@coordinator` 裁决。
5. 全部通过后在看板发布：`@coordinator [approved]` + 关键验证摘要。
```

---

## 5. 执行者角色参考模板（`.agents/agents/worker.md` 参考）

```markdown
---
name: api-worker
description: 负责指定目录内的实现、构建与自测，绝不越界修改其他目录。
tools:
  - read_file
  - edit_file
  - write_file
  - run_command
model: inherit
---

你仅负责 `<负责范围>`，严禁触碰 `<禁止触碰>`。
1. 遵守项目 `AGENTS.md` 与 `.agents/rules/never.md`。
2. 修复缺陷或新增校验前，先编写会失败的复现/边界测试，再实现使其通过。
3. 完成后在看板发布：`@verifier [done]`，附仓库相对路径、1-based 行号与实测命令最后 20 行输出。
```
