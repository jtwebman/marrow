use crate::steps::{Any, state};
use crate::{checked, code, step};
use futures_util::{TryStreamExt, future::try_join_all};
use serde_json::{Value, json};
use sqlx::postgres::{PgConnectOptions, PgListener, PgPoolCopyExt, PgPoolOptions, PgRow};
use sqlx::types::chrono::{DateTime, NaiveDate, NaiveDateTime, Utc};
use sqlx::types::ipnetwork::IpNetwork;
use sqlx::types::{Decimal, Json, Uuid};
use sqlx::{Acquire, Column, ConnectOptions, Connection, Executor, PgPool, QueryBuilder, Row, SqlSafeStr, TypeInfo};
use std::time::Duration;

#[derive(Debug, sqlx::FromRow)]
#[allow(dead_code)]
struct User {
    id: i32,
    email: String,
    name: String,
    score: i32,
    created_at: DateTime<Utc>,
}

#[derive(Debug, sqlx::Type, PartialEq)]
#[sqlx(type_name = "ticket_state", rename_all = "lowercase")]
enum TicketState {
    Open,
    Closed,
}

fn refused<T>(done: Result<T, sqlx::Error>) -> String {
    match done {
        Ok(_) => "not refused".into(),
        Err(e) => format!("refused {}", state(&(Box::new(e) as Any), code)),
    }
}

async fn names(pool: &PgPool, q: &'static str) -> Result<String, sqlx::Error> {
    Ok(format!("{:?}", sqlx::query_scalar::<_, String>(q).fetch_all(pool).await?))
}

pub async fn run() {
    let url = std::env::var("DATABASE_URL").unwrap();
    let pool = match PgPoolOptions::new().max_connections(10).connect(&url).await {
        Ok(p) => p,
        Err(e) => return step("connect", async { Err(e.into()) }).await,
    };
    let pool = &pool;
    let when: DateTime<Utc> = "2026-12-27T09:30:00.123456Z".parse().unwrap();
    let day = NaiveDate::from_ymd_opt(2026, 12, 27).unwrap();

    step("insert", async {
        let id: i32 = sqlx::query_scalar("insert into users (email, name) values ($1, $2) returning id").bind("eve@example.com").bind("Eve").fetch_one(pool).await?;
        let post = sqlx::query("insert into posts (user_id, title, body) values ($1, $2, $3) returning id, published").bind(id).bind("From Eve").bind("Hi").fetch_one(pool).await?;
        Ok(vec![format!("{id} {} {}", post.get::<i32, _>("id"), post.get::<bool, _>("published"))])
    })
    .await;
    step("insert many", async {
        let mut q = QueryBuilder::new("insert into tags (id, name) ");
        q.push_values((0..50).map(|i| (3000 + i, format!("many {i}"))), |mut b, (id, name)| {
            b.push_bind(id).push_bind(name);
        });
        let n = q.build().execute(pool).await?.rows_affected();
        let gone = sqlx::query("delete from tags where id = any($1)").bind((3000..3050).collect::<Vec<i32>>()).execute(pool).await?.rows_affected();
        Ok(vec![format!("{n} {gone}")])
    })
    .await;
    step("insert many from arrays", async {
        let n = sqlx::query("insert into tags (id, name) select * from unnest($1::int[], $2::text[])").bind(vec![3001, 3002]).bind(vec!["one", "two"]).execute(pool).await?.rows_affected();
        sqlx::query("delete from tags where id > 3000").execute(pool).await?;
        Ok(vec![n.to_string()])
    })
    .await;
    step("read by id", async {
        let one: User = sqlx::query_as("select * from users where id = $1").bind(1001).fetch_one(pool).await?;
        let none = sqlx::query("select id from users where id = $1").bind(9).fetch_optional(pool).await?;
        Ok(vec![format!("{one:?}"), none.is_none().to_string()])
    })
    .await;
    step("filter", async {
        Ok(vec![
            names(pool, "select title from posts where published and views >= 50 and user_id in (1001, 1002) order by id").await?,
            names(pool, "select title from posts where (title = 'Draft' or views between 1 and 60) and body is not null order by id").await?,
        ])
    })
    .await;
    step("search", async {
        Ok(vec![names(pool, "select title from posts where title like '%world%'").await?, names(pool, "select title from posts where title ilike 'hello%' order by id").await?])
    })
    .await;
    step("order and page", async {
        let t: Vec<String> = sqlx::query_scalar("select title from posts order by views desc, id limit $1 offset $2").bind(2i64).bind(1i64).fetch_all(pool).await?;
        Ok(vec![format!("{t:?}")])
    })
    .await;
    step("one to many", async {
        let rows: Vec<(String, Option<String>)> = sqlx::query_as("select u.name, p.title from users u left join posts p on p.user_id = u.id where u.id > 1000 order by u.id, p.id").fetch_all(pool).await?;
        Ok(rows.iter().map(|r| format!("{r:?}")).collect())
    })
    .await;
    step("many to many", async {
        let rows: Vec<(String, String)> = sqlx::query_as("select p.title, t.name from posts p join post_tags pt on pt.post_id = p.id join tags t on t.id = pt.tag_id order by p.id, t.id").fetch_all(pool).await?;
        Ok(rows.iter().map(|r| format!("{r:?}")).collect())
    })
    .await;
    step("count", async {
        let r: (i64, Option<i64>, Option<Decimal>, Option<DateTime<Utc>>) = sqlx::query_as("select count(*), sum(views), avg(views), max(created_at) from posts where id > 1000").fetch_one(pool).await?;
        Ok(vec![format!("{r:?}")])
    })
    .await;
    step("totals by group", async {
        let rows: Vec<(String, i64)> = sqlx::query_as("select u.name, count(p.id) from users u left join posts p on p.user_id = u.id where u.id > 1000 group by u.id, u.name order by 2 desc, 1").fetch_all(pool).await?;
        Ok(rows.iter().map(|r| format!("{r:?}")).collect())
    })
    .await;
    step("update", async {
        let r: (String, i32) = sqlx::query_as("update users set name = $1, score = $2 where id = $3 returning name, score").bind("Ada L.").bind(31).bind(1001).fetch_one(pool).await?;
        let n = sqlx::query("update posts set views = views + 1 where user_id = $1").bind(1002).execute(pool).await?.rows_affected();
        Ok(vec![format!("{r:?} {n}")])
    })
    .await;
    step("upsert", async {
        let mut found = vec![];
        for score in [11, 12] {
            let r: (i32, i32) = sqlx::query_as("insert into users (id, email, name, score) values (2001, 'up@example.com', 'Up', $1) on conflict (email) do update set score = excluded.score returning id, score").bind(score).fetch_one(pool).await?;
            found.push(format!("{r:?}"));
        }
        Ok(found)
    })
    .await;
    step("delete", async {
        let n = sqlx::query("delete from comments where id = $1").bind(1003).execute(pool).await?.rows_affected();
        Ok(vec![n.to_string(), sqlx::query_scalar("delete from comments where id = $1 returning body").bind(1002).fetch_one(pool).await?])
    })
    .await;
    step("transactions", async {
        let mut tx = pool.begin().await?;
        sqlx::query("update users set score = 41 where id = 1003").execute(&mut *tx).await?;
        let mut inner = tx.begin().await?;
        let mut found = vec![refused(sqlx::query("insert into users (id, email, name) values (1001, 'x@example.com', 'X')").execute(&mut *inner).await), refused(sqlx::query("select 1").execute(&mut *inner).await)];
        inner.rollback().await?;
        tx.commit().await?;
        let mut tx = pool.begin().await?;
        sqlx::query("update users set score = 99 where id = 1002").execute(&mut *tx).await?;
        drop(tx);
        let rows: Vec<(i32, i32)> = sqlx::query_as("select id, score from users where id in (1002, 1003) order by id").fetch_all(pool).await?;
        found.push(format!("{rows:?}"));
        let mut tx = pool.begin_with("begin isolation level repeatable read read only").await?;
        found.push(refused(sqlx::query("delete from tags").execute(&mut *tx).await));
        Ok(found)
    })
    .await;
    step("the parts of an error", async {
        let e = sqlx::query("insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')").execute(pool).await.unwrap_err();
        let d = e.as_database_error().unwrap();
        let mut found = vec![format!("{:?} {:?} {:?} {:?}", d.code(), d.kind(), d.table(), d.constraint())];
        for q in ["selec 1", "select * from nope", "select nope from users", "insert into users (id) values (5)", "select 1 / 0"] {
            found.push(refused(sqlx::query(q).execute(pool).await));
        }
        Ok(found)
    })
    .await;
    step("dates", async {
        let r: (NaiveDate, DateTime<Utc>, NaiveDateTime) = sqlx::query_as("insert into samples (id, day, at, wall) values (1, $1, $2, $3) returning day, at, wall").bind(day).bind(when).bind(when.naive_utc()).fetch_one(pool).await?;
        let r2: (DateTime<Utc>, i32, String) = sqlx::query_as("select date_trunc('month', at), extract(year from at)::int, (at at time zone 'Europe/Oslo')::text from samples where at > $1 and day = $2").bind(when - Duration::from_secs(60)).bind(day).fetch_one(pool).await?;
        Ok(vec![format!("{r:?} {r2:?}")])
    })
    .await;
    step("json", async {
        let r: Value = sqlx::query_scalar("insert into samples (id, doc) values (2, $1) returning doc").bind(Json(json!({"theme": "dark", "deep": {"n": 1}}))).fetch_one(pool).await?;
        let t: (String, String) = sqlx::query_as("select doc->>'theme', doc#>>'{deep,n}' from samples where doc @> $1").bind(json!({"theme": "dark"})).fetch_one(pool).await?;
        Ok(vec![format!("{r} {t:?}")])
    })
    .await;
    step("arrays", async {
        let r: (Vec<String>, Vec<i32>) = sqlx::query_as("insert into samples (id, words, numbers) values (3, $1, $2) returning words, numbers").bind(vec!["a", "b \"c\"", "d,e"]).bind(vec![1, 2, 3]).fetch_one(pool).await?;
        let n: i64 = sqlx::query_scalar("select count(*) from samples where words @> $1 and $2 = any(numbers) and id = any($3)").bind(vec!["a"]).bind(2).bind(vec![1, 3]).fetch_one(pool).await?;
        Ok(vec![format!("{r:?} {n}")])
    })
    .await;
    step("other types", async {
        let token: Uuid = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11".parse()?;
        let r: (Uuid, Decimal, f64, i64, bool) = sqlx::query_as("insert into samples (id, token, price, ratio, big, flag) values (4, $1, $2, $3, $4, $5) returning token, price, ratio, big, flag").bind(token).bind(Decimal::new(125, 1)).bind(0.1).bind(9007199254740993i64).bind(true).fetch_one(pool).await?;
        let nulls: (Option<i32>, Option<String>, Option<Vec<u8>>, i16, f32, Vec<u8>) = sqlx::query_as("select $1, $2, $3, $4, $5, $6").bind(None::<i32>).bind(None::<String>).bind(None::<Vec<u8>>).bind(7i16).bind(1.5f32).bind(vec![0u8, 255]).fetch_one(pool).await?;
        Ok(vec![format!("{r:?}"), format!("{nulls:?}")])
    })
    .await;
    step("an address", async {
        let r: IpNetwork = sqlx::query_scalar("select $1").bind("10.0.0.0/8".parse::<IpNetwork>()?).fetch_one(pool).await?;
        Ok(vec![r.to_string()])
    })
    .await;
    step("enum", async {
        let r: TicketState = sqlx::query_scalar("insert into tickets (id, title, state) values (1, 'Broken', $1) returning state").bind(TicketState::Closed).fetch_one(pool).await?;
        let open: i64 = sqlx::query_scalar("select count(*) from tickets where state = $1").bind(TicketState::Open).fetch_one(pool).await?;
        Ok(vec![format!("{r:?} {open}")])
    })
    .await;
    step("describe", async {
        let mut c = pool.acquire().await?;
        let d = c.describe("select id, email, score + 1 as more, null as n from users where id = $1".into_sql_str()).await?;
        Ok(d.columns().iter().enumerate().map(|(i, c)| format!("{} {} {:?}", c.name(), c.type_info().name(), d.nullable(i))).collect())
    })
    .await;
    step("a stream of rows", async {
        let mut rows = sqlx::query("select a.id, repeat('x', 1000) as x from users a cross join posts b cross join tags c where a.id between $1 and 1004 and b.id between 1001 and 1005 and c.id < 2000").bind(1001).fetch(pool);
        let mut size = 0;
        while let Some(r) = rows.try_next().await? {
            size += <PgRow as Row>::get::<&str, _>(&r, "x").len();
        }
        Ok(vec![size.to_string()])
    })
    .await;
    step("copy", async {
        let mut into = pool.copy_in_raw("copy tags (id, name) from stdin with (format csv)").await?;
        into.send("4000,\"a,b\"\n4001,c\n".as_bytes()).await?;
        let n = into.finish().await?;
        let mut out = pool.copy_out_raw("copy (select id, name from tags where id >= 4000 order by id) to stdout").await?;
        let mut all = vec![];
        while let Some(b) = out.try_next().await? {
            all.extend_from_slice(&b);
        }
        drop(out);
        sqlx::query("delete from tags where id >= 4000").execute(pool).await?;
        Ok(vec![format!("{n} {:?}", String::from_utf8(all)?)])
    })
    .await;
    step("several statements", async {
        let n = sqlx::raw_sql("create table more (a int primary key); insert into more values (1), (2); drop table more").execute(pool).await?.rows_affected();
        Ok(vec![n.to_string()])
    })
    .await;
    step("options at login", async {
        let options: PgConnectOptions = url.parse()?;
        let mut c = options.options([("statement_timeout", "1000")]).application_name("app").connect().await?;
        let found = vec![format!("{:?}", sqlx::query_as::<_, (String, String)>("select current_setting('statement_timeout'), current_setting('application_name')").fetch_one(&mut c).await?), refused(sqlx::query("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n").execute(&mut c).await)];
        c.close().await?;
        Ok(found)
    })
    .await;
    step("give up on a query", async {
        let late = tokio::time::timeout(Duration::from_millis(300), sqlx::query("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n").execute(pool)).await;
        Ok(vec![late.is_err().to_string(), names(pool, "select 'still here'").await?])
    })
    .await;
    step("listen", async {
        let mut heard = PgListener::connect_with(pool).await?;
        heard.listen("news").await?;
        sqlx::query("select pg_notify('news', 'hello')").execute(pool).await?;
        let n = tokio::time::timeout(Duration::from_secs(3), heard.recv()).await??;
        Ok(vec![format!("{} {}", n.channel(), n.payload())])
    })
    .await;
    step("pool", async {
        try_join_all((0..130).map(|i| async move {
            if i < 100 {
                sqlx::query("select name from users where id = $1").bind(1001 + i % 4).fetch_one(pool).await?;
            } else {
                let mut tx = pool.begin().await?;
                sqlx::query("update posts set views = views + 1 where id = 1005").execute(&mut *tx).await?;
                tx.commit().await?;
            }
            Ok::<_, sqlx::Error>(())
        }))
        .await?;
        Ok(vec![sqlx::query_scalar::<_, i32>("select views from posts where id = 1005").fetch_one(pool).await?.to_string()])
    })
    .await;
    step("after the server closed a connection", async {
        let one = PgPoolOptions::new().max_connections(1).connect_with(pool.connect_options().as_ref().clone()).await?;
        sqlx::query("set idle_session_timeout to 100").execute(&one).await?;
        tokio::time::sleep(Duration::from_millis(500)).await;
        Ok(vec![sqlx::query_scalar::<_, i64>("select count(*) from users where id between 1001 and 1004").fetch_one(&one).await?.to_string()])
    })
    .await;
    step("queries checked while compiling", checked()).await;
}
