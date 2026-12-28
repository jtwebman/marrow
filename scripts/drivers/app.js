// What an ordinary program does with node-postgres. Run by scripts/drivers.sh against stock and Marrow, which must print
// the same.
//
// node app.js PORT
const { Client, Pool, types } = require('pg');
const Cursor = require('pg-cursor');

const config = { host: '127.0.0.1', port: Number(process.argv[2]), user: 'postgres', database: 'postgres', application_name: 'app' };
const step = (name) => console.log('==', name);
const show = (r) => console.log(r.command, r.rowCount, JSON.stringify(r.rows), r.fields.map((f) => [f.name, f.dataTypeID, f.dataTypeSize, f.dataTypeModifier, f.format].join(':')).join(' '));

async function failing(f) {
  try {
    await f();
    console.log('no error');
  } catch (e) {
    console.log(e.constructor.name, e.code, e.message, e.detail, e.hint, e.position);
  }
}

async function main() {
  const c = new Client(config);
  c.on('notice', (n) => console.log('notice', n.code, n.message));
  await c.connect();
  await c.query('drop table if exists people, every');

  step('every type, there and back');
  await c.query('create table every (id int primary key, a bool, b smallint, c bigint, d float8, e numeric(10,3), f text, g varchar(5), h timestamp, i timestamptz, j uuid, k char(4), l real, m oid, n name, o "char", p xid, q date, r time, s interval, t bytea)');
  const rows = [
    [1, true, -32768, '9007199254740993', 1.5, '12.5', "it's", 'abcde', '2026-12-27 09:30:00.123456', new Date(Date.UTC(2026, 11, 27)), 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'ab', 0.1, 4294967295, 'n'.repeat(70), 'r', '7', '2026-12-27', '09:30:00.5', '1 day 02:03:04.5', Buffer.from([0, 255, 92])],
    [2, false, 32767, -5, -1e300, '0', 'caf\u00e9 \u{1f600}', '', '1969-12-31', '2000-01-01T00:00:00+05:30', '00000000000000000000000000000000', '', '1e38', 7, '', '', 0, new Date(Date.UTC(2026, 11, 27)), '24:00', '2 mons -1 days', Buffer.alloc(0)],
    [3, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null, null],
    [4, 't', '7', 7n, 'Infinity', 'NaN', 'x'.repeat(70000), 'z', 'infinity', '-infinity', '{A0EEBC99-9C0B4EF8-BB6D6BB9-BD380A11}', 'abcd  ', 'NaN', '-1', 'a b', 'xyz', '0x1f', 'infinity', '00:00', '1 year 14 mons', '\\x6162'],
  ];
  const marks = rows[0].map((_, i) => '$' + (i + 1)).join(', ');
  for (const row of rows) {
    const r = await c.query(`insert into every values (${marks}) returning *`, row);
    if (row[0] === 4) r.rows[0].f = r.rows[0].f.length;
    show(r);
  }
  show(await c.query({ text: 'select a, b, c, d, f from every where id < $1 order by id', values: [4], rowMode: 'array' }));
  show(await c.query({ text: 'select id, a, b, d, f from every where id < $1 order by id', values: [4], binary: true }));

  step('json');
  await c.query('drop table if exists documents');
  await c.query('create table documents (id int primary key, a json, b jsonb, c jsonb[])');
  const documents = [[1, { b: 1, aa: [1, null, 'x'] }, { b: 1, aa: [1, null, 'caf\u00e9'], a: 0.5 }, [{ a: 1 }, null]], [2, '[1, 2]', JSON.stringify([1, 2]), []], [3, null, null, null]];
  for (const d of documents) show(await c.query('insert into documents values ($1, $2, $3, $4) returning *', d));
  show(await c.query("select id, b->'aa'->>2 as x, b->'aa' as y from documents where b @> $1", [{ b: 1 }]));
  show(await c.query("update documents set b = jsonb_set(b, '{aa,0}', $1) where b ? 'aa' returning b", [{ new: true }]));
  show(await c.query('select b from documents where b = $1', [JSON.stringify([1, 2])]));
  await failing(() => c.query('insert into documents values (4, $1)', ['{"a":']));

  step('lists');
  await c.query("create table posts (id int primary key, tags text[] not null default '{}', scores int[], at timestamptz[])");
  for (const row of [[1, ['a', 'say "hi"', null, 'x,y'], [1, 2], [new Date(0)]], [2, [], null, []], [3, ['b', 'NULL'], [[1, 2], [3, 4]], null]]) {
    show(await c.query('insert into posts values ($1, $2, $3, $4) returning *', row));
  }
  show(await c.query('select id from posts where id = any ($1) order by id', [[1, 3, 9]]));
  show(await c.query('select id from posts where id = any ($1::int[]) order by id', [[]]));
  show(await c.query('select id from posts where $1 = any (tags)', ['b']));
  show(await c.query('select tags[1], scores, cardinality(tags) from posts where tags @> $1', [['a']]));
  await failing(() => c.query('select id from posts where id = any ($1)', [['x']]));
  await c.query('drop table posts');

  step('an enum');
  // Its number is another one in each database.
  const plain = (r) => console.log(r.command, r.rowCount, JSON.stringify(r.rows), r.fields.map((f) => [f.name, f.dataTypeSize, f.dataTypeModifier, f.format].join(':')).join(' '));
  await c.query('drop table if exists days');
  await c.query('drop type if exists mood');
  await c.query("create type mood as enum ('sad', 'so so', 'happy')");
  await c.query("create table days (id int primary key, felt mood not null default 'so so', all_day mood[])");
  plain(await c.query('insert into days values ($1, $2, $3) returning *', [1, 'happy', ['sad', null, 'so so']]));
  const known = (await c.query("select typarray, (select json_agg(enumlabel order by enumsortorder) from pg_enum where enumtypid = t.oid) as labels from pg_type t where typname = 'mood'")).rows[0];
  console.log(JSON.stringify(known.labels));
  types.setTypeParser(known.typarray, types.getTypeParser(1009));
  plain(await c.query('insert into days (id, all_day) values ($1, $2) returning *', [2, []]));
  plain(await c.query('insert into days values ($1, $2, null) returning *', [3, 'sad']));
  plain(await c.query('select id, felt, all_day from days where felt >= $1 order by felt desc', ['so so']));
  plain(await c.query('select id from days where felt = any ($1) order by id', [['sad', 'happy']]));
  plain(await c.query('select felt, count(*)::int as n from days group by felt order by felt'));
  for (let i = 1; i < 4; i++) plain(await c.query({ name: 'days', text: 'select * from days where id = $1', values: [i] }));
  await failing(() => c.query('insert into days values ($1, $2)', [4, 'glad']));
  await c.query("alter type mood add value 'glad' after 'so so'");
  plain(await c.query({ name: 'more days', text: 'insert into days values ($1, $2) returning felt', values: [4, 'glad'] }));
  await failing(() => c.query('drop type mood'));
  await c.query('drop table days');
  await c.query('drop type mood');

  step('prepared by name');
  for (let i = 0; i < 6; i++) show(await c.query({ name: 'by id', text: 'select id, f from every where id = $1', values: [i % 3] }));
  await failing(() => c.query({ name: 'bad', text: 'select nope from every', values: [] }));
  show(await c.query({ name: 'bad', text: 'select 1 as x', values: [] }));

  step('mistakes');
  await failing(() => c.query('selec 1'));
  await failing(() => c.query('select * from nope where a = $1', [1]));
  await failing(() => c.query('insert into every (id) values ($1)', [1]));
  await failing(() => c.query('insert into every (id) values ($1)', ['x']));
  await failing(() => c.query('select $1::int / 0', [1]));
  await failing(() => c.query('select $1', []));
  await failing(() => c.query('select 1; select 2', [1]));
  show(await c.query('select count(*) from every'));
  const several = await c.query('select 1 as a; create table if not exists every (x int); select 2 as b');
  several.forEach(show);

  step('transactions');
  await c.query('create table people (id int primary key, name text not null, score int default 0)');
  await c.query('BEGIN');
  for (let i = 1; i <= 100; i++) await c.query('insert into people values ($1, $2)', [i, 'p' + i]);
  await c.query('SAVEPOINT s');
  await failing(() => c.query('insert into people values ($1, $2)', [1, 'again']));
  await failing(() => c.query('select 1'));
  await c.query('ROLLBACK TO s');
  show(await c.query('select count(*) from people'));
  await c.query('COMMIT');
  await c.query('BEGIN');
  show(await c.query('delete from people where id > $1', [50]));
  await c.query('ROLLBACK');

  step('a cursor');
  await c.query('BEGIN');
  const cursor = c.query(new Cursor('select id, name from people where id > $1 order by id', [90]));
  for (;;) {
    const part = await cursor.read(4);
    console.log(JSON.stringify(part));
    if (part.length < 4) break;
  }
  await cursor.close();
  const early = c.query(new Cursor('select id from people order by id'));
  console.log(JSON.stringify(await early.read(2)));
  await early.close();
  await c.query('COMMIT');

  step('a pool');
  const pool = new Pool({ ...config, max: 5 });
  await Promise.all(Array.from({ length: 60 }, async (_, i) => {
    const one = await pool.connect();
    try {
      await one.query('begin');
      await one.query('update people set score = score + 1 where id = $1', [1 + (i % 3)]);
      await one.query('commit');
    } finally {
      one.release();
    }
  }));
  show(await pool.query('select id, score from people where score > 0 order by id'));
  await pool.end();

  step('notifications');
  const heard = [];
  const enough = (n) => new Promise((resolve) => {
    const look = () => (heard.length >= n ? resolve() : setTimeout(look, 5));
    look();
  });
  c.on('notification', (msg) => heard.push([msg.channel, msg.payload, typeof msg.processId]));
  await c.query('LISTEN foo');
  await c.query("NOTIFY foo, 'bar!'");
  const other = new Client(config);
  await other.connect();
  await other.query('BEGIN');
  await other.query('SELECT pg_notify($1, $2)', ['foo', 'from another']);
  await other.query("NOTIFY nobody, 'x'");
  await other.query('COMMIT');
  await Promise.all(Array.from({ length: 50 }, (_, i) => other.query('SELECT pg_notify($1, $2)', ['foo', JSON.stringify({ i })])));
  await enough(52);
  console.log(JSON.stringify(heard));
  await c.query('UNLISTEN foo');
  await other.query("NOTIFY foo, 'too late'");
  await other.end();
  await c.query('SELECT 1');
  console.log(heard.length);

  await c.query('drop table people, every');
  await c.end();
  console.log('done');
}

main().catch((e) => {
  console.log('it failed:', e.code, e.message);
  process.exit(1);
});
