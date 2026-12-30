Logger.configure(level: :none)
env = &System.fetch_env!/1
options = [hostname: env.("PGHOST"), port: String.to_integer(env.("PGPORT")), username: env.("PGUSER"), password: env.("PGPASSWORD"), database: env.("PGDATABASE")]

told = fn library, step, run ->
  said =
    try do
      inspect(run.(), limit: :infinity, printable_limit: :infinity)
    rescue
      e -> "fails: " <> (Exception.message(e) |> String.split() |> Enum.join(" ") |> String.slice(0, 300))
    catch
      _, e -> "fails: " <> (inspect(e) |> String.slice(0, 300))
    end

  IO.puts("#{library} | #{step} | #{said}")
end

lib = "Postgrex"
{:ok, db} = Postgrex.start_link(options)
told.(lib, "connect", fn -> Postgrex.query!(db, "select 1", []).rows end)
told.(lib, "make a table", fn -> Postgrex.query!(db, "create table notes_postgrex (id serial primary key, body varchar(80) unique, span interval, made timestamptz default now())", []).command end)
told.(lib, "insert", fn -> Postgrex.query!(db, "insert into notes_postgrex (body, span) values ($1, $2) returning id", ["one", %Postgrex.Interval{days: 1, secs: 5}]).rows end)
told.(lib, "read", fn -> Postgrex.query!(db, "select id, body, span, made > '2000-01-01' from notes_postgrex where body = $1", ["one"]).rows end)
told.(lib, "list the tables", fn -> Postgrex.query!(db, "select table_name from information_schema.tables where table_name = 'notes_postgrex'", []).rows end)

defmodule Repo do
  use Ecto.Repo, otp_app: :app, adapter: Ecto.Adapters.Postgres
end

defmodule Note do
  use Ecto.Schema

  schema "notes_ecto" do
    field :body, :string
    timestamps()
  end
end

defmodule MakeNotes do
  use Ecto.Migration

  def change do
    create table(:notes_ecto) do
      add :body, :string, size: 80
      timestamps()
    end

    create unique_index(:notes_ecto, [:body])
  end
end

import Ecto.Query
lib = "Ecto"
told.(lib, "connect", fn -> {:ok, _} = Repo.start_link(options); Repo.query!("select 1").rows end)
told.(lib, "make a table", fn -> Ecto.Migrator.run(Repo, [{1, MakeNotes}], :up, all: true, log: false) end)
told.(lib, "insert", fn -> Repo.insert!(struct(Note, body: "one")).id end)
told.(lib, "read", fn -> Repo.all(from n in Note, where: like(n.body, "o%"), select: {n.id, n.body}) end)
told.(lib, "list the tables", fn -> Ecto.Migrator.migrations(Repo, [{1, MakeNotes}]) end)
