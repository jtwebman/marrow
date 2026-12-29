use crate::{connect, step};
use postgres_types::{FromSql, Kind, ToSql};

#[derive(Debug, ToSql, FromSql)]
#[postgres(name = "ticket_state", rename_all = "lowercase")]
enum TicketState {
    Open,
    Closed,
}

async fn kind_of(column: &str, table: &str) -> Result<Vec<String>, crate::steps::Any> {
    let c = connect().await?;
    let made = c.prepare(&format!("select {column} from {table}")).await?;
    let of = made.columns()[0].type_();
    let kind = match of.kind() {
        Kind::Array(item) => format!("array of {} {:?}", item.name(), item.kind()),
        kind => format!("{kind:?}"),
    };
    Ok(vec![format!("{} {kind}", of.name())])
}

/// What tokio-postgres asks about types that it doesn't know. It does so by itself, whenever one turns up.
pub async fn ask() {
    let c = connect().await.expect("connect");
    c.batch_execute(include_str!("../../shared/own-types.sql")).await.expect("types");
    for column in ["state", "states", "many"] {
        step(&format!("a column with a type of its own, {column}"), async { kind_of(column, "owned").await }).await;
    }
    step("an enum there and back", async {
        let c = connect().await?;
        let row = c.query_one("select state from owned where state = $1 and state <> $2", &[&TicketState::Closed, &TicketState::Open]).await?;
        Ok(vec![format!("{:?}", row.get::<_, TicketState>(0))])
    })
    .await;
    step("composite types and ranges", async {
        c.batch_execute(include_str!("../../shared/own-shapes.sql")).await?;
        Ok([kind_of("home", "shaped").await?, kind_of("length", "shaped").await?].concat())
    })
    .await;
}
