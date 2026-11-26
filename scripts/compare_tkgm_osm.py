"""Hem TKGM hem OSM ile ad-eşleşen muhtarlıklarda iki poligonun örtüşmesini (IoU) ölçer (İstanbul örneği)."""
import gzip, json
from pathlib import Path
import numpy as np, pandas as pd
from shapely.geometry import shape, LineString
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parent.parent
osm = json.loads(gzip.open(ROOT / "data/raw/osm/osm_tr34_admin8_geom.json.gz", "rb").read())
og = {}
for e in osm["elements"]:
    lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e.get("members", [])
             if m["type"] == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
    polys = list(polygonize(unary_union(lines)))
    if polys:
        og[e["id"]] = unary_union(polys)
m = pd.read_parquet(ROOT / "data/staging/match/muhtarlik_birlesik.parquet")
m = m[(m.il_ADI == "İSTANBUL")]
tg = pd.read_parquet(ROOT / "data/staging/match/tkgm_mahalle_geom.parquet").set_index("tkgm_mahalle_id")["geometry_geojson"]
res = []
for r in m[m.kaynak == "tkgm+osm"].itertuples():
    if r.osm_id not in og: continue
    a = shape(json.loads(tg[r.tkgm_mahalle_id])); a = a if a.is_valid else a.buffer(0)
    b = og[r.osm_id]
    res.append({"ilce": r.ilce_ADI, "ad": r.muhtarlik_ADI, "iou": a.intersection(b).area / a.union(b).area, "secmen": r.secmen})
d = pd.DataFrame(res)
print("İstanbul'da hem TKGM hem OSM ile eşleşen:", len(d), "| OSM geometrisi kurulabilen OSM ilişkisi:", len(og))
print("IoU dağılımı:", d.iou.describe().round(3).to_dict())
for t in (0.9, 0.8, 0.5, 0.2):
    print(f"  IoU >= {t}: {(d.iou >= t).mean():.1%} (seçmen ağırlıklı {d.loc[d.iou >= t, 'secmen'].sum() / d.secmen.sum():.1%})")
print(d.sort_values("iou").head(8).to_string())
print("İstanbul kaynak dağılımı:", m.kaynak.value_counts().to_dict())
