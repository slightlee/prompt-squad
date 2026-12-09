#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod commands;
mod roles;

use roles::Database;
use std::path::PathBuf;
use tauri::{Manager, WebviewWindowBuilder};

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| {
            let dev_data_dir = std::env::var_os("PROMPT_SQUAD_DEV_DATA_DIR")
                .filter(|_| cfg!(debug_assertions))
                .map(PathBuf::from);
            let data_dir = match &dev_data_dir {
                Some(path) => path.clone(),
                None => app.path().app_local_data_dir()?,
            };
            std::fs::create_dir_all(&data_dir)?;
            let database = Database::initialize(data_dir.join("roles.sqlite3"))
                .map_err(std::io::Error::other)?;
            app.manage(database);

            // 配置里的主窗口 create 为 false。开发态要把 WebView 数据目录
            // 指到 PROMPT_SQUAD_DEV_DATA_DIR，所以这里按那份配置手动创建窗口。
            let configuration = app
                .config()
                .app
                .windows
                .iter()
                .find(|window| window.label == "main")
                .ok_or("缺少主窗口配置。")?;
            let mut window = WebviewWindowBuilder::from_config(app.handle(), configuration)?;
            if let Some(path) = dev_data_dir {
                window = window.data_directory(path.join("webview"));
            }
            window.build()?;
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::list_roles,
            commands::read_role,
            commands::read_role_version,
            commands::import_role,
            commands::rename_role,
            commands::delete_role,
            commands::save_version,
            commands::export_version
        ])
        .run(tauri::generate_context!())
        .expect("无法启动 Prompt Squad");
}
