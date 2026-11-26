"""TKGM ile eşleşmeyen YSK muhtarlıklarını OSM admin_level=8 sınırlarıyla eşleştirmeyi dener.

OSM merkez noktası → TKGM ilçe poligonu (point-in-polygon) ile ilçe belirlenir, sonra ilçe içinde
match_mahalle.py ile aynı normalize ad anahtarı kullanılır. Yalnızca kapsam ölçümü içindir;
OSM geometrisi ayrıca indirilmelidir (ODbL: türetilmiş veritabanı paylaşımında aynı lisans koşulu).

Çıktı: data/staging/match/muhtarlik_birlesik.parquet
"""
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from shapely import STRtree
from shapely.geometry import Point, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from match_mahalle import norm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "staging" / "match"


def key(name):
    return norm(name)[0].replace(" ", "")


def tkgm_ilce_polys():
    geoms, ids = [], []
    for f in sorted((ROOT / "data/raw/tkgm/mahalle").glob("il[0-9]*.jsonl.gz")):
        for line in gzip.open(f, "rt", encoding="utf-8"):
            r = json.loads(line)
            if r["kind"] == "ilce_list":
                for ft in json.loads(r["body"])["features"]:
                    if ft.get("geometry"):
                        g = shape(ft["geometry"])
                        geoms.append(g if g.is_valid else g.buffer(0))
                        ids.append(ft["properties"]["id"])
    return geoms, ids


def main():
    osm = json.loads(gzip.open(ROOT / "data/raw/osm/osm_tr_admin8_tags_center.json.gz", "rb").read())
    rows = []
    for e in osm["elements"]:
        t = e.get("tags", {})
        if "center" in e and t.get("name"):
            rows.append({"osm_id": e["id"], "osm_name": t["name"], "lat": e["center"]["lat"], "lon": e["center"]["lon"],
                         "osm_ref": t.get("ref"), "osm_wikidata": t.get("wikidata")})
    o = pd.DataFrame(rows)
    geoms, ids = tkgm_ilce_polys()
    tree = STRtree(geoms)
    def ilce_of(lon, lat):
        p = Point(lon, lat)
        for j in tree.query(p):
            if geoms[j].contains(p):
                return ids[j]
        return None
    o["tkgm_ilce_id"] = [ilce_of(x, y) for x, y in zip(o.lon, o.lat)]
    o["key"] = o["osm_name"].map(key)
    print("OSM admin8 (adlı):", len(o), "| ilçeye yerleşen:", o["tkgm_ilce_id"].notna().sum())

    m = pd.read_parquet(OUT / "muhtarlik_tkgm.parquet")
    m["k1"] = m["muhtarlik_ADI"].fillna("").map(key)
    m["k2"] = [key(n.split("-", 1)[1]) if b and "-" in n else None for n, b in zip(m["muhtarlik_ADI"].fillna(""), m["belde_ID"])]
    by_ilce = {k: g for k, g in o.groupby("tkgm_ilce_id")}
    osm_id, osm_method = [], []
    for r in m.itertuples():
        g = by_ilce.get(r.tkgm_ilce_id)
        hit = None
        if g is not None:
            for k in (r.k1, r.k2):
                if k:
                    c = g[g["key"] == k]
                    if len(c) == 1:
                        hit = c.iloc[0]["osm_id"]; break
        osm_id.append(hit); osm_method.append("exact" if hit else "unmatched")
    m["osm_id"], m["osm_method"] = osm_id, osm_method

    tk_ok = m["method"].isin(["exact", "exact_type", "fuzzy"]) & m["tkgm_geometri_var"]
    m["kaynak"] = "yok"
    m.loc[m["osm_id"].notna(), "kaynak"] = "osm"
    m.loc[tk_ok, "kaynak"] = "tkgm"
    # Kentsel mahallelerde TKGM kadastro mahallesi olabileceği için OSM de varsa ikisini birlikte işaretle
    m.loc[tk_ok & m["osm_id"].notna(), "kaynak"] = "tkgm+osm"
    m.drop(columns=["k1", "k2"]).to_parquet(OUT / "muhtarlik_birlesik.parquet", index=False)

    tot = m["secmen"].sum()
    print("\nKaynak dağılımı (muhtarlık sayısı / seçmen payı):")
    s = m.groupby("kaynak").agg(n=("muhtarlik_ID", "size"), secmen=("secmen", "sum"))
    s["secmen_pay"] = (s["secmen"] / tot).round(4)
    print(s.to_string())
    print("\nOSM eşleşmesi tek başına:", m["osm_id"].notna().sum(), "muhtarlık,",
          round(m.loc[m["osm_id"].notna(), "secmen"].sum() / tot, 4), "seçmen payı")
    big = m.groupby("il_ADI").apply(lambda d: pd.Series({
        "muhtarlik": len(d),
        "geometrili_pay_secmen": round(d.loc[d["kaynak"] != "yok", "secmen"].sum() / d["secmen"].sum(), 3),
        "osm_pay_secmen": round(d.loc[d["osm_id"].notna(), "secmen"].sum() / d["secmen"].sum(), 3)}))
    big.to_csv(OUT / "il_kapsam.csv")
    print("\nEn düşük kapsamlı 12 il:\n", big.sort_values("geometrili_pay_secmen").head(12).to_string())
    for il in ("İSTANBUL", "ANKARA", "İZMİR"):
        print(il, big.loc[il].to_dict())


if __name__ == "__main__":
    main()
