using System.Data;
using System.Data.Common;
using System.Text.Json;
using Npgsql;
using NpgsqlTypes;
using static Steps;

static class Queries
{
    static async Task All(NpgsqlConnection c, string sql, params object?[] values)
    {
        await using var ask = new NpgsqlCommand(sql, c);
        foreach (var v in values)
            ask.Parameters.Add(v as NpgsqlParameter ?? new NpgsqlParameter { Value = v ?? DBNull.Value });
        await using var r = await ask.ExecuteReaderAsync();
        var n = 0;
        for (; await r.ReadAsync(); n++)
        {
            var row = new object[r.FieldCount];
            r.GetValues(row);
            Show([.. row.Select(x => x is DBNull ? null : x is byte[] b ? "\\x" + Convert.ToHexString(b) : x)]);
        }
        if (n == 0) Show("no rows");
    }

    static async Task<int> Do(NpgsqlConnection c, string sql)
    {
        await using var ask = new NpgsqlCommand(sql, c);
        return await ask.ExecuteNonQueryAsync();
    }

    /// `loads` is false for Npgsql's own option for servers without its system tables. Then it knows only its own types.
    public static NpgsqlDataSource Source(NpgsqlConnectionStringBuilder where, bool loads)
    {
        var made = new NpgsqlDataSourceBuilder(where.ConnectionString);
        if (!loads) made.ConfigureTypeLoading(x => x.EnableTypeLoading(false));
        return made.Build();
    }

    // Each step opens a connection, which comes from the pool.
    public static Task On(NpgsqlDataSource source, string name, Func<NpgsqlConnection, Task> work) => Step(name, async () =>
    {
        await using var c = await source.OpenConnectionAsync();
        await work(c);
    });

    public static async Task Run(NpgsqlDataSource source, NpgsqlConnectionStringBuilder where, bool loads)
    {
        var at = new DateTime(2026, 12, 27, 9, 30, 0, DateTimeKind.Utc).AddTicks(1234560);
        var id = Guid.Parse("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11");

        await On(source, "read by id", async c =>
        {
            await All(c, "select id, email, name, score, created_at from users where id = $1", 1001);
            await All(c, "select id from users where id = $1", 9);
        });
        await On(source, "numbers", c => All(c, "select $1, $2, $3, $4, $5, $6, $7", true, short.MinValue, int.MaxValue, long.MinValue, 1.5f, 0.1, -1234567890123456.125m));
        await On(source, "text and bytes", async c =>
        {
            await All(c, "select $1, $2::varchar(5), $3::char(4), $4::name, $5", "caf\u00e9 \U0001f600", "abcde", "ab", "me", new byte[] { 0, 255, 92 });
            await All(c, "select $1, $2::\"char\", $3", id, new NpgsqlParameter { Value = 'r', NpgsqlDbType = NpgsqlDbType.InternalChar }, new NpgsqlParameter { Value = 4294967295u, NpgsqlDbType = NpgsqlDbType.Oid });
        });
        await On(source, "dates", async c =>
        {
            await All(c, "insert into samples (id, day, at, wall) values (1, $1, $2, $3) returning day, at, wall", new DateOnly(2026, 12, 27), at, DateTime.SpecifyKind(at, DateTimeKind.Unspecified));
            await All(c, "select $1, $2::text", new TimeOnly(9, 30, 0, 5), new TimeSpan(1, 2, 3, 4));
            await All(c, "select date_trunc('month', at), extract(year from at)::int, (at at time zone 'Europe/Oslo')::text from samples where at > $1 and day = $2", at.AddHours(-1), new DateOnly(2026, 12, 27));
        });
        await On(source, "json", async c =>
        {
            await All(c, "insert into samples (id, doc) values (2, $1) returning doc", new NpgsqlParameter { Value = """{"theme": "dark", "deep": {"n": 1}}""", NpgsqlDbType = NpgsqlDbType.Jsonb });
            await All(c, "select doc->>'theme', doc#>>'{deep,n}' from samples where doc @> $1", new NpgsqlParameter { Value = """{"theme": "dark"}""", NpgsqlDbType = NpgsqlDbType.Jsonb });
            await All(c, "select $1", new NpgsqlParameter { Value = "[1, null]", NpgsqlDbType = NpgsqlDbType.Json });
        });
        await On(source, "arrays", async c =>
        {
            await All(c, "insert into samples (id, words, numbers) values (3, $1, $2) returning words, numbers", new[] { "a", "b \"c\"", "d,e" }, new List<int> { 1, 2, 3 });
            await All(c, "select id from samples where words @> $1 and $2 = any(numbers) and id = any($3)", new[] { "a" }, 2, new[] { 1, 3 });
            await All(c, "select $1, $2, $3", new[] { id }, new[] { at }, Array.Empty<bool>());
        });
        await On(source, "nulls", c => All(c, "select $1::int, $2::text, $3", null, null, new NpgsqlParameter<string?> { TypedValue = null }));
        await On(source, "parameters by name", async c =>
        {
            await using var ask = new NpgsqlCommand("select name, @x + 1 from users where id = @id and score >= @x", c);
            ask.Parameters.AddWithValue("id", 1001);
            ask.Parameters.AddWithValue("x", 5);
            await using var r = await ask.ExecuteReaderAsync();
            await r.ReadAsync();
            Show(r.GetString(0), r.GetInt32(1));
        });
        await On(source, "prepared", async c =>
        {
            await using var ask = new NpgsqlCommand("select name from users where id = $1", c) { Parameters = { new NpgsqlParameter<int> { TypedValue = 0 } } };
            await ask.PrepareAsync();
            var names = new List<string?>();
            for (var i = 0; i < 6; i++)
            {
                ((NpgsqlParameter<int>)ask.Parameters[0]).TypedValue = 1001 + i % 4;
                names.Add((string?)await ask.ExecuteScalarAsync());
            }
            Show(names, ask.IsPrepared);
            await ask.UnprepareAsync();
        });
        await On(source, "batch", async c =>
        {
            await using var many = new NpgsqlBatch(c)
            {
                BatchCommands =
                {
                    new("insert into tags (id, name) values ($1, $2)") { Parameters = { new() { Value = 3000 }, new() { Value = "one" } } },
                    new("select count(*) from tags where id >= 3000"),
                    new("delete from tags where id >= 3000"),
                },
            };
            await using (var r = await many.ExecuteReaderAsync())
                do
                {
                    while (await r.ReadAsync()) Show(r.GetInt64(0));
                } while (await r.NextResultAsync());
            Show(many.BatchCommands.Cast<NpgsqlBatchCommand>().Select(x => x.RecordsAffected));
        });
        await On(source, "a mistake in a batch", async c =>
        {
            await using (var many = new NpgsqlBatch(c) { BatchCommands = { new("insert into tags (id, name) values (3100, 'x')"), new("insert into tags (id, name) values (3100, 'y')"), new("insert into tags (id, name) values (3101, 'z')") } })
                await Refused(() => many.ExecuteNonQueryAsync());
            await All(c, "select count(*) from tags where id >= 3100");
        });
        await On(source, "several statements", async c => Show(await Do(c, "create table more (a int primary key); insert into more values (1), (2); drop table more")));
        await On(source, "transactions", async c =>
        {
            await using (var tx = await c.BeginTransactionAsync())
            {
                await Do(c, "update users set score = 41 where id = 1003");
                await tx.SaveAsync("before");
                await Refused(() => Do(c, "insert into users (id, email, name) values (1001, 'x@example.com', 'X')"));
                await Refused(() => Do(c, "select 1"));
                await tx.RollbackAsync("before");
                await tx.CommitAsync();
            }
            await using (var _ = await c.BeginTransactionAsync())
                await Do(c, "update users set score = 99 where id = 1002");
            await All(c, "select id, score from users where id in (1002, 1003) order by id");
        });
        foreach (var level in new[] { IsolationLevel.ReadCommitted, IsolationLevel.RepeatableRead, IsolationLevel.Serializable })
            await On(source, $"isolation {level}", async c =>
            {
                await using var tx = await c.BeginTransactionAsync(level);
                await All(c, "select current_setting('transaction_isolation')");
                await tx.CommitAsync();
            });
        await On(source, "the parts of an error", async c =>
        {
            foreach (var sql in new[] { "insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')", "insert into users (id, email) values (1, 'x')", "selec 1", "select * from nope", "select nope from users", "select 1 / 0" })
                try { await Do(c, sql); }
                catch (PostgresException e) { Show(e.SqlState, e.Severity, e.InvariantSeverity, e.SchemaName, e.TableName, e.ColumnName, e.ConstraintName, e.Position); }
        });
        await On(source, "notices", async c =>
        {
            void Heard(object _, NpgsqlNoticeEventArgs e) => Show(e.Notice.SqlState, e.Notice.Severity);
            c.Notice += Heard;
            await Do(c, "drop table if exists nope");
            c.Notice -= Heard;
        });
        await On(source, "copy in and out", async c =>
        {
            await using (var into = await c.BeginBinaryImportAsync("copy samples (id, at, words, price, doc) from stdin (format binary)"))
            {
                for (var i = 0; i < 1000; i++)
                    await into.WriteRowAsync(default, 4000 + i, at, new[] { "a\tb" }, 1.25m, DBNull.Value);
                Show(await into.CompleteAsync());
            }
            await using (var text = await c.BeginTextImportAsync("copy tags (id, name) from stdin"))
                await text.WriteAsync("4000\tone\n4001\t\\N\\\\\n".Replace("\\N\\\\", "two"));
            await using (var from = await c.BeginBinaryExportAsync("copy (select id, words, price from samples where id in (4000, 4001) order by id) to stdout (format binary)"))
                while (await from.StartRowAsync() != -1)
                    Show(await from.ReadAsync<int>(), await from.ReadAsync<string[]>(), await from.ReadAsync<decimal>());
            using (var from = await c.BeginTextExportAsync("copy (select * from tags where id >= 4000 order by id) to stdout (format csv, header)"))
                Show(await from.ReadToEndAsync());
            // Left without CompleteAsync, so nothing of it stays.
            await using (var into = await c.BeginBinaryImportAsync("copy tags (id, name) from stdin (format binary)"))
                await into.WriteRowAsync(default, 5000, "gone");
            await All(c, "select count(*) from tags where id = 5000");
            await Do(c, "delete from tags where id >= 4000; delete from samples where id >= 4000");
        });
        await On(source, "a large answer, read a piece at a time", async c =>
        {
            await using var ask = new NpgsqlCommand("select a.id, repeat('x', 100000) from users a cross join posts b where a.id > 1000", c);
            await using var r = await ask.ExecuteReaderAsync(CommandBehavior.SequentialAccess);
            var (n, size) = (0, 0);
            var piece = new char[8000];
            for (; await r.ReadAsync(); n++)
            {
                using var text = await r.GetTextReaderAsync(1);
                for (int got; (got = await text.ReadAsync(piece)) > 0;) size += got;
            }
            Show(n, size);
        });
        await On(source, "cancel by a token", async c =>
        {
            using var soon = new CancellationTokenSource(300);
            await using var ask = new NpgsqlCommand("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n", c);
            try { await ask.ExecuteNonQueryAsync(soon.Token); Show("not cancelled"); }
            catch (OperationCanceledException e) { Show("cancelled", Code(e.InnerException!)); }
            await All(c, "select 'still here'");
        });
        await On(source, "cancel by a time limit", async c =>
        {
            await using (var ask = new NpgsqlCommand("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n", c) { CommandTimeout = 1 })
                await Refused(() => ask.ExecuteNonQueryAsync());
            await All(c, "select 'still here'");
        });
        await On(source, "listen", async c =>
        {
            void Heard(object _, NpgsqlNotificationEventArgs e) => Show(e.Channel, e.Payload);
            c.Notification += Heard;
            await Do(c, "listen news");
            await Do(c, "notify news, 'hello'");
            await c.WaitAsync(TimeSpan.FromSeconds(3));
            c.Notification -= Heard;
        });
        await On(source, "pool", async c =>
        {
            await Task.WhenAll(Enumerable.Range(0, 130).Select(async i =>
            {
                await using var one = await source.OpenConnectionAsync();
                if (i < 100)
                {
                    await using var ask = new NpgsqlCommand("select name from users where id = $1", one) { Parameters = { new() { Value = 1001 + i % 4 } } };
                    await ask.ExecuteScalarAsync();
                    return;
                }
                await using var tx = await one.BeginTransactionAsync();
                await Do(one, "update posts set views = views + 1 where id = 1005");
                await tx.CommitAsync();
            }));
            await All(c, "select views from posts where id = 1005");
        });
        await Step("after the server closed a connection", async () =>
        {
            await using var few = Source(new NpgsqlConnectionStringBuilder(where.ConnectionString) { MaxPoolSize = 1 }, loads);
            await using (var one = await few.OpenConnectionAsync())
                await Do(one, "set idle_session_timeout to 100");
            await Task.Delay(500);
            // The first to use it may find out.
            try { await using var two = await few.OpenConnectionAsync(); await Do(two, "select 1"); }
            catch (NpgsqlException) { }
            await using var three = await few.OpenConnectionAsync();
            await All(three, "select count(*) from users where id between 1001 and 1004");
        });
        // The pool sends `DISCARD ALL` or its parts before the next user gets a connection.
        await On(source, "a connection from the pool is clean", async c =>
        {
            await using var few = Source(new NpgsqlConnectionStringBuilder(where.ConnectionString) { MaxPoolSize = 1 }, loads);
            await using (var one = await few.OpenConnectionAsync())
                await Do(one, "set statement_timeout to 5000");
            await using (var two = await few.OpenConnectionAsync())
                await All(two, "select current_setting('statement_timeout')");
        });
    }
}
