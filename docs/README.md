# Prompt Squad 文档审阅索引

版本：1.0-draft · 日期：2026-12-08 · 状态：待产品负责人评审

产品愿景：一处生成，到处使用（Create once. Deploy anywhere）。本地优先的跨平台智能体提示词资产管理与分发工具，逐步演进为云端资产库、分享社区及积分兑换生态。

| 文档 | 职责 |
|---|---|
| ROADMAP.md | 产品长期路线、阶段门槛与指标 |
| PRD.md | 用户需求、功能、业务规则和验收 |
| TECHNICAL_DESIGN.md | 技术架构、选型建议、Git 分支及迁移策略 |
| AGENT_SPEC.md | 智能体、小队、版本及交换格式规范 |
| ADAPTER_SPEC.md | 平台能力、接口、推送与 Orca 验证方案 |
| IMPLEMENTATION_PLAN.md | 实施顺序、任务依赖及交付门槛 |
| TEST_PLAN.md | 测试矩阵、发布验收与回归 |
| CLOUD_COMMUNITY.md | 后续云端、分享和积分业务设计 |

阅读顺序：路线图 → PRD → 技术设计 → 数据与适配器规范 → 实施计划 → 验收规范；云端社区为独立未来设计。PRD 决定功能边界，技术文档不得擅自扩大范围。需求编号 P-xx、适配器编号 A-xx、测试编号 T-xx 用于追踪。

本索引所列文档是角色资产管理方向的开发依据。原有 [产品需求与发展规划](product-requirements.md) 和 [顶层技术架构](architecture.md) 保留为多 BOT 协作方向的历史资料。

已确认本地 MVP 范围与开发技术栈。先实现单角色本地闭环，再验证 Orca 已有 BOT，之后根据实测结果完善正式 V1 界面。分支基线已在本地核实，Orca 写入与桌面资源占用待实测。
