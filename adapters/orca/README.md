# Orca 角色与小队部署（预览）

当前目标：统一维护角色资产，并使用 Orca 原生 BOT 创建方式快速配置团队。不需要 Skill、MCP、Plugin、Python 虚拟环境或额外依赖。需要 Python 3.10+、已安装并运行的 Orca 1.4.294。原生创建卡片仍需用户确认；完整 SOUL.md 和群组配置尚需用户完成，**不是一键安装**。

## 1. 查看角色、生成部署计划

在 Prompt Squad 仓库根目录执行：

    python -m adapters.orca.deploy list
    python -m adapters.orca.deploy prepare --squad software-development

只部署一个角色：

    python -m adapters.orca.deploy prepare --role software-development/qa-engineer

内容创作小队：

    python -m adapters.orca.deploy prepare --squad content-creation

Windows 自动查找默认安装位置，否则在子命令前指定 --orca "C:/.../orca.exe"。Mac 优先查找 PATH 中的 orca。prepare 只读取 Orca 状态和 BOT 列表，生成临时目录（或用 --output 指定新目录），不会创建 BOT。输出包含 plan.json、INSTALL.md 和每个角色完整原始 SOUL.md；不复制记忆、配置、凭据。不要提交本机生成的清单。

同名 BOT 标记为 review-existing，不会自动覆盖或创建；不同名称可能是同一岗位，先人工核对。可用 --bind ROLE_ID=BOT_ID 指定已确认的角色映射（可重复指定；仅写入计划，不修改 BOT）。如果已经有研发小队，优先复用，不需要再创建六个 BOT。

## 2. 原生创建卡片

首先审查 plan.json 的 missing 项与已有 BOT 是否实际重复（包括别名、远端 BOT 和未处理创建卡片）。在已有 BOT 的独立 Orca 会话中，授权执行以下命令；不要从群组或外部 PowerShell 直接运行 propose。若尚无 BOT，先在 Orca 原生界面创建一个；不冒用会话身份。

    python -m adapters.orca.deploy propose --plan "<prepare 输出的目录>" --role software-development/qa-engineer --confirm-offers

可以把 --role 替换为 --all-missing，一次为所有经用户确认确实缺失的角色提出创建卡片。协调 BOT 必须能够访问仓库，命令须在仓库根目录执行；如果 Orca/Python 不在 PATH，用实际绝对路径。可以只给 BOT 一句话：“我已确认此部署清单的缺失角色，请从 Prompt Squad 仓库执行清单对应的 propose 命令，只创建原生确认卡片，不执行业务任务。” 

每张卡片仍需用户点击 Create bot；工具只提供简短用途，不能将完整提示词塞进 seed。成功的 offered-not-created 仅证明卡片已显示，不代表 BOT 已创建。记录 intent/receipt，失败、超时或重复执行时停止；先核对 Orca 中已存在的 BOT 和卡片，再决定是否重新 prepare，不自动重试。同名复查不是跨进程原子锁，不要并发运行或同时创建同名 BOT。首轮真实调用尚待测试。

## 3. 配置完整角色和群组

按输出目录中的 INSTALL.md 完成。将每份原始 SOUL.md 配置到对应 BOT 的 Soul（也可在该 BOT 自己的会话中明确授权它读取文件并更新自身角色）。保留原有安全约束与用户个性化内容，先审查差异再修改；不覆盖 MEMORY.md，不启动自动化。新 BOT 的首次初始化可能改写 SOUL.md，先完成原生首次启动再配置、复核。确认新会话加载正确角色后，在 Orca 原生界面创建/复用群组并加入对应成员。安装是否成功以实际 BOT、实际角色内容和群组为准，不以模型报告或计划文件为准。

不调用私有 RPC、不直接写入 Orca 数据库、不关闭权限审批。本版本没有自动 Soul 更新、自动群组创建、原生模板发布或自定义流程调度。后续以真实部署验证的缺口决定是否增加这些功能。

## 4. 测试

    python -m unittest discover -s tests/deployment -v

覆盖真实注册表、两支小队、单角色、完整原始提示词、同名/绑定、原生创建命令模拟、确认和重复提议拒绝、文件篡改、创建前复查及不确定结果。模拟测试不等于 Orca 实机验收。

实机验收：先选一个未创建且未绑定的角色，prepare 后在已有 BOT 独立会话发起一次 propose，确认卡片，配置完整 Soul，重新打开会话验证；然后再验证小队安装和原生群组。对于已有 BOT 先使用 prepare 检查，不重复创建。记录实际操作次数及耗时。

平台依据（固定版本）：
- [CLI 创建方式](https://github.com/stablyai/orca/blob/v1.4.294/src/cli/specs/bot.ts#L12-L50)
- [创建提议的会话限制](https://github.com/stablyai/orca/blob/v1.4.294/src/main/runtime/rpc/methods/bots-create-offer.ts)
- [群组调用者限制](https://github.com/stablyai/orca/blob/v1.4.294/src/main/runtime/rpc/methods/bot-groups.ts#L16-L67)
- [Soul 初始化及读取](https://github.com/stablyai/orca/blob/v1.4.294/src/main/bots/bot-preamble.ts)
