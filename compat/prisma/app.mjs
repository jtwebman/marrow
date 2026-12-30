import { appendFileSync, cpSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { PrismaPg } from '@prisma/adapter-pg';
import { Prisma, PrismaClient } from './generated/client.ts';
import { code, main, show, showText, step, tool } from './steps.mjs';

const open = (max) => new PrismaClient({ adapter: new PrismaPg({ connectionString: process.env.DATABASE_URL, max }) });

/** Shows Prisma's own code, which its guide says to look for, and the SQLSTATE behind it. */
async function refused(work) {
  try {
    await work();
  } catch (e) {
    show('refused', e.code ?? e.constructor.name, code(e));
    return;
  }
  show('not refused');
}

const prisma = (...args) => tool('npx', 'prisma', ...args);

/** The first migration alone. */
function first() {
  cpSync('migrations', '/tmp/first', { recursive: true });
  rmSync('/tmp/first/20260102000000_bio', { recursive: true });
  return '/tmp/first';
}

/** `prisma migrate dev` as in the guide, with a second database that's there already for trying the migrations. */
async function withShadow() {
  process.env.SHADOW_DATABASE_URL = process.env.SECOND_URL;
  process.env.MIGRATIONS = '/tmp/mine';
  process.env.SCHEMA = '/tmp/mine.prisma';
  cpSync('migrations', '/tmp/mine', { recursive: true });
  cpSync('schema2.prisma', '/tmp/mine.prisma');
  const made = (name) => showText(readFileSync(`/tmp/mine/${readdirSync('/tmp/mine').find((d) => d.endsWith(`_${name}`))}/migration.sql`, 'utf8'));
  await step('prisma migrate dev with a shadow database, nothing to do', () => prisma('migrate', 'dev'));
  await step('prisma migrate dev with a shadow database, a new table', () => {
    appendFileSync('/tmp/mine.prisma', '\nmodel Extra {\n  id Int @id\n  note String @default("x")\n}\n');
    prisma('migrate', 'dev', '--name', 'extra');
    made('extra');
  });
  await step('prisma migrate diff with a shadow database', () => prisma('migrate', 'diff', '--from-migrations', '/tmp/mine', '--to-schema', '/tmp/mine.prisma', '--exit-code'));
  delete process.env.SHADOW_DATABASE_URL;
  process.env.MIGRATIONS = 'migrations';
}

main({
  async migrate() {
    process.env.MIGRATIONS = first();
    await step('migrate', () => prisma('migrate', 'deploy'));
    process.env.MIGRATIONS = 'migrations';
    await step('change a table', () => prisma('migrate', 'deploy'));
  },

  async app() {
    const db = open(5);
    const byId = { orderBy: { id: 'asc' } };
    const ours = { where: { id: { gt: 1000 } }, ...byId };
    await step('insert', async () => {
      const user = await db.user.create({ data: { email: 'eve@example.com', name: 'Eve' } });
      show(user.id, user.email, user.score);
      const post = await db.post.create({ data: { userId: user.id, title: 'From Eve', body: 'Hi' } });
      show(post.id, post.title, post.published);
      await db.post.delete({ where: { id: post.id } });
      await db.user.delete({ where: { id: user.id } });
    });
    await step('insert many', async () => {
      const data = [1, 2, 3].map((i) => ({ email: `many${i}@example.com`, name: `Many ${i}`, score: i }));
      show(await db.user.createMany({ data }));
      show(await db.user.deleteMany({ where: { email: { startsWith: 'many' } } }));
      show(await db.user.createManyAndReturn({ data, select: { id: true, name: true } }));
      await db.user.deleteMany({ where: { email: { startsWith: 'many' } } });
    });
    await step('read by id', async () => {
      show(await db.user.findUnique({ where: { id: 1001 } }));
      show(await db.user.findUnique({ where: { id: 9 } }));
      show(await Promise.all([1002, 1003].map((id) => db.user.findUnique({ where: { id }, select: { name: true } }))));
    });
    await step('filter', async () => {
      const select = { id: true, title: true };
      show(await db.post.findMany({ select, where: { published: true, views: { gte: 50 }, userId: { in: [1001, 1002] } }, ...byId }));
      show(await db.post.findMany({ select, where: { OR: [{ title: 'Draft' }, { views: { gte: 1, lte: 60 } }], NOT: { body: '' } }, ...byId }));
    });
    await step('search', async () => {
      const select = { title: true };
      show(await db.post.findMany({ select, where: { title: { contains: 'world' } }, ...byId }));
      show(await db.post.findMany({ select, where: { title: { startsWith: 'hello', mode: 'insensitive' } }, ...byId }));
      show(await db.post.findMany({ select, where: { body: { contains: '%' } }, ...byId }));
    });
    await step('order and page', async () => {
      const select = { title: true };
      show(await db.post.findMany({ select, orderBy: [{ views: 'desc' }, { id: 'asc' }], take: 2, skip: 1 }));
      show(await db.post.findMany({ select, orderBy: { id: 'asc' }, take: 2, skip: 1, cursor: { id: 1002 } }));
      show(await db.user.findMany({ select: { name: true }, where: { id: { gt: 1000 } }, orderBy: { name: 'asc' } }));
    });
    await step('one to many', async () => {
      show(await db.user.findMany({ ...ours, select: { name: true, posts: { select: { id: true, title: true }, ...byId } } }));
      show(await db.comment.findMany({ ...ours, include: { user: { select: { name: true } }, post: { select: { title: true } } } }));
    });
    await step('many to many', async () => {
      show(await db.post.findMany({ ...ours, select: { title: true, tags: { select: { tag: { select: { name: true } } }, orderBy: { tagId: 'asc' } } } }));
    });
    await step('exists', async () => {
      show(await db.post.findMany({ select: { title: true }, where: { tags: { some: { tag: { name: 'news' } } } }, ...byId }));
      show(await db.user.findMany({ select: { name: true }, where: { id: { gt: 1000 }, posts: { none: {} } }, ...byId }));
      show(await db.post.findMany({ select: { title: true }, where: { user: { name: 'Ben' } }, ...byId }));
    });
    await step('count', async () => {
      const where = { id: { gt: 1000 } };
      show(await db.post.count({ where }));
      show(await db.post.aggregate({ where, _count: true, _sum: { views: true }, _avg: { views: true }, _max: { createdAt: true } }));
    });
    await step('count related rows', async () => show(await db.user.findMany({ ...ours, select: { name: true, _count: { select: { posts: true } } } })));
    await step('totals by group', async () => {
      show(await db.post.groupBy({ by: ['userId'], where: { id: { gt: 1000 } }, _count: true, _sum: { views: true }, having: { views: { _sum: { lt: 1000 } } }, orderBy: { userId: 'asc' } }));
    });
    await step('distinct', async () => show(await db.post.findMany({ distinct: ['userId'], select: { userId: true }, where: { id: { gt: 1000 } }, orderBy: { userId: 'asc' } })));
    await step('update', async () => {
      show(await db.user.update({ where: { id: 1001 }, data: { name: 'Ada L.', score: 31 }, select: { id: true, name: true, score: true } }));
      show(await db.post.updateMany({ where: { userId: 1002 }, data: { views: { increment: 1 } } }));
      await refused(() => db.user.update({ where: { id: 9 }, data: { score: 1 } }));
    });
    await step('upsert', async () => {
      for (const score of [11, 12]) {
        const user = await db.user.upsert({ where: { email: 'up@example.com' }, create: { id: 2001, email: 'up@example.com', name: 'Up', score }, update: { score } });
        show(user.id, user.score);
      }
      show(await db.tag.createMany({ data: [{ id: 1001, name: 'news' }], skipDuplicates: true }));
    });
    await step('delete', async () => {
      show(await db.comment.delete({ where: { id: 1003 }, select: { id: true, body: true } }));
      show(await db.comment.deleteMany({ where: { id: 1002 } }));
      await refused(() => db.comment.delete({ where: { id: 9 } }));
    });
    await step('delete with children', async () => {
      await db.user.createMany({ data: { id: 2002, email: 'gone@example.com', name: 'Gone' } });
      await db.post.createMany({ data: { id: 2002, userId: 2002, title: 'Gone too' } });
      await db.user.deleteMany({ where: { id: 2002 } });
      show(await db.post.findMany({ select: { id: true }, where: { id: 2002 } }));
      await refused(() => db.post.create({ data: { id: 2003, userId: 9999, title: 'Nobody' } }));
    });
    await step('nested insert', async () => {
      const user = await db.user.create({
        data: { id: 2301, email: 'nest@example.com', name: 'Nest', posts: { create: { id: 2301, title: 'Nested', comments: { create: { id: 2301, userId: 1002, body: 'Deep' } } } } },
        include: { posts: { include: { comments: true } } },
      });
      show(user.posts[0].title, user.posts[0].comments[0].body);
      await db.user.deleteMany({ where: { id: 2301 } });
    });
    await step('commit', async () => {
      await db.$transaction([
        db.user.createMany({ data: { id: 2101, email: 'tx@example.com', name: 'Tx' } }),
        db.user.updateMany({ where: { id: 2101 }, data: { score: 5 } }),
      ]);
      await db.$transaction((tx) => tx.user.updateMany({ where: { id: 2101 }, data: { score: { increment: 1 } } }), { isolationLevel: Prisma.TransactionIsolationLevel.RepeatableRead });
      show((await db.user.findUnique({ where: { id: 2101 } })).score);
    });
    await step('roll back', async () => {
      await refused(() => db.$transaction(async (tx) => {
        await tx.user.updateMany({ where: { id: 1002 }, data: { score: 99 } });
        throw new RangeError('changed my mind');
      }));
      show((await db.user.findUnique({ where: { id: 1002 } })).score);
    });
    await step('unique violation', () => refused(() => db.user.create({ data: { id: 2201, email: 'ada@example.com', name: 'Again' } })));
    await step('dates', async () => {
      const at = new Date('2026-12-27T09:30:00.123Z');
      show(await db.sample.create({ data: { id: 1, day: new Date('2026-12-27'), at, wall: at }, select: { day: true, at: true, wall: true } }));
      show(await db.sample.findMany({ select: { id: true }, where: { at: { gt: new Date('2026-12-01') }, day: new Date('2026-12-27') } }));
    });
    await step('json', async () => {
      const doc = { theme: 'dark', langs: ['nb', 'en'], deep: { n: 1 } };
      show(await db.sample.create({ data: { id: 2, doc }, select: { doc: true } }));
      show(await db.sample.findMany({ select: { id: true }, where: { doc: { path: ['theme'], equals: 'dark' } } }));
      show(await db.sample.findMany({ select: { id: true }, where: { doc: { path: ['deep', 'n'], gte: 1 } } }));
    });
    await step('arrays', async () => {
      show(await db.sample.create({ data: { id: 3, words: ['a', 'b "c"', 'd,e'], numbers: [1, 2, 3] }, select: { words: true, numbers: true } }));
      show(await db.sample.findMany({ select: { id: true }, where: { words: { has: 'a' }, numbers: { hasSome: [2, 9] } } }));
      show(await db.sample.update({ where: { id: 3 }, data: { words: { push: 'f' } }, select: { words: true } }));
    });
    await step('other types', async () => {
      const row = { id: 4, token: 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', price: '12.5', ratio: 0.1, big: 9007199254740993n, flag: true };
      show(await db.sample.create({ data: row, select: { token: true, price: true, ratio: true, big: true, flag: true } }));
    });
    await step('enum', async () => {
      show(await db.ticket.create({ data: { id: 1, title: 'Broken', state: 'closed' } }));
      show(await db.ticket.findMany({ select: { title: true }, where: { state: 'closed' } }));
    });
    await step('raw SQL', async () => {
      show(await db.$queryRaw`select id, title from posts where user_id = ${1001} and views > ${60}`);
      show(await db.$executeRaw`update users set score = score + ${1} where id = ${1002}`);
      await refused(() => db.$queryRaw`select nope from posts`);
    });
    await step('pool', async () => {
      const many = open(10);
      const found = await Promise.all(Array.from({ length: 100 }, (_, i) => many.user.findFirst({ where: { id: 1001 + (i % 4) } })));
      show(new Set(found.map((r) => r.name)).size);
      await Promise.all(Array.from({ length: 10 }, () => many.$transaction((tx) => tx.post.updateMany({ where: { id: 1005 }, data: { views: { increment: 1 } } }))));
      show((await many.post.findUnique({ where: { id: 1005 } })).views);
      await many.$disconnect();
    });
  },

  async tools() {
    process.env.SCHEMA = 'schema2.prisma';
    await step('prisma migrate status', () => showText(prisma('migrate', 'status').replace(/127\.0\.0\.1:\d+/g, 'the server')));
    await step('prisma migrate dev', () => prisma('migrate', 'dev'));
    await step('prisma db push', () => {
      prisma('db', 'push');
      showText(prisma('db', 'pull', '--print'));
    });
    await step('prisma db pull', () => showText(prisma('db', 'pull', '--print')));
  },

  async schema() {
    process.env.MIGRATIONS = first();
    await step('prisma migrate deploy', () => prisma('migrate', 'deploy'));
    process.env.MIGRATIONS = 'migrations';
    await step('prisma migrate deploy, one more', () => prisma('migrate', 'deploy'));
    await step('prisma migrate deploy, nothing to do', () => prisma('migrate', 'deploy'));
    await step('prisma migrate status', () => showText(prisma('migrate', 'status').replace(/127\.0\.0\.1:\d+/g, 'the server')));
    process.env.SCHEMA = 'schema2.prisma';
    await step('prisma migrate dev, nothing to do', () => prisma('migrate', 'dev'));
    await withShadow();
    process.env.SCHEMA = 'schema2.prisma';
    await step('prisma db pull', () => showText(prisma('db', 'pull', '--print')));
    await step('prisma db push, nothing to do', () => prisma('db', 'push'));
    await step('prisma migrate reset', () => prisma('migrate', 'reset', '--force'));
    process.env.SCHEMA = 'schema.prisma';
    await step('prisma db push, forced', () => prisma('db', 'push', '--force-reset'));
    process.env.SCHEMA = 'schema2.prisma';
    await step('prisma db push, a new column', () => {
      prisma('db', 'push');
      showText(prisma('db', 'pull', '--print'));
    });
  },
});
