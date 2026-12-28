using Npgsql;

var where = new NpgsqlConnectionStringBuilder
{
    Host = Environment.GetEnvironmentVariable("PGHOST"),
    Port = int.Parse(Environment.GetEnvironmentVariable("PGPORT")!),
    Username = Environment.GetEnvironmentVariable("PGUSER"),
    Password = Environment.GetEnvironmentVariable("PGPASSWORD"),
    Database = Environment.GetEnvironmentVariable("PGDATABASE"),
    SslMode = SslMode.Disable,
    MaxPoolSize = 10,
};

if (args[0] == "schema")
{
    await Schema.Ask(where.ConnectionString);
    return;
}
if (args[0] != "app")
    return;

await using var source = Queries.Source(where, true);
var loads = true;
await Steps.Step("connect", async () =>
{
    loads = false;
    await using var c = await source.OpenConnectionAsync();
    loads = true;
    Steps.Show(c.PostgreSqlVersion.ToString());
});
if (!loads)
    await Steps.Step("connect without loading types", async () =>
    {
        await using var without = Queries.Source(where, false);
        await using var c = await without.OpenConnectionAsync();
        Steps.Show(c.PostgreSqlVersion.ToString());
    });
await using var used = Queries.Source(where, loads);
await Queries.Run(used, where, loads);
await WithDapper.Run(used);
