using Npgsql;

var where = new NpgsqlConnectionStringBuilder
{
    Host = Environment.GetEnvironmentVariable("PGHOST"),
    Port = int.Parse(Environment.GetEnvironmentVariable("PGPORT")!),
    Username = Environment.GetEnvironmentVariable("PGUSER"),
    Password = Environment.GetEnvironmentVariable("PGPASSWORD"),
    Database = Environment.GetEnvironmentVariable("PGDATABASE"),
    SslMode = SslMode.Disable,
};

if (args[0] == "schema")
{
    await Schema.Ask(where.ConnectionString);
    return;
}
if (args[0] != "app")
    return;

await using var source = NpgsqlDataSource.Create(where);
var loads = true;
await Steps.Step("connect", async () =>
{
    loads = false;
    await using var c = await source.OpenConnectionAsync();
    loads = true;
    Steps.Show(c.PostgreSqlVersion.ToString());
});
if (loads)
{
    await Queries.Run(source);
    await WithDapper.Run(source);
    return;
}

// Npgsql's own option for servers without its system tables. It then knows only the types that it knows by itself.
var bare = new NpgsqlDataSourceBuilder(where.ConnectionString);
bare.ConfigureTypeLoading(x => x.EnableTypeLoading(false));
await using var without = bare.Build();
await Steps.Step("connect without loading types", async () =>
{
    await using var c = await without.OpenConnectionAsync();
    Steps.Show(c.PostgreSqlVersion.ToString());
});
await Queries.Run(without);
await WithDapper.Run(without);
