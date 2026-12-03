// Read-only: dumps the perk records (type 1000036) as hex, one per line; aodb_index.py decodes them.
//   dotnet run -- "C:/Funcom/Anarchy Online" HARVEST/aodb/perks_raw.tsv
using AODb.Common;
var rdb = new RdbController(args[0]);
var ids = rdb.RecordTypeToId[1000036].Keys.OrderBy(x => x).ToList();
Console.WriteLine($"{ids.Count} perk records; first {string.Join(",", ids.Take(10))}");
using var w = new StreamWriter(args[1]);
foreach (int id in ids)
{
    var r = rdb.Get(1000036, id);
    var ms = new MemoryStream(); r.BaseStream.CopyTo(ms);
    w.WriteLine($"{id}\t{Convert.ToHexString(ms.ToArray())}");
}
