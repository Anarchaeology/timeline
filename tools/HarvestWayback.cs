// HarvestWayback.cs
// Downloads the Wayback Machine's raw saved copies (the "id_" form: the file as the server sent it, without the
// Wayback toolbar or rewritten links) of a list of addresses, and records when each copy was saved and what the
// original server said about it.
// One request at a time, 5-7 s apart. A copy that fails (5xx/timeouts) is tried twice, 15 s apart, then recorded
// as "error"; after three such rows in a row it pauses 30 min, since the Wayback Machine is likely down.
// A 429 ("slow down") is waited out (60 s, doubling up to 15 min) without counting against the row.
// Resumable: rows already in done.tsv are skipped, except "error" ones, which are retried. Keeps the PC awake.
//
// Needs the .NET 10 SDK:
//   dotnet run HarvestWayback.cs -- PLAN.tsv OUTFOLDER [--limit N]
//
// PLAN.tsv: Wayback timestamp <tab> original address [<tab> note]. A full 14-digit timestamp from a CDX listing
// fetches that exact copy; a shorter one (e.g. 2002) fetches the copy saved nearest to it.
// Writes, in OUTFOLDER:
//   files/<address as a file name>__<saved timestamp><extension>   each copy, byte for byte
//   done.tsv   asked timestamp, address, status (ok | missing | error), saved timestamp, content type, bytes,
//              original server's Last-Modified, original server's Date, file, note
//   progress.log

using System.Net;
using System.Text;
using System.Text.RegularExpressions;

const string UserAgent = "AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time, 5-7 s apart)";

if (args.Length < 2) { Console.Error.WriteLine("Usage: dotnet run HarvestWayback.cs -- PLAN.tsv OUTFOLDER [--limit N]"); return 2; }
string planPath = args[0], outDir = args[1];
int limit = args.Length >= 4 && args[2] == "--limit" ? int.Parse(args[3]) : int.MaxValue;
Directory.CreateDirectory(Path.Combine(outDir, "files"));
string donePath = Path.Combine(outDir, "done.tsv"), logPath = Path.Combine(outDir, "progress.log");

var done = File.Exists(donePath)
    ? File.ReadLines(donePath).Select(l => l.Split('\t')).Where(f => f.Length >= 3 && f[2] != "error").Select(f => f[0] + " " + f[1]).ToHashSet()
    : new HashSet<string>();
var todo = File.ReadLines(planPath).Select(l => l.Split('\t')).Where(f => f.Length >= 2 && f[0].Length > 0 && !done.Contains(f[0] + " " + f[1])).Distinct(new RowKey()).ToList();
Log($"start: {todo.Count} copies to fetch, {done.Count} already done");

Power.SetThreadExecutionState(Power.Continuous | Power.SystemRequired);
using var http = new HttpClient(new HttpClientHandler { AllowAutoRedirect = true, AutomaticDecompression = DecompressionMethods.All })
    { Timeout = TimeSpan.FromSeconds(120) };
http.DefaultRequestHeaders.UserAgent.ParseAdd(UserAgent);

var savedTsRx = new Regex(@"/web/(\d{14})id_/", RegexOptions.Compiled);
var rng = new Random();
int fetched = 0, errorsInARow = 0, slowDownWait = 60;
foreach (var f in todo.Take(limit))
{
    string ts = f[0], url = f[1], note = f.Length >= 3 ? f[2] : "";
    var r = await Fetch($"https://web.archive.org/web/{ts}id_/{url}");
    string status = r.Error ? "error" : r.Body is null ? "missing" : "ok", saved = "", file = "";
    if (r.Body is not null)
    {
        saved = savedTsRx.Match(r.FinalUrl ?? "") is { Success: true } m ? m.Groups[1].Value : ts;
        file = FileName(url, saved, r.ContentType);
        await File.WriteAllBytesAsync(Path.Combine(outDir, "files", file), r.Body);
    }
    File.AppendAllText(donePath, string.Join('\t', ts, url, status, saved, r.ContentType ?? "", r.Body?.Length.ToString() ?? "",
        r.LastModified ?? "", r.OrigDate ?? "", file, note) + "\n");
    fetched++;
    Log($"{fetched}/{Math.Min(todo.Count, limit)}  {ts} {url}: {status}{(saved.Length > 0 ? $", saved {saved}, {r.Body!.Length} bytes" : "")}");
    errorsInARow = status == "error" ? errorsInARow + 1 : 0;
    if (errorsInARow >= 3)
    {
        Log("three copies in a row failed; the Wayback Machine is probably down, pausing 30 min");
        await Task.Delay(TimeSpan.FromMinutes(30));
        errorsInARow = 0;
    }
    await Task.Delay(rng.Next(5000, 7001));
}
Power.SetThreadExecutionState(Power.Continuous);
Log($"finished this run: {fetched} rows");
return 0;

// The copy; or no copy and Error = false if the Wayback Machine has none (404); or no copy and Error = true after
// two failed tries, 15 s apart. A 429 is waited out and doesn't use up a try.
async Task<Result> Fetch(string url)
{
    for (int attempt = 1; ; attempt++)
    {
        try
        {
            using var resp = await http.GetAsync(url);
            if (resp.StatusCode == HttpStatusCode.NotFound) return new(null, false, null, null, null, null);
            if (resp.IsSuccessStatusCode)
            {
                slowDownWait = 60;
                return new(await resp.Content.ReadAsByteArrayAsync(), false, resp.RequestMessage?.RequestUri?.ToString(),
                    resp.Content.Headers.ContentType?.MediaType, Header(resp, "X-Archive-Orig-Last-Modified"), Header(resp, "X-Archive-Orig-Date"));
            }
            if (resp.StatusCode == HttpStatusCode.TooManyRequests)
            {
                Log($"HTTP 429 (asked to slow down); waiting {slowDownWait} s");
                await Task.Delay(slowDownWait * 1000);
                slowDownWait = Math.Min(slowDownWait * 2, 900);
                attempt--;
                continue;
            }
            Log($"HTTP {(int)resp.StatusCode} for {url} (try {attempt})");
        }
        catch (Exception ex) when (ex is HttpRequestException or TaskCanceledException)
        {
            Log($"{ex.GetType().Name} for {url} (try {attempt})");
        }
        if (attempt == 2) return new(null, true, null, null, null, null);
        await Task.Delay(15_000);
    }
}

static string? Header(HttpResponseMessage resp, string name) =>
    resp.Headers.TryGetValues(name, out var v) ? string.Join(", ", v) : null;

// "http://www.anarchy-online.com:80/content/game/x.html" -> "anarchy-online.com_content_game_x.html__20020219115303.html"
static string FileName(string url, string saved, string? contentType)
{
    string s = Regex.Replace(url, @"^https?://(www\.)?", "", RegexOptions.IgnoreCase).Replace(":80/", "/");
    s = Regex.Replace(s, @"[^A-Za-z0-9._-]+", "_").Trim('_');
    if (s.Length > 150) s = s[..150];
    string ext = Path.GetExtension(new Uri(url).AbsolutePath).ToLowerInvariant();
    if (ext is "" or ".html" or ".htm" || ext.Length > 5)
        ext = contentType switch { "text/html" => ".html", "text/css" => ".css", "image/gif" => ".gif", "image/jpeg" => ".jpg",
            "image/png" => ".png", "application/x-javascript" or "text/javascript" or "application/javascript" => ".js", _ => ext.Length is > 0 and <= 5 ? ext : ".bin" };
    return $"{s}__{saved}{ext}";
}

void Log(string message)
{
    string line = $"{DateTime.Now:yyyy-MM-dd HH:mm:ss}  {message}";
    Console.WriteLine(line);
    File.AppendAllText(logPath, line + "\n");
}

record Result(byte[]? Body, bool Error, string? FinalUrl, string? ContentType, string? LastModified, string? OrigDate);

class RowKey : IEqualityComparer<string[]>
{
    public bool Equals(string[]? a, string[]? b) => a![0] == b![0] && a[1] == b[1];
    public int GetHashCode(string[] f) => HashCode.Combine(f[0], f[1]);
}

static class Power
{
    public const uint Continuous = 0x80000000, SystemRequired = 0x00000001;
    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    public static extern uint SetThreadExecutionState(uint flags);
}
