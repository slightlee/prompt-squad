# Prompt Squad

**Build your own AI team.**

面向不同工作领域的专业 AI 小队与角色提示词项目，探索从专业角色定义、多角色协作到受控自主执行的工作方式。

## 项目简介

Prompt Squad 以专业小队（Squad）为组织单位，将工作中的职责分工、专业规范、决策边界和交付标准整理为可复用的 AI 角色提示词。

长期目标是让 AI 在明确的权限和质量边界内承担更多专业工作、任务流转和验证，让人专注于目标、关键决策和必要授权。

**当前阶段：v1.1.0 · 专业小队与角色标准化。** 目前提供软件研发和内容创作两个专业小队，共十份完整中文提示词。自动调度、共享上下文和执行引擎尚未实现。

## 启动桌面应用

本地角色库在 `apps/desktop`。在仓库根目录执行：

```powershell
pnpm install --frozen-lockfile
pnpm dev
```

仓库根目录只有三条命令。`pnpm dev` 打开桌面应用。`pnpm test` 做类型检查并运行 Rust 测试。`pnpm build` 生成当前系统的发布包；在 Windows 上安装包输出到 `apps/desktop/src-tauri/target/release/bundle/nsis/`。

## 专业小队

| 小队 | 主要场景 | 状态 |
| --- | --- | --- |
| [软件研发（Software Development）](squads/software-development/README.md) | 产品规划、架构、设计、开发、测试 | 已提供五个角色 |
| [内容创作（Content Creation）](squads/content-creation/README.md) | 内容策划、文案、视觉设计、视频制作、内容审核 | 已提供五个角色 |
| 市场运营（Marketing） | 市场研究、品牌、增长与运营 | 未来探索 |
| 数据分析（Data Analytics） | 数据处理、分析、可视化与业务洞察 | 未来探索 |

每个小队拥有独立的专业角色与工作规范。角色既可以独立使用，也可以在具备相应协作能力的运行平台中组合使用。

## 软件研发小队

| 角色 | 主要职责 | 提示词 |
| --- | --- | --- |
| 产品经理 | 产品定位、市场调研、需求规划与 PRD | [查看](squads/software-development/prompts/product-manager.md) |
| 软件架构师 | 技术选型、系统架构、性能、安全与演进 | [查看](squads/software-development/prompts/software-architect.md) |
| UI/UX 设计师 | 界面、交互、设计规范与体验评审 | [查看](squads/software-development/prompts/ui-ux-designer.md) |
| 开发工程师 | 功能实现、排障、代码评审与工程交付 | [查看](squads/software-development/prompts/software-engineer.md) |
| 测试工程师 | 独立测试、回归验证与发布评估 | [查看](squads/software-development/prompts/qa-engineer.md) |

## 内容创作小队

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

不需要同时配置所有角色。简单任务直接使用对应角色即可。

提示词文件可以直接复制使用，不需要安装依赖。桌面应用需要先执行上面的安装和 `pnpm dev`。本项目不绑定具体模型或运行平台。联网、文件访问、图像或视频生成、代码执行及外部操作等能力取决于实际平台和授权；提示词本身不能授予工具权限或保证执行结果。

## 设计原则

- **专业分工**：明确角色职责与交付标准，不盲目追求角色数量。
- **独立判断**：基于事实和证据提供专业意见，不盲目迎合。
- **知识时效性**：对具有时效性的外部信息进行必要核验。
- **增量迭代**：保护已确认的需求、设计、成果及项目基线。
- **简单优先**：根据任务复杂度选择工作方式，不提前引入无必要的机制。
- **真实交付**：区分建议、实际产出、验证证据和未验证事项。
- **受控自主**：尽量减少重复人工协调，重大决策及高风险操作保留必要授权。

## 路线图

以下为能力演进方向，不承诺固定发布日期或版本号。每个阶段根据实际验证结果逐步推进。

### Phase 1 · 专业小队与角色标准化

- [x] 建立按领域组织的小队目录结构。
- [x] 提供软件研发小队的五份完整提示词。
- [x] 明确角色职责、专业规范、决策边界和交付标准。
- [ ] 收集真实使用反馈并验证角色规范的有效性。
- [x] 提供内容创作小队的五份完整提示词，覆盖策划、写作、视觉、视频和独立审核。
- [ ] 通过真实软件研发和内容创作任务验证角色行为与领域差异。

### Phase 2 · 通用角色协作标准化

- [ ] 定义通用协调者职责、任务模型和角色通信规范。
- [ ] 定义共享上下文、任务状态、交付契约及决策机制。
- [ ] 使用软件研发与内容创作场景验证通用规则和领域差异。
- [ ] 明确权限边界、质量检查、阻塞与异常处理。

### Phase 3 · 多角色工作流自动化

- [ ] 评估现有 Agent 平台与轻量调度方案。
- [ ] 实现实际角色调用、任务流转、依赖管理与并行执行。
- [ ] 支持状态持久化、失败恢复、质量检查和修正闭环。
- [ ] 在真实任务中验证协作效果及人工参与成本。

### Phase 4 · 多领域受控自主协作

- [ ] 按实际需求扩展专业小队与领域工具。
- [ ] 探索跨小队协作和可复用工作流。
- [ ] 完善权限治理、质量门禁、审计及必要的人为监督。

通用协作机制负责组织工作，专业小队负责领域内的专业判断和执行。未来是否提供独立执行引擎，将根据实际需求和技术验证决定。

## 目录结构

```text
prompt-squad/
├── apps/desktop/          # 本地桌面应用，仓库根目录执行 pnpm dev
├── package.json
├── pnpm-workspace.yaml
├── README.md
├── LICENSE
├── CHANGELOG.md
└── squads/
    ├── software-development/
    │   ├── README.md
    │   └── prompts/
    │       ├── product-manager.md
    │       ├── software-architect.md
    │       ├── ui-ux-designer.md
    │       ├── software-engineer.md
    │       └── qa-engineer.md
    └── content-creation/
        ├── README.md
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
