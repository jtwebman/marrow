using System.Data.Common;
using System.Diagnostics;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.RegularExpressions;

/// The steps of a program in C#. A step that fails doesn't stop the others.
static partial class Steps
{
    static readonly JsonSerializerOptions Plain = new() { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping, NumberHandling = System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals };
    static readonly List<string> found = [];

    /// What the step found, printed after its name.
    public static void Show(params object?[] what) =>
        found.Add("  " + string.Join(" ", what.Select(w => w as string ?? JsonSerializer.Serialize(w, Plain))));

    /// The SQLSTATE of an error, however deep the library hides it.
    public static string Code(Exception e)
    {
        for (var at = e; at != null; at = at.InnerException)
            if (at is DbException { SqlState: { } state }) return state;
            else if (at is ToolFailed tool) return tool.State;
        return e.GetType().Name;
    }

    public static async Task Step(string name, Func<Task> work)
    {
        await File.WriteAllTextAsync(Environment.GetEnvironmentVariable("STEP_FILE")!, name);
        found.Clear();
        try
        {
            await Task.Run(work).WaitAsync(TimeSpan.FromSeconds(60));
            Console.WriteLine($"step {name}: ok");
            foreach (var line in found) Console.WriteLine(line);
        }
        catch (Exception e)
        {
            Console.Error.WriteLine($"step {name}: {e}");
            var said = Spaces().Replace(e.GetBaseException().Message, " ");
            Console.WriteLine($"step {name}: {(e is TimeoutException ? "TIMEOUT" : Code(e))} {said[..Math.Min(said.Length, 300)]}");
        }
    }

    /// Expects an error and shows its SQLSTATE.
    public static async Task Refused(Func<Task> work)
    {
        try { await work(); }
        catch (Exception e)
        {
            Show("refused", Code(e));
            return;
        }
        Show("not refused");
    }

    class ToolFailed(string state, string message) : Exception(message)
    {
        public string State => state;
    }

    /// Runs a command-line tool. Its own words go to stderr, because they hold times and versions.
    public static async Task<string> Tool(string command, params string[] args)
    {
        using var run = Process.Start(new ProcessStartInfo(command, args) { RedirectStandardOutput = true, RedirectStandardError = true })!;
        var (said, wrong) = (run.StandardOutput.ReadToEndAsync(), run.StandardError.ReadToEndAsync());
        await run.WaitForExitAsync();
        var all = await said + "\n" + await wrong;
        Console.Error.WriteLine($"$ {command} {string.Join(' ', args)}\n{all}");
        if (run.ExitCode == 0) return await said;
        var error = PostgresError().Match(all);
        throw new ToolFailed(error.Success ? error.Groups[1].Value : $"exit {run.ExitCode}", error.Success ? error.Groups[2].Value : all.Trim().Split('\n')[^1]);
    }

    [GeneratedRegex(@"\s+")]
    private static partial Regex Spaces();

    [GeneratedRegex(@"\b([0-9A-Z]{5}): (.+)")]
    private static partial Regex PostgresError();
}
