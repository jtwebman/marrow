use crate::schema::rust_types::TicketState;
use crate::schema::{comments, post_tags, posts, samples, tags, tickets, users};
use crate::steps::{Any, state};
use crate::{code, step};
use bigdecimal::BigDecimal;
use chrono::{DateTime, NaiveDate, NaiveDateTime, Utc};
use diesel::connection::{AnsiTransactionManager, TransactionManager};
use diesel::dsl::{avg, count, count_star, exists, max, now, sum};
use diesel::prelude::*;
use diesel::r2d2::{ConnectionManager, Pool};
use diesel::result::Error;
use diesel::upsert::excluded;
use serde_json::{Value, json};
use uuid::Uuid;

#[derive(Debug, Queryable, Selectable, Identifiable)]
#[diesel(check_for_backend(diesel::pg::Pg))]
struct User {
    id: i32,
    email: String,
    name: String,
    score: i32,
    created_at: DateTime<Utc>,
}

#[derive(Debug, Queryable, Selectable, Identifiable, Associations)]
#[diesel(belongs_to(User), check_for_backend(diesel::pg::Pg))]
struct Post {
    id: i32,
    user_id: i32,
    title: String,
}

#[derive(Debug, Queryable, Selectable, Identifiable)]
#[diesel(check_for_backend(diesel::pg::Pg))]
struct Tag {
    id: i32,
    name: String,
}

#[derive(Debug, Selectable, Queryable, Identifiable, Associations)]
#[diesel(table_name = post_tags, belongs_to(Post), belongs_to(Tag), primary_key(post_id, tag_id), check_for_backend(diesel::pg::Pg))]
#[allow(dead_code)]
struct PostTag {
    post_id: i32,
    tag_id: i32,
}

#[derive(Insertable, Clone)]
#[diesel(table_name = users)]
struct NewUser<'a> {
    id: Option<i32>,
    email: &'a str,
    name: &'a str,
    score: i32,
}

fn new(id: Option<i32>, email: &str, name: &str, score: i32) -> impl Fn() -> NewUser<'static> {
    let (email, name) = (email.to_string().leak() as &str, name.to_string().leak() as &str);
    move || NewUser { id, email, name, score }
}

fn refused<T>(done: Result<T, Error>) -> String {
    match done {
        Ok(_) => "not refused".into(),
        Err(e) => format!("refused {}", state(&(Box::new(e) as Any), code)),
    }
}

pub fn run() {
    let url = std::env::var("DATABASE_URL").unwrap();
    let mut connection = match PgConnection::establish(&url) {
        Ok(c) => c,
        Err(e) => return step("connect", || Err(e.into())),
    };
    let c = &mut connection;

    step("insert", || {
        let (id, email, score): (i32, String, i32) = diesel::insert_into(users::table).values((users::email.eq("eve@example.com"), users::name.eq("Eve"))).returning((users::id, users::email, users::score)).get_result(c)?;
        let (post, published): (i32, bool) = diesel::insert_into(posts::table).values((posts::user_id.eq(id), posts::title.eq("From Eve"), posts::body.eq("Hi"))).returning((posts::id, posts::published)).get_result(c)?;
        Ok(vec![format!("{id} {email} {score} {post} {published}")])
    });
    step("insert many", || {
        let rows: Vec<_> = (1..=3).map(|i| new(None, &format!("many{i}@example.com"), &format!("Many {i}"), i)()).collect();
        let made: Vec<String> = diesel::insert_into(users::table).values(&rows).returning(users::name).get_results(c)?;
        let gone = diesel::delete(users::table.filter(users::email.like("many%"))).execute(c)?;
        Ok(vec![format!("{made:?} {gone}")])
    });
    step("read by id", || {
        let one: User = users::table.find(1001).select(User::as_select()).first(c)?;
        let none = users::table.find(9).select(User::as_select()).first(c).optional()?;
        Ok(vec![format!("{} {} {} {} {}", one.id, one.email, one.name, one.score, one.created_at), none.is_none().to_string()])
    });
    step("filter", || {
        let a: Vec<String> = posts::table.filter(posts::published.and(posts::views.ge(50)).and(posts::user_id.eq_any([1001, 1002]))).order(posts::id).select(posts::title).load(c)?;
        let b: Vec<i32> = posts::table.filter(posts::title.eq("Draft").or(posts::views.between(1, 60))).filter(posts::body.is_not_null()).order(posts::id).select(posts::id).load(c)?;
        let none: Vec<i32> = posts::table.filter(posts::id.eq_any(Vec::<i32>::new())).select(posts::id).load(c)?;
        Ok(vec![format!("{a:?} {b:?} {none:?}")])
    });
    step("search", || {
        let a: Vec<String> = posts::table.filter(posts::title.like("%world%")).select(posts::title).load(c)?;
        let b: Vec<String> = posts::table.filter(posts::title.ilike("hello%")).order(posts::id).select(posts::title).load(c)?;
        let d: Vec<String> = posts::table.filter(posts::body.like("%!%%").escape('!')).select(posts::title).load(c)?;
        Ok(vec![format!("{a:?} {b:?} {d:?}")])
    });
    step("order and page", || {
        let a: Vec<String> = posts::table.order((posts::views.desc(), posts::id.asc())).limit(2).offset(1).select(posts::title).load(c)?;
        let b: Vec<String> = users::table.filter(users::id.gt(1000)).order(users::name).select(users::name).load(c)?;
        Ok(vec![format!("{a:?} {b:?}")])
    });
    step("one to many", || {
        let all: Vec<User> = users::table.filter(users::id.gt(1000)).order(users::id).select(User::as_select()).load(c)?;
        let theirs: Vec<Vec<Post>> = Post::belonging_to(&all).order(posts::id).select(Post::as_select()).load(c)?.grouped_by(&all);
        Ok(all.iter().zip(theirs).map(|(u, p)| format!("{} {:?}", u.name, p.iter().map(|p| &p.title).collect::<Vec<_>>())).collect())
    });
    step("a left join", || {
        let rows: Vec<(String, Option<String>)> = users::table.left_join(posts::table).filter(users::id.gt(1000)).order((users::id, posts::id)).select((users::name, posts::title.nullable())).load(c)?;
        Ok(rows.iter().map(|r| format!("{r:?}")).collect())
    });
    step("many to many", || {
        let all: Vec<Post> = posts::table.filter(posts::id.gt(1000)).order(posts::id).select(Post::as_select()).load(c)?;
        let theirs = PostTag::belonging_to(&all).inner_join(tags::table).order(tags::id).select((PostTag::as_select(), Tag::as_select())).load::<(PostTag, Tag)>(c)?.grouped_by(&all);
        Ok(all.iter().zip(theirs).map(|(p, t)| format!("{} {} {:?}", p.id, p.title, t.iter().map(|(_, t)| &t.name).collect::<Vec<_>>())).collect())
    });
    step("with a subquery", || {
        let a: Vec<String> = posts::table.filter(exists(post_tags::table.filter(post_tags::post_id.eq(posts::id)).filter(post_tags::tag_id.eq(1001)))).order(posts::id).select(posts::title).load(c)?;
        let b: Vec<String> = posts::table.filter(posts::id.eq_any(post_tags::table.filter(post_tags::tag_id.eq(1003)).select(post_tags::post_id))).select(posts::title).load(c)?;
        Ok(vec![format!("{a:?} {b:?}")])
    });
    step("count", || {
        let all = posts::table.filter(posts::id.gt(1000));
        let n: i64 = all.count().get_result(c)?;
        let (views, mean, latest): (Option<i64>, Option<BigDecimal>, Option<DateTime<Utc>>) = all.select((sum(posts::views), avg(posts::views), max(posts::created_at))).first(c)?;
        let any: bool = diesel::select(exists(all.filter(posts::views.gt(99)))).get_result(c)?;
        Ok(vec![format!("{n} {views:?} {} {latest:?} {any}", mean.unwrap().normalized())])
    });
    step("totals by group", || {
        let rows: Vec<(String, i64, Option<i64>)> = users::table
            .left_join(posts::table)
            .filter(users::id.gt(1000))
            .group_by((users::id, users::name))
            .having(count(posts::id.nullable()).lt(5))
            .select((users::name, count(posts::id.nullable()), sum(posts::views.nullable())))
            .order((count(posts::id.nullable()).desc(), users::name))
            .load(c)?;
        Ok(rows.iter().map(|r| format!("{r:?}")).collect())
    });
    step("distinct", || {
        let ids: Vec<i32> = posts::table.filter(posts::id.gt(1000)).select(posts::user_id).distinct().order(posts::user_id).load(c)?;
        Ok(vec![format!("{ids:?}")])
    });
    step("update", || {
        let one: (String, i32) = diesel::update(users::table.find(1001)).set((users::name.eq("Ada L."), users::score.eq(31))).returning((users::name, users::score)).get_result(c)?;
        let many = diesel::update(posts::table.filter(posts::user_id.eq(1002))).set(posts::views.eq(posts::views + 1)).execute(c)?;
        Ok(vec![format!("{one:?} {many}")])
    });
    step("upsert", || {
        let mut found = vec![];
        for score in [11, 12] {
            let row: (i32, i32) = diesel::insert_into(users::table).values(new(Some(2001), "up@example.com", "Up", score)()).on_conflict(users::email).do_update().set(users::score.eq(excluded(users::score))).returning((users::id, users::score)).get_result(c)?;
            found.push(format!("{row:?}"));
        }
        found.push(diesel::insert_into(tags::table).values((tags::id.eq(1001), tags::name.eq("news"))).on_conflict_do_nothing().execute(c)?.to_string());
        Ok(found)
    });
    step("delete", || {
        let one = diesel::delete(comments::table.find(1003)).execute(c)?;
        let body: String = diesel::delete(comments::table.find(1002)).returning(comments::body).get_result(c)?;
        Ok(vec![format!("{one} {body}")])
    });
    step("delete with children", || {
        diesel::insert_into(users::table).values(new(Some(2002), "gone@example.com", "Gone", 0)()).execute(c)?;
        diesel::insert_into(posts::table).values((posts::id.eq(2002), posts::user_id.eq(2002), posts::title.eq("Gone too"))).execute(c)?;
        diesel::delete(users::table.find(2002)).execute(c)?;
        let left: i64 = posts::table.find(2002).count().get_result(c)?;
        let nobody = diesel::insert_into(posts::table).values((posts::id.eq(2003), posts::user_id.eq(9999), posts::title.eq("Nobody"))).execute(c);
        Ok(vec![left.to_string(), refused(nobody)])
    });
    step("commit", || {
        c.transaction::<_, Error, _>(|c| {
            diesel::insert_into(users::table).values(new(Some(2101), "tx@example.com", "Tx", 0)()).execute(c)?;
            diesel::update(users::table.find(2101)).set(users::score.eq(5)).execute(c)
        })?;
        Ok(vec![users::table.find(2101).select(users::score).first::<i32>(c)?.to_string()])
    });
    step("roll back", || {
        let done = c.transaction::<(), Error, _>(|c| {
            diesel::update(users::table.find(1002)).set(users::score.eq(99)).execute(c)?;
            Err(Error::RollbackTransaction)
        });
        Ok(vec![refused(done), users::table.find(1002).select(users::score).first::<i32>(c)?.to_string()])
    });
    step("savepoint", || {
        let inner = c.transaction::<_, Error, _>(|c| {
            diesel::update(users::table.find(1003)).set(users::score.eq(41)).execute(c)?;
            Ok(refused(c.transaction::<_, Error, _>(|c| {
                diesel::update(users::table.find(1003)).set(users::score.eq(42)).execute(c)?;
                diesel::insert_into(users::table).values(new(Some(1001), "x@example.com", "X", 0)()).execute(c)
            })))
        })?;
        Ok(vec![inner, users::table.find(1003).select(users::score).first::<i32>(c)?.to_string()])
    });
    step("read only and repeatable read", || {
        let done = c.build_transaction().repeatable_read().read_only().run(|c| diesel::delete(tags::table.find(1002)).execute(c));
        Ok(vec![refused(done)])
    });
    step("unique violation", || {
        let done = diesel::insert_into(users::table).values(new(Some(2201), "ada@example.com", "Again", 0)()).execute(c);
        if let Err(Error::DatabaseError(_, info)) = &done {
            return Ok(vec![format!("{:?} {:?} {:?}", info.table_name(), info.constraint_name(), info.details()), refused(done)]);
        }
        Ok(vec![refused(done)])
    });
    step("row lock", || {
        Ok(vec![c.transaction::<String, Error, _>(|c| users::table.find(1001).select(users::name).for_update().first(c))?])
    });
    step("dates", || {
        let when: DateTime<Utc> = "2026-12-27T09:30:00.123456Z".parse()?;
        let day = NaiveDate::from_ymd_opt(2026, 12, 27).unwrap();
        let row: (Option<NaiveDate>, Option<DateTime<Utc>>, Option<NaiveDateTime>) = diesel::insert_into(samples::table)
            .values((samples::id.eq(1), samples::day.eq(day), samples::at.eq(when), samples::wall.eq(when.naive_utc())))
            .returning((samples::day, samples::at, samples::wall))
            .get_result(c)?;
        let old: i64 = posts::table.filter(posts::created_at.lt(now)).filter(posts::id.between(1001, 1005)).select(count_star()).first(c)?;
        let on: Vec<i32> = samples::table.filter(samples::day.eq(day)).select(samples::id).load(c)?;
        Ok(vec![format!("{row:?} {old} {on:?}")])
    });
    step("json", || {
        let back: Option<Value> = diesel::insert_into(samples::table).values((samples::id.eq(2), samples::doc.eq(json!({"theme": "dark", "deep": {"n": 1}})))).returning(samples::doc).get_result(c)?;
        let theme: Option<String> = samples::table.filter(samples::doc.contains(json!({"theme": "dark"}))).select(samples::doc.retrieve_as_text("theme")).first(c)?;
        Ok(vec![format!("{} {theme:?}", back.unwrap())])
    });
    step("arrays", || {
        let row: (Option<Vec<Option<String>>>, Option<Vec<Option<i32>>>) =
            diesel::insert_into(samples::table).values((samples::id.eq(3), samples::words.eq(vec!["a", "b \"c\"", "d,e"]), samples::numbers.eq(vec![1, 2, 3]))).returning((samples::words, samples::numbers)).get_result(c)?;
        let ids: Vec<i32> = samples::table.filter(samples::words.contains(vec!["a"])).select(samples::id).load(c)?;
        Ok(vec![format!("{row:?} {ids:?}")])
    });
    step("other types", || {
        let token: Uuid = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11".parse()?;
        let price: BigDecimal = "12.5".parse()?;
        let row: (Option<Uuid>, Option<BigDecimal>, Option<f64>, Option<i64>, Option<bool>) = diesel::insert_into(samples::table)
            .values((samples::id.eq(4), samples::token.eq(token), samples::price.eq(price), samples::ratio.eq(0.1), samples::big.eq(9007199254740993i64), samples::flag.eq(true)))
            .returning((samples::token, samples::price, samples::ratio, samples::big, samples::flag))
            .get_result(c)?;
        Ok(vec![format!("{} {} {:?} {:?} {:?}", row.0.unwrap(), row.1.unwrap(), row.2, row.3, row.4)])
    });
    step("enum", || {
        let made: TicketState = diesel::insert_into(tickets::table).values((tickets::id.eq(1), tickets::title.eq("Broken"), tickets::state.eq(TicketState::Closed))).returning(tickets::state).get_result(c)?;
        let found: Vec<String> = tickets::table.filter(tickets::state.eq(TicketState::Closed)).select(tickets::title).load(c)?;
        Ok(vec![format!("{made:?} {found:?}")])
    });
    step("copy", || {
        #[derive(Insertable, Queryable, Debug)]
        #[diesel(table_name = tags, treat_none_as_default_value = false)]
        struct Row {
            id: i32,
            name: String,
        }
        let rows: Vec<Row> = (0..500).map(|i| Row { id: 4000 + i, name: format!("copied\t{i}") }).collect();
        let n = diesel::copy_from(tags::table).from_insertable(&rows).execute(c)?;
        let back = diesel::copy_to(tags::table).load::<Tag, _>(c)?.filter(|t| t.as_ref().is_ok_and(|t| t.id >= 4000)).count();
        let gone = diesel::delete(tags::table.filter(tags::id.ge(4000))).execute(c)?;
        Ok(vec![format!("{n} {back} {gone}")])
    });
    step("raw SQL", || {
        #[derive(QueryableByName, Debug)]
        #[allow(dead_code)]
        struct Row {
            #[diesel(sql_type = diesel::sql_types::Text)]
            name: String,
        }
        let rows: Vec<Row> = diesel::sql_query("select name from users where id > $1 order by id limit 2").bind::<diesel::sql_types::Integer, _>(1001).load(c)?;
        Ok(vec![format!("{rows:?} {}", AnsiTransactionManager::is_broken_transaction_manager(c))])
    });
    step("pool", || {
        let pool = Pool::builder().max_size(10).test_on_check_out(true).build(ConnectionManager::<PgConnection>::new(&url))?;
        let threads: Vec<_> = (0..20)
            .map(|t| {
                let pool = pool.clone();
                std::thread::spawn(move || -> Result<(), String> {
                    for i in 0..5 {
                        let c = &mut pool.get().map_err(|e| e.to_string())?;
                        users::table.find(1001 + (t + i) % 4).select(users::name).first::<String>(c).map_err(|e| e.to_string())?;
                        c.transaction(|c| diesel::update(posts::table.find(1005)).set(posts::views.eq(posts::views + 1)).execute(c)).map_err(|e: Error| e.to_string())?;
                    }
                    Ok(())
                })
            })
            .collect();
        for t in threads {
            t.join().unwrap()?;
        }
        Ok(vec![posts::table.find(1005).select(posts::views).first::<i32>(c)?.to_string()])
    });
    step("after the server closed a connection", || {
        let pool = Pool::builder().max_size(1).test_on_check_out(true).build(ConnectionManager::<PgConnection>::new(&url))?;
        diesel::sql_query("set idle_session_timeout to 100").execute(&mut pool.get()?)?;
        std::thread::sleep(std::time::Duration::from_millis(500));
        Ok(vec![users::table.filter(users::id.between(1001, 1004)).select(count_star()).first::<i64>(&mut pool.get()?)?.to_string()])
    });
}
