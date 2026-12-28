import { cpSync, readFileSync, writeFileSync } from 'node:fs';
import pg from 'pg';
import { main, step, tool } from './steps.mjs';

const kit = (command, env = {}, ...more) => {
  Object.assign(process.env, env);
  return tool('npx', 'drizzle-kit', command, ...more);
};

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
  const c = new pg.Client();
  await c.connect();
  await c.query('drop schema if exists drizzle cascade; drop schema public cascade; create schema public');
  await c.end();
}

main({
  async schema() {
    await step('drizzle-kit generate', () => kit('generate'));
    await step('drizzle-kit migrate', () => kit('migrate', { OUT: upTo(1) }));
    await step('drizzle-kit migrate, one more', () => kit('migrate', { OUT: upTo(2) }));
    await step('drizzle-kit migrate, nothing to do', () => kit('migrate'));
    await step('drizzle-kit pull', () => kit('pull', { OUT: '/tmp/pulled' }));
    await step('drizzle-kit push, nothing to do', () => kit('push', { SCHEMA: './schema2.ts' }, '--force'));
    await emptied();
    await step('drizzle-kit push, into an empty database', () => kit('push', { SCHEMA: './schema.ts' }, '--force'));
    await step('drizzle-kit push, a new column', () => kit('push', { SCHEMA: './schema2.ts' }, '--force'));
  },
});
