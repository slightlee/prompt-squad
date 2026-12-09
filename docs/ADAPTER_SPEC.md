# 平台适配器规范

版本 1.0-draft | 待评审

## 1. 职责与能力声明

适配器将统一角色资产转换为平台允许的配置，不能接管目标平台执行、权限或模型。每个适配器声明版本范围、平台实例标识、授权方式、读/列举/写/创建/校验/恢复能力、小队映射及限制。能力按 verified、unsupported、unknown 区分；unknown 不开放自动写操作。实例标识应区分安装、配置档案及账号范围，避免跨环境误写。

| ID | 接口（语言无关契约） | 行为 |
|---|---|---|
| A-01 | detect() -> Instance[] | 只读发现版本、路径与能力，拒绝未经确认的实例 |
| A-02 | listTargets(instance) | 返回稳定 ID、名称、类型，不读取无关私人记忆 |
| A-03 | readPrompt(instance,targetId) | 返回原文、比较哈希、可用 revision、可读性 |
| A-04 | plan(assetVersion,binding,snapshot) | 无副作用；输出写入字段、差异、警告、预期哈希 |
| A-05 | apply(plan,expectedHash,approval) | 检查权限、版本及目标哈希；仅更新指定字段；返回成功、待审批或错误 |
| A-06 | verify(plan) | 独立读回并比对；不可读回则 unverified |
| A-07 | restore(snapshot,expectedHash) | 检查当前内容与授权，恢复原值并读回；不覆盖新冲突 |
| A-08 | createTarget(plan,approval) | 可选；明确人工创建或申请流程；获取真实目标 ID 后才绑定 |

接口为设计提案，不代表 Orca 存在同名命令。返回统一 errorCode、是否可重试、脱敏信息及平台原生状态；不得吞掉错误。超时、取消与平台退出应记录未知结果并读回核对。

## 2. 推送算法

1. 固定本地版本及目标 ID；验证能力与平台版本。
2. 读取目标快照，与 lastAppliedHash 比较；首次绑定需用户确认基准。
3. 若目标等于期望，直接标记已验证无需写；若目标与基准不同，显示冲突；若本地和目标均修改，保留双方。
4. 生成逐字段差异及写入计划；确认后先保存恢复快照和意图日志。
5. 临写复读或使用平台提供的条件更新；检测变化即停，不自动覆盖。
6. 写入并独立读回；内容一致才更新 lastAppliedVersionId/hash。部分失败单独记录。平台可能对内容有规范化，适配器须声明可逆规则，不能静默截断。
7. 失败或崩溃时按意图和真实目标读回恢复；恢复前再次校验当前值，避免覆盖后续修改。

幂等键使用 bindingId + versionId + expectedTargetHash + operationId；同一计划重复提交不得重复产生 BOT。没有平台原子接口时，不声称跨进程原子性。批量推送逐目标授权、结果与恢复，不承诺整批事务。

## 3. Orca 首发验证（P0）

此前讨论过 v1.4.298，待以 Windows 实际安装版本和对应源码提交为准。Orca 仓库的 [CLI 概览](https://github.com/stablyai/orca/blob/main/docs/site/content/docs/cli/overview.mdx) 描述了 CLI 与运行中的桌面应用的关系，[BOT 指南](https://github.com/stablyai/orca/blob/main/skill-guides/orca-cli/references/bots.md) 列出了 BOT 查询与通信。面向 BOT 会话的命令需单独核实外部应用调用时的身份要求。当前尚未证实外部程序可通过稳定公开接口更新已有 BOT 的提示词。首轮实测分别记录列举、提示词读取、更新、恢复、首次创建和群聊配置的能力。

| 验证项 | 证据与通过条件 |
|---|---|
| O-01 环境 | 记录实际 Orca 版本、OS、CLI 路径、目标配置档案；执行只读 help/list，保存脱敏输出 |
| O-02 读取 | 通过平台支持的接口或明确允许的配置文件读取测试 BOT 的提示词，确认稳定 ID 与字段含义 |
| O-03 写入 | 用户明确批准测试 BOT；备份提示词和非目标字段摘要；通过支持的写入路径修改一段无害测试文字 |
| O-04 读回 | CLI/受支持接口与 UI 均核对新文本；验证是否需重启、重载、会话更新；不触发业务任务 |
| O-05 恢复 | 还原原文并读回，模型、记忆、权限等字段未改动 |
| O-06 冲突 | 测试计划后由用户在 Orca 修改；适配器停止覆盖并报告 |
| O-07 首次部署 | 如只能人工创建，用户在 UI 创建后读取并绑定；如支持 offer 则遵守审批，不自动确认 |
| O-08 兼容 | macOS/Windows 分别执行受支持流程；升级后能力重新探测，未验证版本默认只读 |

不要求 BOT 执行 Python 或临时目录部署脚本；由用户本地直接执行最小探针即可。若公开接口仅可读，支持导出/复制并清楚标注手动同步；若只有内部数据库或未授权私有 RPC 能写，不采用。明确区分首次创建与后续更新。P0 通过后再定最终接口实现。

## 4. 多平台接入策略

Grok Bot 与 Grok Build 分别研究，不混用配置接口；OpenClaw、Claude Code 等亦需独立验证。适配器接入优先级：官方稳定 API/CLI → 官方支持的本地文件 → 官方导入导出 → 手动导出。未经验证的非官方桥接不作为首发生产依赖。平台不能表达小队或协作规则时输出降级说明，不将所有提示词随意拼接。

## 5. 定时同步（V2）

默认仅检测本地及来源版本，支持用户设定间隔和启停。自动推送需逐绑定明确授权、指定版本策略；冲突、未知平台版本、权限变化或异常时暂停。退出应用不保证继续执行，未来后台服务另行设计。定时检查不等于自动调用模型重写提示词。

## 6. 错误与契约测试

建议错误码：NOT_INSTALLED、UNSUPPORTED_VERSION、READ_UNAVAILABLE、WRITE_UNAVAILABLE、TARGET_MISSING、CONFLICT、APPROVAL_REQUIRED、PERMISSION_DENIED、TIMEOUT、VERIFY_FAILED、INVALID_CONTENT、RECOVERY_REQUIRED。测试适配器模拟失败与延迟；每个平台发布前必须通过相同契约测试和真实环境烟测。错误记录禁止输出凭据或完整私有提示词。
