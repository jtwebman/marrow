use crate::steps::{Any, state};
use crate::{code, connect, step};
use bytes::Bytes;
use chrono::{DateTime, NaiveDate, NaiveDateTime, NaiveTime, Utc};
use futures_util::{SinkExt, StreamExt, TryStreamExt, future::try_join_all, pin_mut};
use rust_decimal::Decimal;
use serde_json::{Value, json};
use std::time::Duration;
use tokio_postgres::types::{ToSql, Type};
use tokio_postgres::{Client, Error, IsolationLevel, NoTls, SimpleQueryMessage, binary_copy::BinaryCopyInWriter};
use uuid::Uuid;

fn refused<T>(done: Result<T, Error>) -> String {
    match done {
        Ok(_) => "not refused".into(),
        Err(e) => format!("refused {}", state(&(Box::new(e) as Any), code)),
    }
}

/// One value there and back.
async fn there<T>(c: &Client, kind: &str, value: T) -> Result<String, Error>
where
    T: ToSql + Sync + for<'a> tokio_postgres::types::FromSql<'a> + std::fmt::Debug + PartialEq,
{
    let row = c.query_one(&format!("select $1::{kind}, $1::{kind} = $1::{kind}"), &[&value]).await?;
    let back: T = row.get(0);
    Ok(format!("{kind} {back:?} {} {}", back == value, row.get::<_, bool>(1)))
}

pub async fn run() {
    let mut c = match connect().await {
        Ok(c) => c,
        Err(e) => return step("connect", async { Err(e.into()) }).await,
    };
    let when: DateTime<Utc> = "2026-12-27T09:30:00.123456Z".parse().unwrap();
    let day = NaiveDate::from_ymd_opt(2026, 12, 27).unwrap();
    let id: Uuid = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11".parse().unwrap();

    step("read by id", async {
        let r = c.query_one("select id, email, name, score, created_at from users where id = $1", &[&1001]).await?;
        let none = c.query_opt("select id from users where id = $1", &[&9]).await?;
        Ok(vec![format!("{} {} {} {} {}", r.get::<_, i32>(0), r.get::<_, &str>(1), r.get::<_, &str>(2), r.get::<_, i32>(3), r.get::<_, DateTime<Utc>>(4)), format!("{}", none.is_none())])
    })
    .await;
    step("numbers", async {
        Ok(vec![
            there(&c, "bool", true).await?,
            there(&c, "int2", i16::MIN).await?,
            there(&c, "int4", i32::MAX).await?,
            there(&c, "int8", i64::MIN).await?,
            there(&c, "float4", 1.5f32).await?,
            there(&c, "float8", 0.1f64).await?,
            there(&c, "numeric", "-12345678901234567890.125".parse::<Decimal>()?).await?,
            there(&c, "oid", u32::MAX).await?,
            there(&c, "\"char\"", b'r' as i8).await?,
        ])
    })
    .await;
    step("text and bytes", async {
        Ok(vec![
            there(&c, "text", "caf\u{e9} \u{1f600}".to_string()).await?,
            there(&c, "varchar", "abcde".to_string()).await?,
            there(&c, "char(4)", "ab  ".to_string()).await?,
            there(&c, "name", "me".to_string()).await?,
            there(&c, "bytea", vec![0u8, 255, 92]).await?,
            there(&c, "uuid", id).await?,
        ])
    })
    .await;
    step("dates", async {
        let wall: NaiveDateTime = when.naive_utc();
        let mut found = vec![there(&c, "timestamptz", when).await?, there(&c, "timestamp", wall).await?, there(&c, "date", day).await?, there(&c, "time", NaiveTime::from_hms_micro_opt(9, 30, 0, 5).unwrap()).await?];
        c.execute("insert into samples (id, day, at, wall) values (1, $1, $2, $3)", &[&day, &when, &wall]).await?;
        let r = c.query_one("select date_trunc('month', at), extract(year from at)::int, (at at time zone 'Europe/Oslo')::text from samples where at > $1 and day = $2", &[&(when - Duration::from_secs(3600)), &day]).await?;
        found.push(format!("{} {} {}", r.get::<_, DateTime<Utc>>(0), r.get::<_, i32>(1), r.get::<_, &str>(2)));
        Ok(found)
    })
    .await;
    step("json", async {
        let doc = json!({"theme": "dark", "langs": ["nb", "en"], "deep": {"n": 1}});
        let r = c.query_one("insert into samples (id, doc) values (2, $1) returning doc", &[&doc]).await?;
        let back: Value = r.get(0);
        let r = c.query_one("select doc->>'theme', doc#>>'{deep,n}' from samples where doc @> $1", &[&json!({"theme": "dark"})]).await?;
        Ok(vec![format!("{} {} {}", back == doc, r.get::<_, &str>(0), r.get::<_, &str>(1)), there(&c, "json", json!([1, null])).await.map_or_else(|e| refused::<()>(Err(e)), |x| x)])
    })
    .await;
    step("arrays", async {
        let words = vec!["a".to_string(), "b \"c\"".into(), "d,e".into()];
        c.execute("insert into samples (id, words, numbers) values (3, $1, $2)", &[&words, &vec![1, 2, 3]]).await?;
        let n = c.query_one("select count(*) from samples where words @> $1 and $2 = any(numbers) and id = any($3)", &[&vec!["a"], &2, &vec![1, 3]]).await?;
        Ok(vec![
            n.get::<_, i64>(0).to_string(),
            there(&c, "text[]", vec![Some("a".to_string()), None, Some("NULL".into()), Some("".into())]).await?,
            there(&c, "int4[]", vec![Some(1), None]).await?,
            there(&c, "uuid[]", vec![id]).await?,
            there(&c, "timestamptz[]", vec![when]).await?,
            there(&c, "bool[]", Vec::<bool>::new()).await?,
            there(&c, "bytea[]", vec![vec![0u8, 1], vec![]]).await?,
        ])
    })
    .await;
    step("nulls", async {
        let r = c.query_one("select $1::int, $2::text, $3::jsonb, $4::int[], null", &[&None::<i32>, &None::<String>, &None::<Value>, &None::<Vec<i32>>]).await?;
        Ok(vec![format!("{:?} {:?} {:?} {:?} {}", r.get::<_, Option<i32>>(0), r.get::<_, Option<String>>(1), r.get::<_, Option<Value>>(2), r.get::<_, Option<Vec<i32>>>(3), r.columns()[4].type_())])
    })
    .await;
    step("prepared", async {
        let by_id = c.prepare_typed("select name from users where id = $1", &[Type::INT4]).await?;
        let mut names = vec![];
        for i in 0..6 {
            names.push(c.query_one(&by_id, &[&(1001 + i % 4)]).await?.get::<_, String>(0));
        }
        let many = c.prepare("insert into tags (id, name) values ($1, $2) returning *").await?;
        Ok(vec![names.join(" "), format!("{:?} {:?}", many.params(), many.columns().iter().map(|c| (c.name(), c.type_().name())).collect::<Vec<_>>())])
    })
    .await;
    step("queries sent together", async {
        let q = "select $1::int * 2";
        let found = try_join_all((0..50).map(|i| {
            let c = &c;
            async move { c.query_one(q, &[&i]).await.map(|r| r.get::<_, i32>(0)) }
        }))
        .await?;
        let (a, b, c) = tokio::join!(c.query_one("select 1", &[]), c.query_one("select 1 / $1::int", &[&0]), c.query_one("select 'after'", &[]));
        Ok(vec![found.iter().sum::<i32>().to_string(), format!("{} {} {}", a?.get::<_, i32>(0), refused(b), c?.get::<_, &str>(0))])
    })
    .await;
    step("a stream of rows", async {
        let rows = c.query_raw("select a.id, repeat('x', 1000) from users a cross join posts b cross join comments c cross join tags d where a.id > $1", [1000]).await?;
        pin_mut!(rows);
        let (mut n, mut size) = (0, 0);
        while let Some(r) = rows.try_next().await? {
            n += 1;
            size += r.get::<_, &str>(1).len();
        }
        Ok(vec![format!("{n} {size} {:?}", rows.rows_affected())])
    })
    .await;
    step("simple queries", async {
        let all = c.simple_query("create table if not exists more (a int primary key); insert into more values (1), (2); select a, null as b from more order by a; drop table more").await?;
        Ok(all
            .iter()
            .map(|m| match m {
                SimpleQueryMessage::Row(r) => format!("row {:?} {:?}", r.get(0), r.get(1)),
                SimpleQueryMessage::CommandComplete(n) => format!("done {n}"),
                SimpleQueryMessage::RowDescription(d) => format!("columns {:?}", d.iter().map(|c| c.name()).collect::<Vec<_>>()),
                _ => "other".into(),
            })
            .collect())
    })
    .await;
    step("transactions", async {
        let mut tx = c.transaction().await?;
        tx.execute("update users set score = 41 where id = 1003", &[]).await?;
        let inner = tx.transaction().await?;
        let mut found = vec![refused(inner.execute("insert into users (id, email, name) values (1001, 'x@example.com', 'X')", &[]).await), refused(inner.query_one("select 1", &[]).await)];
        inner.rollback().await?;
        tx.commit().await?;
        let tx = c.transaction().await?;
        tx.execute("update users set score = 99 where id = 1002", &[]).await?;
        drop(tx);
        for r in c.query("select id, score from users where id in (1002, 1003) order by id", &[]).await? {
            found.push(format!("{} {}", r.get::<_, i32>(0), r.get::<_, i32>(1)));
        }
        let tx = c.build_transaction().isolation_level(IsolationLevel::RepeatableRead).read_only(true).start().await?;
        found.push(refused(tx.execute("delete from tags", &[]).await));
        Ok(found)
    })
    .await;
    step("a portal read in parts", async {
        let tx = c.transaction().await?;
        let portal = tx.bind("select id from posts where id > $1 order by id", &[&1000]).await?;
        let mut found = vec![];
        loop {
            let part = tx.query_portal(&portal, 2).await?;
            if part.is_empty() {
                break;
            }
            found.push(format!("{:?}", part.iter().map(|r| r.get::<_, i32>(0)).collect::<Vec<_>>()));
        }
        Ok(found)
    })
    .await;
    step("serializable", async {
        let tx = c.build_transaction().isolation_level(IsolationLevel::Serializable).start().await?;
        let n = tx.query_one("select count(*) from tags", &[]).await?.get::<_, i64>(0);
        tx.commit().await?;
        Ok(vec![n.to_string()])
    })
    .await;
    step("the parts of an error", async {
        let e = c.execute("insert into users (id, email, name) values ($1, $2, $3)", &[&2201, &"ada@example.com", &"Again"]).await.unwrap_err();
        let d = e.as_db_error().unwrap();
        let mut found = vec![format!("{:?} {:?} {:?} {:?} {:?}", d.code(), d.parsed_severity(), d.table(), d.constraint(), d.detail())];
        for q in ["selec 1", "select * from nope", "select nope from users", "insert into users (id) values (5)", "select 1 / 0"] {
            found.push(refused(c.execute(q, &[]).await));
        }
        Ok(found)
    })
    .await;
    step("copy", async {
        let into = c.copy_in("copy tags (id, name) from stdin").await?;
        pin_mut!(into);
        for i in 0..1000 {
            into.send(Bytes::from(format!("{}\tcopied {i}\n", 4000 + i))).await?;
        }
        let mut found = vec![into.finish().await?.to_string()];
        let into = c.copy_in("copy samples (id, at, doc, words, price) from stdin binary").await?;
        let binary = BinaryCopyInWriter::new(into, &[Type::INT4, Type::TIMESTAMPTZ, Type::JSONB, Type::TEXT_ARRAY, Type::NUMERIC]);
        pin_mut!(binary);
        for i in 0..100 {
            binary.as_mut().write(&[&(4000 + i), &when, &json!({"n": i}), &vec!["a", "b"], &Decimal::new(125, 2)]).await?;
        }
        found.push(binary.finish().await?.to_string());
        let out: Vec<Bytes> = c.copy_out("copy (select id, doc, words, price from samples where id in (4000, 4001) order by id) to stdout").await?.try_collect().await?;
        found.extend(out.iter().map(|b| String::from_utf8_lossy(b).trim_end().to_string()));
        let into = c.copy_in("copy tags (id, name) from stdin").await?;
        pin_mut!(into);
        into.send(Bytes::from_static(b"5000\n")).await?;
        found.push(refused(into.finish().await));
        c.batch_execute("delete from tags where id >= 4000; delete from samples where id >= 4000").await?;
        Ok(found)
    })
    .await;
    step("cancel", async {
        let token = c.cancel_token();
        tokio::spawn(async move {
            tokio::time::sleep(Duration::from_millis(300)).await;
            token.cancel_query(NoTls).await
        });
        let done = c.execute("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n", &[]).await;
        Ok(vec![refused(done), c.query_one("select 'still here'", &[]).await?.get(0)])
    })
    .await;
    step("listen", async {
        let (c, mut connection) = tokio_postgres::connect(&std::env::var("DATABASE_URL")?, NoTls).await?;
        let (tell, mut heard) = tokio::sync::mpsc::unbounded_channel();
        tokio::spawn(async move {
            let mut all = futures_util::stream::poll_fn(move |x| connection.poll_message(x));
            while let Some(Ok(m)) = all.next().await {
                if let tokio_postgres::AsyncMessage::Notification(n) = m {
                    let _ = tell.send(format!("{} {}", n.channel(), n.payload()));
                }
            }
        });
        c.batch_execute("listen news; notify news, 'hello'").await?;
        Ok(vec![tokio::time::timeout(Duration::from_secs(3), heard.recv()).await?.unwrap_or_default()])
    })
    .await;
    step("pool", async {
        let mut config = deadpool_postgres::Config::new();
        config.url = Some(std::env::var("DATABASE_URL")?);
        config.pool = Some(deadpool_postgres::PoolConfig::new(10));
        config.manager = Some(deadpool_postgres::ManagerConfig { recycling_method: deadpool_postgres::RecyclingMethod::Verified });
        let pool = config.create_pool(Some(deadpool_postgres::Runtime::Tokio1), NoTls)?;
        let work = (0..130).map(|i| {
            let pool = pool.clone();
            async move {
                let mut c = pool.get().await?;
                if i < 100 {
                    let q = c.prepare_cached("select name from users where id = $1").await?;
                    c.query_one(&q, &[&(1001 + i % 4)]).await?;
                } else {
                    let tx = c.transaction().await?;
                    tx.execute("update posts set views = views + 1 where id = 1005", &[]).await?;
                    tx.commit().await?;
                }
                Ok::<_, Any>(())
            }
        });
        try_join_all(work).await?;
        Ok(vec![pool.get().await?.query_one("select views from posts where id = 1005", &[]).await?.get::<_, i32>(0).to_string()])
    })
    .await;
    step("after the server closed a connection", async {
        let mut config = deadpool_postgres::Config::new();
        config.url = Some(std::env::var("DATABASE_URL")?);
        config.pool = Some(deadpool_postgres::PoolConfig::new(1));
        config.manager = Some(deadpool_postgres::ManagerConfig { recycling_method: deadpool_postgres::RecyclingMethod::Verified });
        let pool = config.create_pool(Some(deadpool_postgres::Runtime::Tokio1), NoTls)?;
        pool.get().await?.batch_execute("set idle_session_timeout to 100").await?;
        tokio::time::sleep(std::time::Duration::from_millis(500)).await;
        Ok(vec![pool.get().await?.query_one("select count(*) from users where id between 1001 and 1004", &[]).await?.get::<_, i64>(0).to_string()])
    })
    .await;
}
