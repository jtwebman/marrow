using Dapper;
using Npgsql;
using static Steps;

static class WithDapper
{
    record User(int Id, string Email, string Name, int Score, DateTime Created_At);

    record Post
    {
        public int Id { get; init; }
        public string Title { get; init; } = "";
        public User? By { get; init; }
    }

    public static async Task Run(NpgsqlDataSource source)
    {
        await Queries.On(source, "dapper, read by id", async c =>
        {
            Show(await c.QuerySingleAsync<User>("select id, email, name, score, created_at from users where id = @id", new { id = 1002 }));
            Show(await c.QuerySingleOrDefaultAsync<User>("select id, email, name, score, created_at from users where id = @id", new { id = 9 }));
        });
        await Queries.On(source, "dapper, a list of values", async c =>
        {
            Show(await c.QueryAsync<string>("select title from posts where user_id = any(@ids) order by id", new { ids = new[] { 1001, 1002 } }));
            Show(await c.QueryAsync<string>("select title from posts where user_id in @ids order by id", new { ids = new[] { 1001, 1002 } }));
        });
        await Queries.On(source, "dapper, insert and get the id", async c =>
        {
            var id = await c.ExecuteScalarAsync<int>("insert into users (email, name) values (@email, @name) returning id", new { email = "dapper@example.com", name = "Dapper" });
            Show(id > 0);
        });
        await Queries.On(source, "dapper, insert many", async c =>
        {
            Show(await c.ExecuteAsync("insert into tags (id, name) values (@id, @name)", Enumerable.Range(3000, 5).Select(i => new { id = i, name = $"t{i}" })));
            Show(await c.ExecuteAsync("delete from tags where id >= 3000"));
        });
        await Queries.On(source, "dapper, rows with their parent", async c =>
            Show(await c.QueryAsync<Post, User, Post>("select p.id, p.title, u.id, u.email, u.name, u.score, u.created_at from posts p join users u on u.id = p.user_id where p.id > 1000 and u.id = 1002 order by p.id", (p, u) => p with { By = u })));
        await Queries.On(source, "dapper, several answers", async c =>
        {
            await using var all = await c.QueryMultipleAsync("select count(*) from users where id between @a and @b; select name from tags where id > @a order by id", new { a = 1000, b = 1999 });
            Show(await all.ReadSingleAsync<long>(), await all.ReadAsync<string>());
        });
        await Queries.On(source, "dapper, totals by group", async c =>
            Show(await c.QueryAsync<(string Name, long Posts)>("select u.name, count(p.id) from users u join posts p on p.user_id = u.id where u.id > 1000 group by u.name order by 1")
                .ContinueWith(x => x.Result.Select(r => $"{r.Name} {r.Posts}"))));
        await Queries.On(source, "dapper, a transaction", async c =>
        {
            await using (var tx = await c.BeginTransactionAsync())
            {
                await c.ExecuteAsync("update users set score = @score where id = 1002", new { score = 99 }, tx);
                await tx.RollbackAsync();
            }
            Show(await c.QuerySingleAsync<int>("select score from users where id = 1002"));
        });
        await Queries.On(source, "dapper, unique violation", c => Refused(() => c.ExecuteAsync("insert into users (id, email, name) values (2301, 'ada@example.com', 'Again')")));
    }
}
