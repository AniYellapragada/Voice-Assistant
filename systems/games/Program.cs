// Games Agent — lists installed games from two sources: Steam (reads
// appmanifest_*.acf files directly, no Web API key needed) and the Xbox app
// (each installed game gets its own top-level folder under the configured
// Xbox games directory, e.g. C:\XboxGames\<Game Name>\Content — no official
// API for this, so a folder scan is the reliable option). No NuGet packages
// needed for either.
using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

var steamAppsPath = args.Length > 0 ? args[0] : @"C:\Program Files (x86)\Steam\steamapps";
var xboxGamesPath = args.Length > 1 ? args[1] : @"C:\XboxGames";
var prefix = "http://localhost:5101/";
var listener = new HttpListener();
listener.Prefixes.Add(prefix);
listener.Start();
Console.WriteLine($"Games Agent listening on {prefix} (Steam: {steamAppsPath}, Xbox: {xboxGamesPath})");

while (true)
{
    var context = await listener.GetContextAsync();
    _ = HandleRequest(context);
}

async Task HandleRequest(HttpListenerContext context)
{
    try
    {
        if (context.Request.HttpMethod != "POST" || context.Request.Url?.AbsolutePath != "/command")
        {
            context.Response.StatusCode = 404;
            context.Response.Close();
            return;
        }
        using var reader = new StreamReader(context.Request.InputStream, Encoding.UTF8);
        var body = await reader.ReadToEndAsync();
        JsonSerializer.Deserialize<CommandRequest>(body, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });

        var steamGames = ScanSteamGames(steamAppsPath);
        var xboxGames = ScanXboxGames(xboxGamesPath);
        var games = steamGames.Concat(xboxGames).ToList();

        var reply = games.Count == 0
            ? $"No games found under {steamAppsPath} or {xboxGamesPath} — pass the correct paths as arguments."
            : $"Installed: {string.Join(", ", games)}";
        var json = JsonSerializer.Serialize(new { agent = "games", reply, games, steam = steamGames, xbox = xboxGames });
        var bytes = Encoding.UTF8.GetBytes(json);
        context.Response.ContentType = "application/json";
        await context.Response.OutputStream.WriteAsync(bytes);
    }
    finally
    {
        context.Response.Close();
    }
}

List<string> ScanSteamGames(string path)
{
    var results = new List<string>();
    if (!Directory.Exists(path)) return results;

    foreach (var manifest in Directory.GetFiles(path, "appmanifest_*.acf"))
    {
        var content = File.ReadAllText(manifest);
        var match = Regex.Match(content, "\"name\"\\s*\"([^\"]+)\"");
        if (match.Success)
        {
            results.Add(match.Groups[1].Value);
        }
    }
    return results;
}

List<string> ScanXboxGames(string path)
{
    var results = new List<string>();
    if (!Directory.Exists(path)) return results;

    foreach (var dir in Directory.GetDirectories(path))
    {
        var name = Path.GetFileName(dir);
        // "GameSave" and similar aren't games — every real title has a
        // Content subfolder; utility folders Xbox creates alongside them don't.
        if (Directory.Exists(Path.Combine(dir, "Content")))
        {
            results.Add(name);
        }
    }
    return results;
}

record CommandRequest(string Text);
