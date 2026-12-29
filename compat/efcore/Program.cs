using Microsoft.EntityFrameworkCore;
using static Steps;

switch (args[0])
{
    case "migrate":
        await Migrate();
        break;
    case "app":
        await Queries.Run();
        break;
    case "schema":
        await Schema();
        break;
}

static Task<string> Ef(params string[] args) => Tool("dotnet-ef", [.. args, "--no-build", "--no-color"]);

static async Task Migrate()
{
    await Step("migrate", () => Ef("database", "update", "First"));
    await Step("change a table", () => Ef("database", "update"));
}

// Makes classes of the tables that are there, and shows them.
static async Task Scaffold(string folder)
{
    await Ef("dbcontext", "scaffold", Blog.Where(), "Npgsql.EntityFrameworkCore.PostgreSQL", "-o", folder);
    foreach (var file in Directory.GetFiles(folder, "*.cs").Order(StringComparer.Ordinal))
        foreach (var line in await File.ReadAllLinesAsync(file))
            Show(System.Text.RegularExpressions.Regex.Replace(line, @"Port=\d+", "Port=_"));
}

// What Entity Framework Core and its tool ask about the tables.
static async Task Schema()
{
    await Step("tables by EnsureCreated, without migrations", async () =>
    {
        await using var db = new Blog();
        Show(await db.Database.EnsureCreatedAsync(), await db.Database.EnsureCreatedAsync());
        var user = new User { Email = "eve@example.com", Name = "Eve", Posts = { new Post { Title = "From Eve", Body = "Hi" } } };
        db.Add(user);
        await db.SaveChangesAsync();
        Show(await db.Users.Where(u => u.Email == "eve@example.com").Select(u => new { u.Id, u.Name, Posts = u.Posts.Count }).ToListAsync());
        await Refused(() => db.Database.ExecuteSqlAsync($"insert into posts (user_id, title, body) values (999, 'x', 'y')"));
    });
    await Step("dbcontext scaffold of those tables", () => Scaffold("/tmp/first"));
    await Step("everything gone", async () =>
    {
        await using var db = new Blog();
        await db.Database.ExecuteSqlRawAsync("drop schema public cascade; create schema public");
    });
    await Migrate();
    await Step("migrate again", () => Ef("database", "update"));
    await Step("migrations add", () => Ef("migrations", "add", "Another"));
    await Step("migrations list", async () =>
    {
        foreach (var line in (await Ef("migrations", "list")).Trim().Split('\n')) Show(line.TrimEnd());
    });
    await Step("dbcontext scaffold", () => Scaffold("/tmp/back"));
    await Step("from the program", async () =>
    {
        await using var db = new Blog();
        Show(await db.Database.CanConnectAsync(), await db.Database.GetAppliedMigrationsAsync(), await db.Database.GetPendingMigrationsAsync());
        await db.Database.MigrateAsync();
    });
    await Step("back to the first", () => Ef("database", "update", "First"));
    await Step("made without migrations", async () =>
    {
        await using var db = new Blog();
        Show(await db.Database.EnsureDeletedAsync(), await db.Database.EnsureCreatedAsync(), await db.Database.EnsureCreatedAsync());
    });
}
