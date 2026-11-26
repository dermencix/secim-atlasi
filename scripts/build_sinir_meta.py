"""Sınır kalite sayfası (web/sinir.html) için küçük özet: web/data/sinir_meta.json.

Girdiler: ~/secim-build/out/il.geojsonl (il bbox) + data/staging/national/{sinir_ozet.json, il_kapsama.csv,
          karo_istatistik.json}. WSL ya da Windows'ta çalışır.
"""
import json
import os
from pathlib import Path

import pandas as pd

PROJ = Path(os.environ.get("SECIM_PROJ", Path(__file__).resolve().parent.parent))
OUT = Path(os.path.expanduser("~/secim-build/out"))
NAT = PROJ / "data/staging/national"


def bbox(coords, b):
    if isinstance(coords[0], (int, float)):
        b[0], b[1] = min(b[0], coords[0]), min(b[1], coords[1])
        b[2], b[3] = max(b[2], coords[0]), max(b[3], coords[1])
    else:
        for c in coords:
            bbox(c, b)
    return b


il_bbox = {}
for line in open(OUT / "il.geojsonl", encoding="utf-8"):
    f = json.loads(line)
    il_bbox[f["id"]] = [round(v, 4) for v in bbox(f["geometry"]["coordinates"], [180, 90, -180, -90])]

ilce_bbox = {}
for line in open(OUT / "ilce.geojsonl", encoding="utf-8"):
    f = json.loads(line)
    ilce_bbox[f["id"]] = [round(v, 4) for v in bbox(f["geometry"]["coordinates"], [180, 90, -180, -90])]
(NAT / "bbox.json").write_text(json.dumps({"il": il_bbox, "ilce": ilce_bbox}), encoding="utf-8")

il = pd.read_csv(NAT / "il_kapsama.csv")
il["bbox"] = il.il_ID.map(il_bbox)
meta = {
    "ozet": json.loads((NAT / "sinir_ozet.json").read_text(encoding="utf-8")),
    "karo": json.loads((NAT / "karo_istatistik.json").read_text(encoding="utf-8")),
    "iller": il.to_dict("records"),
    "kaynak": "Sınırlar: OSM (Geofabrik turkey-latest, 17.10.2026) ve TKGM (16.10.2026); muhtarlık evreni YSK 2024",
}
(PROJ / "web/data/sinir_meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("yazıldı:", PROJ / "web/data/sinir_meta.json", len(il), "il")
