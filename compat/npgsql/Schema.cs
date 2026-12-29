using System.Data;
using Npgsql;
using static Steps;

enum TicketState { Open, Closed }

static class Schema
{
    // What Npgsql asks when it connects, for GetSchema and for the columns of an answer.
    public static async Task Ask(string where)
    {
        await using var source = NpgsqlDataSource.Create(where);
        await Step("connect", async () =>
        {
            foreach (var file in new[] { "tables.sql", "own-types.sql" })
            {
                await using var made = source.CreateCommand(await File.ReadAllTextAsync(Path.Combine(AppContext.BaseDirectory, file)));
                await made.ExecuteNonQueryAsync();
            }
        });
        var builder = new NpgsqlDataSourceBuilder(where);
        builder.MapEnum<TicketState>("ticket_state");
        await using var known = builder.Build();
        await using var c = await known.OpenConnectionAsync();
        await Step("an enum", async () =>
        {
            await using var ask = new NpgsqlCommand("select state from owned where state = $1", c) { Parameters = { new() { Value = TicketState.Closed } } };
            Show(((TicketState)(await ask.ExecuteScalarAsync())!).ToString());
        });
        await Step("the columns of an answer", async () =>
        {
            await using var ask = new NpgsqlCommand("select id, email, score, score + 1 as more from users", c);
            await using var r = await ask.ExecuteReaderAsync(CommandBehavior.KeyInfo);
            foreach (var column in await r.GetColumnSchemaAsync())
                Show(column.ColumnName, column.DataTypeName, column.AllowDBNull, column.IsKey, column.BaseTableName);
        });
        await Step("an update made from a query", () =>
        {
            using var made = new NpgsqlCommandBuilder(new NpgsqlDataAdapter("select id, name from users", c));
            Show(made.GetUpdateCommand().CommandText);
            return Task.CompletedTask;
        });
        foreach (DataRow row in c.GetSchema().Rows)
        {
            var name = (string)row[0];
            await Step($"GetSchema {name}", () =>
            {
                Show(string.Join(", ", c.GetSchema(name).Columns.Cast<DataColumn>().Select(x => x.ColumnName)));
                return Task.CompletedTask;
            });
        }
        await Step("composite types and ranges", async () =>
        {
            await using var made = new NpgsqlCommand(await File.ReadAllTextAsync(Path.Combine(AppContext.BaseDirectory, "own-shapes.sql")), c);
            await made.ExecuteNonQueryAsync();
            await c.ReloadTypesAsync();
            await using var ask = new NpgsqlCommand("select home, length from shaped", c);
            await using var r = await ask.ExecuteReaderAsync();
            Show(r.GetDataTypeName(0), r.GetDataTypeName(1));
        });
        await Step("GetSchema for one table", async () =>
        {
            foreach (var (name, limits) in new (string, string?[])[] { ("Tables", [null, "public", "posts"]), ("Columns", [null, "public", "posts"]), ("Indexes", [null, "public", "users"]), ("IndexColumns", [null, "public", "users"]) })
                foreach (var row in (await c.GetSchemaAsync(name, limits)).Rows.Cast<DataRow>().Select(x => string.Join("|", x.ItemArray)).Order(StringComparer.Ordinal))
                    Show(name, row);
        });
    }
}
