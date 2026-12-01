// Read-only export of the live client's item and nano records (via TinkerParse's AODb libraries) to JSON lines.
//   dotnet run -- "C:/Funcom/Anarchy Online" HARVEST/aodb/records.jsonl   (uses the AODb libraries of a local TinkerParse build)
using System.Text.Json;
using AODb.Common;
using AODb.Data;
using AODb.Data.TemplateData;
var rdb = new RdbController(args[0]);
using var w = new StreamWriter(args[1]);
int n = 0, bad = 0;
foreach (var (type, kind) in new[] { (1000020, "item"), (1040005, "nano") })
{
    foreach (int id in rdb.RecordTypeToId[type].Keys)
    {
        try
        {
            var r = rdb.Get(type, id);
            if (r == null) continue;
            List<StatValue> sv; string name, desc; ActionData ad;
            if (kind == "item") { var it = new Item(); it.PopulateFromStream(r); sv = it.StatValues; name = it.Name; desc = it.Description; ad = it.ActionData; }
            else { var np = new NanoProgram(); np.PopulateFromStream(r); sv = np.StatValues; name = np.Name; desc = np.Description; ad = np.ActionData; }
            var stats = new Dictionary<string, int>();
            foreach (var v in sv ?? new()) stats[v.Stat.ToString()] = v.RawValue;
            var acts = (ad?.Actions ?? new()).Select(a => new { a = a.Action.ToString(),
                c = (a.Criteria ?? new()).Select(c => new object[] { c.Value1, c.Value2, c.Operator.ToString(), ((Stat)c.Value1).ToString() }).ToList() }).ToList();
            w.WriteLine(JsonSerializer.Serialize(new { t = kind, id, name, desc, stats, acts }));
            n++;
        }
        catch { bad++; }
    }
}
Console.WriteLine($"{n} records written, {bad} unreadable");
