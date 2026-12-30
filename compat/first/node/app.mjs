import 'reflect-metadata'

const { PGHOST: host, PGPORT, PGUSER: user, PGPASSWORD: password, PGDATABASE: database } = process.env
const port = Number(PGPORT)

const told = async (library, step, run) => {
  try {
    console.log(`${library} | ${step} | ${JSON.stringify(await run()) ?? 'ok'}`)
  } catch (e) {
    console.log(`${library} | ${step} | fails: ${`${e.message ?? e}`.replace(/\s+/g, ' ').slice(0, 200)}`)
  }
}

const typeorm = async () => {
  const { DataSource, EntitySchema } = await import('typeorm')
  const Note = new EntitySchema({
    name: 'notes_typeorm',
    columns: { id: { type: 'int', primary: true, generated: true }, body: { type: 'varchar', length: 80, unique: true }, made: { type: 'timestamptz', createDate: true } },
  })
  const db = new DataSource({ type: 'postgres', host, port, username: user, password, database, entities: [Note] })
  await told('TypeORM', 'connect', async () => { await db.initialize() })
  await told('TypeORM', 'make a table', () => db.synchronize())
  await told('TypeORM', 'insert', async () => (await db.getRepository(Note).save({ body: 'one' })).id)
  await told('TypeORM', 'read', async () => (await db.getRepository(Note).find()).map((x) => [x.id, x.body, x.made.getFullYear() > 2000]))
  await told('TypeORM', 'list the tables', async () => {
    const t = await db.createQueryRunner().getTable('notes_typeorm')
    return [t.name, t.columns.map((c) => [c.name, c.type, c.isNullable, c.default]), (await db.driver.createSchemaBuilder().log()).upQueries.map((q) => q.query)]
  })
  await db.destroy()
}

const sequelize = async () => {
  const { Sequelize, DataTypes } = await import('sequelize')
  const db = new Sequelize(database, user, password, { host, port, dialect: 'postgres', logging: false })
  const Note = db.define('notes_sequelize', { body: { type: DataTypes.STRING(80), unique: true } }, { freezeTableName: true })
  await told('Sequelize', 'connect', () => db.authenticate())
  await told('Sequelize', 'make a table', async () => { await db.sync() })
  await told('Sequelize', 'insert', async () => (await Note.create({ body: 'one' })).id)
  await told('Sequelize', 'read', async () => (await Note.findAll()).map((x) => [x.id, x.body, x.createdAt.getFullYear() > 2000]))
  await told('Sequelize', 'change the table', async () => { await db.sync({ alter: true }) })
  await told('Sequelize', 'list the tables', async () => [(await db.getQueryInterface().showAllTables()).map((t) => t.tableName ?? t).filter((t) => t === 'notes_sequelize'), Object.entries(await db.getQueryInterface().describeTable('notes_sequelize')).sort((a, b) => a[0] < b[0] ? -1 : 1)])
  await db.close()
}

const knex = async () => {
  const { default: make } = await import('knex')
  const { Model } = await import('objection')
  const db = make({ client: 'pg', connection: { host, port, user, password, database } })
  await told('Knex', 'connect', async () => (await db.raw('select 1 as one')).rows)
  await told('Knex', 'make a table', () => db.schema.createTable('notes_knex', (t) => { t.increments(); t.string('body', 80).unique(); t.timestamps(true, true) }).then(() => null))
  await told('Knex', 'insert', () => db('notes_knex').insert({ body: 'one' }).returning('id'))
  await told('Knex', 'read', async () => (await db('notes_knex').select()).map((x) => [x.id, x.body, x.created_at.getFullYear() > 2000]))
  await told('Knex', 'list the tables', async () => [await db.schema.hasTable('notes_knex'), Object.entries(await db('notes_knex').columnInfo()).sort((a, b) => a[0] < b[0] ? -1 : 1)])
  await told('Knex', 'migrate', () => db.migrate.latest({ migrationSource: { getMigrations: async () => ['one'], getMigrationName: (x) => x, getMigration: async () => ({ up: (k) => k.schema.alterTable('notes_knex', (t) => { t.integer('stars').defaultTo(0) }), down: async () => {} }) } }).then((x) => x[1]))
  class Note extends Model { static tableName = 'notes_knex' }
  Note.knex(db)
  await told('Objection', 'insert', async () => (await Note.query().insert({ body: 'two' })).id)
  await told('Objection', 'read', async () => (await Note.query().where('stars', 0).orderBy('id')).map((x) => x.body))
  await db.destroy()
}

const mikro = async () => {
  const { MikroORM, EntitySchema } = await import('@mikro-orm/postgresql')
  const Note = new EntitySchema({ name: 'NotesMikro', properties: { id: { type: 'number', primary: true }, body: { type: 'string', unique: true } } })
  let db
  await told('MikroORM', 'connect', async () => {
    db = await MikroORM.init({ host, port, user, password, dbName: database, entities: [Note], allowGlobalContext: true, schemaGenerator: { ignoreSchema: ['information_schema'] } })
    await db.em.getConnection().execute('select 1')
  })
  await told('MikroORM', 'make a table', async () => { await (db.schema.create ?? db.schema.createSchema).call(db.schema) })
  await told('MikroORM', 'insert', async () => { const x = db.em.create(Note, { body: 'one' }); await db.em.persist(x).flush(); return x.id })
  await told('MikroORM', 'read', async () => (await db.em.fork().find(Note, {})).map((x) => [x.id, x.body]))
  await told('MikroORM', 'list the tables', async () => (await (db.schema.getUpdateSchemaSQL ?? db.schema.getUpdateSQL).call(db.schema, { safe: true })).split('\n').filter((x) => x.includes('mikro')))
  await db?.close()
}

for (const run of [typeorm, sequelize, knex, mikro]) await run().catch((e) => console.log(`${run.name} | all | fails: ${e.message}`))
process.exit(0)
