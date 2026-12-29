import { promises as fs } from 'node:fs';
import path from 'node:path';
import { Kysely, PostgresDialect, sql } from 'kysely';
import { jsonArrayFrom, jsonObjectFrom } from 'kysely/helpers/postgres';
import { FileMigrationProvider, Migrator } from 'kysely/migration';
import pg from 'pg';
import { main, refused, show, step } from './steps.mjs';

const pool = (max) => new pg.Pool({ max });
const db = new Kysely({ dialect: new PostgresDialect({ pool: pool(5) }) });
const migrator = new Migrator({ db, provider: new FileMigrationProvider({ fs, path, migrationFolder: path.resolve('migrations') }) });

async function migrated(work) {
  const { error, results } = await work;
  if (error) throw error;
  show(results.map((r) => `${r.migrationName} ${r.direction} ${r.status}`));
}

main({
  async migrate() {
    await step('migrate', () => migrated(migrator.migrateTo('1_blog')));
    await step('change a table', () => migrated(migrator.migrateToLatest()));
  },

  async app() {
    await step('insert', async () => {
      const user = await db.insertInto('users').values({ email: 'eve@example.com', name: 'Eve' }).returning(['id', 'email', 'score']).executeTakeFirstOrThrow();
      show(user);
      show(await db.insertInto('posts').values({ user_id: user.id, title: 'From Eve', body: 'Hi' }).returning(['id', 'title', 'published']).executeTakeFirst());
      await db.deleteFrom('users').where('id', '=', user.id).execute();
    });
    await step('insert many', async () => {
      const rows = [1, 2, 3].map((i) => ({ email: `many${i}@example.com`, name: `Many ${i}`, score: i }));
      show(await db.insertInto('users').values(rows).returning(['id', 'name']).execute());
      show(await db.deleteFrom('users').where('email', 'like', 'many%').executeTakeFirst());
    });
    await step('read by id', async () => {
      show(await db.selectFrom('users').select(['id', 'email', 'name', 'score', 'created_at']).where('id', '=', 1001).executeTakeFirst());
      show((await db.selectFrom('users').selectAll().where('id', '=', 9).executeTakeFirst()) ?? 'nobody');
    });
    await step('filter', async () => {
      show(await db.selectFrom('posts').select(['id', 'title']).where('published', '=', true).where('views', '>=', 50).where('user_id', 'in', [1001, 1002]).orderBy('id').execute());
      show(await db.selectFrom('posts').select('id').where((eb) => eb.or([eb('title', '=', 'Draft'), eb.between('views', 1, 60)])).where('body', 'is not', null).orderBy('id').execute());
      show(await db.selectFrom('users').select('id').where('id', '=', (eb) => eb.fn.any(eb.val([1001, 1003]))).orderBy('id').execute());
    });
    await step('search', async () => {
      show(await db.selectFrom('posts').select('title').where('title', 'like', '%world%').orderBy('id').execute());
      show(await db.selectFrom('posts').select('title').where('title', 'ilike', 'hello%').orderBy('id').execute());
    });
    await step('order and page', async () => {
      show(await db.selectFrom('posts').select('title').orderBy('views', 'desc').orderBy('id').limit(2).offset(1).execute());
      show(await db.selectFrom('users').select('name').where('id', '>', 1000).orderBy('name', (o) => o.desc().nullsLast()).execute());
    });
    await step('one to many', async () => {
      show(await db.selectFrom('users as u').leftJoin('posts as p', 'p.user_id', 'u.id').select(['u.name', 'p.title']).where('u.id', '>', 1000).orderBy('u.id').orderBy('p.id').execute());
    });
    await step('related rows as JSON', async () => {
      show(await db.selectFrom('users as u').select(['u.id', 'u.name']).where('u.id', '>', 1000).orderBy('u.id')
        .select((eb) => jsonArrayFrom(eb.selectFrom('posts as p').select(['p.id', 'p.title']).whereRef('p.user_id', '=', 'u.id').orderBy('p.id')).as('posts')).execute());
      show(await db.selectFrom('posts as p').select('p.id').where('p.id', '>', 1000).orderBy('p.id')
        .select((eb) => jsonObjectFrom(eb.selectFrom('users as u').select(['u.id', 'u.name']).whereRef('u.id', '=', 'p.user_id')).as('author')).execute());
    });
    await step('many to many', async () => {
      show(await db.selectFrom('posts as p').innerJoin('post_tags as pt', 'pt.post_id', 'p.id').innerJoin('tags as t', 't.id', 'pt.tag_id').select(['p.title', 't.name']).orderBy('p.id').orderBy('t.id').execute());
    });
    await step('count', async () => {
      show(await db.selectFrom('posts').where('id', '>', 1000).select((eb) => [eb.fn.countAll().as('n'), eb.fn.sum('views').as('views'), eb.fn.avg('views').as('mean'), eb.fn.max('created_at').as('latest')]).executeTakeFirst());
    });
    await step('totals by group', async () => {
      show(await db.selectFrom('users as u').leftJoin('posts as p', 'p.user_id', 'u.id').where('u.id', '>', 1000).groupBy(['u.id', 'u.name'])
        .select((eb) => ['u.name', eb.fn.count('p.id').as('posts'), eb.fn.coalesce(eb.fn.sum('p.views'), sql`0`).as('views')])
        .having((eb) => eb.fn.count('p.id'), '<', 5).orderBy('posts', 'desc').orderBy('u.name').execute());
      show(await db.selectFrom('posts').select('user_id').distinct().where('id', '>', 1000).orderBy('user_id').execute());
    });
    await step('update', async () => {
      show(await db.updateTable('users').set({ name: 'Ada L.', score: 31 }).where('id', '=', 1001).returning(['id', 'name', 'score']).execute());
      show(await db.updateTable('posts').set((eb) => ({ views: eb('views', '+', 1) })).where('user_id', '=', 1002).executeTakeFirst());
    });
    await step('upsert', async () => {
      for (const score of [11, 12]) {
        show(await db.insertInto('users').values({ id: 2001, email: 'up@example.com', name: 'Up', score })
          .onConflict((oc) => oc.column('email').doUpdateSet((eb) => ({ score: eb.ref('excluded.score') }))).returning(['id', 'score']).execute());
      }
      show(await db.insertInto('tags').values({ id: 1001, name: 'news' }).onConflict((oc) => oc.doNothing()).executeTakeFirst());
    });
    await step('delete', async () => {
      show(await db.deleteFrom('comments').where('id', '=', 1003).executeTakeFirst());
      show(await db.deleteFrom('comments').where('id', '=', 1002).returning(['id', 'body']).execute());
    });
    await step('delete with children', async () => {
      await db.insertInto('users').values({ id: 2002, email: 'gone@example.com', name: 'Gone' }).execute();
      await db.insertInto('posts').values({ id: 2002, user_id: 2002, title: 'Gone too' }).execute();
      await db.deleteFrom('users').where('id', '=', 2002).execute();
      show(await db.selectFrom('posts').select('id').where('id', '=', 2002).execute());
      await refused(() => db.insertInto('posts').values({ id: 2003, user_id: 9999, title: 'Nobody' }).execute());
    });
    await step('commit', async () => {
      await db.transaction().execute(async (tx) => {
        await tx.insertInto('users').values({ id: 2101, email: 'tx@example.com', name: 'Tx' }).execute();
        await tx.updateTable('users').set({ score: 5 }).where('id', '=', 2101).execute();
      });
      await db.transaction().setIsolationLevel('repeatable read').execute((tx) => tx.updateTable('users').set({ score: 6 }).where('id', '=', 2101).execute());
      show(await db.selectFrom('users').select(['id', 'score']).where('id', '=', 2101).execute());
    });
    await step('roll back', async () => {
      await refused(() => db.transaction().execute(async (tx) => {
        await tx.updateTable('users').set({ score: 99 }).where('id', '=', 1002).execute();
        throw Object.assign(new Error('changed my mind'), { code: 'MINDS' });
      }));
      show(await db.selectFrom('users').select('score').where('id', '=', 1002).execute());
    });
    await step('savepoint', async () => {
      const tx = await db.startTransaction().execute();
      await tx.updateTable('users').set({ score: 41 }).where('id', '=', 1003).execute();
      const sp = await tx.savepoint('before').execute();
      await refused(() => sp.insertInto('users').values({ id: 1001, email: 'x@example.com', name: 'X' }).execute());
      await sp.rollbackToSavepoint('before').execute();
      await tx.commit().execute();
      show(await db.selectFrom('users').select('score').where('id', '=', 1003).execute());
    });
    await step('unique violation', () => refused(() => db.insertInto('users').values({ id: 2201, email: 'ada@example.com', name: 'Again' }).execute()));
    await step('dates', async () => {
      const at = new Date('2026-12-27T09:30:00.123Z');
      show(await db.insertInto('samples').values({ id: 1, day: '2026-12-27', at, wall: at }).returning(['day', 'at', 'wall']).execute());
      show(await db.selectFrom('samples').select('id').where('at', '>', new Date('2026-12-01')).where('day', '=', '2026-12-27').execute());
      show(await db.selectFrom('samples').select(sql`date_trunc('month', at)`.as('month')).where('id', '=', 1).execute());
      show(await db.selectFrom('posts').select('id').where('created_at', '<', sql`now() - interval '1 day'`).where('id', '>', 1000).orderBy('created_at', 'desc').limit(2).execute());
    });
    await step('json', async () => {
      const doc = { theme: 'dark', langs: ['nb', 'en'], deep: { n: 1 } };
      show(await db.insertInto('samples').values({ id: 2, doc: JSON.stringify(doc) }).returning('doc').execute());
      show(await db.selectFrom('samples').select((eb) => [eb.ref('doc', '->>').key('theme').as('theme'), eb.ref('doc', '->').key('langs').at(1).as('second')]).where('doc', '@>', JSON.stringify({ theme: 'dark' })).execute());
    });
    await step('arrays', async () => {
      show(await db.insertInto('samples').values({ id: 3, words: ['a', 'b "c"', 'd,e'], numbers: [1, 2, 3] }).returning(['words', 'numbers']).execute());
      show(await db.selectFrom('samples').select('id').where('words', '@>', sql`${['a']}::text[]`).where(sql`2`, '=', (eb) => eb.fn.any('numbers')).execute());
    });
    await step('other types', async () => {
      show(await db.insertInto('samples').values({ id: 4, token: 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', price: '12.5', ratio: 0.1, big: 9007199254740993n, flag: true }).returning(['token', 'price', 'ratio', 'big', 'flag']).execute());
    });
    await step('enum', async () => {
      show(await db.insertInto('tickets').values({ id: 1, title: 'Broken', state: 'closed' }).returning('state').execute());
      show(await db.selectFrom('tickets').select('title').where('state', '=', 'closed').execute());
      await refused(() => db.insertInto('tickets').values({ id: 2, title: 'Bad', state: 'nope' }).execute());
    });
    await step('exists', async () => {
      show(await db.selectFrom('posts').select('title').where('id', 'in', (eb) => eb.selectFrom('post_tags').select('post_id').where('tag_id', '=', 1001)).orderBy('id').execute());
      show(await db.selectFrom('posts as p').select('title').where((eb) => eb.exists(eb.selectFrom('post_tags as pt').select('pt.tag_id').whereRef('pt.post_id', '=', 'p.id').where('pt.tag_id', '=', 1001))).orderBy('id').execute());
    });
    await step('subqueries', async () => {
      show(await db.with('busy', (q) => q.selectFrom('posts').select(['user_id', 'views']).where('views', '>', 60)).selectFrom('busy').innerJoin('users', 'users.id', 'busy.user_id').select(['name', 'views']).orderBy('views').execute());
      show(await db.selectFrom((eb) => eb.selectFrom('posts').select(['id', 'views']).where('published', '=', true).as('p')).select('id').where('views', '<', 60).orderBy('id').execute());
      show(await db.selectFrom('users').select('name').where('id', '=', 1001).union((eb) => eb.selectFrom('tags').select('name').where('id', '=', 1003)).orderBy('name').execute());
    });
    await step('pool', async () => {
      const many = new Kysely({ dialect: new PostgresDialect({ pool: pool(10) }) });
      const found = await Promise.all(Array.from({ length: 100 }, (_, i) => many.selectFrom('users').select(['name', sql`${i}::int`.as('n')]).where('id', '=', 1001 + (i % 4)).executeTakeFirst()));
      show(found.reduce((all, r) => all + r.n, 0), new Set(found.map((r) => r.name)).size);
      await Promise.all(Array.from({ length: 30 }, () => many.transaction().execute((tx) => tx.updateTable('posts').set((eb) => ({ views: eb('views', '+', 1) })).where('id', '=', 1005).execute())));
      show(await many.selectFrom('posts').select('views').where('id', '=', 1005).execute());
      await many.destroy();
    });
    await step('look at the tables', async () => show((await db.introspection.getTables()).map((t) => [t.name, t.columns.length])));
  },

  async schema() {
    await step('migrate up to the first', () => migrated(migrator.migrateTo('1_blog')));
    await step('migrate to the latest', () => migrated(migrator.migrateToLatest()));
    await step('migrate again with nothing to do', () => migrated(migrator.migrateToLatest()));
    await step('list the migrations', () => migrator.getMigrations());
    // Marrow keeps large values elsewhere, so it has no pg_toast.
    await step('introspection.getSchemas', async () => show((await db.introspection.getSchemas()).map((s) => s.name).filter((n) => n !== 'pg_toast').sort()));
    await step('introspection.getTables', async () => show(await db.introspection.getTables()));
    await step('migrate down', () => migrated(migrator.migrateDown()));
  },
});
