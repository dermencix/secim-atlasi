"""PMTiles arşivinin zoom bazında karo sayısı ve boyut dağılımı (sıkıştırılmış bayt).

Kullanım: python scripts/pmtiles_stats.py <arsiv.pmtiles> [çıktı.json]
"""
import json
import sys
from collections import defaultdict

from pmtiles.reader import MmapSource, Reader, all_tiles

path = sys.argv[1]
with open(path, "rb") as f:
    r = Reader(MmapSource(f))
    h = r.header()
    by = defaultdict(list)
    worst = {}
    for (z, x, y), data in all_tiles(r.get_bytes):
        by[z].append(len(data))
        if len(data) > worst.get(z, (0,))[0]:
            worst[z] = (len(data), x, y)
out = {}
for z in sorted(by):
    s = sorted(by[z])
    out[z] = {"karo": len(s), "toplam_MB": round(sum(s) / 1e6, 2), "medyan_KB": round(s[len(s) // 2] / 1024, 1),
              "p95_KB": round(s[int(len(s) * 0.95)] / 1024, 1), "maks_KB": round(s[-1] / 1024, 1),
              "maks_karo": f"{z}/{worst[z][1]}/{worst[z][2]}"}
    print(z, out[z])
print("başlık: min/max zoom", h["min_zoom"], h["max_zoom"], "sıkıştırma", h["tile_compression"])
if len(sys.argv) > 2:
    json.dump(out, open(sys.argv[2], "w"), indent=1)
