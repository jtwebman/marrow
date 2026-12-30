import { defineConfig } from 'prisma/config';

export default defineConfig({
  schema: process.env.SCHEMA ?? 'schema.prisma',
  migrations: { path: process.env.MIGRATIONS ?? 'migrations' },
  datasource: { url: process.env.DATABASE_URL ?? 'postgres://nobody@localhost/none', shadowDatabaseUrl: process.env.SHADOW_DATABASE_URL },
});
