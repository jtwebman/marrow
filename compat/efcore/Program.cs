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

static Task Ef(params string[] args) => Tool("dotnet-ef", [.. args, "--no-build", "--no-color"]);

static async Task Migrate()
{
    await Step("migrate", () => Ef("database", "update", "First"));
    await Step("change a table", () => Ef("database", "update"));
}

// What Entity Framework Core and its tool ask about the tables.
static async Task Schema()
{
    await Migrate();
    await Step("migrate again", () => Ef("database", "update"));
    await Step("migrations add", () => Ef("migrations", "add", "Another"));
    await Step("migrations list", () => Ef("migrations", "list"));
    await Step("dbcontext scaffold", () => Ef("dbcontext", "scaffold", Blog.Where(), "Npgsql.EntityFrameworkCore.PostgreSQL", "-o", "/tmp/back"));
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
