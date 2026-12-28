import postgres from 'postgres';
import { main, refused, show, step } from './steps.mjs';

const sql = postgres({ max: 5, onnotice: () => {} });

main({
  async migrate() {
    await step('migrate', () => sql.begin((tx) => tx.file('migration.sql')));
    await step('change a table', () => sql.begin((tx) => tx.file('change.sql')));
  },

  async app() {
    await step('insert', async () => {
      const [user] = await sql`insert into users (email, name) values (${'eve@example.com'}, ${'Eve'}) returning id, email, score`;
      show(user);
      const post = { user_id: user.id, title: 'From Eve', body: 'Hi' };
      show((await sql`insert into posts ${sql(post)} returning id, title, published`)[0]);
      await sql`delete from users where email = 'eve@example.com'`;
    });
    await step('insert many', async () => {
      const rows = [1, 2, 3].map((i) => ({ email: `many${i}@example.com`, name: `Many ${i}`, score: i }));
      const made = await sql`insert into users ${sql(rows, 'email', 'name', 'score')} returning id, name`;
      show(made.count, made);
      await sql`delete from users where email like 'many%'`;
    });
    await step('read by id', async () => {
      show((await sql`select id, email, name, score, created_at from users where id = ${1001}`)[0]);
      show(await sql`select id from users where id = ${9}`);
    });
    await step('filter', async () => {
      show(await sql`select id, title from posts where published and views >= ${50} and user_id in ${sql([1001, 1002])} order by id`);
      show(await sql`select id from posts where (title = ${'Draft'} or views between 1 and 60) and body is not null order by id`);
      show(await sql`select id from users where id = any(${[1001, 1003]}) order by id`);
    });
    await step('search', async () => {
      show(await sql`select title from posts where title like ${'%world%'} order by id`);
      show(await sql`select title from posts where title ilike ${'hello%'} order by id`);
      show(await sql`select title from posts where body like ${'%\\%%'}`);
    });
    await step('order and page', async () => {
      show(await sql`select title from posts order by views desc, id limit ${2} offset ${1}`);
      show(await sql`select name from users where id > 1000 order by name`);
    });
    await step('one to many', async () => {
      show(await sql`select u.name, p.title from users u left join posts p on p.user_id = u.id where u.id > 1000 order by u.id, p.id`);
    });
    await step('related rows as JSON', async () => {
      show(await sql`
        select u.id, u.name, (select coalesce(json_agg(json_build_object('id', p.id, 'title', p.title) order by p.id), '[]') from posts p where p.user_id = u.id) as posts
        from users u where u.id > 1000 order by u.id`);
    });
    await step('many to many', async () => {
      show(await sql`
        select p.title, t.name from posts p join post_tags pt on pt.post_id = p.id join tags t on t.id = pt.tag_id
        order by p.id, t.id`);
    });
    await step('count', async () => {
      show(await sql`select count(*)::int as n, sum(views) as views, avg(views)::float as mean, max(created_at) as latest from posts where id > 1000`);
    });
    await step('totals by group', async () => {
      show(await sql`
        select u.name, count(p.id)::int as posts, coalesce(sum(p.views), 0) as views
        from users u left join posts p on p.user_id = u.id where u.id > 1000
        group by u.id, u.name having count(p.id) < 5 order by posts desc, u.name`);
      show(await sql`select distinct user_id from posts where id > 1000 order by user_id`);
    });
    await step('update', async () => {
      const done = await sql`update users set ${sql({ name: 'Ada L.', score: 31 })} where id = ${1001} returning id, name, score`;
      show(done.count, done);
      show((await sql`update posts set views = views + 1 where user_id = ${1002}`).count);
    });
    await step('upsert', async () => {
      for (const score of [11, 12]) {
        show(await sql`
          insert into users (id, email, name, score) values (2001, 'up@example.com', 'Up', ${score})
          on conflict (email) do update set score = excluded.score returning id, score`);
      }
      show((await sql`insert into tags (id, name) values (1001, 'news') on conflict do nothing`).count);
    });
    await step('delete', async () => {
      show((await sql`delete from comments where id = ${1003}`).count);
      show(await sql`delete from comments where id = ${1002} returning id, body`);
    });
    await step('delete with children', async () => {
      await sql`insert into users (id, email, name) values (2002, 'gone@example.com', 'Gone')`;
      await sql`insert into posts (id, user_id, title) values (2002, 2002, 'Gone too')`;
      await sql`delete from users where id = 2002`;
      show(await sql`select id from posts where id = 2002`);
      await refused(() => sql`insert into posts (id, user_id, title) values (2003, 9999, 'Nobody')`);
    });
    await step('commit', async () => {
      const id = await sql.begin(async (tx) => {
        await tx`insert into users (id, email, name) values (2101, 'tx@example.com', 'Tx')`;
        await tx`update users set score = 5 where id = 2101`;
        return 2101;
      });
      show(await sql`select id, score from users where id = ${id}`);
    });
    await step('roll back', async () => {
      await refused(() => sql.begin(async (tx) => {
        await tx`update users set score = 99 where id = 1002`;
        throw Object.assign(new Error('changed my mind'), { code: 'MINDS' });
      }));
      show(await sql`select score from users where id = 1002`);
    });
    await step('savepoint', async () => {
      await sql.begin(async (tx) => {
        await tx`update users set score = 41 where id = 1003`;
        await refused(() => tx.savepoint(async (sp) => {
          await sp`update users set score = 42 where id = 1003`;
          await sp`insert into users (id, email, name) values (1001, 'x@example.com', 'X')`;
        }));
      });
      show(await sql`select score from users where id = 1003`);
    });
    await step('unique violation', () => refused(() => sql`insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')`));
    await step('dates', async () => {
      const at = new Date('2026-12-27T09:30:00.123Z');
      show(await sql`insert into samples (id, day, at, wall) values (1, ${'2026-12-27'}, ${at}, ${at}) returning day, at, wall`);
      show(await sql`select id from samples where at > ${new Date('2026-12-01')} and day = ${'2026-12-27'}`);
      show(await sql`select date_trunc('month', at) as month, extract(year from at)::int as year, (at at time zone 'Europe/Oslo')::text as oslo from samples where id = 1`);
      show(await sql`select id from posts where created_at < now() - interval '1 day' and id > 1000 order by created_at desc limit 2`);
    });
    await step('json', async () => {
      const doc = { theme: 'dark', langs: ['nb', 'en'], deep: { n: 1 } };
      show(await sql`insert into samples (id, doc) values (2, ${sql.json(doc)}) returning doc`);
      show(await sql`select doc->>'theme' as theme, doc#>>'{deep,n}' as n from samples where doc @> ${sql.json({ theme: 'dark' })}`);
      show(await sql`update samples set doc = doc || ${sql.json({ theme: 'light' })} where id = 2 returning doc`);
    });
    await step('arrays', async () => {
      show(await sql`insert into samples (id, words, numbers) values (3, ${['a', 'b "c"', 'd,e']}, ${[1, 2, 3]}) returning words, numbers`);
      show(await sql`select id from samples where words @> ${['a']} and 2 = any(numbers)`);
    });
    await step('other types', async () => {
      const v = { id: 4, token: 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', price: '12.5', ratio: 0.1, big: 9007199254740993n, flag: true };
      show(await sql`insert into samples ${sql(v)} returning token, price, ratio, big, flag`);
    });
    await step('enum', async () => {
      show(await sql`insert into tickets (id, title, state) values (1, 'Broken', 'closed') returning state`);
      show(await sql`select title from tickets where state = ${'closed'}`);
      await refused(() => sql`insert into tickets (id, title, state) values (2, 'Bad', ${'nope'})`);
    });
    await step('exists', async () => {
      show(await sql`select title from posts p where exists (select 1 from post_tags pt where pt.post_id = p.id and pt.tag_id = ${1001}) order by id`);
      show(await sql`select title from posts where id in (select post_id from post_tags where tag_id = ${1001}) order by id`);
    });
    await step('subqueries', async () => {
      show(await sql`with busy as (select user_id, views from posts where views > 60) select name, views from busy join users on users.id = busy.user_id order by views`);
      show(await sql`select id from (select id, views from posts where published) p where views < 60 order by id`);
      show(await sql`select name from users where id = 1001 union select name from tags where id = 1003 order by name`);
    });
    await step('insert from arrays', async () => {
      const made = await sql`insert into tags (id, name) select * from unnest(${[3001, 3002]}::int[], ${['x', 'y']}::text[]) returning id, name`;
      show(made);
    });
    await step('cursor', async () => {
      const parts = [];
      for await (const rows of sql`select id from posts where id between 1001 and 1005 order by id`.cursor(2)) parts.push(rows.map((r) => r.id));
      show(parts);
    });
    await step('copy', async () => {
      const { pipeline } = await import('node:stream/promises');
      const { Readable } = await import('node:stream');
      await pipeline(Readable.from(['4001\tcopied\n', '4002\ttoo\n']), await sql`copy tags (id, name) from stdin`.writable());
      const out = [];
      for await (const part of await sql`copy (select id, name from tags where id > 4000 order by id) to stdout`.readable()) out.push(part.toString());
      show(out.join(''));
    });
    await step('cancel', async () => {
      const slow = sql.unsafe(`select count(*) from ${'abcdefghijklmnop'.split('').map((x) => `posts ${x}`).join(', ')}`).execute();
      setTimeout(() => slow.cancel(), 200);
      await refused(() => slow);
    });
    await step('listen', async () => {
      const heard = new Promise((ok, no) => sql.listen('news', ok).then(() => sql.notify('news', 'hello')).catch(no));
      show(await heard);
    });
    await step('pool', async () => {
      const pool = postgres({ max: 10 });
      const found = await Promise.all(Array.from({ length: 100 }, (_, i) => pool`select ${i}::int as n, name from users where id = ${1001 + (i % 4)}`));
      show(found.reduce((all, [r]) => all + r.n, 0), new Set(found.map(([r]) => r.name)).size);
      await Promise.all(Array.from({ length: 30 }, () => pool.begin(async (tx) => {
        await tx`update posts set views = views + 1 where id = 1005`;
      })));
      show(await pool`select views from posts where id = 1005`);
      await pool.end();
    });
  },
});
