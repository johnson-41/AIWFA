#!/usr/bin/env python3
"""AIWFA 单一配置源（版本、门槛、核心清单与启动提示词）。

各运维脚本从此模块读取共享常量，避免文档、体检与归档门槛再次漂移。
"""

from __future__ import annotations

VERSION = "v2.3"
VERSION_DATE = "2026-12-19"
VERSION_LABEL = f"{VERSION} · {VERSION_DATE}"

# 《理解的日志》根目录保留条数：归档默认值、体检告警门槛、文档口径共用。
LOG_KEEP_ROWS = 10
LOG_SIZE_WARN_BYTES = 12 * 1024
PITFALLS_SIZE_WARN_BYTES = 5632  # 5.5 KB

CORE_DOCS = [
    "agent.md",
    "全局工作台.md",
    "复利与踩坑.md",
    "新项目流程.md",
    "工程的原则.md",
    "方法论日志.md",
]

ON_DEMAND_DOCS = [
    "多Agent协作.md",
]

OPS_SCRIPTS = [
    "aiwfa_config.py",
    "init_workspace.py",
    "new_project.py",
    "archive_ledgers.py",
    "check_workspace.py",
    "sync_aiwfa.py",
]

REQUIRED_WORKSPACE_DIRS = [
    "Workspace",
    "Workspace/Project",
    "Workspace/Project/Archive",
    "Workspace/LedgerArchive",
    "scripts",
]

STARTUP_PROMPT = """你是我的工作助手。启动复杂任务前，先读取 <WORKSPACE_ROOT>/Workspace/ 下的活跃核心文档：
agent.md、全局工作台.md、复利与踩坑.md、新项目流程.md（涉及代码或高风险改动再读工程的原则.md；方法论日志.md 冷启动免读）。
同时读取 <WORKSPACE_ROOT>/项目的台账.md 与 <WORKSPACE_ROOT>/理解的日志.md。
确认理解后，随后按「新项目流程」执行，向我的汇报遵循 STE 规范。"""

ENGINEERING_PRINCIPLE_TITLES = [
    "动手前先想",
    "简单优先",
    "外科手术式改动",
    "目标驱动执行",
    "汇报遵循 STE 规范",
    "改动可复现",
    "验收先于交付",
    "高风险前留回滚点",
]

PUBLIC_SCAN_GLOBS = [
    "workspace/**/*.md",
    "skill/aiwfa/**/*.md",
    "lite/**/*.md",
    "AIWFA.md",
    "README.md",
    "AGENTS.md",
]
