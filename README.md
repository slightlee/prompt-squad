# Prompt Squad

**Build your own AI team.**

开源、平台无关的 AI 团队能力基座：统一维护专业 BOT 的角色提示词、小队组织及协作规范，优先帮助用户在第三方 Agent 平台快速组建团队。Orca 是首个适配目标，未来可扩展自定义协作流程及独立运行能力。

## 项目简介

Prompt Squad 以专业小队（Squad）为组织单位，将工作中的职责分工、专业规范、决策边界和交付标准整理为可复用的 AI 角色提示词。

长期目标是让 AI 在明确的权限和质量边界内主动发现问题与机会，组织专业工作、独立验证、交付及反馈，让人专注于目标、关键决策和必要授权。优先复用已有 Agent 运行平台，不重复建设其基础执行能力。

**版本基线：v1.1.0，未发布更新。** 已提供两个专业小队、十份专业角色提示词、两份小队负责人提示词及一份全局协调者提示词，共十三份；正在推进 Phase 2 组织与协作标准化。已提供最小协作契约 0.1.0 草案、角色注册表及合成场景测试；已提供治理契约 0.1.0 草案及静态测试；已新增 Orca 角色部署预览（清单、原始提示词导出及原生创建提议）；实机部署、权限实施、自动调度与主动工作流尚未验收。

## 全局协调者

[全局协调者（Squad Orchestrator）](core/prompts/squad-orchestrator.md)：负责跨小队目标拆解、路由、依赖与资源协调、全局验收及授权交付。单一专业或单小队任务可直接使用对应角色，无需经过全局协调者。实际多角色调用依赖运行平台；当前仅提供提示词。

## 专业小队

| 小队 | 主要场景 | 状态 |
| --- | --- | --- |
| [软件研发（Software Development）](squads/software-development/README.md) | 产品规划、架构、设计、开发、测试 | 已提供五个专业角色及一名负责人 |
| [内容创作（Content Creation）](squads/content-creation/README.md) | 内容策划、文案、视觉设计、视频制作、内容审核 | 已提供五个专业角色及一名负责人 |
| 市场运营（Marketing） | 市场研究、品牌、增长与运营 | 未来探索 |
| 数据分析（Data Analytics） | 数据处理、分析、可视化与业务洞察 | 未来探索 |

每个小队拥有独立的专业角色与工作规范。角色既可以独立使用，也可以在具备相应协作能力的运行平台中组合使用。

## 软件研发小队

小队负责人：[研发项目经理（Engineering Project Manager）](squads/software-development/lead/engineering-project-manager.md)，统筹研发任务、依赖、质量与交付，组织主动维护闭环。

| 角色 | 主要职责 | 提示词 |
| --- | --- | --- |
| 产品经理 | 产品定位、市场调研、需求规划与 PRD | [查看](squads/software-development/prompts/product-manager.md) |
| 软件架构师 | 技术选型、系统架构、性能、安全与演进 | [查看](squads/software-development/prompts/software-architect.md) |
| UI/UX 设计师 | 界面、交互、设计规范与体验评审 | [查看](squads/software-development/prompts/ui-ux-designer.md) |
| 开发工程师 | 功能实现、排障、代码评审与工程交付 | [查看](squads/software-development/prompts/software-engineer.md) |
| 测试工程师 | 独立测试、回归验证与发布评估 | [查看](squads/software-development/prompts/qa-engineer.md) |

## 内容创作小队

小队负责人：[内容制作总监（Content Director）](squads/content-creation/lead/content-director.md)，统筹内容立项、制作、审核、授权发布及反馈。

| 角色 | 主要职责 | 提示词 |
| --- | --- | --- |
| 内容策划 | 账号定位、受众研究、选题、内容规划与数据复盘 | [查看](squads/content-creation/prompts/content-strategist.md) |
| 文案创作 | 文章、社交文案、口播稿、视频脚本及编辑 | [查看](squads/content-creation/prompts/content-writer.md) |
| 视觉设计 | 封面、配图、信息图、AI 生图与视觉资产 | [查看](squads/content-creation/prompts/visual-designer.md) |
| 视频制作 | 分镜、AI 视频生成、剪辑、字幕与成片交付 | [查看](squads/content-creation/prompts/video-producer.md) |
| 内容审核 | 独立事实核验、内容质量、版权风险与发布评估 | [查看](squads/content-creation/prompts/content-reviewer.md) |

## 快速开始

1. 选择与任务对应的小队和角色。
2. 将对应 Markdown 文件的完整内容配置到 AI 工具支持的系统提示词、自定义指令或角色配置中。
3. 提供必要的工作背景、项目资料、目标、约束及验收标准。
4. 发起任务，根据实际交付成果和验证证据评估结果。

不需要同时配置所有角色。简单任务直接使用对应角色；涉及完整领域工作周期时，可配置相应小队负责人并使用平台实际支持的角色委派能力。跨小队任务可配置全局协调者。没有委派能力时，协调者及负责人只能规划及提供待执行任务，不代表已经自动协作。

本项目不绑定具体模型或运行平台，当前版本无需安装任何依赖。联网、文件访问、图像或视频生成、代码执行及外部操作等能力取决于实际平台和授权；提示词本身不能授予工具权限或保证执行结果。

### Orca 快速部署（预览）

使用 Python 3.10+，不需要额外依赖：

```sh
python -m adapters.orca.deploy list
python -m adapters.orca.deploy prepare --squad software-development
```

读取本地 Orca BOT 列表，按注册表生成完整角色提示词和安装清单；支持在原生 BOT 会话中提出创建卡片。用户仍需确认创建、配置完整 Soul、在 Orca 中完成群组。优先复用已有角色，不绕过平台授权。详细操作及限制见 [Orca 部署指南](adapters/orca/README.md)。

## 设计原则

- **专业分工**：明确角色职责与交付标准，不盲目追求角色数量。
- **独立判断**：基于事实和证据提供专业意见，不盲目迎合。
- **知识时效性**：对具有时效性的外部信息进行必要核验。
- **增量迭代**：保护已确认的需求、设计、成果及项目基线。
- **简单优先**：根据任务复杂度选择工作方式，不提前引入无必要的机制。
- **真实交付**：区分建议、实际产出、验证证据和未验证事项。
- **受控自主**：尽量减少重复人工协调，重大决策及高风险操作保留必要授权。
- **分层协作**：跨小队协调与领域内项目管理分离，简单任务可直接交给专业角色。
- **主动工作**：将定时、外部事件和结果反馈纳入统一任务来源；实际触发依赖运行平台。
- **平台无关**：优先复用已有运行平台，保持角色和协作规范独立，按实测缺口决定适配范围。
- **开放扩展**：核心依赖平台无关契约，平台差异由适配层隔离；按实际能力声明与验证结果选择运行方式，不强制平台支持全部功能。

## 组织架构与主动协作

目标组织由全局协调者、小队负责人及专业角色组成：

- 全局协调者（global-orchestrator）负责跨小队目标、依赖及资源协调。
- 小队负责人（domain-orchestrator）：研发项目经理和内容制作总监分别统筹各自领域的完整工作周期。
- 专业角色（specialist）负责实际分析、制作、执行和独立验证；可被用户直接调用。

用户可见岗位名称与系统角色类型分离，已纳入 [角色注册表](core/registry.json) 及 [机器可读契约](core/schemas/collaboration.schema.json)。

任务既可以来自用户或其他角色，也可以由定时、外部事件、条件或反馈触发。发现、执行、独立验证和授权交付形成闭环。无需每项任务经过所有组织层级。

Prompt Squad 提供团队定义、角色与协作规范；运行平台提供实际调度、事件接入、工具调用和状态管理。Orca 是首个部署适配目标，并非强制依赖；当前部署预览尚待实机验收。自动发布默认不启用。

详细设计见 [产品需求与发展规划](docs/product-requirements.md) 和 [顶层技术架构](docs/architecture.md)。

## 协作契约

当前提供 [最小协作契约 0.1.0 草案](core/protocols/collaboration.md)、[角色及小队注册表](core/registry.json) 和 [JSON Schema](core/schemas/collaboration.schema.json)，统一任务、事件、上下文、成果、验证及决策的结构。

已通过三个合成场景、34 条业务记录及 21 个异常用例的静态检查。测试文件位于 [tests/contracts](tests/contracts/validate.py)；安装可选开发测试依赖后可复现验证。尚未进行真实 Agent 执行测试；结构校验不代表运行授权或质量门禁已实施。

## 主动触发与运行治理

治理契约 0.1.0 草案定义 [主动触发](core/governance/trigger-policy.md)、[权限与授权](core/governance/permission-policy.md)、[质量门禁](core/governance/quality-gate.md)、[执行、预算及恢复](core/governance/execution-policy.md) 及 [治理 JSON Schema](core/schemas/governance.schema.json)。平台能力声明按版本、环境与验证证据区分支持、部分支持、不支持和未知。

已执行 [治理静态测试](tests/governance/validate.py)：9 条治理配置、旧契约 11 个任务的策略引用兼容性检查及 41 个异常拒绝用例通过。原有协作 Schema、角色及测试数据不变。静态测试不等同于权限实施或真实自动化运行；默认禁止未经授权的外部交付。

## 路线图

以下为能力演进方向，不承诺固定发布日期或版本号。各阶段按实际验证结果推进，可并行开展低风险技术试验。

### Phase 1 · 专业小队与角色标准化

- [x] 建立按领域组织的小队目录结构。
- [x] 提供软件研发和内容创作小队共十份完整提示词。
- [x] 明确专业职责、工作规范、决策边界和交付标准。
- [ ] 持续收集真实使用反馈，验证角色行为与领域差异。

### Phase 2 · 组织与协作标准化（进行中）

- [x] 建立产品需求及顶层技术架构设计基线。
- [x] 编写研发项目经理及内容制作总监提示词，明确领域内生命周期、主动任务接入及独立验收边界。
- [x] 编写全局协调者提示词，明确跨小队路由及协作边界。
- [x] 定义角色、任务、事件、交付结果及共享上下文的最小契约草案（0.1.0），完成机器结构与合成快照测试。
- [x] 定义主动触发、质量门禁、权限、预算及异常恢复规范草案，并完成治理静态测试。
- [x] 确定平台扩展原则、能力声明草案及七阶段长期规划。
- [x] 通过合成软件研发、内容创作及跨队场景进行契约静态走查与测试。
- [ ] 通过真实多 Agent 任务验证组织边界及契约。
- [ ] 并行开展 Orca 技术验证，记录实际能力与缺口。

### Phase 3 · 运行平台适配（当前优先角色部署）

- [x] 提供角色/小队清单导出及原生创建提议工具（尚待实机验证）。
- [ ] 验证创建、完整提示词配置、已有角色复用及群组配置。
- [ ] 根据实际平台能力完善角色同步与更新。

- [ ] 优先验证 Orca 的角色配置、任务委派、状态管理及工具执行。
- [ ] 根据实际能力验证确定最小扩展接口，提供团队配置、导入方式或轻量适配代码；不预设完整 SDK。
- [ ] 验证任务依赖、成果传递、独立验证、失败恢复和权限隔离。
- [ ] 基于真实任务评估协作质量与人工参与成本；必要时评估其他平台。

### Phase 4 · 主动式工作流

- [ ] 支持定时巡检、事件监听、条件触发及反馈触发。
- [ ] 验证 GitHub Issue/回归测试驱动的主动维护闭环。
- [ ] 验证内容热点监测、选题筛选及内容制作审核闭环。
- [ ] 完善事件去重、成本预算、重试、停止及异常升级机制。

### Phase 5 · 多领域受控自主运行

- [ ] 支持预授权范围内通过质量门禁的持续交付与反馈。
- [ ] 探索跨小队协作、多平台适配及按需扩展专业小队。
- [ ] 完善权限治理、审计、故障恢复、持续监测及必要人工监督。
- [ ] 在实际运行中验证安全性、质量与成本，再逐步扩大自主范围。

### Phase 6 · 可视化管理与开放生态（长期规划）

- [ ] 按实际用户需求提供可视化小队、角色、任务、工作流、触发及权限管理。
- [ ] 提供运行状态、审批、成果、日志及成本视图，降低团队配置和使用门槛。
- [ ] 在多个实际适配器验证后，探索安全的插件发现、安装、版本兼容及动态加载。
- [ ] 支持第三方扩展专业小队、角色及平台适配能力。

### Phase 7 · 运行基础设施演进（条件性规划）

- [ ] 按实际负载和可用性需求评估本地、远程及云端多节点执行。
- [ ] 优先复用第三方分布式调度、资源管理、故障恢复及高可用能力。
- [ ] 仅在现有平台无法满足经验证的核心需求时，评估补充运行组件或自研执行引擎。

Phase 6/7 为长期发展方向，不承诺全部自研，也不是当前阶段的交付条件；可根据实际需求交叉推进。现阶段不创建空模块或提前实现复杂框架。

## 目录结构

```text
prompt-squad/
├── README.md
├── LICENSE
├── CHANGELOG.md
├── core/
│   ├── registry.json
│   ├── prompts/
│   │   └── squad-orchestrator.md
│   ├── protocols/
│   │   └── collaboration.md
│   ├── schemas/
│   │   ├── collaboration.schema.json
│   │   └── governance.schema.json
│   └── governance/
│       ├── trigger-policy.md
│       ├── permission-policy.md
│       ├── quality-gate.md
│       └── execution-policy.md
├── adapters/
│   └── orca/                    # 角色部署预览
├── docs/
│   ├── product-requirements.md
│   └── architecture.md
├── tests/
│   ├── deployment/
│   │   └── test_orca_deploy.py
│   ├── contracts/
│   │   ├── fixtures.json
│   │   └── validate.py
│   └── governance/
│       ├── fixtures.json
│       └── validate.py
└── squads/
    ├── software-development/
    │   ├── README.md
    │   ├── lead/
    │   │   └── engineering-project-manager.md
    │   └── prompts/
    │       ├── product-manager.md
    │       ├── software-architect.md
    │       ├── ui-ux-designer.md
    │       ├── software-engineer.md
    │       └── qa-engineer.md
    └── content-creation/
        ├── README.md
        ├── lead/
        │   └── content-director.md
        └── prompts/
            ├── content-strategist.md
            ├── content-writer.md
            ├── visual-designer.md
            ├── video-producer.md
            └── content-reviewer.md
```

暂不创建空目录、人工交接模板或尚未实现的自动化模块。

## 贡献与反馈

欢迎通过 [Issues](https://github.com/slightlee/prompt-squad/issues) 分享真实使用场景、角色行为偏差、改进建议和新小队需求。建议说明实际输入、预期结果、实际结果及可复现条件，注意不要提交密钥或私人项目资料。

## License

本项目采用 [MIT License](LICENSE)。
