"""Türkiye geneli sınır katmanı: YSK muhtarlıkları için mahalle poligonu seçimi + il/ilçe katmanları.

WSL'de çalışır (~/secim-build/.venv). Proje dosyalarını /mnt/c üzerinden SALT OKUNUR kullanır;
büyük ara çıktılar ~/secim-build/out altına yazılır (OneDrive dışında).

Girdiler
    ~/secim-build/osm_admin.parquet                         (osm_extract_admin.py; Geofabrik PBF)
    data/staging/match/muhtarlik_birlesik.parquet           (YSK muhtarlık evreni + TKGM ad eşleşmesi)
    data/staging/match/tkgm_mahalle_geom.parquet            (TKGM mahalle/köy geometrileri)
    data/staging/match/ilce_match.parquet                   (YSK ilçe ↔ TKGM ilçe)
    data/raw/tkgm/mahalle/*.jsonl.gz                        (TKGM il ve ilçe geometrileri)

Kurallar (uydurma yok)
    • OSM admin_level=8 poligonu → temsil noktası → TKGM ilçe poligonu → ilçe içinde normalize ad ile eşleşme.
      Aynı ilçede aynı ada birden çok OSM poligonu varsa eşleştirme yapılmaz (belirsiz).
    • Sınır seçimi: OSM > TKGM > yok. Aynı poligon birden çok muhtarlığa düşerse hiçbirine çizilmez (paylaşımlı).
    • Kalite sınıfı (sinir_kalite):
        osm_dogrulandi  OSM ve TKGM birlikte var, IoU ≥ 0.8
        osm             OSM var (TKGM yok ya da IoU < 0.8)
        tkgm_koy        yalnız TKGM, birim köy
        tkgm            yalnız TKGM, mahalle, ilçede kadastro riski işareti yok
        tkgm_riskli     yalnız TKGM, mahalle, ilçede kadastro riski var (kentte idari sınırla farklı olabilir)
        yok             sınır yok (sinir_neden: eslesme_yok | tkgm_geometri_bos | belirsiz | paylasimli)
    • İlçe kadastro riski: aynı ilçede OSM+TKGM ikisi de olan mahallelerde medyan IoU < 0.6 VEYA
      ilçedeki TKGM birim sayısı < 0.7 × YSK mahalle sayısı.

Çıktılar (~/secim-build/out)
    mahalle.geojsonl, ilce.geojsonl, il.geojsonl   tippecanoe girdileri (feature id: muhtarlik_ID / YSK ilce_ID / plaka)
    sinir_tablosu.parquet                           her muhtarlık için seçim, kalite, IoU, neden
    sinir_ozet.json                                 kapsama ve kalite özeti
"""
import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely import STRtree
from shapely.geometry import mapping, shape

PROJ = Path(os.environ.get("SECIM_PROJ", Path(__file__).resolve().parent.parent))
BUILD = Path(os.path.expanduser("~/secim-build"))
OUT = BUILD / "out"
sys.path.insert(0, str(PROJ / "scripts"))
from match_mahalle import norm  # noqa: E402

IOU_DOGRU = 0.8
RISK_IOU = 0.6
RISK_ORAN = 0.7
COORD_DEC = 6


def key(name):
    return norm(name)[0].replace(" ", "") if isinstance(name, str) else ""


def valid(g):
    return g if g is None or g.is_valid else shapely.make_valid(g, method="structure", keep_collapsed=False)


def polys_only(g):
    """make_valid sonrası çizgi/nokta parçalarını at; yalnız alan geometrisi kalsın."""
    if g is None or g.is_empty:
        return None
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    parts = [p for p in getattr(g, "geoms", []) if p.geom_type in ("Polygon", "MultiPolygon")]
    return shapely.union_all(parts) if parts else None


def iou(a, b):
    try:
        u = a.union(b).area
        return round(a.intersection(b).area / u, 3) if u else None
    except shapely.errors.GEOSException:
        return None


def tkgm_il_ilce():
    il, ilce = [], []
    d = PROJ / "data/raw/tkgm/mahalle"
    for line in gzip.open(d / "il_list.jsonl.gz", "rt", encoding="utf-8"):
        for f in json.loads(json.loads(line)["body"])["features"]:
            il.append({"tkgm_il_id": f["properties"]["id"], "ad": f["properties"]["text"], "geom": f.get("geometry")})
    for f in sorted(d.glob("il[0-9]*.jsonl.gz")):
        for line in gzip.open(f, "rt", encoding="utf-8"):
            r = json.loads(line)
            if r["kind"] == "ilce_list":
                for ft in json.loads(r["body"])["features"]:
                    ilce.append({"tkgm_il_id": r["params"]["il"], "tkgm_ilce_id": ft["properties"]["id"],
                                 "ad": ft["properties"]["text"], "geom": ft.get("geometry")})
    il, ilce = pd.DataFrame(il), pd.DataFrame(ilce)
    for d_ in (il, ilce):
        d_["geom"] = [polys_only(valid(shape(g))) if g else None for g in d_["geom"]]
    return il, ilce


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m = pd.read_parquet(PROJ / "data/staging/match/muhtarlik_birlesik.parquet")
    m = m[~m.muhtarlik_ADI.str.contains("CEZA", na=False)].drop_duplicates("muhtarlik_ID").reset_index(drop=True)
    ilce_match = pd.read_parquet(PROJ / "data/staging/match/ilce_match.parquet")
    tk_geom = pd.read_parquet(PROJ / "data/staging/match/tkgm_mahalle_geom.parquet")
    tk_attr = pd.read_parquet(PROJ / "data/staging/match/tkgm_mahalle_attrs.parquet")
    tk_il, tk_ilce = tkgm_il_ilce()
    print(f"YSK muhtarlık (cezaevi hariç): {len(m):,} | TKGM ilçe: {len(tk_ilce)} | TKGM il: {len(tk_il)}")

    # ---- OSM admin_level=8 → TKGM ilçe ----
    osm = pd.read_parquet(BUILD / "osm_admin.parquet")
    o8 = osm[osm.admin_level == 8].copy()
    o8["geom"] = [polys_only(valid(g)) for g in shapely.from_wkb(o8.wkb.values)]
    o8 = o8[o8.geom.notna()].reset_index(drop=True)
    ilce_geoms = tk_ilce.dropna(subset=["geom"]).reset_index(drop=True)
    tree = STRtree(ilce_geoms.geom.values)
    pts = shapely.point_on_surface(o8.geom.values)
    pi, gi = tree.query(pts, predicate="within")
    o8["tkgm_ilce_id"] = pd.Series(ilce_geoms.tkgm_ilce_id.values[gi], index=pi).groupby(level=0).first()
    o8["ad"] = o8["name_tr"].fillna(o8["name"])
    o8["key"] = o8["ad"].map(key)
    print(f"OSM admin8: {len(o8):,} poligon, ilçeye yerleşen {o8.tkgm_ilce_id.notna().sum():,}")
    osm_by = {k: g for k, g in o8.dropna(subset=["tkgm_ilce_id"]).groupby("tkgm_ilce_id")}

    # ---- YSK muhtarlık ↔ OSM (ad, ilçe içi) ----
    k1 = m.muhtarlik_ADI.fillna("").map(key)
    k2 = [key(n.split("-", 1)[1]) if b and "-" in n else None for n, b in zip(m.muhtarlik_ADI.fillna(""), m.belde_ID)]
    osm_idx, osm_neden, osm_tam = [], [], []
    for i, r in enumerate(m.itertuples()):
        g = osm_by.get(r.tkgm_ilce_id)
        hit, neden, tam = None, "eslesme_yok", False
        if g is not None:
            for j, k in enumerate((k1[i], k2[i])):
                if not k:
                    continue
                c = g[g.key == k]
                if len(c) == 1:
                    hit, tam = c.index[0], j == 0  # tam = önek atılmadan, tam adla eşleşti
                    break
                if len(c) > 1:
                    neden = "belirsiz"
        osm_idx.append(hit)
        osm_neden.append(None if hit is not None else neden)
        osm_tam.append(tam)
    m["osm_row"] = osm_idx
    m["osm_tam"] = osm_tam
    m["osm_id_pbf"] = [o8.osm_id[i] if i is not None else None for i in osm_idx]
    m["osm_type"] = [o8.osm_type[i] if i is not None else None for i in osm_idx]

    # ---- TKGM geometri ----
    tk_ok = m.method.isin(["exact", "exact_type", "fuzzy"]) & m.tkgm_mahalle_id.notna()
    tg_map = dict(zip(tk_geom.tkgm_mahalle_id, tk_geom.geometry_geojson))
    m["tkgm_geom"] = [polys_only(valid(shape(json.loads(tg_map[t])))) if ok and tg_map.get(t, "null") != "null" else None
                      for t, ok in zip(m.tkgm_mahalle_id, tk_ok)]
    m["osm_geom"] = [o8.geom[i] if i is not None else None for i in osm_idx]

    # Paylaşımlı poligonlar: aynı OSM/TKGM poligonu birden çok muhtarlığa düşerse, talep edenler arasında
    # TEK bir "güçlü" aday varsa (belde dışı + tam ad / tam eşleşme) poligon ona verilir; aksi halde kimseye.
    def coz(poly_col, geom_col, guclu, flag):
        m[flag] = False
        claimed = m[m[geom_col].notna()]
        for _, grp in claimed.groupby(poly_col):
            if len(grp) < 2:
                continue
            g_ = grp[guclu.loc[grp.index]]
            kazanan = g_.index[0] if len(g_) == 1 else None
            for ix in grp.index:
                if ix != kazanan:
                    m.at[ix, geom_col] = None
                    m.at[ix, flag] = True
    coz("osm_row", "osm_geom", (m.belde_ID == 0) & m.osm_tam, "osm_paylasimli")
    coz("tkgm_mahalle_id", "tkgm_geom", (m.belde_ID == 0) & (m.method == "exact"), "tkgm_paylasimli")

    m["iou"] = [iou(a, b) if a is not None and b is not None else None for a, b in zip(m.osm_geom, m.tkgm_geom)]

    # ---- ilçe kadastro riski ----
    mah = m[m.kind != "koy"]
    ilce_stats = pd.DataFrame({
        "medyan_iou": mah.groupby("tkgm_ilce_id").iou.median(),
        "ysk_mahalle": mah.groupby("tkgm_ilce_id").size(),
        "tkgm_birim": tk_attr[tk_attr.kind != "koy"].groupby("tkgm_ilce_id").size(),
    })
    ilce_stats["risk"] = (ilce_stats.medyan_iou < RISK_IOU) | (
        ilce_stats.tkgm_birim.fillna(0) < RISK_ORAN * ilce_stats.ysk_mahalle.fillna(0))
    risk = ilce_stats.risk.to_dict()

    # ---- seçim ----
    secim, kalite, neden = [], [], []
    for r in m.itertuples():
        if r.osm_geom is not None:
            secim.append("OSM")
            kalite.append("osm_dogrulandi" if r.iou is not None and r.iou >= IOU_DOGRU else "osm")
            neden.append(None)
        elif r.tkgm_geom is not None:
            secim.append("TKGM")
            kalite.append("tkgm_koy" if r.kind == "koy" else ("tkgm_riskli" if risk.get(r.tkgm_ilce_id) else "tkgm"))
            neden.append(None)
        else:
            secim.append(None)
            kalite.append("yok")
            tk_bos = r.method in ("exact", "exact_type", "fuzzy") and not r.tkgm_geometri_var
            neden.append("paylasimli" if (r.osm_paylasimli or r.tkgm_paylasimli) else
                         "belirsiz" if (osm_neden_ := osm_neden[r.Index]) == "belirsiz" or r.method == "ambiguous" else
                         "tkgm_geometri_bos" if tk_bos else "eslesme_yok")
    m["sinir_kaynagi"], m["sinir_kalite"], m["sinir_neden"] = secim, kalite, neden
    m["geom"] = [a if a is not None else b for a, b in zip(m.osm_geom, m.tkgm_geom)]

    # ---- çakışma (seçilen poligonlar arasında) ----
    sel = m[m.geom.notna()]
    g_arr = sel.geom.values
    t2 = STRtree(g_arr)
    a_idx, b_idx = t2.query(g_arr, predicate="intersects")
    msk = a_idx < b_idx
    a_idx, b_idx = a_idx[msk], b_idx[msk]
    inter = shapely.area(shapely.intersection(g_arr[a_idx], g_arr[b_idx]))
    small = np.minimum(shapely.area(g_arr[a_idx]), shapely.area(g_arr[b_idx]))
    oran = np.divide(inter, small, out=np.zeros_like(inter), where=small > 0)
    cak = oran > 0.05
    # Çakışma türü: oran > 0.95 → küçük poligon "kapsanan", büyük "kapsayan" (genellikle güncellenmemiş eski
    # üst poligon); 0.05–0.95 → "kismi". Geometri DEĞİŞTİRİLMEZ; istemcide küçük poligon üstte çizilir.
    ids = sel.muhtarlik_ID.values
    area = shapely.area(g_arr)
    a_c, b_c, o_c = a_idx[cak], b_idx[cak], oran[cak]
    kucuk = np.where(area[a_c] <= area[b_c], a_c, b_c)
    buyuk = np.where(area[a_c] <= area[b_c], b_c, a_c)
    tur = {}
    for k_, b_, o_ in zip(ids[kucuk], ids[buyuk], o_c):
        if o_ > 0.95:
            tur[k_] = "kapsanan"
            tur.setdefault(b_, "kapsayan") if tur.get(b_) != "kapsanan" else None
        else:
            tur.setdefault(k_, "kismi")
            tur.setdefault(b_, "kismi")
    m["cakisma"] = m.muhtarlik_ID.map(tur)
    cak_pairs = pd.DataFrame({"kucuk": ids[kucuk], "buyuk": ids[buyuk], "oran": o_c.round(3)})

    # ---- yazım ----
    def fc_line(fid, props, g):
        g = shapely.set_precision(shapely.force_2d(g), 10 ** -COORD_DEC)  # bazı TKGM geometrileri 3B (z=0)
        return json.dumps({"type": "Feature", "id": int(fid), "properties": props, "geometry": mapping(g)},
                          ensure_ascii=False, separators=(",", ":"))

    with open(OUT / "mahalle.geojsonl", "w", encoding="utf-8") as f:
        for r in m[m.geom.notna()].itertuples():
            props = {"il": int(r.il_ID), "ilce": int(r.ilce_ID), "ad": r.muhtarlik_ADI, "k": r.sinir_kalite}
            if isinstance(r.cakisma, str):
                props["c"] = r.cakisma  # kapsayan | kapsanan | kismi
            f.write(fc_line(r.muhtarlik_ID, props, r.geom) + "\n")

    # ---- il ve ilçe katmanları: TKGM; TKGM geometrisi yoksa OSM (admin_level 4 / 6) ----
    def osm_poly(level):
        d = osm[osm.admin_level == level].copy()
        d["geom"] = [polys_only(valid(g)) for g in shapely.from_wkb(d.wkb.values)]
        d["key"] = d["name_tr"].fillna(d["name"]).map(key)
        return d[d.geom.notna()].reset_index(drop=True)
    o4, o6 = osm_poly(4), osm_poly(6)

    il_rows = {}
    il_map = ilce_match.drop_duplicates("il_ID").set_index("tkgm_il_id")[["il_ID", "il_ADI"]]
    tk_il_geom = dict(zip(tk_il.tkgm_il_id, tk_il.geom))
    for tkid, x in il_map.iterrows():
        g, src = tk_il_geom.get(tkid), "TKGM"
        if g is None:
            c = o4[o4.key == key(x.il_ADI)]
            g, src = (c.geom.iloc[0], f"OSM r{c.osm_id.iloc[0]}") if len(c) == 1 else (None, None)
        il_rows[int(x.il_ID)] = (x.il_ADI, g, src)

    tki = dict(zip(tk_ilce.tkgm_ilce_id, tk_ilce.geom))
    ilce_rows = {}
    for r in ilce_match.itertuples():
        g, src = (tki.get(r.tkgm_ilce_id), "TKGM") if pd.notna(r.tkgm_ilce_id) else (None, None)
        if g is None:
            # OSM admin6: ilçe adı (il adı öneki atılmış "X MERKEZ" dahil) + temsil noktası ilin içinde
            il_g = il_rows.get(int(r.il_ID), (None, None, None))[1]
            ks = {key(r.ilce_ADI), key(r.ilce_ADI.replace(r.il_ADI + " ", "", 1))}
            c = o6[o6.key.isin(ks)]
            if il_g is not None and len(c):
                c = c[[il_g.contains(shapely.point_on_surface(gg)) for gg in c.geom]]
            g, src = (c.geom.iloc[0], f"OSM r{c.osm_id.iloc[0]}") if len(c) == 1 else (None, None)
        ilce_rows[int(r.ilce_ID)] = (int(r.il_ID), r.ilce_ADI, g, src)

    with open(OUT / "ilce.geojsonl", "w", encoding="utf-8") as f:
        for iid, (il, ad, g, src) in ilce_rows.items():
            if g is not None:
                f.write(fc_line(iid, {"il": il, "ad": ad}, g) + "\n")
    with open(OUT / "il.geojsonl", "w", encoding="utf-8") as f:
        for il, (ad, g, src) in il_rows.items():
            if g is not None:
                f.write(fc_line(il, {"il": il, "ad": ad}, g) + "\n")
    n_ilce = sum(g is not None for _, _, g, _ in ilce_rows.values())
    n_il = sum(g is not None for _, g, _ in il_rows.values())
    il_kaynak = {k: v[2] for k, v in il_rows.items()}
    ilce_kaynak = {k: v[3] for k, v in ilce_rows.items()}
    pd.DataFrame([{"ilce_ID": k, "il_ID": v[0], "ilce_ADI": v[1], "kaynak": v[3]} for k, v in ilce_rows.items()]
                 ).to_parquet(OUT / "ilce_kaynak.parquet", index=False)

    keep = ["il_ID", "il_ADI", "ilce_ID", "ilce_ADI", "belde_ID", "muhtarlik_ID", "muhtarlik_ADI", "kind", "secmen",
            "sandik_sayisi", "tkgm_ilce_id", "tkgm_mahalle_id", "method", "tkgm_geometri_var", "osm_id_pbf", "osm_type",
            "iou", "sinir_kaynagi", "sinir_kalite", "sinir_neden", "cakisma", "osm_paylasimli", "tkgm_paylasimli"]
    m["bbox"] = [list(np.round(g.bounds, 5)) if g is not None else None for g in m.geom]
    m[keep + ["bbox"]].to_parquet(OUT / "sinir_tablosu.parquet", index=False)
    cak_pairs.to_parquet(OUT / "cakisma_ciftleri.parquet", index=False)
    ilce_stats.reset_index().to_parquet(OUT / "ilce_kadastro_risk.parquet", index=False)

    tot = m.secmen.sum()
    ozet = {
        "muhtarlik": int(len(m)), "poligonlu": int(m.geom.notna().sum()),
        "kalite_sayi": m.sinir_kalite.value_counts().to_dict(),
        "kalite_secmen_pay": (m.groupby("sinir_kalite").secmen.sum() / tot).round(4).to_dict(),
        "neden_sayi": m.sinir_neden.value_counts().to_dict(),
        "secmen_kapsama": round(float(m.loc[m.geom.notna(), "secmen"].sum() / tot), 4),
        "cakisma_cift": int(len(cak_pairs)), "cakisma_turu": m.cakisma.value_counts().to_dict(),
        "il_kaynak_farkli": {k: v for k, v in il_kaynak.items() if v != "TKGM"},
        "ilce_kaynak_farkli": {k: v for k, v in ilce_kaynak.items() if v != "TKGM"},
        "riskli_ilce": int(ilce_stats.risk.sum()), "ilce_poligon": n_ilce, "il_poligon": n_il,
        "osm_admin8": int(len(o8)), "osm_eslesen": int(m.osm_row.notna().sum()),
        "iou_medyan": float(m.iou.median()), "iou_n": int(m.iou.notna().sum()),
    }
    (OUT / "sinir_ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")

    # İl bazında kapsama (seçmen ağırlıklı) — rapor için
    il_k = m.assign(poligonlu=m.geom.notna(), w=m.secmen).groupby(["il_ID", "il_ADI"]).apply(lambda d: pd.Series({
        "muhtarlik": len(d), "poligonlu": int(d.poligonlu.sum()),
        "secmen_kapsama": round(d.loc[d.poligonlu, "w"].sum() / d.w.sum(), 4),
        "osm_pay": round(d.loc[d.sinir_kaynagi == "OSM", "w"].sum() / d.w.sum(), 4),
        "riskli_pay": round(d.loc[d.sinir_kalite == "tkgm_riskli", "w"].sum() / d.w.sum(), 4)}),
        include_groups=False).reset_index()
    il_k.to_csv(OUT / "il_kapsama.csv", index=False, encoding="utf-8-sig")

    # Küçük çıktılar projeye (büyük geojsonl/pmtiles OneDrive dışında kalır)
    dst = PROJ / "data/staging/national"
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("sinir_tablosu.parquet", "sinir_ozet.json", "cakisma_ciftleri.parquet", "ilce_kadastro_risk.parquet",
                 "ilce_kaynak.parquet", "il_kapsama.csv"):
        (dst / name).write_bytes((OUT / name).read_bytes())
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    print("en düşük kapsamlı 8 il:\n", il_k.sort_values("secmen_kapsama").head(8).to_string(index=False))


if __name__ == "__main__":
    main()
