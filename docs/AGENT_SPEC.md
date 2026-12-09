# 智能体数据与交换规范

版本 1.0-draft | 待评审 | 规范关键词“必须”表示设计验收要求，尚非现有实现

## 1. 核心模型

| 实体 | 必要字段 | 约束 |
|---|---|---|
| Agent | id, name, description, tags, headVersionId, createdAt, updatedAt, archived | UUID；名称非唯一；ID 不因改名变化 |
| AgentVersion | id, agentId, parentVersionId, versionLabel, prompt, contentHash, changeNote, createdAt, provenance | 不可变；父版本属于同一角色；版本号仅展示，ID 才是标识 |
| Squad | id, name, description, headVersionId | 独立 ID |
| SquadVersion | id, squadId, members, protocol, contentHash, createdAt | 成员固定 agentId + versionId + duty + order；不引用浮动 head |
| Binding | id, agentId, adapterId, instanceId, targetId, lastAppliedVersionId, lastAppliedHash | 同一平台实例目标最多一个有效角色绑定；禁止靠名称更新 |
| Deployment | id, bindingId, versionId, expectedTargetHash, resultHash, status, errorCode, createdAt | 记录计划与结果，不存凭据 |
| Provenance | sourceType, sourceUri, upstreamAssetId, upstreamVersionId, author, license | 可空未知字段；未知许可证不得暗示可再发布 |

本地用户所有权由安装环境管理，未来云端增加 ownerId、ACL、同步修订号；不提前建用户表。所有时间 UTC ISO 8601，UUID 使用标准生成库。版本标签可采用递增整数或语义版本，待 UI 评审；不可用于并发控制。

## 2. 内容与哈希

提示词原文使用 UTF-8；编辑与导入保留内容，不修剪首尾或替换标点。规范化换行 LF 用于逻辑比较，同时目标平台读回可保留原始快照以便恢复。角色 contentHash = SHA-256(UTF-8 的 LF 规范化 prompt)。其他字段变化仍可产生新版本；交换包完整性另计算文件哈希，不将 prompt 哈希当全资产签名。小队哈希采用约定的确定性 JSON 序列化（按 RFC 8785 候选）包含有序成员及协议；实现前锁定序列化与测试向量。

## 3. 交换包 v1 示例

```json
{
  "schemaVersion": 1,
  "type": "agent",
  "assetId": "7e7c2b51-518f-438f-9aca-6aa0c9d64520",
  "versionId": "0dd76a92-c617-4a10-b193-4741f92b5791",
  "name": "高级全栈开发工程师",
  "description": "软件开发角色",
  "tags": ["development"],
  "promptPath": "prompt.md",
  "versionLabel": "1.0.0",
  "provenance": {"sourceType": "local", "author": null, "license": null}
}
```

示例为结构草案，不是可直接通过最终校验的完整包；正式 manifest 需附文件长度及 SHA-256。单角色可导出 JSON 内嵌原文或 manifest + Markdown 目录；首发只实现一种标准包及普通 Markdown 导入，避免多套格式。小队包包含固定版本成员内容和协议，禁止缺失依赖或循环引用。不得包含平台账户、凭据、BOT 私人记忆、绝对路径、运行会话或目标 ID（除用户专门执行本地备份）。

## 4. 导入规则

解析并验证 schema、类型、大小、路径、哈希、引用，再显示预览。相同 ID + 版本 + 哈希为已存在；相同 ID 不同内容不得静默覆盖，用户可导入为独立副本或新版本；相同名称不同 ID 可以共存。来源版本与本地版本独立；复制创建新 ID 并保留来源。未知主 schema 拒绝导入并说明兼容限制；可扩展字段按规范保留或明确报告。完整导入事务失败不留下半套小队。

## 5. 部署与状态

角色版本与目标快照各自记录；lastAppliedHash 基于适配器可比较的目标字段。目标缺失标为 orphaned；不得自动重绑定同名目标。状态：unbound、pending、in_sync、conflict、requires_approval、failed、unverified、orphaned。in_sync 必须有读回证据；仅导出或创建申请不能算成功。

## 6. 生命周期与未来同步

归档不删除版本；删除前检查引用和绑定，不删除第三方 BOT。未来云同步引入 revision、tombstone 和设备变更记录，发生双端编辑时保留双方版本并显式合并；不按本地时间戳静默覆盖。社区发布是独立不可变快照，用户本地修改不自动公开。作者、许可、来源与订阅关系分别建模，支持撤销链接但不承诺撤回已下载副本。

## 7. 实现产物与验收

开发阶段补充机器可读 JSON Schema、迁移映射、哈希测试向量和真实示例包；这些不是本次文档阶段的代码交付。至少验证中文、多行 Markdown、空值、重复 ID、损坏哈希、未知版本、缺失小队成员和路径攻击。
