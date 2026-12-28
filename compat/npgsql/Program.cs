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
    await Schema.Ask(where.ConnectionString);
