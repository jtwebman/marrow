// What Npgsql gets from a server with TLS. Run by scripts/tls-check.sh.
//
// App CERTS PORT [strict], where db.test leads to the server, which is another computer. strict: it wants TLS 1.3.
using System.Security.Authentication;
using Npgsql;

var (certs, port) = (args[0], int.Parse(args[1]));
var bad = 0;

async Task<string> What(SslMode mode, string authority, SslProtocols protocols, ChannelBinding binding = ChannelBinding.Prefer)
{
    var builder = new NpgsqlDataSourceBuilder(new NpgsqlConnectionStringBuilder
    {
        Host = "db.test", Port = port, Username = "ann", Password = "secret", Database = "app", Timeout = 10, Pooling = false,
        SslMode = mode, ChannelBinding = binding,
        RootCertificate = mode == SslMode.VerifyFull ? $"{certs}/{authority}.crt" : null,
    }.ConnectionString);
    builder.UseSslClientAuthenticationOptionsCallback(o => o.EnabledSslProtocols = protocols);
    try
    {
        await using var source = builder.Build();
        await using var c = await source.OpenConnectionAsync();
        await using var ask = new NpgsqlCommand("select current_user || length($1)", c) { Parameters = { new() { Value = new string('x', 5_000_000) } } };
        return $"in, {await ask.ExecuteScalarAsync()}";
    }
    catch (Exception e)
    {
        var all = "";
        for (Exception? x = e; x != null; x = x.InnerException) all += x.Message + " ";
        return all;
    }
}

void Told(string name, string got, string want)
{
    var fine = got.Contains(want);
    if (!fine) bad++;
    Console.WriteLine($"{(fine ? "ok  " : "BAD ")} Npgsql, {name} -> {got.ReplaceLineEndings(" ")}{(fine ? "" : $" (wanted {want})")}");
}

var strict = args.Length > 2;
if (strict) Told("only TLS 1.2", await What(SslMode.VerifyFull, "ca", SslProtocols.Tls12), "SSL handshake");
foreach (var protocols in strict ? new[] { SslProtocols.Tls13 } : new[] { SslProtocols.Tls13, SslProtocols.Tls12 })
{
    Told($"verify-full, {protocols}", await What(SslMode.VerifyFull, "ca", protocols), "in, ann5000000");
    Told($"login bound to the connection, {protocols}", await What(SslMode.VerifyFull, "ca", protocols, ChannelBinding.Require), "in, ann5000000");
    Told($"another authority, {protocols}", await What(SslMode.VerifyFull, "other", protocols), "certificate");
}
Told("no TLS", await What(SslMode.Disable, "ca", SslProtocols.None), "28000: connections from other computers must use TLS");
return bad > 0 ? 1 : 0;
