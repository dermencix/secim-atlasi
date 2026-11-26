"""Ordu (il 52) ve Kadıköy (İstanbul) prototipi için web verisi üretir.

Çıktı:
    web/data/mahalle.pmtiles      — tüm alanların mahalle ("mahalle") ve ilçe ("ilce") sınırları, vektör karo
    web/data/{alan}_birimler.json — mahalle öznitelikleri + bbox (detay paneli, tablodan yakınlaştırma)
    web/data/{alan}_sonuc.json    — sonuçlar ve aday adları
    web/data/meta.json

Sınır kuralı (her poligona `sinir_kaynagi` olarak yazılır):
    1. OSM admin_level=8 ilişkisi adla eşleşmişse ve geometrisi kurulabiliyorsa → OSM (idari mahalle)
    2. değilse TKGM geometrisi varsa → TKGM (kadastro tabanlı; kentlerde idari sınırdan farklı olabilir)
    3. hiçbiri yoksa → haritada gösterilmez, "sınırı olmayanlar" listesine girer (sonuç yine verilir)
Her iki kaynak da varsa ikisinin örtüşmesi (IoU) `iou_tkgm_osm` olarak yazılır.
Cezaevi sandıkları haritaya çizilmez; alan toplamına dahildir ve ayrı listelenir.
Sonuçlar sandıkların toplamıdır; hiçbir değer tahmin edilmez.
"""
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from shapely.geometry import LineString, shape
from shapely.ops import polygonize, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from match_mahalle import norm, tr_upper  # noqa: E402
from tiler import write_pmtiles  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STG = ROOT / "data" / "staging"
OUT = ROOT / "web" / "data"
TUR = {6: "Büyükşehir Belediye Başkanlığı", 2: "Belediye Başkanlığı", 3: "Belediye Meclisi"}
ALANLAR = {
    "ordu": {"ad": "Ordu", "alt": "İl geneli · 19 ilçe", "il": 52, "ilce": None, "osm": "osm_tr52_admin8_geom.json.gz"},
    "kadikoy": {"ad": "Kadıköy", "alt": "İstanbul · ilçe", "il": 34, "ilce": "KADIKÖY", "osm": "osm_tr34_admin8_geom.json.gz"},
}


def osm_polys(fname):
    osm = json.loads(gzip.open(ROOT / "data/raw/osm" / fname, "rb").read())
    out = {}
    for e in osm["elements"]:
        lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e.get("members", [])
                 if m["type"] == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
        polys = list(polygonize(unary_union(lines))) if lines else []
        if polys:
            g = unary_union(polys)
            out[e["id"]] = g if g.is_valid else g.buffer(0)
    return out


def tkgm_polys(ids):
    g = pd.read_parquet(STG / "match" / "tkgm_mahalle_geom.parquet")
    g = g[g["tkgm_mahalle_id"].isin(ids) & (g["geometry_geojson"] != "null")]
    out = {}
    for i, gj in zip(g["tkgm_mahalle_id"], g["geometry_geojson"]):
        s = shape(json.loads(gj))
        out[i] = s if s.is_valid else s.buffer(0)
    return out




def ilce_key(ad):
    return norm((ad or "").split(" - ")[0])[0].replace(" ", "")


def aday_sozlugu(il, yil=2024):
    """{(secim_turu, ilce_key | '*'): {sonuçtaki ad: {"aday", "bagimsiz", "liste_basi", "liste_sayisi"}}}

    Aday listelerindeki ilce_KODU, sonuç verisindeki ilce_ID ile aynı kod sistemi değildir; ilçe adıyla eşlenir.
    Partili adaylar sonuçta parti kısa adıyla, bağımsızlar kişi adıyla geçer.
    """
    raw = ROOT / "data" / "raw" / "ysk_aday"

    def load(ep):
        f = raw / f"{yil}_{ep}_il{il}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []  # belde meclis listesi sonradan eklendi

    def anahtar(x):
        return x["adi_SOYADI"] if x["parti_KISA_ADI"] == "BAĞIMSIZ" else x["parti_KISA_ADI"]

    def ik_of(x):
        return ilce_key(x["ilce_ADI"]) + ("|" + ilce_key(x["belde_ADI"]) if x["belde_ADI"] else "")

    d = {}
    for x in load("getBuyuksehirBelediyeBaskanligiAdayListesi"):
        d.setdefault((6, "*"), {})[anahtar(x)] = {"aday": x["adi_SOYADI"], "bagimsiz": x["parti_KISA_ADI"] == "BAĞIMSIZ"}
    for x in load("getIlceBelediyeBaskanligiAdayListesi") + load("getBeldeBelediyeBaskanligiAdayListesi"):
        d.setdefault((2, ik_of(x)), {})[anahtar(x)] = {"aday": x["adi_SOYADI"], "bagimsiz": x["parti_KISA_ADI"] == "BAĞIMSIZ"}
    for x in load("getIlceBelediyeMeclisiAdayListesi") + load("getBeldeBelediyeMeclisiAdayListesi"):
        e = d.setdefault((3, ik_of(x)), {}).setdefault(anahtar(x), {"bagimsiz": x["parti_KISA_ADI"] == "BAĞIMSIZ", "liste_sayisi": 0})
        if x["adaylik_TURU"] in ("ASIL", None):
            e["liste_sayisi"] += 1
            if x["aday_SIRA_NO"] == 1 or (e["bagimsiz"] and "liste_basi" not in e):
                e["liste_basi"] = x["adi_SOYADI"]
    # Aynı partinin farklı kısa yazımları (YSK'nın tam parti adı parti_ADI ile doğrulanmış): ör. 2019'da sonuç
    # başlığı "BBP", meclis listesi "BÜYÜK BİRLİK". Her kayıt, aynı parti_ADI'ye sahip diğer kısa adlarla da erişilebilir.
    al = parti_takma_adlari()
    for tab in d.values():
        for k in list(tab):
            for k2 in al.get(k, ()):
                tab.setdefault(k2, tab[k])
    return d


_TAKMA = None


def parti_takma_adlari():
    """{kısa ad: {aynı tam ada (parti_ADI) sahip diğer kısa adlar}} — tüm indirilmiş aday listelerinden."""
    global _TAKMA
    if _TAKMA is None:
        tam = {}
        for f in (ROOT / "data" / "raw" / "ysk_aday").glob("*_il*.json"):
            for x in json.loads(f.read_text(encoding="utf-8")):
                if x["parti_KISA_ADI"] != "BAĞIMSIZ" and x.get("parti_ADI"):
                    tam.setdefault(x["parti_ADI"], set()).add(x["parti_KISA_ADI"])
        _TAKMA = {k: v - {k} for v in tam.values() if len(v) > 1 for k in v}
    return _TAKMA


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = pd.read_parquet(STG / "ysk_2024" / "sandik.parquet")
    lo = pd.read_parquet(STG / "ysk_2024" / "sandik_oy.parquet")
    agg = pd.read_parquet(STG / "ysk_2024" / "belediye_agg.parquet")
    match = pd.read_parquet(STG / "match" / "muhtarlik_birlesik.parquet")
    tile_mahalle, tile_ilce = [], []
    meta = {"secim": "31 Mart 2024 Mahalli İdareler Genel Seçimi", "secim_id": 20260,
            "kaynak": "YSK Açık Veri Portalı (acikveri.ysk.gov.tr), indirme 16.10.2026", "alanlar": {}}

    for key, a in ALANLAR.items():
        sel = (s.il_ID == a["il"]) & s.secim_TURU.isin(TUR.keys())
        if a["ilce"]:
            sel &= s.ilce_ADI.str.split(" - ").str[0] == a["ilce"]
        ss = s[sel].copy()
        ss["cezaevi"] = ss["cezaevi_ID"] != 0
        ss["fazla"] = ss["oy_KULLANAN_SECMEN_SAYISI"] > ss["secmen_SAYISI"]
        # Harita birimi = (muhtarlik_ID, cezaevi mi). Cezaevi kaydı ev sahibi mahalleden ayrılır.
        ss["birim"] = ss["muhtarlik_ID"].astype(str) + ss["cezaevi"].map({True: "_cezaevi", False: ""})

        # --- geometri ---
        mm = match[match.muhtarlik_ID.isin(ss.muhtarlik_ID)]
        mm = mm[~mm.muhtarlik_ADI.str.contains("CEZA", na=False)].drop_duplicates("muhtarlik_ID")
        op = osm_polys(a["osm"])
        tp = tkgm_polys(set(mm.tkgm_mahalle_id.dropna()))
        feats, sinirsiz, ious, geoms_by_ilce = [], [], [], {}
        ilce_adlari = ss.drop_duplicates("muhtarlik_ID").set_index("muhtarlik_ID")["ilce_ADI"].str.split(" - ").str[0]
        for r in mm.itertuples():
            og = op.get(r.osm_id) if pd.notna(r.osm_id) else None
            tg = tp.get(r.tkgm_mahalle_id) if pd.notna(r.tkgm_mahalle_id) and r.method in ("exact", "exact_type", "fuzzy") else None
            iou = round(og.intersection(tg).area / og.union(tg).area, 3) if og is not None and tg is not None else None
            if iou is not None:
                ious.append(iou)
            geom, src = (og, "OSM") if og is not None else ((tg, "TKGM") if tg is not None else (None, None))
            props = {"id": str(r.muhtarlik_ID), "ad": r.muhtarlik_ADI, "ilce": ilce_adlari.get(r.muhtarlik_ID),
                     "sinir_kaynagi": src, "iou_tkgm_osm": iou, "tkgm_eslesme": r.method,
                     "osm_id": int(r.osm_id) if pd.notna(r.osm_id) else None,
                     "tkgm_id": int(r.tkgm_mahalle_id) if pd.notna(r.tkgm_mahalle_id) else None}
            if geom is None or geom.is_empty:
                sinirsiz.append(props)
            else:
                props["bbox"] = [round(v, 5) for v in geom.bounds]
                feats.append(props)
                # Karoya yalnızca etkileşim için gereken küçük öznitelikler; gerisi birimler.json'da
                tile_mahalle.append((geom, {"alan": key, "ad": props["ad"], "ilce": props["ilce"]}, int(r.muhtarlik_ID)))
                geoms_by_ilce.setdefault(props["ilce"], []).append(geom)
        for ilce, gs in geoms_by_ilce.items():
            tile_ilce.append((unary_union(gs).buffer(0), {"alan": key, "ilce": ilce}, len(tile_ilce) + 1))
        allb = [f["bbox"] for f in feats]
        bbox = [min(b[0] for b in allb), min(b[1] for b in allb), max(b[2] for b in allb), max(b[3] for b in allb)]
        (OUT / f"{key}_birimler.json").write_text(json.dumps({f["id"]: f for f in feats}, ensure_ascii=False,
                                                            separators=(",", ":")), encoding="utf-8")

        # --- sonuçlar ---
        v = lo[lo.baslikta_var & lo.sandik_ID.isin(ss.sandik_ID)].merge(
            ss[["secim_TURU", "sandik_ID", "birim"]], on=["secim_TURU", "sandik_ID"])
        adaylar = aday_sozlugu(a["il"])
        contests = {}
        for t, label in TUR.items():
            st = ss[ss.secim_TURU == t]
            if st.empty:
                continue
            g = st.groupby("birim").agg(ad=("muhtarlik_ADI", "first"), ilce=("ilce_ADI", "first"), muhtarlik_ID=("muhtarlik_ID", "first"),
                                        cezaevi=("cezaevi", "any"), sandik=("sandik_ID", "nunique"), secmen=("secmen_SAYISI", "sum"),
                                        oy_kullanan=("oy_KULLANAN_SECMEN_SAYISI", "sum"), gecerli=("gecerli_OY_TOPLAMI", "sum"),
                                        gecersiz=("gecersiz_OY_TOPLAMI", "sum"), fazla_oy_sandik=("fazla", "sum"))
            vt = v[v.secim_TURU == t].groupby(["birim", "ad"])["oy"].sum().reset_index()
            oylar = {b: sorted([[n, int(o)] for n, o in zip(d["ad"], d["oy"]) if o > 0], key=lambda x: -x[1])
                     for b, d in vt.groupby("birim")}
            birimler = {}
            for b, r in g.iterrows():
                birimler[b] = {"ad": r.ad, "ilce": r.ilce, "ik": "*" if t == 6 else ilce_key(r.ilce), "muhtarlik_id": int(r.muhtarlik_ID), "cezaevi": bool(r.cezaevi),
                               "sandik": int(r.sandik), "secmen": int(r.secmen), "oy_kullanan": int(r.oy_kullanan),
                               "gecerli": int(r.gecerli), "gecersiz": int(r.gecersiz),
                               "fazla_oy_sandik": int(r.fazla_oy_sandik), "oylar": oylar.get(b, [])}
            tot = vt.groupby("ad")["oy"].sum().sort_values(ascending=False)
            # Aday adları: sonuçtaki her (çevre, ad) için listeden karşılık; eşleşmeyenler raporlanır
            st_ik = st.assign(ik=["*" if t == 6 else ilce_key(x) for x in st.ilce_ADI])
            vt_ik = vt.merge(st_ik.drop_duplicates("birim")[["birim", "ik"]], on="birim")
            ad_out, eksik = {}, []
            for ik, grp in vt_ik.groupby("ik"):
                # Parti kısa adı listeler arasında farklı yazılabiliyor ("DEM Parti" / "DEM PARTİ"): Türkçe büyük harfle karşılaştır
                kaynak = {tr_upper(k): v for k, v in adaylar.get((t, ik), {}).items()}
                ad_out[ik] = {n: kaynak[tr_upper(n)] for n in set(grp["ad"]) if tr_upper(n) in kaynak}
                eksik += [(ik, n) for n in set(grp["ad"]) if tr_upper(n) not in kaynak]
            print(f"  {key} t{t}: aday eşleşmesi {sum(len(v) for v in ad_out.values())}, eksik {len(eksik)} {eksik[:5]}")
            # Kontrol: sandık toplamı = YSK'nın kendi belediye/ilçe toplamı
            a2 = agg[(agg.secim_turu == t) & (agg.il_ID == a["il"])]
            if a["ilce"]:
                a2 = a2[a2.ilce_ADI.str.split(" - ").str[0] == a["ilce"]]
            assert int(a2.gecerli_OY_TOPLAMI.sum()) == int(st.gecerli_OY_TOPLAMI.sum()), (key, t)
            contests[str(t)] = {
                "ad": label, "birimler": birimler,
                "toplam": {"secmen": int(st.secmen_SAYISI.sum()), "oy_kullanan": int(st.oy_KULLANAN_SECMEN_SAYISI.sum()),
                           "gecerli": int(st.gecerli_OY_TOPLAMI.sum()), "gecersiz": int(st.gecersiz_OY_TOPLAMI.sum()),
                           "sandik": int(st.sandik_ID.nunique()), "oylar": [[n, int(o)] for n, o in tot.items() if o > 0]},
                "ysk_toplam_eslesti": True, "adaylar": ad_out,
            }
        (OUT / f"{key}_sonuc.json").write_text(json.dumps({"alan": key, "secimler": contests}, ensure_ascii=False,
                                                          separators=(",", ":")), encoding="utf-8")
        src_counts = pd.Series([f["sinir_kaynagi"] for f in feats]).value_counts().to_dict()
        meta["alanlar"][key] = {"ad": a["ad"], "alt": a["alt"], "poligon": len(feats), "sinir_kaynagi": src_counts, "bbox": bbox,
                                "sinirsiz": sinirsiz, "secimler": list(contests.keys())}
        print(f"{key}: {len(feats)} poligon {src_counts}, sınırsız {len(sinirsiz)}, "
              f"IoU medyan {pd.Series(ious).median() if ious else None} (n={len(ious)}), "
              f"IoU<0.5: {sum(i < 0.5 for i in ious)}")
    stats, nbytes = write_pmtiles(OUT / "mahalle.pmtiles", {"mahalle": tile_mahalle, "ilce": tile_ilce},
                                  minzoom=5, maxzoom=14, name="secim-2024-prototip",
                                  attribution="Sınırlar © OpenStreetMap katkıcıları (ODbL), TKGM")
    print("karo sayısı (zoom):", stats, "| karo verisi:", round(nbytes / 1e6, 2), "MB (gzip)")
    for old in OUT.glob("*.geojson"):
        old.unlink()
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
