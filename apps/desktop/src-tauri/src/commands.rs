use crate::roles::{Database, Role, RoleSummary, Version};
use tauri::{AppHandle, State};
use tauri_plugin_dialog::DialogExt;

#[tauri::command]
pub fn list_roles(database: State<'_, Database>) -> Result<Vec<RoleSummary>, String> {
    database.list()
}

#[tauri::command]
pub fn read_role(database: State<'_, Database>, id: i64) -> Result<Role, String> {
    database.read(id)
}

#[tauri::command]
pub fn read_role_version(
    database: State<'_, Database>,
    id: i64,
    number: i64,
) -> Result<Version, String> {
    database.read_version(id, number)
}

#[tauri::command]
pub fn import_role(
    database: State<'_, Database>,
    name: String,
    content: String,
) -> Result<Role, String> {
    database.import(&name, &content)
}

#[tauri::command]
pub fn rename_role(database: State<'_, Database>, id: i64, name: String) -> Result<Role, String> {
    database.rename(id, &name)
}

#[tauri::command]
pub fn delete_role(database: State<'_, Database>, id: i64) -> Result<(), String> {
    database.delete(id)
}

#[tauri::command]
pub fn save_version(
    database: State<'_, Database>,
    id: i64,
    expected: i64,
    content: String,
) -> Result<Role, String> {
    database.save(id, expected, &content)
}

#[tauri::command]
pub fn export_version(
    app: AppHandle,
    database: State<'_, Database>,
    id: i64,
    number: i64,
) -> Result<bool, String> {
    let version = database.read_version(id, number)?;
    let destination = app
        .dialog()
        .file()
        .add_filter("Markdown", &["md"])
        .set_file_name(format!("role-{id}-v{number}.md"))
        .blocking_save_file();
    let Some(destination) = destination else {
        return Ok(false);
    };
    let path = destination.into_path().map_err(|error| error.to_string())?;
    std::fs::write(path, version.content).map_err(|error| format!("导出失败：{error}"))?;
    Ok(true)
}
