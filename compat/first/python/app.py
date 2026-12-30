import asyncio
import os

HOST, PORT, USER, WORD, NAME = (os.environ[k] for k in ("PGHOST", "PGPORT", "PGUSER", "PGPASSWORD", "PGDATABASE"))
AT = f"{USER}:{WORD}@{HOST}:{PORT}/{NAME}"


def told(library, step, run):
    try:
        print(f"{library} | {step} | {run()}", flush=True)
    except Exception as e:
        print(f"{library} | {step} | fails: {' '.join(str(e).split())[:200]}", flush=True)


def sqlalchemy(library, driver):
    import sqlalchemy as sa
    meta = sa.MetaData()
    notes = sa.Table(f"notes_{driver}", meta, sa.Column("id", sa.Integer, primary_key=True), sa.Column("body", sa.String(80), unique=True), sa.Column("made", sa.DateTime(timezone=True), server_default=sa.func.now()))
    if driver == "asyncpg":
        from sqlalchemy.ext.asyncio import create_async_engine
        engine = create_async_engine(f"postgresql+asyncpg://{AT}")

        async def once(work):
            async with engine.begin() as c:
                answer = await c.run_sync(work)
            await engine.dispose()
            return answer

        def inside(work):
            return asyncio.run(once(work))
    else:
        engine = sa.create_engine(f"postgresql+{driver}://{AT}")

        def inside(work):
            with engine.begin() as c:
                return work(c)
    told(library, "connect", lambda: inside(lambda c: c.execute(sa.text("select 1")).scalar()))
    told(library, "make a table", lambda: inside(lambda c: meta.create_all(c)))
    told(library, "insert", lambda: inside(lambda c: c.execute(notes.insert().returning(notes.c.id), {"body": "one"}).scalar()))
    told(library, "read", lambda: inside(lambda c: [(r.id, r.body, r.made.year > 2000) for r in c.execute(sa.select(notes))]))

    def listed(c):
        look = sa.inspect(c)
        return sorted(t for t in look.get_table_names() if t == notes.name), [(x["name"], str(x["type"]), x["nullable"]) for x in look.get_columns(notes.name)], look.get_unique_constraints(notes.name)
    told(library, "list the tables", lambda: inside(listed))


def django():
    import django
    from django.conf import settings
    settings.configure(DATABASES={"default": {"ENGINE": "django.db.backends.postgresql", "HOST": HOST, "PORT": PORT, "USER": USER, "PASSWORD": WORD, "NAME": NAME}}, INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth"], USE_TZ=True)
    django.setup()
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection
    told("Django", "connect", lambda: connection.ensure_connection())
    told("Django", "make a table", lambda: call_command("migrate", verbosity=0))
    told("Django", "insert", lambda: User.objects.create(username="ann").pk)
    told("Django", "read", lambda: [(u.pk, u.username, u.date_joined.year > 2000) for u in User.objects.filter(username__startswith="a")])
    told("Django", "list the tables", lambda: sorted(t for t in connection.introspection.table_names() if t.startswith(("auth_", "django_"))))


def peewee():
    import peewee as p
    db = p.PostgresqlDatabase(NAME, host=HOST, port=int(PORT), user=USER, password=WORD)

    class Peewee(p.Model):
        body = p.CharField(unique=True)

        class Meta:
            database = db
            table_name = "notes_peewee"
    told("peewee", "connect", db.connect)
    told("peewee", "make a table", lambda: db.create_tables([Peewee]))
    told("peewee", "insert", lambda: Peewee.create(body="one").id)
    told("peewee", "read", lambda: [(x.id, x.body) for x in Peewee.select()])
    told("peewee", "list the tables", lambda: [t for t in db.get_tables() if t == "notes_peewee"] + [c.name for c in db.get_columns("notes_peewee")] + [i.columns for i in sorted(db.get_indexes("notes_peewee"), key=str)])


def pandas():
    import pandas
    import sqlalchemy as sa
    engine = sa.create_engine(f"postgresql+psycopg://{AT}")
    told("pandas", "make a table", lambda: pandas.DataFrame({"n": [1, 2], "x": [0.5, 1.5], "s": ["a", "b"]}).to_sql("notes_pandas", engine, index=False))
    told("pandas", "read", lambda: pandas.read_sql("select * from notes_pandas order by n", engine).to_dict("list"))


sqlalchemy("SQLAlchemy, psycopg", "psycopg")
sqlalchemy("SQLAlchemy, psycopg2", "psycopg2")
sqlalchemy("SQLAlchemy, asyncpg", "asyncpg")
django()
peewee()
pandas()
