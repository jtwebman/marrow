//! Queries that sqlx checks while it compiles, by asking the server for the types of parameters and columns and whether
//! a column can be null.
#[derive(Debug, sqlx::Type)]
#[sqlx(type_name = "ticket_state", rename_all = "lowercase")]
enum TicketState {
    Open,
    Closed,
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = sqlx::PgPool::connect(&std::env::var("DATABASE_URL").unwrap()).await?;
    let user = sqlx::query!("insert into users (email, name) values ($1, $2) returning id, bio", "checked@example.com", "Checked").fetch_one(&pool).await?;
    println!("{:?}", user.bio);
    let joined = sqlx::query!(
        "select p.id, p.title, p.created_at, u.name, c.body as \"comment?\", count(*) over () as total
         from posts p join users u on u.id = p.user_id left join comments c on c.post_id = p.id
         where p.published = $1 and p.views > $2 order by p.id, c.id",
        true,
        10
    )
    .fetch_all(&pool)
    .await?;
    for r in joined {
        println!("{} {} {:?} {:?}", r.id, r.name, r.comment, r.total);
    }
    let words = sqlx::query!("select words, doc, price, token, day from samples where words @> $1", &["a".to_string()]).fetch_all(&pool).await?;
    println!("{}", words.len());
    sqlx::query!("insert into tickets (id, title, state) values (9, 'Checked', $1)", TicketState::Closed as TicketState).execute(&pool).await?;
    let ticket = sqlx::query!(r#"select state as "state: TicketState" from tickets where state = $1"#, TicketState::Closed as TicketState).fetch_one(&pool).await?;
    println!("{:?}", ticket.state);
    sqlx::query!("delete from tickets where state = $1 or state = $2", TicketState::Closed as TicketState, TicketState::Open as TicketState).execute(&pool).await?;
    sqlx::query!("delete from users where id = $1", user.id).execute(&pool).await?;
    Ok(())
}
