using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using static Steps;

static class Queries
{
    static DateTime At(string s) => DateTime.Parse(s, null, System.Globalization.DateTimeStyles.AdjustToUniversal);

    // Each step has a context of its own, as each request of a web app has.
    static Task Db(string name, Func<Blog, Task> work) => Step(name, async () =>
    {
        await using var db = new Blog();
        await work(db);
    });

    public static async Task Run()
    {
        var loads = false;
        await Db("connect", async db =>
        {
            await db.Database.OpenConnectionAsync();
            loads = true;
        });
        if (!loads)
        {
            Blog.LoadTypes = false;
            await Db("connect without loading types", db => db.Database.OpenConnectionAsync());
        }
        await Db("insert", async db =>
        {
            var user = new User { Email = "eve@example.com", Name = "Eve" };
            user.Posts.Add(new Post { Title = "From Eve", Body = "Hi" });
            db.Add(user);
            Show(await db.SaveChangesAsync(), user.Id, user.Email, user.Score, user.Posts[0].Id, user.Posts[0].Published);
        });
        await Db("insert many", async db =>
        {
            db.Users.AddRange(Enumerable.Range(1, 3).Select(i => new User { Email = $"many{i}@example.com", Name = $"Many {i}", Score = i }));
            Show(await db.SaveChangesAsync());
            Show(await db.Users.Where(u => u.Email.StartsWith("many")).ExecuteDeleteAsync());
        });
        await Db("read by id", async db =>
        {
            var user = await db.Users.FindAsync(1001);
            Show(user!.Id, user.Email, user.Name, user.Score, user.CreatedAt);
            Show(await db.Users.FirstOrDefaultAsync(u => u.Id == 9));
        });
        await Db("filter", async db =>
        {
            int[] some = [1001, 1002];
            Show(await db.Posts.Where(p => p.Published && p.Views >= 50 && some.Contains(p.UserId)).OrderBy(p => p.Id).Select(p => new { p.Id, p.Title }).ToListAsync());
            Show(await db.Posts.Where(p => p.Title == "Draft" || p.Views >= 1 && p.Views <= 60).OrderBy(p => p.Id).Select(p => p.Id).ToListAsync());
            Show(await db.Users.Where(u => u.Bio == null && u.Id > 1000).CountAsync());
        });
        await Db("search", async db =>
        {
            Show(await db.Posts.Where(p => p.Title.Contains("world")).Select(p => p.Title).ToListAsync());
            Show(await db.Posts.Where(p => EF.Functions.ILike(p.Title, "hello%")).OrderBy(p => p.Id).Select(p => p.Title).ToListAsync());
            Show(await db.Posts.Where(p => p.Body.Contains("%")).Select(p => p.Title).ToListAsync());
            Show(await db.Posts.Where(p => p.Title.ToLower().StartsWith("hello")).OrderBy(p => p.Id).Select(p => p.Title).ToListAsync());
        });
        await Db("order and page", async db =>
        {
            Show(await db.Posts.OrderByDescending(p => p.Views).ThenBy(p => p.Id).Skip(1).Take(2).Select(p => p.Title).ToListAsync());
            Show(await db.Users.Where(u => u.Id > 1000).OrderBy(u => u.Name).Select(u => u.Name).ToListAsync());
        });
        await Db("one to many", async db =>
        {
            foreach (var u in await db.Users.Include(u => u.Posts.OrderBy(p => p.Id)).Where(u => u.Id > 1000).OrderBy(u => u.Id).ToListAsync())
                Show(u.Name, u.Posts.Select(p => p.Title));
        });
        await Db("one to many, in two queries", async db =>
        {
            foreach (var u in await db.Users.AsSplitQuery().Include(u => u.Posts.OrderBy(p => p.Id)).Where(u => u.Id > 1000).OrderBy(u => u.Id).ToListAsync())
                Show(u.Name, u.Posts.Select(p => p.Title));
        });
        await Db("the one of many", async db =>
            Show(await db.Posts.Include(p => p.User).Where(p => p.Id > 1000).OrderBy(p => p.Id).Select(p => new { p.Title, p.User.Name }).ToListAsync()));
        await Db("many to many", async db =>
        {
            foreach (var p in await db.Posts.Include(p => p.Tags.OrderBy(t => t.Id)).Where(p => p.Id > 1000).OrderBy(p => p.Id).ToListAsync())
                Show(p.Title, p.Tags.Select(t => t.Name));
        });
        await Db("with a subquery", async db =>
            Show(await db.Posts.Where(p => p.Tags.Any(t => t.Id == 1001)).OrderBy(p => p.Id).Select(p => new { p.Title, Comments = p.Comments.Count }).ToListAsync()));
        await Db("count", async db =>
        {
            var posts = db.Posts.Where(p => p.Id > 1000);
            Show(await posts.CountAsync(), await posts.SumAsync(p => p.Views), await posts.AverageAsync(p => p.Views), await posts.MaxAsync(p => p.CreatedAt), await posts.AnyAsync(p => p.Views > 99));
        });
        await Db("totals by group", async db =>
            Show(await db.Posts.Where(p => p.Id > 1000).GroupBy(p => p.User.Name).Where(g => g.Count() < 5)
                .Select(g => new { Name = g.Key, Posts = g.Count(), Views = g.Sum(p => p.Views) }).OrderByDescending(x => x.Posts).ThenBy(x => x.Name).ToListAsync()));
        await Db("distinct", async db =>
            Show(await db.Posts.Where(p => p.Id > 1000).Select(p => p.UserId).Distinct().OrderBy(x => x).ToListAsync()));
        await Db("update", async db =>
        {
            var user = await db.Users.SingleAsync(u => u.Id == 1001);
            (user.Name, user.Score) = ("Ada L.", 31);
            Show(await db.SaveChangesAsync());
            Show(await db.Posts.Where(p => p.UserId == 1002).ExecuteUpdateAsync(s => s.SetProperty(p => p.Views, p => p.Views + 1)));
        });
        // Entity Framework has no upsert, so people write it by hand.
        await Db("upsert", async db =>
        {
            foreach (var score in new[] { 11, 12 })
                Show(await db.Database.ExecuteSqlAsync($"insert into users (id, email, name, score) values (2001, 'up@example.com', 'Up', {score}) on conflict (email) do update set score = excluded.score"));
            Show(await db.Users.Where(u => u.Id == 2001).Select(u => u.Score).ToListAsync());
        });
        await Db("delete", async db =>
        {
            db.Remove(await db.Comments.SingleAsync(c => c.Id == 1003));
            Show(await db.SaveChangesAsync());
            Show(await db.Comments.Where(c => c.Id == 1002).ExecuteDeleteAsync());
        });
        await Db("delete with children", async db =>
        {
            var user = new User { Id = 2002, Email = "gone@example.com", Name = "Gone" };
            db.Add(user);
            db.Add(new Post { Id = 2002, UserId = 2002, Title = "Gone too" });
            await db.SaveChangesAsync();
            await db.Users.Where(u => u.Id == 2002).ExecuteDeleteAsync();
            Show(await db.Posts.CountAsync(p => p.Id == 2002));
            await Refused(async () =>
            {
                await using var other = new Blog();
                other.Add(new Post { Id = 2003, UserId = 9999, Title = "Nobody" });
                await other.SaveChangesAsync();
            });
        });
        await Db("commit", async db =>
        {
            await using (var tx = await db.Database.BeginTransactionAsync())
            {
                db.Add(new User { Id = 2101, Email = "tx@example.com", Name = "Tx" });
                await db.SaveChangesAsync();
                await db.Users.Where(u => u.Id == 2101).ExecuteUpdateAsync(s => s.SetProperty(u => u.Score, 5));
                await tx.CommitAsync();
            }
            Show(await db.Users.Where(u => u.Id == 2101).Select(u => u.Score).SingleAsync());
        });
        await Db("roll back", async db =>
        {
            await using (var tx = await db.Database.BeginTransactionAsync())
            {
                await db.Users.Where(u => u.Id == 1002).ExecuteUpdateAsync(s => s.SetProperty(u => u.Score, 99));
                await tx.RollbackAsync();
            }
            Show(await db.Users.Where(u => u.Id == 1002).Select(u => u.Score).SingleAsync());
        });
        await Db("savepoint", async db =>
        {
            await using (var tx = await db.Database.BeginTransactionAsync())
            {
                await db.Users.Where(u => u.Id == 1003).ExecuteUpdateAsync(s => s.SetProperty(u => u.Score, 41));
                await tx.CreateSavepointAsync("before");
                await db.Users.Where(u => u.Id == 1003).ExecuteUpdateAsync(s => s.SetProperty(u => u.Score, 42));
                // SaveChanges makes a savepoint of its own and goes back to it.
                db.Add(new User { Id = 1001, Email = "x@example.com", Name = "X" });
                await Refused(() => db.SaveChangesAsync());
                await tx.RollbackToSavepointAsync("before");
                await tx.CommitAsync();
            }
            Show(await db.Users.Where(u => u.Id == 1003).Select(u => u.Score).SingleAsync());
        });
        await Db("unique violation", async db =>
        {
            db.Add(new User { Id = 2201, Email = "ada@example.com", Name = "Again" });
            await Refused(() => db.SaveChangesAsync());
        });
        await Db("dates", async db =>
        {
            var at = At("2026-12-27T09:30:00.123456Z");
            db.Add(new Sample { Id = 1, Day = new DateOnly(2026, 12, 27), At = at, Wall = DateTime.SpecifyKind(at, DateTimeKind.Unspecified) });
            await db.SaveChangesAsync();
            Show(await db.Samples.Where(s => s.Id == 1).Select(s => new { s.Day, s.At, s.Wall }).SingleAsync());
            Show(await db.Samples.Where(s => s.At > At("2026-12-01T00:00:00Z") && s.Day == new DateOnly(2026, 12, 27)).Select(s => new { s.At!.Value.Year, s.At.Value.Date, s.Day!.Value.DayOfWeek, Next = s.Day.Value.AddDays(1) }).SingleAsync());
            Show(await db.Posts.Where(p => p.Id > 1000 && p.CreatedAt < DateTime.UtcNow.AddDays(-1)).CountAsync());
        });
        await Db("json", async db =>
        {
            db.Add(new Sample { Id = 2, Doc = JsonDocument.Parse("""{"theme": "dark", "langs": ["nb", "en"], "deep": {"n": 1}}""") });
            await db.SaveChangesAsync();
            Show(await db.Samples.Where(s => s.Doc!.RootElement.GetProperty("theme").GetString() == "dark").Select(s => new { s.Doc, N = s.Doc!.RootElement.GetProperty("deep").GetProperty("n").GetInt32() }).SingleAsync());
            Show(await db.Samples.Where(s => EF.Functions.JsonContains(s.Doc!, """{"theme": "dark"}""")).Select(s => s.Id).ToListAsync());
        });
        await Db("arrays", async db =>
        {
            db.Add(new Sample { Id = 3, Words = ["a", "b \"c\"", "d,e"], Numbers = [1, 2, 3] });
            await db.SaveChangesAsync();
            Show(await db.Samples.Where(s => s.Words!.Contains("a") && s.Numbers!.Any(n => n == 2)).Select(s => new { s.Words, s.Numbers, s.Words!.Count }).SingleAsync());
        });
        await Db("other types", async db =>
        {
            db.Add(new Sample { Id = 4, Token = Guid.Parse("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"), Price = 12.5m, Ratio = 0.1, Big = 9007199254740993, Flag = true });
            await db.SaveChangesAsync();
            Show(await db.Samples.Where(s => s.Token != null).Select(s => new { s.Token, s.Price, s.Ratio, s.Big, s.Flag }).SingleAsync());
        });
        await Db("enum", async db =>
        {
            db.Add(new Ticket { Id = 1, Title = "Broken", State = TicketState.Closed });
            await db.SaveChangesAsync();
            Show(await db.Tickets.Where(t => t.State == TicketState.Closed).Select(t => t.Title).ToListAsync());
            await Refused(() => db.Database.ExecuteSqlRawAsync("insert into tickets (id, title, state) values (2, 'Bad', 'nope')"));
        });
        await Db("cancel", async db =>
        {
            using var soon = new CancellationTokenSource(300);
            try { await db.Database.ExecuteSqlRawAsync("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n", soon.Token); Show("not cancelled"); }
            catch (OperationCanceledException) { Show("cancelled"); }
            Show(await db.Users.Where(u => u.Id == 1002).Select(u => u.Name).SingleAsync());
        });
        await Step("pool", async () =>
        {
            await Task.WhenAll(Enumerable.Range(0, 100).Select(async i =>
            {
                await using var db = new Blog();
                await db.Users.Where(u => u.Id == 1001 + i % 4).Select(u => u.Name).SingleAsync();
            }));
            await Task.WhenAll(Enumerable.Range(0, 30).Select(async _ =>
            {
                await using var db = new Blog();
                await db.Posts.Where(p => p.Id == 1005).ExecuteUpdateAsync(s => s.SetProperty(p => p.Views, p => p.Views + 1));
            }));
            await using var last = new Blog();
            Show(await last.Posts.Where(p => p.Id == 1005).Select(p => p.Views).SingleAsync());
        });
    }
}
