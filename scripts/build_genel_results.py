"""Genel oylamaları (milletvekili 8, cumhurbaşkanı 9, halkoylaması 7) harita biçimine dönüştürür.

Girdi: parse_2024.py staging klasörü (sandik/sandik_oy/belediye_agg/ilce_cevre .parquet) + ham klasördeki
t{tür}/yurtdisi.jsonl.gz (yurt dışı ve gümrük toplamları).
Çıktı: SECIM_DATA/sonuc/{anahtar}/ (ör. mv2023, cb2023a) — yerel seçimlerle aynı biçim:
    iller.json   il toplamları (çok çevreli illerde çevreler ayrıca), Türkiye: yurt içi / yurt dışı / toplam
    ilceler.json ilçe toplamları
    il{NN}.json  mahalle/köy birimleri (muhtarlık kimliğiyle 2024 sınırına), sınır bilgisi
Kurallar:
  - Bütün değerler sandık toplamıdır; il ve çevre toplamları YSK'nın kendi toplamıyla karşılaştırılır (assert).
  - Her sandıkta oy toplamı = geçerli oy denetlenir (başlık birleştirmesinde çoğalma olmasın diye; assert).
  - İttifak sütunları (2018+ milletvekili): yalnız ittifak işaretlenmiş oylardır; DAĞITILMAZ, "… (yalnız ittifak)"
    adıyla ayrı satırdır. YSK'nın sandalye hesabındaki dağıtım burada yapılmaz.
  - Yurt dışı ve gümrük oyları yalnız toplamdır; haritada yoktur, Türkiye kartında ayrıca verilir.

Kullanım:
  python -X utf8 scripts/build_genel_results.py --anahtar mv2023 --tur 8 --staging %USERPROFILE%/secim-data/staging/ysk_2023 --raw data/raw/ysk_2023
"""
import argparse
import gzip
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import SAYI, ad_eslestir, birim, oy_ser, yaz, yukle  # noqa: E402
import build_national_results  # noqa: E402

# YSK kesin sonuç ilanının Türkiye toplamı açık verinin sandık toplamından farklı olan oylamalar (kaynak farkı; harita ve
# il/ilçe sonuçları açık veriye dayanır, fark kartta görünür). Değerler ilan belgesinden okundu.
RESMI = {
    "ref2010": ("YSK halkoylaması sonuç tutanağı, 22.09.2010 (gümrük ve ceza infaz kurumu oyları dahil)",
                {"oy_kullanan": 38369099, "gecerli": 37644037, "EVET": 21787244, "HAYIR": 15856793}),
    "cb2018": ("YSK 416/D kesin sonuç duyurusu (yurt içi + yurt dışı + gümrük); fark gümrük kapıları toplamında (ilanda 165.325 geçerli oy)",
               {"oy_kullanan": 51197959, "gecerli": 50068627, "RECEP TAYYİP ERDOĞAN": 26330823, "MUHARREM İNCE": 15340321,
                "MERAL AKŞENER": 3649030, "SELAHATTİN DEMİRTAŞ": 4205794, "TEMEL KARAMOLLAOĞLU": 443704, "DOĞU PERİNÇEK": 98955}),
    "cb2014": ("YSK 2009–2019 seçim istatistikleri kitabı s. 197", {"oy_kullanan": 41283627}),
    "cb2023b": ("YSK 2020–2024 seçim istatistikleri kitabı s. 90", {"oy_kullanan": 54023601}),
}
CEZAEVI_DAHIL = {"ref2010", "mv2011"}  # bkz. build_national_results.CEZAEVI_SECMEN_DAHIL
from build_prototype import ilce_key, parti_takma_adlari  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TUR_AD = {7: "Halkoylaması", 8: "Milletvekili Genel Seçimi", 9: "Cumhurbaşkanı Seçimi"}
ITTIFAK_EK = " (yalnız ittifak)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anahtar", required=True, help="çıktı klasörü adı, ör. mv2023")
    ap.add_argument("--tur", type=int, required=True)
    ap.add_argument("--staging", required=True)
    ap.add_argument("--raw", required=True, help="ham klasör (yurtdisi.jsonl.gz için)")
    ap.add_argument("--secim-ad", default="")
    ap.add_argument("--yil", type=int, required=True)
    a = ap.parse_args()
    t = a.tur
    build_national_results.CEZAEVI_SECMEN_DAHIL = a.anahtar in CEZAEVI_DAHIL
    OUT = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc" / a.anahtar
    OUT.mkdir(parents=True, exist_ok=True)
    STG = ROOT / "data" / "staging"

    s, lo, agg = yukle(Path(a.staging))
    s, lo, agg = s[s.secim_TURU == t].copy(), lo[lo.secim_TURU == t].copy(), agg[agg.secim_turu == t].copy()
    # İttifak sütunları ayrı adla (parti oyu değildir; dağıtılmaz)
    itt = lo.column_NAME.str.startswith("ittifak")
    lo.loc[itt, "ad"] = lo.loc[itt, "ad"] + ITTIFAK_EK
    # ---- sandık başına oy toplamı = geçerli oy (başlık birleştirmesinde çoğalma denetimi) ----
    top = lo.groupby("sandik_ID").oy.sum()
    g = s.set_index("sandik_ID").gecerli_OY_TOPLAMI
    fark = (top.reindex(g.index).fillna(0) - g)
    assert (fark == 0).all(), f"{int((fark != 0).sum())} sandıkta oy toplamı ≠ geçerli oy: {fark[fark != 0].head().to_dict()}"
    notlar = []
    sinir = pd.read_parquet(STG / "national" / "sinir_tablosu.parquet")
    bbox = json.loads((STG / "national" / "bbox.json").read_text(encoding="utf-8"))
    eslesen = ad_eslestir(s, a.yil)
    s["kaynak_mid"] = s.muhtarlik_ID
    s["muhtarlik_ID"] = s.muhtarlik_ID.map(lambda x: eslesen.get(x, x))
    if eslesen:
        notlar.append(f"{len(eslesen):,} muhtarlık kimliği 2024'te yok; aynı ilçede tekil adla 2024 birimine bağlandı.")
    s["cezaevi"] = s.cezaevi_ID != 0
    s["ilce_saf"] = s.ilce_ADI.str.split(" - ").str[0]
    s["ik"] = [ilce_key(x) for x in s.ilce_ADI]
    partiler = sorted(set(lo.loc[lo.column_NAME.str.startswith("parti") & lo.ad.notna(), "ad"]))
    lo = lo.drop(columns="column_NAME").merge(
        s[["sandik_ID", "il_ID", "ilce_ID", "_cevre_id", "muhtarlik_ID", "cezaevi"]], on="sandik_ID")

    # ---- YSK toplamlarıyla kontrol: ilçe düzeyi (il_agg yanıtları, çevre başına istenmiş) ----
    keys = ["il_ID", "ilce_ID"]
    mine = s.groupby(keys)[SAYI].sum()
    ysk = agg[agg.ilce_ID > 0].groupby(keys)[SAYI].sum()
    j = mine.join(ysk, rsuffix="_y", how="outer").fillna(-1)
    bad = j[(j[SAYI].values != j[[c + "_y" for c in SAYI]].values).any(axis=1)]
    assert bad.empty, f"YSK ilçe toplamıyla {len(bad)} uyuşmazlık: {bad.head()}"
    print(f"{a.anahtar}: YSK ilçe toplamlarıyla kontrol — {len(j)} ilçe, 0 uyuşmazlık · sandık başına oy = geçerli ✓")

    cevre_ad = {}
    il_list_f = Path(a.raw) / f"t{t}" / "il_list.jsonl.gz"
    with gzip.open(il_list_f, "rt", encoding="utf-8") as f:
        for x in json.loads(json.loads(f.readline())["body"]):
            cevre_ad[x["secim_CEVRESI_ID"]] = x["il_ADI"]

    iller_out = {"yil": a.yil, "anahtar": a.anahtar, "genel": True, "secim": a.secim_ad or a.anahtar,
                 "kaynak": "YSK Açık Veri Portalı (sandık düzeyi)", "tur_ad": TUR_AD, "notlar": notlar, "partiler": partiler,
                 "parti_takma": {k: sorted(v) for k, v in parti_takma_adlari().items()},
                 "aday_secimi": t in (7, 9), "iller": {}, "turkiye": {}}
    ilceler_out = {}
    sinir_ix = sinir.set_index("muhtarlik_ID")
    sizes = []
    for il, si in s.groupby("il_ID"):
        li = lo[lo.il_ID == il]
        e_il = {"ad": si.il_ADI.iloc[0], "bb": False, "ana": t, "bbox": bbox["il"].get(str(il)),
                "ilce_sayisi": int(si.ilce_ID.nunique()), "ana_sonuc": birim(si, oy_ser(li))}
        if si._cevre_id.nunique() > 1:
            e_il["cevreler"] = [{"ad": cevre_ad.get(c, str(c)), "ilce_sayisi": int(sc.ilce_ID.nunique()),
                                 "ana_sonuc": birim(sc, oy_ser(li[li._cevre_id == c]))} for c, sc in si.groupby("_cevre_id")]
        iller_out["iller"][int(il)] = e_il
        il_obj = {"il": int(il), "ad": e_il["ad"], "ana": t, "yil": a.anahtar, "birimler": {}, "adaylar": {"ana": {}},
                  "muhtarlik": {}, "sinirsiz": [], "beldeler": {}}
        for ilce, sc in si.groupby("ilce_ID"):
            lc = li[li.ilce_ID == ilce]
            e = {"il": int(il), "ad": sc.ilce_saf.iloc[0], "bbox": bbox["ilce"].get(str(ilce)), "ik": sc.ik.iloc[0],
                 "ana_sonuc": birim(sc, oy_ser(lc)), "belde_sayisi": 0}
            if si._cevre_id.nunique() > 1:
                e["cevre"] = cevre_ad.get(sc._cevre_id.iloc[0])
            ilceler_out[int(ilce)] = e
        st = si.copy()
        st["birim"] = st.muhtarlik_ID.astype(str) + st.cezaevi.map({True: "_cezaevi", False: ""})
        lt = li.merge(st[["sandik_ID", "birim"]], on="sandik_ID")
        votes = {b: g_.groupby("ad").oy.sum() for b, g_ in lt.groupby("birim")}
        units = {}
        for b, g_ in st.groupby("birim"):
            u = birim(g_, votes.get(b, pd.Series(dtype=int)))
            u["ik"] = g_.ik.iloc[0]
            units[b] = u
        il_obj["birimler"]["ana"] = units
        for r in si.drop_duplicates(["muhtarlik_ID", "cezaevi"]).itertuples():
            mid = f"{r.muhtarlik_ID}_cezaevi" if r.cezaevi else str(r.muhtarlik_ID)
            m = {"ad": r.muhtarlik_ADI, "ilce": r.ilce_saf, "ilce_id": int(r.ilce_ID), "belde_id": 0}
            if r.kaynak_mid != r.muhtarlik_ID:
                m.update({"eslesme": "ad_il" if r.kaynak_mid in ad_eslestir.il_ici else "ad", "kaynak_id": int(r.kaynak_mid)})
            if r.cezaevi:
                m["cezaevi"] = True
            elif r.muhtarlik_ID in sinir_ix.index:
                x = sinir_ix.loc[r.muhtarlik_ID]
                m.update({"sinir": x.sinir_kaynagi if isinstance(x.sinir_kaynagi, str) else None, "kalite": x.sinir_kalite,
                          "iou": None if pd.isna(x.iou) else float(x.iou),
                          "cakisma": x.cakisma if isinstance(x.cakisma, str) else None,
                          "bbox": list(x.bbox) if x.bbox is not None else None,
                          "osm": None if pd.isna(x.osm_id_pbf) else f"{x.osm_type}{int(x.osm_id_pbf)}",
                          "tkgm": None if pd.isna(x.tkgm_mahalle_id) else int(x.tkgm_mahalle_id)})
                if x.sinir_kalite == "yok":
                    il_obj["sinirsiz"].append({"id": mid, "neden": x.sinir_neden})
            else:
                m.update({"kalite": "yok", "yalniz_bu_yil": True})
                il_obj["sinirsiz"].append({"id": mid, "neden": "2024te_yok"})
            il_obj["muhtarlik"][mid] = m
        n, g2 = yaz(OUT / f"il{int(il):02d}.json", il_obj)
        sizes.append(g2)

    # ---- Türkiye: yurt içi (sandık toplamı) + yurt dışı ve gümrük (YSK toplamı) ----
    yi = birim(s, oy_ser(lo)) | {"il_sayisi": int(s.il_ID.nunique())}
    iller_out["turkiye"][str(t)] = yi
    yd_f = Path(a.raw) / f"t{t}" / "yurtdisi.jsonl.gz"
    if yd_f.exists():
        bas = pd.read_parquet(Path(a.staging) / "baslik.parquet")
        bas = bas[bas.secim_turu == t].drop_duplicates("column_NAME")
        ad_of = {r.column_NAME: (r.ad + ITTIFAK_EK if r.column_NAME.startswith("ittifak") else r.ad) for r in bas.itertuples()
                 if r.column_NAME != "bagimsiz_ALDIGI_OY"}
        satir = {}
        with gzip.open(yd_f, "rt", encoding="utf-8") as f:
            for line in f:
                for x in json.loads(json.loads(line)["body"]):
                    satir[x["il_ADI"]] = x

        def toplam_birim(x):
            oy = {ad_of[c]: v for c, v in x.items() if c.endswith("_ALDIGI_OY") and v and c in ad_of}
            eksik = {c: v for c, v in x.items() if c.endswith("_ALDIGI_OY") and v and c not in ad_of}
            assert not eksik, eksik
            return {"secmen": x.get("secmen_SAYISI") or None, "oy_kullanan": x["oy_KULLANAN_SECMEN_SAYISI"],
                    "gecerli": x["gecerli_OY_TOPLAMI"], "gecersiz": x["gecersiz_OY_TOPLAMI"], "sandik": None, "fazla_oy_sandik": 0,
                    "oylar": sorted([[k, int(v)] for k, v in oy.items()], key=lambda z: -z[1])}
        ydu = {k: toplam_birim(satir[k]) for k in ("ÜLKELER SANDIKLAR TOPLAMI", "GÜMRÜK KAPILARI SANDIKLAR TOPLAMI",
                                                   "YURT İÇİ SANDIKLAR TOPLAMI", "YURT DIŞI SANDIKLAR TOPLAMI") if k in satir}
        yic = ydu.get("YURT İÇİ SANDIKLAR TOPLAMI")
        assert yic and yic["gecerli"] == yi["gecerli"] and yic["oy_kullanan"] == yi["oy_kullanan"], "yurt içi toplamı sandık toplamıyla tutmuyor"
        ydis = ydu["YURT DIŞI SANDIKLAR TOPLAMI"]
        ul, gm = ydu.get("ÜLKELER SANDIKLAR TOPLAMI"), ydu.get("GÜMRÜK KAPILARI SANDIKLAR TOPLAMI")
        if ul and gm:
            assert ul["gecerli"] + gm["gecerli"] == ydis["gecerli"], "ülkeler + gümrük ≠ yurt dışı"
        tum = {}
        for u in (yi, ydis):
            for k, v in u["oylar"]:
                tum[k] = tum.get(k, 0) + v
        iller_out["turkiye"][f"{t}_yurtdisi"] = ydis | {"ulkeler": ul and ul["gecerli"], "gumruk": gm and gm["gecerli"]}
        iller_out["turkiye"][f"{t}_toplam"] = {"secmen": None, "oy_kullanan": yi["oy_kullanan"] + ydis["oy_kullanan"],
                                               "gecerli": yi["gecerli"] + ydis["gecerli"], "gecersiz": yi["gecersiz"] + ydis["gecersiz"],
                                               "sandik": None, "fazla_oy_sandik": 0,
                                               "oylar": sorted([[k, v] for k, v in tum.items()], key=lambda z: -z[1])}
    if a.anahtar in RESMI:
        kaynak, resmi = RESMI[a.anahtar]
        tt = iller_out["turkiye"].get(f"{t}_toplam") or yi
        bizde = {"oy_kullanan": tt["oy_kullanan"], "gecerli": tt["gecerli"]} | dict(tt["oylar"])
        fark = [[k, bizde.get(k), v] for k, v in resmi.items() if bizde.get(k) != v]
        if fark:
            iller_out["turkiye"]["resmi_fark"] = {"kaynak": kaynak, "alanlar": fark}
            print("YSK ilanıyla kaynak farkı:", fark)
    n1, g1 = yaz(OUT / "iller.json", iller_out)
    n2, g2 = yaz(OUT / "ilceler.json", {"yil": a.yil, "ilceler": ilceler_out})
    cizilen = s[s.muhtarlik_ID.isin(sinir_ix.index[sinir_ix.sinir_kalite != "yok"]) & ~s.cezaevi].secmen_SAYISI.sum()
    print(f"iller.json gz {g1 / 1024:.0f} KB · ilceler.json gz {g2 / 1024:.0f} KB · il dosyaları gz medyan "
          f"{sorted(sizes)[len(sizes) // 2] / 1024:.0f} KB · haritada çizilebilen seçmen %{100 * cizilen / s.secmen_SAYISI.sum():.1f}")
    tt = iller_out["turkiye"].get(f"{t}_toplam") or yi
    print("Türkiye (yurt içi + yurt dışı) ilk 5:", [(k, v, round(100 * v / tt["gecerli"], 2)) for k, v in tt["oylar"][:5]])


if __name__ == "__main__":
    main()
