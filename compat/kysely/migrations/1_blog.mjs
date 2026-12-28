import { sql } from 'kysely';

const id = (c) => c.primaryKey().generatedByDefaultAsIdentity();
const now = (c) => c.notNull().defaultTo(sql`now()`);
const on = (where) => (c) => c.notNull().references(where).onDelete('cascade');

export async function up(db) {
  await db.schema.createType('ticket_state').asEnum(['open', 'closed']).execute();
  await db.schema
    .createTable('users')
    .addColumn('id', 'integer', id)
    .addColumn('email', 'varchar(200)', (c) => c.notNull().unique())
    .addColumn('name', 'text', (c) => c.notNull())
    .addColumn('score', 'integer', (c) => c.notNull().defaultTo(0))
    .addColumn('created_at', 'timestamptz', now)
    .execute();
  await db.schema
    .createTable('posts')
    .addColumn('id', 'integer', id)
    .addColumn('user_id', 'integer', on('users.id'))
    .addColumn('title', 'text', (c) => c.notNull())
    .addColumn('body', 'text', (c) => c.notNull().defaultTo(''))
    .addColumn('views', 'integer', (c) => c.notNull().defaultTo(0))
    .addColumn('published', 'boolean', (c) => c.notNull().defaultTo(false))
    .addColumn('created_at', 'timestamptz', now)
    .execute();
  await db.schema.createIndex('posts_user_id').on('posts').column('user_id').execute();
  await db.schema.createTable('tags').addColumn('id', 'integer', id).addColumn('name', 'text', (c) => c.notNull().unique()).execute();
  await db.schema
    .createTable('post_tags')
    .addColumn('post_id', 'integer', on('posts.id'))
    .addColumn('tag_id', 'integer', on('tags.id'))
    .addPrimaryKeyConstraint('post_tags_pkey', ['post_id', 'tag_id'])
    .execute();
  await db.schema
    .createTable('comments')
    .addColumn('id', 'integer', id)
    .addColumn('post_id', 'integer', on('posts.id'))
    .addColumn('user_id', 'integer', (c) => c.notNull().references('users.id'))
    .addColumn('body', 'text', (c) => c.notNull())
    .addColumn('created_at', 'timestamptz', now)
    .execute();
  await db.schema
    .createTable('samples')
    .addColumn('id', 'integer', (c) => c.primaryKey())
    .addColumn('token', 'uuid')
    .addColumn('day', 'date')
    .addColumn('at', 'timestamptz')
    .addColumn('wall', 'timestamp')
    .addColumn('price', 'numeric(10, 2)')
    .addColumn('ratio', 'double precision')
    .addColumn('big', 'bigint')
    .addColumn('flag', 'boolean')
    .addColumn('doc', 'jsonb')
    .addColumn('words', sql`text[]`)
    .addColumn('numbers', sql`integer[]`)
    .execute();
  await db.schema
    .createTable('tickets')
    .addColumn('id', 'integer', (c) => c.primaryKey())
    .addColumn('title', 'text', (c) => c.notNull())
    .addColumn('state', sql`ticket_state`, (c) => c.notNull().defaultTo('open'))
    .execute();
}

export async function down(db) {
  for (const t of ['tickets', 'samples', 'comments', 'post_tags', 'tags', 'posts', 'users']) await db.schema.dropTable(t).execute();
  await db.schema.dropType('ticket_state').execute();
}
