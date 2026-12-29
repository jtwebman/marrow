import { cpSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { aliasedTable, and, arrayContains, asc, avg, between, count, desc, eq, exists, gt, gte, ilike, inArray, isNotNull, like, lt, max, or, sql, sum, TransactionRollbackError } from 'drizzle-orm';
import { union } from 'drizzle-orm/pg-core';
import postgres from 'postgres';
import * as schema from './schema.ts';
import { main, refused, show, step, tool } from './steps.mjs';

const { comments, posts, postTags, samples, tags, tickets, users } = schema;

/** Drizzle on node-postgres, or on postgres.js if DRIVER says so. */
async function open(max) {
  if (process.env.DRIVER === 'postgres-js') {
    const client = postgres(process.env.DATABASE_URL, { max, onnotice: () => {} });
    const { drizzle } = await import('drizzle-orm/postgres-js');
    return { db: drizzle(client, { schema }), close: () => client.end() };
  }
  const { default: pg } = await import('pg');
  const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max });
  const { drizzle } = await import('drizzle-orm/node-postgres');
  return { db: drizzle(pool, { schema }), close: () => pool.end() };
}

const kit = (command, env = {}, ...more) => {
  Object.assign(process.env, env);
  return tool('npx', 'drizzle-kit', command, ...more);
};

/**
 * What the tool makes of the tables that are there, line by line in order of the alphabet, and names in lists too: it reads
 * tables and the columns of keys without ORDER BY. The names of its files are made by chance.
 */
function pulled() {
  kit('pull', { OUT: '/tmp/pulled' });
  const inOrder = (line) => line.replace(/([({[])([^(){}[\]]*,[^(){}[\]]*)([)}\]])/g, (_, open, names, close) => open + names.split(',').map((n) => n.trim()).sort().join(', ') + close);
  for (const kind of ['.ts', '.sql'])
    for (const name of readdirSync('/tmp/pulled').filter((n) => n.endsWith(kind)).sort())
      readFileSync(`/tmp/pulled/${name}`, 'utf8').split('\n').map((l) => inOrder(l).trim()).filter((l) => l).sort().forEach((l) => show(l));
}

/** The migrations up to number `last` in a folder of their own. */
function upTo(last) {
  const to = `/tmp/drizzle${last}`;
  cpSync('drizzle', to, { recursive: true });
  const journal = JSON.parse(readFileSync(`${to}/meta/_journal.json`));
  journal.entries = journal.entries.slice(0, last);
  writeFileSync(`${to}/meta/_journal.json`, JSON.stringify(journal));
  return to;
}

async function emptied() {
  const { default: pg } = await import('pg');
  const c = new pg.Client();
  await c.connect();
  await c.query('drop schema if exists drizzle cascade; drop schema public cascade; create schema public');
  await c.end();
}

main({
  async migrate() {
    await step('migrate', () => kit('migrate', { OUT: upTo(1) }));
    await step('change a table', () => kit('migrate', { OUT: upTo(2) }));
  },

  async app() {
    const { db } = await open(5);
    await step('insert', async () => {
      const [user] = await db.insert(users).values({ email: 'eve@example.com', name: 'Eve' }).returning({ id: users.id, email: users.email, score: users.score });
      show(user);
      show(await db.insert(posts).values({ userId: user.id, title: 'From Eve', body: 'Hi' }).returning({ id: posts.id, title: posts.title, published: posts.published }));
      await db.delete(users).where(eq(users.id, user.id));
    });
    await step('insert many', async () => {
      const rows = [1, 2, 3].map((i) => ({ email: `many${i}@example.com`, name: `Many ${i}`, score: i }));
      show(await db.insert(users).values(rows).returning({ id: users.id, name: users.name }));
      await db.delete(users).where(like(users.email, 'many%'));
    });
    await step('read by id', async () => {
      show(await db.select().from(users).where(eq(users.id, 1001)));
      show((await db.query.users.findFirst({ where: eq(users.id, 9) })) ?? 'nobody');
    });
    await step('filter', async () => {
      const few = { id: posts.id, title: posts.title };
      show(await db.select(few).from(posts).where(and(eq(posts.published, true), gte(posts.views, 50), inArray(posts.userId, [1001, 1002]))).orderBy(asc(posts.id)));
      show(await db.select(few).from(posts).where(and(or(eq(posts.title, 'Draft'), between(posts.views, 1, 60)), isNotNull(posts.body))).orderBy(posts.id));
    });
    await step('search', async () => {
      show(await db.select({ title: posts.title }).from(posts).where(like(posts.title, '%world%')));
      show(await db.select({ title: posts.title }).from(posts).where(ilike(posts.title, 'hello%')).orderBy(posts.id));
    });
    await step('order and page', async () => {
      show(await db.select({ title: posts.title }).from(posts).orderBy(desc(posts.views), posts.id).limit(2).offset(1));
      show(await db.query.users.findMany({ columns: { name: true }, where: gt(users.id, 1000), orderBy: users.name, limit: 3 }));
    });
    await step('one to many', async () => {
      show(await db.select({ name: users.name, title: posts.title }).from(users).leftJoin(posts, eq(posts.userId, users.id)).where(gt(users.id, 1000)).orderBy(users.id, posts.id));
      const author = aliasedTable(users, 'author');
      show(await db.select().from(comments).innerJoin(author, eq(author.id, comments.userId)).orderBy(comments.id).limit(1));
    });
    await step('many to many', async () => {
      show(await db.select({ title: posts.title, tag: tags.name }).from(posts).innerJoin(postTags, eq(postTags.postId, posts.id)).innerJoin(tags, eq(tags.id, postTags.tagId)).orderBy(posts.id, tags.id));
    });
    await step('related rows as JSON', async () => {
      show(await db.query.users.findMany({ columns: { id: true, name: true }, where: gt(users.id, 1000), orderBy: users.id, with: { posts: { columns: { id: true, title: true }, orderBy: posts.id } } }));
      show(await db.query.posts.findMany({ columns: { title: true }, where: gt(posts.id, 1000), orderBy: posts.id, with: { user: { columns: { name: true } }, postTags: { orderBy: postTags.tagId, with: { tag: true } } } }));
    });
    await step('count', async () => {
      show(await db.select({ n: count(), views: sum(posts.views), mean: avg(posts.views), latest: max(posts.createdAt) }).from(posts).where(gt(posts.id, 1000)));
    });
    await step('count of a table', async () => show(await db.$count(tags)));
    await step('totals by group', async () => {
      const n = count(posts.id);
      show(await db.select({ name: users.name, posts: n, views: sql`coalesce(sum(${posts.views}), 0)` }).from(users).leftJoin(posts, eq(posts.userId, users.id)).where(gt(users.id, 1000)).groupBy(users.id, users.name).having(lt(n, 5)).orderBy(desc(n), users.name));
      show(await db.selectDistinct({ user: posts.userId }).from(posts).where(gt(posts.id, 1000)).orderBy(posts.userId));
    });
    await step('update', async () => {
      show(await db.update(users).set({ name: 'Ada L.', score: 31 }).where(eq(users.id, 1001)).returning({ id: users.id, name: users.name, score: users.score }));
      await db.update(posts).set({ views: sql`${posts.views} + 1` }).where(eq(posts.userId, 1002));
      show(await db.select({ views: posts.views }).from(posts).where(eq(posts.userId, 1002)).orderBy(posts.id));
    });
    await step('upsert', async () => {
      for (const score of [11, 12]) {
        show(await db.insert(users).values({ id: 2001, email: 'up@example.com', name: 'Up', score }).onConflictDoUpdate({ target: users.email, set: { score: sql`excluded.score` } }).returning({ id: users.id, score: users.score }));
      }
      show(await db.insert(tags).values({ id: 1001, name: 'news' }).onConflictDoNothing().returning());
    });
    await step('delete', async () => {
      await db.delete(comments).where(eq(comments.id, 1003));
      show(await db.delete(comments).where(eq(comments.id, 1002)).returning({ id: comments.id, body: comments.body }));
    });
    await step('delete with children', async () => {
      await db.insert(users).values({ id: 2002, email: 'gone@example.com', name: 'Gone' });
      await db.insert(posts).values({ id: 2002, userId: 2002, title: 'Gone too' });
      await db.delete(users).where(eq(users.id, 2002));
      show(await db.select({ id: posts.id }).from(posts).where(eq(posts.id, 2002)));
      await refused(() => db.insert(posts).values({ id: 2003, userId: 9999, title: 'Nobody' }));
    });
    await step('commit', async () => {
      await db.transaction(async (tx) => {
        await tx.insert(users).values({ id: 2101, email: 'tx@example.com', name: 'Tx' });
        await tx.update(users).set({ score: 5 }).where(eq(users.id, 2101));
      });
      await db.transaction((tx) => tx.update(users).set({ score: 6 }).where(eq(users.id, 2101)), { isolationLevel: 'repeatable read', accessMode: 'read write' });
      show(await db.select({ score: users.score }).from(users).where(eq(users.id, 2101)));
    });
    await step('roll back', async () => {
      try {
        await db.transaction(async (tx) => {
          await tx.update(users).set({ score: 99 }).where(eq(users.id, 1002));
          tx.rollback();
        });
      } catch (e) {
        show(e instanceof TransactionRollbackError);
      }
      show(await db.select({ score: users.score }).from(users).where(eq(users.id, 1002)));
    });
    await step('savepoint', async () => {
      await db.transaction(async (tx) => {
        await tx.update(users).set({ score: 41 }).where(eq(users.id, 1003));
        await refused(() => tx.transaction(async (sp) => {
          await sp.update(users).set({ score: 42 }).where(eq(users.id, 1003));
          await sp.insert(users).values({ id: 1001, email: 'x@example.com', name: 'X' });
        }));
      });
      show(await db.select({ score: users.score }).from(users).where(eq(users.id, 1003)));
    });
    await step('unique violation', () => refused(() => db.insert(users).values({ id: 2201, email: 'ada@example.com', name: 'Again' })));
    await step('dates', async () => {
      const at = new Date('2026-12-27T09:30:00.123Z');
      show(await db.insert(samples).values({ id: 1, day: '2026-12-27', at, wall: at }).returning({ day: samples.day, at: samples.at, wall: samples.wall }));
      show(await db.select({ id: samples.id }).from(samples).where(and(gt(samples.at, new Date('2026-12-01')), eq(samples.day, '2026-12-27'))));
      show(await db.select({ month: sql`date_trunc('month', ${samples.at})` }).from(samples).where(eq(samples.id, 1)));
    });
    await step('json', async () => {
      const doc = { theme: 'dark', langs: ['nb', 'en'], deep: { n: 1 } };
      show(await db.insert(samples).values({ id: 2, doc }).returning({ doc: samples.doc }));
      show(await db.select({ theme: sql`${samples.doc}->>'theme'` }).from(samples).where(sql`${samples.doc} @> ${JSON.stringify({ theme: 'dark' })}::jsonb`));
    });
    await step('arrays', async () => {
      show(await db.insert(samples).values({ id: 3, words: ['a', 'b "c"', 'd,e'], numbers: [1, 2, 3] }).returning({ words: samples.words, numbers: samples.numbers }));
      show(await db.select({ id: samples.id }).from(samples).where(arrayContains(samples.words, ['a'])));
    });
    await step('other types', async () => {
      show(await db.insert(samples).values({ id: 4, token: 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', price: '12.5', ratio: 0.1, big: 9007199254740993n, flag: true }).returning());
    });
    await step('enum', async () => {
      show(await db.insert(tickets).values({ id: 1, title: 'Broken', state: 'closed' }).returning());
      show(await db.select({ title: tickets.title }).from(tickets).where(eq(tickets.state, 'closed')));
      await refused(() => db.insert(tickets).values({ id: 2, title: 'Bad', state: 'nope' }));
    });
    await step('exists', async () => {
      const tagged = db.select().from(postTags).where(and(eq(postTags.postId, posts.id), eq(postTags.tagId, 1001)));
      show(await db.select({ title: posts.title }).from(posts).where(exists(tagged)).orderBy(posts.id));
      show(await db.select({ title: posts.title }).from(posts).where(inArray(posts.id, db.select({ id: postTags.postId }).from(postTags).where(eq(postTags.tagId, 1001)))).orderBy(posts.id));
    });
    await step('subqueries', async () => {
      const busy = db.$with('busy').as(db.select({ userId: posts.userId, views: posts.views }).from(posts).where(gt(posts.views, 60)));
      show(await db.with(busy).select({ name: users.name, views: busy.views }).from(busy).innerJoin(users, eq(users.id, busy.userId)).orderBy(busy.views));
      const p = db.select({ id: posts.id, views: posts.views }).from(posts).where(eq(posts.published, true)).as('p');
      show(await db.select({ id: p.id }).from(p).where(lt(p.views, 60)).orderBy(p.id));
      show(await union(db.select({ name: users.name }).from(users).where(eq(users.id, 1001)), db.select({ name: tags.name }).from(tags).where(eq(tags.id, 1003))).orderBy(sql`name`));
    });
    await step('prepared', async () => {
      const byId = db.select({ name: users.name }).from(users).where(eq(users.id, sql.placeholder('id'))).prepare('by_id');
      for (const id of [1002, 1003, 1002]) show(await byId.execute({ id }));
    });
    await step('pool', async () => {
      const many = await open(10);
      const found = await Promise.all(Array.from({ length: 100 }, (_, i) => many.db.select({ name: users.name, n: sql`${i}::int` }).from(users).where(eq(users.id, 1001 + (i % 4)))));
      show(found.reduce((all, [r]) => all + r.n, 0), new Set(found.map(([r]) => r.name)).size);
      await Promise.all(Array.from({ length: 30 }, () => many.db.transaction((tx) => tx.update(posts).set({ views: sql`${posts.views} + 1` }).where(eq(posts.id, 1005)))));
      show(await many.db.select({ views: posts.views }).from(posts).where(eq(posts.id, 1005)));
      await many.close();
    });
  },

  async tools() {
    await step('drizzle-kit push', () => kit('push', { SCHEMA: './schema2.ts' }, '--force'));
    await step('drizzle-kit pull', pulled);
  },

  async schema() {
    await step('drizzle-kit generate', () => kit('generate'));
    await step('drizzle-kit migrate', () => kit('migrate', { OUT: upTo(1) }));
    await step('drizzle-kit migrate, one more', () => kit('migrate', { OUT: upTo(2) }));
    await step('drizzle-kit migrate, nothing to do', () => kit('migrate'));
    await step('drizzle-kit pull', pulled);
    await step('drizzle-kit push, nothing to do', () => kit('push', { SCHEMA: './schema2.ts' }, '--force'));
    await emptied();
    await step('drizzle-kit push, into an empty database', () => kit('push', { SCHEMA: './schema.ts' }, '--force'));
    await step('drizzle-kit push, a new column', () => kit('push', { SCHEMA: './schema2.ts' }, '--force'));
  },
});
