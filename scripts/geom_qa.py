"""TKGM mahalle/köy geometrilerinin kalite özeti."""
import gzip, json
from pathlib import Path
import numpy as np
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely import STRtree

ROOT = Path(__file__).resolve().parent.parent
geoms, ids, il_of, NULLS = [], [], [], []
for f in sorted((ROOT / "data/raw/tkgm/mahalle").glob("il[0-9]*.jsonl.gz")):
    for line in gzip.open(f, "rt", encoding="utf-8"):
        r = json.loads(line)
        if r["kind"] != "mahalle_list":
            continue
        for ft in json.loads(r["body"])["features"]:
            if not ft.get("geometry"):
                NULLS.append((r["params"]["il"], r["params"]["ilce_adi"], ft["properties"]["text"])); continue
            geoms.append(shape(ft["geometry"])); ids.append(ft["properties"]["id"]); il_of.append(r["params"]["il"])
print("geometrisi boş (null) kayıt:", len(NULLS), NULLS[:10])
print("poligon:", len(geoms), "tekil id:", len(set(ids)))
types = {}
for g in geoms: types[g.geom_type] = types.get(g.geom_type, 0) + 1
print("geometri tipleri:", types)
print("geçersiz geometri:", sum(not g.is_valid for g in geoms), "boş:", sum(g.is_empty for g in geoms))
nv = np.array([len(g.exterior.coords) if g.geom_type == "Polygon" else sum(len(p.exterior.coords) for p in g.geoms) for g in geoms])
print("köşe sayısı: medyan", int(np.median(nv)), "p95", int(np.percentile(nv, 95)), "maks", nv.max(), "toplam", nv.sum())
# koordinat hassasiyeti
c = geoms[0].exterior.coords[0]; print("örnek koordinat:", c)
# alan (yaklaşık, enlem düzeltmeli derece² -> km²)
def km2(g):
    lat = g.centroid.y
    return g.area * (111.32 ** 2) * np.cos(np.radians(lat))
tot = sum(km2(g) for g in geoms)
print(f"toplam alan ≈ {tot:,.0f} km² (Türkiye yüzölçümü ≈ 783.562 km², göller dahil)")
# örtüşme örneklemi: ilk 5000 poligonda komşu kesişim alanı
tree = STRtree(geoms)
over = 0; checked = 0
for i in range(0, len(geoms), 10):
    g = geoms[i]
    for j in tree.query(g):
        if j <= i: continue
        inter = g.intersection(geoms[j]).area if g.is_valid and geoms[j].is_valid else 0
        if inter > 1e-7: over += 1
    checked += 1
print(f"örtüşme (örneklem {checked} poligon, > ~1000 m²): {over}")

# Örtüşmenin büyüklüğü: kesişim / küçük poligon alanı
from shapely.validation import make_valid
fixed = [g if g.is_valid else g.buffer(0) for g in geoms]
ratios = []
for i in range(0, len(fixed), 10):
    g = fixed[i]
    for j in tree.query(g):
        if j == i: continue
        a = g.intersection(fixed[j]).area
        if a > 0:
            ratios.append(a / min(g.area, fixed[j].area))
ratios = np.array(ratios)
print("kesişen çift (örneklem):", len(ratios))
for t in (0.001, 0.01, 0.05, 0.5, 0.95):
    print(f"  kesişim/küçük alan > {t}: {(ratios > t).sum()}")
