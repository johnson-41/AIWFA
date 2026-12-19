# 多 Agent 协作（轻量指针）

通用纪律以完整版 [`workspace/多Agent协作.md`](../../workspace/多Agent协作.md) 为唯一主责，本文不重复定义。

冷启动不加载。仅在任务拆成多个执行者、需要独立验证或跨会话交接时读取主责文档。

最低执行要点（完整条文仍以主责文档为准）：

1. 路径隔离：一项分工只改授权路径；触碰同一文件则合并为串行。
2. 独立验证者复核证据并重跑验收命令。
3. 同一分工连续两轮驳回后暂停，升级用户裁决。
4. 协调者不直接改产物；交接写清范围、证据与下一步。

Antigravity 专属调度见 [`lite/skills/agy-multi-agent/SKILL.md`](../skills/agy-multi-agent/SKILL.md)。
