// System Control Agent — local OS actions (open any installed app, list
// recent files, run shell commands, capture the screen). Runs as a tiny
// HTTP server (HttpListener) so the Python orchestrator can call it exactly
// like the other agents. One NuGet dependency now — System.Drawing.Common,
// needed for actual screen capture; everything else stays stdlib-only.
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;

// Fixed location the Python side also knows about — both processes run on
// the same machine, so there's no need to transfer image bytes through the
// JSON contract, just agree on a shared path.
var screenshotPath = @"C:\Users\aniru\jarvis\projects\jarvis-app\orchestrator\screenshots\latest.png";
Directory.CreateDirectory(Path.GetDirectoryName(screenshotPath)!);

// URL/protocol aliases — things Start Menu shortcuts can't resolve, since
// they aren't installed applications with their own shortcut.
var urlAliases = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
{
    ["github"] = "https://github.com",
    ["claude"] = "https://claude.ai",
    ["spotify"] = "spotify:",
    ["youtube"] = "https://youtube.com",
};

// Every real installed app (VS Code, Antigravity, Spotify's desktop
// shortcut, anything) gets found generically by indexing Start Menu
// shortcuts instead of hardcoding paths per app — this is what lets "open
// <anything>" work for whatever's actually installed on this machine.
var shortcutIndex = BuildShortcutIndex();

var prefix = args.Length > 0 ? args[0] : "http://localhost:5100/";
var listener = new HttpListener();
listener.Prefixes.Add(prefix);
listener.Start();
Console.WriteLine($"System Control Agent listening on {prefix} ({shortcutIndex.Count} apps indexed)");

while (true)
{
    var context = await listener.GetContextAsync();
    _ = HandleRequest(context);
}

async Task HandleRequest(HttpListenerContext context)
{
    try
    {
        var path = context.Request.Url?.AbsolutePath;
        if (context.Request.HttpMethod != "POST" || (path != "/command" && path != "/exec"))
        {
            context.Response.StatusCode = 404;
            context.Response.Close();
            return;
        }

        using var reader = new StreamReader(context.Request.InputStream, Encoding.UTF8);
        var body = await reader.ReadToEndAsync();
        var payload = JsonSerializer.Deserialize<CommandRequest>(body, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
        var text = payload?.Text ?? "";

        // /exec is raw shell execution — this process trusts whoever calls it
        // has already approved the exact command. The Python orchestrator is
        // what enforces "ask before doing anything," never this service —
        // /command never executes without going through approval first, and
        // this HTTP port isn't exposed outside localhost.
        var reply = path == "/exec" ? RunShellCommand(text) : Dispatch(text);
        var json = JsonSerializer.Serialize(new { agent = "system_control", reply });
        var bytes = Encoding.UTF8.GetBytes(json);
        context.Response.ContentType = "application/json";
        await context.Response.OutputStream.WriteAsync(bytes);
    }
    finally
    {
        context.Response.Close();
    }
}

Dictionary<string, string> BuildShortcutIndex()
{
    var index = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    var searchRoots = new[]
    {
        Environment.GetFolderPath(Environment.SpecialFolder.CommonStartMenu),
        Environment.GetFolderPath(Environment.SpecialFolder.StartMenu),
    };
    foreach (var root in searchRoots)
    {
        if (!Directory.Exists(root)) continue;
        foreach (var shortcut in Directory.EnumerateFiles(root, "*.lnk", SearchOption.AllDirectories))
        {
            var name = Path.GetFileNameWithoutExtension(shortcut);
            index[name] = shortcut; // later entries (e.g. user-specific) win over duplicates
        }
    }
    return index;
}

string ResolveLaunchTarget(string appName)
{
    if (urlAliases.TryGetValue(appName, out var url)) return url;
    if (shortcutIndex.TryGetValue(appName, out var exact)) return exact;

    // Fall back to a substring match — "code" should find "Visual Studio Code".
    var partial = shortcutIndex.FirstOrDefault(kv => kv.Key.Contains(appName, StringComparison.OrdinalIgnoreCase));
    if (partial.Value != null) return partial.Value;

    // Not indexed — let the shell try its own resolution (works for PATH
    // executables, raw URLs, and registered protocol handlers).
    return appName;
}

string Dispatch(string text)
{
    var lowered = text.ToLowerInvariant();

    if (lowered.StartsWith("launch ") || lowered.StartsWith("open "))
    {
        var appName = text[(lowered.StartsWith("launch ") ? 7 : 5)..].Trim();
        var target = ResolveLaunchTarget(appName);
        return LaunchViaShell(target, $"Launched {appName}.");
    }

    if (lowered.StartsWith("play "))
    {
        // Fallback only — the Python side resolves "play <title>" to a real
        // video URL via the YouTube Data API before staging, and sends that
        // resolved URL through the "open " branch above instead. This search
        // page only fires if that resolution failed (no key, no match).
        var query = text[5..].Trim();
        var searchUrl = $"https://www.youtube.com/results?search_query={Uri.EscapeDataString(query)}";
        return LaunchViaShell(searchUrl, $"Opened YouTube search for \"{query}\".");
    }

    if (lowered == "screenshot" || lowered == "take a screenshot")
    {
        return CaptureScreenshot();
    }

    if (lowered.StartsWith("recent files in "))
    {
        var dir = text["recent files in ".Length..].Trim();
        if (!Directory.Exists(dir))
        {
            return $"No such directory: {dir}";
        }
        var recent = new DirectoryInfo(dir)
            .GetFiles()
            .OrderByDescending(f => f.LastWriteTimeUtc)
            .Take(10)
            .Select(f => f.Name);
        return string.Join(", ", recent);
    }

    return $"System Control doesn't recognize: \"{text}\". Try \"open <app>\", \"play <video title>\", \"screenshot\", or \"recent files in <dir>\".";
}

string CaptureScreenshot()
{
    const int SM_CXSCREEN = 0;
    const int SM_CYSCREEN = 1;
    try
    {
        var width = NativeMethods.GetSystemMetrics(SM_CXSCREEN);
        var height = NativeMethods.GetSystemMetrics(SM_CYSCREEN);
        using var bitmap = new Bitmap(width, height);
        using var g = Graphics.FromImage(bitmap);
        g.CopyFromScreen(0, 0, 0, 0, new Size(width, height));
        bitmap.Save(screenshotPath, ImageFormat.Png);
        return $"Screenshot saved to {screenshotPath}.";
    }
    catch (Exception ex)
    {
        return $"Screenshot failed: {ex.Message}";
    }
}

string LaunchViaShell(string target, string successMessage)
{
    // Verified empirically, not assumed: cmd's `start` reliably resolves bare
    // app names, URLs, and protocol strings (confirmed working for Calculator
    // and a github.com URL) but silently no-ops on .lnk Start Menu shortcuts
    // in this environment — those need explorer.exe instead (confirmed
    // working for Antigravity's shortcut). Route by target type accordingly.
    try
    {
        var isShortcut = target.EndsWith(".lnk", StringComparison.OrdinalIgnoreCase);
        var psi = isShortcut
            ? new ProcessStartInfo("explorer.exe", $"\"{target}\"") { UseShellExecute = false, CreateNoWindow = true }
            : new ProcessStartInfo("cmd.exe", $"/c start \"\" \"{target}\"") { UseShellExecute = false, CreateNoWindow = true };
        Process.Start(psi);
        return successMessage;
    }
    catch (Exception ex)
    {
        return $"Couldn't open {target}: {ex.Message}";
    }
}

string RunShellCommand(string command)
{
    try
    {
        var psi = new ProcessStartInfo("cmd.exe", $"/c {command}")
        {
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
        };
        using var process = Process.Start(psi)!;
        var stdout = process.StandardOutput.ReadToEnd();
        var stderr = process.StandardError.ReadToEnd();
        process.WaitForExit(30000);
        var output = (stdout + stderr).Trim();
        return string.IsNullOrEmpty(output) ? "(no output)" : output;
    }
    catch (Exception ex)
    {
        return $"Command failed: {ex.Message}";
    }
}

record CommandRequest(string Text);

// P/Invoke instead of pulling in System.Windows.Forms just for screen
// dimensions — keeps the one NuGet dependency scoped to what it's actually for.
static class NativeMethods
{
    [DllImport("user32.dll")]
    public static extern int GetSystemMetrics(int nIndex);
}
