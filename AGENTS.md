# AIWFA 仓库协作约定

本仓库是 AIWFA 框架本身。修改规则、脚本或文档时遵守下列流程。

## 真源与同步

1. 核心文档真源是 `workspace/`。改完后运行 `python3 scripts/sync_aiwfa.py`，同步 `skill/aiwfa/references/` 与 `AIWFA.md`。
2. 版本号、日志保留条数与核心清单以 `scripts/aiwfa_config.py` 为单一配置源。
3. 启动提示词以 `scripts/aiwfa_config.py` 中的 `STARTUP_PROMPT` 为准，并与 `README.md`、`skill/aiwfa/SKILL.md` 保持一致。
4. 多 Agent 通用纪律只写在 `workspace/多Agent协作.md`。`lite/rules/multi-agent.md` 与 `lite/skills/agy-multi-agent/` 只引用，不另起一套。

## 修改后必跑

```bash
python3 scripts/sync_aiwfa.py --check
python3 scripts/check_workspace.py --repo-root .
python3 -m unittest discover -s tests -v
python3 scripts/measure_cold_start.py
```

工作区体检对已初始化目录使用：

```bash
python3 scripts/check_workspace.py --workspace <WORKSPACE_ROOT> --repo-root .
```

## 安全边界

- 不覆盖用户工作区已有文件。
- `--dry-run` 不得创建锁文件或写入账本。
- 公开文档禁止写入本机绝对路径与未脱敏高敏信息。
- 冷启动实测数字必须来自 `scripts/measure_cold_start.py` 的真实输出。
