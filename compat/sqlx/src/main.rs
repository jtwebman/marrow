mod app;
#[path = "../../shared/steps.rs"]
mod steps;

use steps::{Any, tool};

pub fn code(e: &Any) -> Option<String> {
    let one = e.downcast_ref::<sqlx::Error>()?.as_database_error()?;
    one.code().map(|c| c.to_string())
}

pub async fn step<F: Future<Output = Result<Vec<String>, Any>>>(name: &str, work: F) {
    steps::begin(name);
    let done = tokio::time::timeout(std::time::Duration::from_secs(120), work).await;
    steps::end(name, done.unwrap_or_else(|_| Err(Box::new(steps::Failed("TIMEOUT".into(), "no answer in 120 s".into())))), code);
}

async fn sqlx_tool(args: &[&str]) -> Result<Vec<String>, Any> {
    tool("sqlx", args).map(|_| vec![])
}

async fn migrate() {
    step("migrate", sqlx_tool(&["migrate", "run", "--target-version", "1"])).await;
    step("change a table", sqlx_tool(&["migrate", "run"])).await;
}

/// `query!` asks the server while the program is compiled.
pub async fn checked() -> Result<Vec<String>, Any> {
    tool("cargo", &["build", "--quiet", "--features", "checked", "--bin", "checked"])?;
    Ok(tool("target/debug/checked", &[])?.lines().map(String::from).collect())
}

async fn types_of(pool: &sqlx::PgPool, table: &str, columns: &[&str]) -> Result<Vec<String>, Any> {
    let mut found = vec![];
    for column in columns {
        let row = sqlx::query(sqlx::AssertSqlSafe(format!("select {column} from {table}"))).fetch_one(pool).await?;
        found.push(format!("{column} {}", sqlx::TypeInfo::name(sqlx::Column::type_info(&sqlx::Row::columns(&row)[0]))));
    }
    Ok(found)
}

/// What sqlx and its tool ask about the tables.
async fn schema() {
    migrate().await;
    step("migrate again", sqlx_tool(&["migrate", "run"])).await;
    step("migrate info", async { Ok(tool("sqlx", &["migrate", "info"])?.lines().map(String::from).collect()) }).await;
    step("queries checked while compiling", checked()).await;
    step("sqlx prepare", async {
        tool("cargo", &["sqlx", "prepare", "--", "--features", "checked"])?;
        let mut files: Vec<_> = std::fs::read_dir(".sqlx")?.filter_map(|d| d.ok()).map(|d| d.path()).collect();
        files.sort();
        let mut found = vec![];
        for f in files {
            found.extend(std::fs::read_to_string(f)?.lines().map(String::from));
        }
        Ok(found)
    }).await;
    step("migrate revert", sqlx_tool(&["migrate", "revert", "--target-version", "0"])).await;
    step("a type that sqlx doesn't know", async {
        let pool = sqlx::PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
        sqlx::raw_sql(include_str!("../../shared/own-types.sql")).execute(&pool).await?;
        types_of(&pool, "owned", &["state", "states", "many"]).await
    })
    .await;
    step("composite types and ranges", async {
        let pool = sqlx::PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
        sqlx::raw_sql(include_str!("../../shared/own-shapes.sql")).execute(&pool).await?;
        types_of(&pool, "shaped", &["home", "length"]).await
    })
    .await;
}

#[tokio::main]
async fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("migrate") => migrate().await,
        Some("app") => app::run().await,
        Some("schema") => schema().await,
        _ => {}
    }
}
