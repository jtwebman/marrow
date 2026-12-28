import { promises as fs } from 'node:fs';
import path from 'node:path';
import { Kysely, PostgresDialect } from 'kysely';
import { FileMigrationProvider, Migrator } from 'kysely/migration';
import pg from 'pg';
import { main, show, step } from './steps.mjs';

const pool = (max) => new pg.Pool({ max });
const db = new Kysely({ dialect: new PostgresDialect({ pool: pool(5) }) });
const migrator = new Migrator({ db, provider: new FileMigrationProvider({ fs, path, migrationFolder: path.resolve('migrations') }) });

async function migrated(work) {
  const { error, results } = await work;
  if (error) throw error;
  show(results.map((r) => `${r.migrationName} ${r.direction} ${r.status}`));
}

main({
  async schema() {
    await step('migrate up to the first', () => migrated(migrator.migrateTo('1_blog')));
    await step('migrate to the latest', () => migrated(migrator.migrateToLatest()));
    await step('migrate again with nothing to do', () => migrated(migrator.migrateToLatest()));
    await step('list the migrations', () => migrator.getMigrations());
    await step('introspection.getSchemas', () => db.introspection.getSchemas());
    await step('introspection.getTables', async () => show(await db.introspection.getTables()));
    await step('migrate down', () => migrated(migrator.migrateDown()));
  },
});
