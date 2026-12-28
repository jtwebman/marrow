import { cpSync, rmSync } from 'node:fs';
import { main, step, tool } from './steps.mjs';

const prisma = (...args) => tool('npx', 'prisma', ...args);

/** The first migration alone. */
function first() {
  cpSync('migrations', '/tmp/first', { recursive: true });
  rmSync('/tmp/first/20260102000000_bio', { recursive: true });
  return '/tmp/first';
}

main({
  async schema() {
    process.env.MIGRATIONS = first();
    await step('prisma migrate deploy', () => prisma('migrate', 'deploy'));
    process.env.MIGRATIONS = 'migrations';
    await step('prisma migrate deploy, one more', () => prisma('migrate', 'deploy'));
    await step('prisma migrate deploy, nothing to do', () => prisma('migrate', 'deploy'));
    await step('prisma migrate status', () => prisma('migrate', 'status'));
    process.env.SCHEMA = 'schema2.prisma';
    await step('prisma migrate dev, nothing to do', () => prisma('migrate', 'dev'));
    await step('prisma db pull', () => prisma('db', 'pull', '--print'));
    await step('prisma db push, nothing to do', () => prisma('db', 'push'));
    await step('prisma migrate reset', () => prisma('migrate', 'reset', '--force'));
    process.env.SCHEMA = 'schema.prisma';
    await step('prisma db push, forced', () => prisma('db', 'push', '--force-reset'));
    process.env.SCHEMA = 'schema2.prisma';
    await step('prisma db push, a new column', () => prisma('db', 'push'));
  },
});
