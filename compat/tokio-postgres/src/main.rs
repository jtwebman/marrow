mod app;
mod schema;
#[path = "../../shared/steps.rs"]
mod steps;

use steps::Any;
use tokio_postgres::{Client, Error, NoTls};

pub fn code(e: &Any) -> Option<String> {
    e.downcast_ref::<Error>().and_then(|e| e.code()).map(|c| c.code().to_string())
}

pub async fn step<F: Future<Output = Result<Vec<String>, Any>>>(name: &str, work: F) {
    steps::begin(name);
    let done = tokio::time::timeout(std::time::Duration::from_secs(30), work).await;
    steps::end(name, done.unwrap_or_else(|_| Err(Box::new(steps::Failed("TIMEOUT".into(), "no answer in 30 s".into())))), code);
}

pub async fn connect() -> Result<Client, Error> {
    let (client, connection) = tokio_postgres::connect(&std::env::var("DATABASE_URL").unwrap(), NoTls).await?;
    tokio::spawn(connection);
    Ok(client)
}

#[tokio::main]
async fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("app") => app::run().await,
        Some("schema") => schema::ask().await,
        _ => {}
    }
}
