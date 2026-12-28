use crate::{connect, step};
use postgres_types::{FromSql, ToSql};

#[derive(Debug, ToSql, FromSql)]
#[postgres(name = "ticket_state", rename_all = "lowercase")]
enum TicketState {
    Open,
    Closed,
}

/// What tokio-postgres asks about types that it doesn't know. It does so by itself, whenever one turns up.
pub async fn ask() {
    let c = connect().await.expect("connect");
    c.batch_execute(include_str!("../../shared/own-types.sql")).await.expect("types");
    for column in ["state", "states", "home", "many", "length"] {
        step(&format!("a column with a type of its own, {column}"), async {
            let c = connect().await?;
            let made = c.prepare(&format!("select {column} from owned")).await?;
            Ok(vec![format!("{} {:?}", made.columns()[0].type_().name(), made.columns()[0].type_().kind())])
        })
        .await;
    }
    step("an enum there and back", async {
        let c = connect().await?;
        let row = c.query_one("select state from owned where state = $1 and state <> $2", &[&TicketState::Closed, &TicketState::Open]).await?;
        Ok(vec![format!("{:?}", row.get::<_, TicketState>(0))])
    })
    .await;
}
