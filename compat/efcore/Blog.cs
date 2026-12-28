using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Npgsql;

public enum TicketState { Open, Closed }

[Index(nameof(Email), IsUnique = true), Index(nameof(Name))]
public class User
{
    public int Id { get; set; }
    public required string Email { get; set; }
    public required string Name { get; set; }
    public int Score { get; set; }
    public string? Bio { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime? UpdatedAt { get; set; }
    public List<Post> Posts { get; } = [];
}

public class Post
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public User User { get; set; } = null!;
    public required string Title { get; set; }
    public string Body { get; set; } = "";
    public int Views { get; set; }
    public bool Published { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime? UpdatedAt { get; set; }
    public List<Tag> Tags { get; } = [];
    public List<Comment> Comments { get; } = [];
}

[Index(nameof(Name), IsUnique = true)]
public class Tag
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public List<Post> Posts { get; } = [];
}

public class Comment
{
    public int Id { get; set; }
    public int PostId { get; set; }
    public int UserId { get; set; }
    public User User { get; set; } = null!;
    public required string Body { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime? UpdatedAt { get; set; }
}

public class Sample
{
    public int Id { get; set; }
    public Guid? Token { get; set; }
    public DateOnly? Day { get; set; }
    public DateTime? At { get; set; }
    public DateTime? Wall { get; set; }
    public decimal? Price { get; set; }
    public double? Ratio { get; set; }
    public long? Big { get; set; }
    public bool? Flag { get; set; }
    public JsonDocument? Doc { get; set; }
    public List<string>? Words { get; set; }
    public int[]? Numbers { get; set; }
}

public class Ticket
{
    public int Id { get; set; }
    public required string Title { get; set; }
    public TicketState State { get; set; }
}

public class Blog : DbContext
{
    public DbSet<User> Users => Set<User>();
    public DbSet<Post> Posts => Set<Post>();
    public DbSet<Tag> Tags => Set<Tag>();
    public DbSet<Comment> Comments => Set<Comment>();
    public DbSet<Sample> Samples => Set<Sample>();
    public DbSet<Ticket> Tickets => Set<Ticket>();

    public static string Where(string? database = null) => new NpgsqlConnectionStringBuilder
    {
        Host = Environment.GetEnvironmentVariable("PGHOST"),
        Port = int.Parse(Environment.GetEnvironmentVariable("PGPORT") ?? "5432"),
        Username = Environment.GetEnvironmentVariable("PGUSER"),
        Password = Environment.GetEnvironmentVariable("PGPASSWORD"),
        Database = database ?? Environment.GetEnvironmentVariable("PGDATABASE"),
        SslMode = SslMode.Disable,
        MaxPoolSize = 10,
        // Entity Framework keeps one data source for each connection string.
        ApplicationName = LoadTypes ? "blog" : "blog without types",
    }.ConnectionString;

    /// False: go on without Npgsql's list of the server's types, by its own option for servers that lack the system tables.
    public static bool LoadTypes = true;

    protected override void OnConfiguring(DbContextOptionsBuilder options) =>
        options.UseNpgsql(Where(), o =>
        {
            o.MapEnum<TicketState>("ticket_state");
            if (!LoadTypes)
                o.ConfigureDataSource(source => source.ConfigureTypeLoading(x => x.EnableTypeLoading(false)));
        }).UseSnakeCaseNamingConvention();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<User>(b =>
        {
            b.Property(u => u.Email).HasMaxLength(200);
            b.Property(u => u.Score).HasDefaultValue(0);
            b.Property(u => u.CreatedAt).HasDefaultValueSql("now()");
        });
        model.Entity<Post>(b =>
        {
            b.Property(p => p.CreatedAt).HasDefaultValueSql("now()");
            b.ToTable(t => t.HasCheckConstraint("views_are_counted", "views >= 0"));
            b.HasMany(p => p.Tags).WithMany(t => t.Posts).UsingEntity("post_tags", l => l.HasOne(typeof(Tag)).WithMany().HasForeignKey("tag_id"), r => r.HasOne(typeof(Post)).WithMany().HasForeignKey("post_id"));
        });
        model.Entity<Comment>().Property(c => c.CreatedAt).HasDefaultValueSql("now()");
        model.Entity<Sample>(b =>
        {
            b.Property(s => s.Id).ValueGeneratedNever();
            b.Property(s => s.Wall).HasColumnType("timestamp without time zone");
            b.Property(s => s.Price).HasPrecision(10, 2);
        });
        model.Entity<Ticket>().Property(t => t.Id).ValueGeneratedNever();
    }
}
