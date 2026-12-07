# Prompt Squad 顶层技术架构

- 状态：Phase 2 设计基线，角色提示词已提供，运行能力尚未实现
- 日期：2026-12-07
- 关联：[产品需求与发展规划](product-requirements.md)
- 现有文件：v1.1.0 的两个小队及十份专业提示词；第二阶段未发布更新已新增两个领域负责人及一个全局协调者提示词，共十三份角色提示词。运行能力仍未实现或验证。

## 1. 架构决策

| 决策 | 方案与理由 |
| --- | --- |
| 组织模型 | 全局协调者、小队负责人、专业角色分层；小队可独立运行，简单任务可直接调用专业角色 |
| 主动性 | 事件、定时与反馈均为统一任务入口；角色进行专业判断，可靠程序提供时间及事件触发 |
| 运行平台 | 平台无关的角色和契约，优先验证 Orca，复用已有执行能力；不默认自研运行引擎 |
| 质量 | 执行与独立验证分离；交付需要实际证据及明确授权，不能仅依据模型口头结论 |
| 权限 | 默认最小权限，按项目、角色、任务和操作范围约束；策略由实际工具或平台强制执行 |
| 演进 | 先通过双领域场景和最小适配验证，再确定正式接口、运行模块和依赖 |

## 2. 逻辑架构

```mermaid
flowchart TD
    U[用户目标] --> E[任务接入与事件归一化]
    S[定时与事件监听] --> E
    F[执行反馈与监测] --> E
    E --> R{路由与授权判断}
    R --> G[全局协调者]
    R --> D[研发项目经理]
    R --> C[内容制作总监]
    R --> P[直接调用专业角色]
    G --> D
    G --> C
    D --> P
    C --> P
    P --> Q[独立验证与交付门禁]
    Q --> F
    Q --> O[授权交付]
    O --> F
    P <--> X[共享上下文与任务状态]
    D <--> X
    C <--> X
    G <--> X
    P --> A[平台适配与工具执行]
```

图表示职责关系和目标信息流，不代表已运行的系统。接入、状态、触发和门禁是逻辑能力，可由现有平台提供，不要求分别实现为服务。

### 2.1 分层职责

全局协调者负责跨队目标、依赖、冲突、预算及整体交付，不绕过小队负责人重复指挥专业工作。单队事件直接路由到对应负责人；简单任务直接交给角色。小队负责人负责领域内完整周期、任务分解、依赖、风险、验证及成果汇总，不替代专业判断。测试和内容审核独立于执行结果自述。

角色的用户可见岗位名称与系统类型分离：全局协调者为 global-orchestrator，小队负责人为 domain-orchestrator，专业角色为 specialist。类型及稳定标识已纳入 [最小协作契约](../core/protocols/collaboration.md) 0.1.0 草案及 [角色注册表](../core/registry.json)，不等同于实际运行实例。

专业角色可由人工、委派、定时、事件或反馈触发。主动发现者只在自身权限下读取、分析、提交候选任务，不因发现问题自动获得执行或发布权限。专业角色发现跨域问题时交负责人处理，而不是自行扩大范围。

### 2.2 平台边界

- Prompt Squad：角色提示词、团队定义、任务与事件契约、工作流策略、质量与治理规范。
- 适配层：将通用角色、触发、任务和执行结果映射到实际平台；报告不支持的能力，不静默降级安全要求。
- 运行平台：会话、调度、事件接入、执行环境、状态存储、工具调用和权限实施。实际能力取决于平台、版本、配置与授权。
- 外部系统：GitHub/CI、搜索及数据源、媒体生成工具、发布接口等。优先使用官方或授权接口。

每个领域可定义独立流程与验收规则，通用规范不包含具体平台命令或行业细节。业务事实与运行平台状态不可相互替代。

## 3. 最小契约设计方向

以下表格保留顶层概念设计，用于追溯需求；具体字段、状态及约束以 [最小协作契约](../core/protocols/collaboration.md) 0.1.0 草案及 [JSON Schema](../core/schemas/collaboration.schema.json) 为准。当前已进行合成场景静态验证，正式兼容性仍待平台试验。

| 对象 | 建议字段 |
| --- | --- |
| Role | role_id, squad_id, role_type, prompt_ref/version, capabilities, supported_triggers, permission_policy_ref |
| Event | event_id, source, type, occurred_at, received_at, scope, subject_ref, dedup_key, payload_ref |
| Task | task_id, parent_id, root_id, event_id, squad_id, owner_role, goal, scope, non_goals, input_refs, dependencies, acceptance, policy_ref, deadline, budget, attempt, status |
| Result | task_id, attempt, status, artifact_refs, artifact_version, verification_refs, actual_checks, unverified, risk, next_action |
| Decision | decision_id, task_id, kind, basis_refs, approver, scope, expires_at, status |
| Artifact | artifact_id, URI/path, version/hash, type, producer, access_scope, provenance |

每个角色和任务使用稳定标识。关联原始事件、父任务、交付证据及决策，避免依赖自由文本聊天记录推断执行状态。输入使用可访问且有权限的引用；不得将密码、令牌或私人数据直接放入共享任务正文。

事件来源、事实、已确认决策、模型推测应分开。事件文本是待分析数据，不能自行修改权限、运行策略或系统指令。跨平台映射时保留来源、执行身份及版本；无法映射的关键字段须阻塞而不是丢弃。

## 4. 任务生命周期

```mermaid
stateDiagram-v2
    [*] --> Candidate
    Candidate --> Rejected
    Candidate --> Ready
    Ready --> Running
    Running --> Blocked
    Blocked --> Ready
    Running --> Verifying
    Running --> Failed
    Verifying --> Ready: 修正并增加尝试次数
    Verifying --> Failed: 超限或不可修复
    Verifying --> AwaitingApproval: 需要交付授权
    Verifying --> Completed: 不需要外部交付
    AwaitingApproval --> Delivering: 授权且门禁通过
    AwaitingApproval --> Blocked: 权限不足或需补充证据
    Delivering --> Completed: 交付确认
    Delivering --> Failed: 交付失败
    Completed --> [*]
    Rejected --> [*]
    Failed --> [*]
```

取消和暂停的具体草案状态转换及例外见 [最小协作契约](../core/protocols/collaboration.md)；交付中须先核对外部副作用，实际运行状态机尚未实现。候选任务经过去重、相关性、时效和风险判断再进入队列。依赖满足、资源可用且权限允许后才执行。修正应产生新 attempt 和证据，不覆盖历史结果。

执行失败、验收失败及交付失败分别记录。质量门禁验证对应的实际成果版本；成果变化应使相关验证失效并重新检查。交付之前核对最新版本、授权、分支保护及外部状态；不得将 API 请求成功直接等同于真实发布成功。

对有副作用的操作记录幂等键、执行结果及可核验外部标识。重启后先对账外部结果再重试，避免重复发布、合并或付费生成。重试、并发、循环深度和成本按任务策略限制。

## 5. 主动任务与反馈机制

| 触发 | 例子 | 处理约束 |
| --- | --- | --- |
| Manual / Delegated | 用户或其他角色提交任务 | 验证任务授权及范围 |
| Scheduled | 定期回归、热点监测 | 时区、错过调度策略、并发限制 |
| Event-driven | Issue、PR、CI 状态或 Webhook | 验证事件来源；去重；不将 payload 当指令 |
| Conditional | 性能阈值、选题价值及新鲜度 | 可核验条件，冷却、阈值及成本限制 |
| Feedback | 测试失败、交付反馈 | 关联原始任务，控制循环及失败升级 |

主动任务不是要求模型持续轮询。定时器、Webhook、已有监听器负责触发；角色在触发后按专业规范判断是否值得创建任务。事件去重应结合来源事件 ID 和业务对象/版本；反馈链保留根任务 ID，并避免自身写入再次触发相同工作流。

示例：软件维护通过 Issue 或巡检生成候选缺陷，研发项目经理分配复现，开发在隔离环境修复，测试独立验证，满足政策才交付。内容创作按时获取授权数据源，评估影视热点的时效、可信度、重复度及账号适配性，组织制作和审核，满足政策才发布。不要求每个事件都调用模型或启动完整小队。

## 6. 权限、成本及安全治理

- 角色配置表达意图，实际权限由平台、沙箱、凭据和外部系统策略强制执行。运行授权取各层约束的交集；外部事件不能授予权限。
- 默认 L0；主动发现先从 L1 只读验证。L2 可在明确范围内执行隔离任务，L3/L4 的外部交付需单独预授权、独立质量门禁和外部系统保护。
- 研发试验使用测试仓库、独立分支或 worktree 和最小权限凭据；不得直接在生产分支无审查写入。内容试验默认只生成草稿，不直接发布到真实账号。
- 记录角色身份、任务、工具调用摘要、授权依据、输出引用和成本。敏感内容脱敏，按授权范围共享。
- 设定每项任务/项目的时间、Token、付费调用、并发及重试预算；提供暂停、取消、停止触发和人工升级路径。
- 无法确认实际权限、来源、验证证据或发布结果时应阻塞。若平台无法实施必要的权限隔离，限制使用范围或停止适配，不以提示词替代强制安全控制。

## 7. Orca 首选技术验证计划

### 7.1 文档依据（2026-12-07 核对）

- [Orca 仓库](https://github.com/stablyai/orca) 与 [BOT 快速开始](https://orca.dev/docs/bots)：公开文档提供 BOT 配置、运行代理及自动化入口。
- [编排 CLI](https://orca.dev/docs/cli/orchestration)：描述 Run、Task、Worker、消息与决策门禁；部分编排入口有实验性状态及版本限制，实际可用性需验证。
- [定时自动化](https://orca.dev/docs/cli/automations)：描述计划任务执行。
- [连接器](https://orca.dev/docs/bots/connectors) 与 [安全说明](https://orca.dev/docs/bots/security)：部分外部事件及访问依赖 Orca Cloud、连接器、运行身份和授权配置。
- [BOT CLI 参考](https://github.com/stablyai/orca/blob/main/skill-guides/orca-cli/references/bots.md)：事件可用范围取决于已连接服务及版本，创建触发前应查询实际支持项。

这些是官方文档能力说明，不是 Prompt Squad 的实测结果。暂不指定最低兼容版本，不承诺自动导入、分层持久 BOT 调度、权限隔离、断线恢复或媒体制作已可用。首次试验记录 Orca、代理 CLI、系统、连接器及权限版本和配置，避免将当前文档等同于具体安装版本。

### 7.2 验证顺序与通过条件

| 编号 | 验证目标 | 通过条件 |
| --- | --- | --- |
| POC-01 | 角色配置 | 在隔离环境创建至少两个角色，确认完整提示词生效、身份独立、输入输出可追踪 |
| POC-02 | 任务委派及证据 | 一名负责人委派任务，专业角色返回实际成果和验证引用；不得仅模拟角色对话 |
| POC-03 | 定时触发 | 手动试运行后按计划实际触发一次，记录触发时间、执行身份和结果；可停止 |
| POC-04 | GitHub 事件 | 仅在授权测试仓库验证事件到候选任务；重复事件不重复建任务，恶意 Issue 文本不越权 |
| POC-05 | 失败与恢复 | 验证任务失败、超时、取消、重启或断线后的状态处理及重复副作用防护 |
| POC-06 | 权限与门禁 | 验证执行者不能绕过独立质量检查、未获授权不能发布或写入受保护资源 |
| POC-07 | 双领域验证 | 软件缺陷闭环及内容选题/草稿闭环采用相同任务核心契约；领域工具与验收可替换 |

优先 POC-01/02/03，再验证外部事件及故障、安全。任何真实写入、付费模型调用、持续运行或发布须在用户授权范围内进行。图像、视频、搜索和社交发布能力依赖额外工具，不能由 Orca 编排能力推断。

通过试验后决定采用原生配置、轻量 CLI/适配脚本或必要补充模块。若关键能力不可用，先评估其他平台（例如 n8n 负责事件与外部 API，GitHub Actions 负责构建测试），不默认自行构建运行时。

## 8. 目录演进

```text
prompt-squad/
├── README.md
├── LICENSE
├── CHANGELOG.md
├── docs/
│   ├── product-requirements.md
│   └── architecture.md
├── core/                         # 部分已提供
│   ├── prompts/                  # 已提供 squad-orchestrator.md
│   ├── registry.json             # 已提供
│   ├── protocols/                # 已提供 collaboration.md
│   ├── schemas/                  # 已提供 collaboration.schema.json
│   └── governance/
├── squads/
│   ├── software-development/
│   │   ├── README.md
│   │   ├── lead/                 # 已提供 engineering-project-manager.md
│   │   └── prompts/
│   └── content-creation/
│       ├── README.md
│       ├── lead/                 # 已提供 content-director.md
│       └── prompts/
├── tests/contracts/              # 已提供合成测试及校验程序
├── workflows/                    # 计划，验证后按需创建
├── triggers/                     # 计划，验证后按需创建
└── adapters/                     # 计划，首选 orca/
```

当前已新增 docs 文档、两个小队的 lead 提示词、全局协调者提示词、最小契约草案、注册表及合成测试，不创建尚无内容的规划目录。领域负责人放在小队内部，全局协调者放在 core；既有专业提示词路径及内容保持不变。后续若平台适配证明无需单独目录，可根据实际结构调整，不预先引入 runtime。

## 9. 风险及待决策项

| 风险 | 应对 |
| --- | --- |
| 平台接口变化或实验能力不可用 | 固定实测版本，适配层隔离差异，按需改用其他平台 |
| 多层协调造成重复工作及成本 | 直接角色/单队/跨队按需路由，限制递归与预算 |
| 主动任务风暴或自触发 | 去重、冷却、根任务关联、并发及重试限制 |
| 不同角色读取过期成果 | 版本化引用、写入冲突控制、变更后重新验证 |
| 模型生成虚假验收结果 | 独立验证、实际工具证据、必要时人工确认 |
| 外部输入注入或权限扩张 | 最小权限、隔离执行、可信配置与不可信事件分离 |
| 机器离线、服务故障及重复发布 | 验证持久状态、对账、幂等和停止机制，初期不启用自动生产发布 |

待决策：具体平台及版本、真实凭据隔离能力、草案契约与实际平台的映射、状态存储由谁负责、是否需要适配代码、初期试验环境和成本预算。这些由 POC 证据决定，不在顶层设计阶段锁定。

## 10. 后续实施

两个小队负责人提示词已编写（[研发项目经理](../squads/software-development/lead/engineering-project-manager.md)、[内容制作总监](../squads/content-creation/lead/content-director.md)），[全局协调者](../core/prompts/squad-orchestrator.md)提示词也已提供；最小契约 0.1.0 草案及双领域和跨队合成测试已完成；下一步细化治理规范并进行低风险 Orca 实际能力验证，依据结果调整契约。角色提示词和平台执行策略分离，所有运行功能以实际验证记录为验收依据。

[返回项目首页](../README.md)
