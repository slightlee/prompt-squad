use rusqlite::{params, Connection, TransactionBehavior};
use serde::Serialize;
use std::{path::PathBuf, time::Duration};

const MAX_MARKDOWN_BYTES: usize = 1024 * 1024;
const MAX_NAME_CHARS: usize = 200;
const SCHEMA_VERSION: i64 = 1;

pub struct Database(PathBuf);

#[derive(Serialize)]
pub struct RoleSummary {
    pub id: i64,
    pub name: String,
}

#[derive(Serialize)]
pub struct Version {
    pub number: i64,
    pub content: String,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Role {
    pub summary: RoleSummary,
    pub latest: Version,
    pub version_numbers: Vec<i64>,
}

impl Database {
    pub fn initialize(path: PathBuf) -> Result<Self, String> {
        let database = Self(path);
        let connection = database.open()?;
        connection
            .pragma_update(None, "journal_mode", "WAL")
            .map_err(database_error)?;
        let version: i64 = connection
            .pragma_query_value(None, "user_version", |row| row.get(0))
            .map_err(database_error)?;
        if version != 0 && version != SCHEMA_VERSION {
            return Err(format!("不支持的本地数据库版本：{version}"));
        }
        connection
            .execute_batch(
                "CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS versions (
                role_id INTEGER NOT NULL REFERENCES roles(id),
                number INTEGER NOT NULL,
                content TEXT NOT NULL,
                PRIMARY KEY (role_id, number)
            );",
            )
            .map_err(database_error)?;
        if version == 0 {
            connection
                .pragma_update(None, "user_version", SCHEMA_VERSION)
                .map_err(database_error)?;
        }
        Ok(database)
    }

    fn open(&self) -> Result<Connection, String> {
        let connection = Connection::open(&self.0).map_err(database_error)?;
        connection
            .busy_timeout(Duration::from_secs(5))
            .map_err(database_error)?;
        connection
            .pragma_update(None, "foreign_keys", true)
            .map_err(database_error)?;
        Ok(connection)
    }

    pub fn list(&self) -> Result<Vec<RoleSummary>, String> {
        let connection = self.open()?;
        let mut statement = connection
            .prepare("SELECT id, name FROM roles ORDER BY id DESC")
            .map_err(database_error)?;
        let rows = statement
            .query_map([], |row| {
                Ok(RoleSummary {
                    id: row.get(0)?,
                    name: row.get(1)?,
                })
            })
            .map_err(database_error)?;
        rows.collect::<rusqlite::Result<_>>()
            .map_err(database_error)
    }

    pub fn read(&self, id: i64) -> Result<Role, String> {
        let mut connection = self.open()?;
        let transaction = connection.transaction().map_err(database_error)?;
        let role = read_role(&transaction, id)?;
        transaction.commit().map_err(database_error)?;
        Ok(role)
    }

    pub fn read_version(&self, id: i64, number: i64) -> Result<Version, String> {
        read_version(&self.open()?, id, number)
    }

    pub fn import(&self, name: &str, content: &str) -> Result<Role, String> {
        validate_content(content)?;
        let name = validate_name(name)?;

        let mut connection = self.open()?;
        let transaction = connection.transaction().map_err(database_error)?;
        transaction
            .execute("INSERT INTO roles (name) VALUES (?1)", [name])
            .map_err(database_error)?;
        let id = transaction.last_insert_rowid();
        insert_version(&transaction, id, 1, content)?;
        let role = read_role(&transaction, id)?;
        transaction.commit().map_err(database_error)?;
        Ok(role)
    }

    pub fn save(&self, id: i64, expected: i64, content: &str) -> Result<Role, String> {
        validate_content(content)?;
        let mut connection = self.open()?;
        let transaction = connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(database_error)?;
        let current = read_role(&transaction, id)?;
        if current.latest.number != expected {
            return Err("该角色已有更新版本。请复制草稿，再重新读取角色后合并修改。".into());
        }

        let role = if current.latest.content == content {
            current
        } else {
            insert_version(&transaction, id, expected + 1, content)?;
            read_role(&transaction, id)?
        };
        transaction.commit().map_err(database_error)?;
        Ok(role)
    }

    pub fn rename(&self, id: i64, name: &str) -> Result<Role, String> {
        let name = validate_name(name)?;
        let mut connection = self.open()?;
        let transaction = connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(database_error)?;
        let updated = transaction
            .execute(
                "UPDATE roles SET name = ?1 WHERE id = ?2",
                params![name, id],
            )
            .map_err(database_error)?;
        if updated == 0 {
            return Err("角色不存在。".into());
        }
        let role = read_role(&transaction, id)?;
        transaction.commit().map_err(database_error)?;
        Ok(role)
    }

    pub fn delete(&self, id: i64) -> Result<(), String> {
        let mut connection = self.open()?;
        let transaction = connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(database_error)?;
        transaction
            .execute("DELETE FROM versions WHERE role_id = ?1", [id])
            .map_err(database_error)?;
        let deleted = transaction
            .execute("DELETE FROM roles WHERE id = ?1", [id])
            .map_err(database_error)?;
        if deleted == 0 {
            return Err("角色不存在。".into());
        }
        transaction.commit().map_err(database_error)?;
        Ok(())
    }
}

fn read_role(connection: &Connection, id: i64) -> Result<Role, String> {
    let name = connection
        .query_row("SELECT name FROM roles WHERE id = ?1", [id], |row| {
            row.get(0)
        })
        .map_err(database_error)?;
    let mut statement = connection
        .prepare("SELECT number FROM versions WHERE role_id = ?1 ORDER BY number DESC")
        .map_err(database_error)?;
    let version_numbers = statement
        .query_map([id], |row| row.get(0))
        .map_err(database_error)?
        .collect::<rusqlite::Result<Vec<i64>>>()
        .map_err(database_error)?;
    let latest_number = *version_numbers.first().ok_or("该角色没有已保存的版本。")?;
    Ok(Role {
        summary: RoleSummary { id, name },
        latest: read_version(connection, id, latest_number)?,
        version_numbers,
    })
}

fn read_version(connection: &Connection, id: i64, number: i64) -> Result<Version, String> {
    let content = connection
        .query_row(
            "SELECT content FROM versions WHERE role_id = ?1 AND number = ?2",
            params![id, number],
            |row| row.get(0),
        )
        .map_err(database_error)?;
    Ok(Version { number, content })
}

fn insert_version(
    connection: &Connection,
    id: i64,
    number: i64,
    content: &str,
) -> Result<(), String> {
    connection
        .execute(
            "INSERT INTO versions (role_id, number, content) VALUES (?1, ?2, ?3)",
            params![id, number, content],
        )
        .map_err(database_error)?;
    Ok(())
}

fn validate_name(name: &str) -> Result<&str, String> {
    let name = name.trim();
    if name.is_empty() {
        return Err("请输入角色名称。".into());
    }
    if name.chars().count() > MAX_NAME_CHARS {
        return Err("角色名称不能超过 200 个字符。".into());
    }
    if name
        .chars()
        .any(|character| character.is_control() || matches!(character, '/' | '\\'))
    {
        return Err("角色名称不能包含路径或控制字符。".into());
    }
    Ok(name)
}

fn validate_content(content: &str) -> Result<(), String> {
    if content.trim().is_empty() {
        return Err("Markdown 内容不能为空。".into());
    }
    if content.len() > MAX_MARKDOWN_BYTES {
        return Err("Markdown 内容不能超过 1 MiB。".into());
    }
    Ok(())
}

fn database_error(error: rusqlite::Error) -> String {
    format!("本地数据库操作失败：{error}")
}

#[cfg(test)]
mod tests {
    use super::*;

    struct TempDatabase {
        path: PathBuf,
        database: Database,
    }

    impl TempDatabase {
        fn new() -> Self {
            let path = std::env::temp_dir().join(format!(
                "prompt-squad-test-{}-{}.sqlite3",
                std::process::id(),
                std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .unwrap()
                    .as_nanos()
            ));
            let database = Database::initialize(path.clone()).unwrap();
            Self { path, database }
        }
    }

    impl Drop for TempDatabase {
        fn drop(&mut self) {
            for suffix in ["", "-wal", "-shm"] {
                let mut path = self.path.clone().into_os_string();
                path.push(suffix);
                let _ = std::fs::remove_file(path);
            }
        }
    }

    #[test]
    fn version_history_survives_reopening() {
        let temp = TempDatabase::new();
        let database = &temp.database;
        let path = &temp.path;
        let role = database.import("编剧", "# 初稿\r\n原文").unwrap();
        let other = database.import("审稿", "# 另一角色").unwrap();
        let id = role.summary.id;
        let updated = database.save(id, 1, "# 二稿").unwrap();
        assert_eq!(updated.version_numbers, [2, 1]);
        assert!(database.save(id, 1, "旧草稿").is_err());
        assert_eq!(
            database.save(id, 2, "# 二稿").unwrap().version_numbers,
            [2, 1]
        );

        let reopened = Database::initialize(path.clone()).unwrap();
        let saved = reopened.read(id).unwrap();
        assert_eq!(saved.latest.content, "# 二稿");
        assert_eq!(
            reopened.read_version(id, 1).unwrap().content,
            "# 初稿\r\n原文"
        );
        assert_eq!(
            reopened.read_version(other.summary.id, 1).unwrap().content,
            "# 另一角色"
        );
        assert!(reopened.read_version(other.summary.id, 2).is_err());
        assert_eq!(reopened.list().unwrap().len(), 2);
        let version: i64 = reopened
            .open()
            .unwrap()
            .pragma_query_value(None, "user_version", |row| row.get(0))
            .unwrap();
        assert_eq!(version, SCHEMA_VERSION);
    }

    #[test]
    fn rejects_invalid_name_and_oversized_content() {
        let temp = TempDatabase::new();
        let database = &temp.database;
        assert!(database.import("   ", "# 正文").is_err());
        assert!(database.import("空白", "  \n").is_err());
        assert!(database.import("角色/草稿", "# 正文").is_err());
        assert!(database
            .import(&"名".repeat(MAX_NAME_CHARS + 1), "# 正文")
            .is_err());
        let oversized = "a".repeat(MAX_MARKDOWN_BYTES + 1);
        assert!(database.import("过大", &oversized).is_err());
        assert_eq!(database.list().unwrap().len(), 0);
    }

    #[test]
    fn rename_and_delete_keep_the_other_role() {
        let temp = TempDatabase::new();
        let database = &temp.database;
        let role = database.import("编剧", "# 初稿").unwrap();
        let other = database.import("审稿", "# 另一角色").unwrap();
        let renamed = database.rename(role.summary.id, "  资深编剧  ").unwrap();
        assert_eq!(renamed.summary.name, "资深编剧");
        assert!(database.rename(role.summary.id, "坏/名字").is_err());
        database.delete(role.summary.id).unwrap();
        assert!(database.read(role.summary.id).is_err());
        assert_eq!(database.list().unwrap().len(), 1);
        assert_eq!(
            database.read(other.summary.id).unwrap().latest.content,
            "# 另一角色"
        );
    }
}
