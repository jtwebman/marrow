export async function up(db) {
  await db.schema.alterTable('users').addColumn('bio', 'text').execute();
  await db.schema.createIndex('users_name').on('users').column('name').execute();
}

export async function down(db) {
  await db.schema.dropIndex('users_name').execute();
  await db.schema.alterTable('users').dropColumn('bio').execute();
}
