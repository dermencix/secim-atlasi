"""Geofabrik Türkiye OSM PBF dosyasından idari sınır poligonlarını çıkarır (WSL'de çalışır).

Girdi : ~/secim-build/raw/turkey-latest.osm.pbf
Çıktı : ~/secim-build/osm_admin.parquet
        sütunlar: osm_type (r/w), osm_id, admin_level, name, name_tr, ref, wikidata, wkb (EPSG:4326)

Yalnızca boundary=administrative ve admin_level ∈ {4, 6, 8} (il, ilçe, mahalle/köy) alınır.
Poligonlar pyosmium'un alan (area) birleştiricisiyle ilişki üyelerinden kurulur; kurulamayan
(kapanmayan/bozuk) ilişkiler sayılır ve raporlanır, tahmini geometri üretilmez.

Kullanım (WSL): ~/secim-build/.venv/bin/python scripts/osm_extract_admin.py [pbf] [çıktı]
"""
import os
import sys
import time

import osmium
import pandas as pd

PBF = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/secim-build/raw/turkey-latest.osm.pbf")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/secim-build/osm_admin.parquet")
LEVELS = {"4", "6", "8"}


def main():
    t0 = time.time()
    wkbfab = osmium.geom.WKBFactory()
    rows, hatali = [], 0
    fp = (osmium.FileProcessor(PBF)
          .with_areas(osmium.filter.TagFilter(("boundary", "administrative")))
          .with_filter(osmium.filter.EntityFilter(osmium.osm.AREA))
          .with_filter(osmium.filter.TagFilter(("boundary", "administrative"))))
    for obj in fp:
        lvl = obj.tags.get("admin_level")
        if lvl not in LEVELS:
            continue
        try:
            wkb = wkbfab.create_multipolygon(obj)
        except Exception:  # geometrisi kurulamayan alan: atlanır ve sayılır
            hatali += 1
            continue
        rows.append({
            "osm_type": "w" if obj.from_way() else "r",
            "osm_id": obj.orig_id(),
            "admin_level": int(lvl),
            "name": obj.tags.get("name"),
            "name_tr": obj.tags.get("name:tr"),
            "ref": obj.tags.get("ref"),
            "wikidata": obj.tags.get("wikidata"),
            "wkb": bytes.fromhex(wkb) if isinstance(wkb, str) else wkb,
        })
    df = pd.DataFrame(rows)
    df.to_parquet(OUT, index=False)
    print(f"{len(df):,} poligon yazıldı ({time.time() - t0:.0f} sn) → {OUT}")
    print("düzeylere göre:", df.groupby("admin_level").size().to_dict())
    print("geometrisi kurulamayan alan:", hatali)


if __name__ == "__main__":
    main()
