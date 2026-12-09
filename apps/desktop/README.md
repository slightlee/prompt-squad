# Prompt Squad 桌面应用

仓库根目录只有三条命令，都转发到这个包：

| 命令 | 作用 |
| --- | --- |
| `pnpm dev` | 启动桌面应用 |
| `pnpm test` | 类型检查，并运行 Rust 测试 |
| `pnpm build` | 生成发布包。Windows 安装包写在 `src-tauri/tauri.windows.conf.json`，输出到 `src-tauri/target/release/bundle/nsis/` |

## 运行

```powershell
pnpm install --frozen-lockfile
pnpm dev
```

终端会显示 Vite 和 Rust 的构建及运行日志。按 Ctrl+C 停止。角色历史保存在应用本地数据目录的 SQLite 数据库中。

## 测试

`pnpm test` 验证重启读回、旧草稿冲突保护、相同内容重复保存，以及非法名称和超限内容会被拒绝。

桌面验收时，导入 `squads/` 中的一份 Markdown 提示词，编辑并保存新版本，也可以修改名称或删除角色。关闭应用再打开，确认保留的版本仍在。分别导出两个版本，对比导出内容与所选版本。
