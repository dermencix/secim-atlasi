"""22 Temmuz 2007 milletvekili seçimini sandık tutanaklarından (parse_mv2007_tutanak.py) il → ilçe → mahalle haritasına çevirir.

Bağlama: tutanak satırlarında muhtarlık kimliği yok, köy/mahalle ADI var.
  1. Dosya → ilçe: tarama raporundaki (logs/mv2007_tutanak_tarama.json) 2009 ilçe adı. 2008'de bölünen il merkezleri
     ("MERKEZ") ve Eminönü için aday havuzu: o ilin 2007'de dosyası olmayan (2008'de kurulan) ilçeleri / Fatih.
  2. Ad → 2009 muhtarlığı (aynı ilçe / havuz): normalize ad (tür eki, boşluk, noktalama atılmış) birebir ve tekil;
     olmazsa benzerlik ≥ 92 ve tekil en iyi (ikinciyle en az 4 puan fark) → "yakın ad" olarak işaretlenir.
  3. 2009 kimliği → 2024: aynı kimlik ya da build_national_results.ad_eslestir (2009 için kullanılan kural).
Eşleşmeyen satırların oyu il toplamında kalır; ilçe toplamına yalnız dosya ilçesi bugün tek bir ilçeye karşılık geliyorsa
eklenir; mahalle haritasında görünmez ("haritada gösterilemeyenler" listesinde sonucuyla).
Partiler tutanakta sabit bir ülke sırasıyla dizilir; başlığı okunamayan dosyalarda (yazı tipinde İ/Ğ/Ş yok, Bayburt)
14 sütunun tamamı dolu olduğundan bu sıra kullanılır.
Denetimler: her sandık P+B = geçerli; il geçerli oy toplamı ↔ TÜİK (gümrük hariç geçerli); Türkiye parti toplamları ↔
YSK "gümrük kapıları hariç" tablosu (data/raw/ysk_arsiv/mv2007/gumrukharic.pdf).
Kullanım: python -X utf8 scripts/build_mv2007.py
"""
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd
import pypdf
from rapidfuzz import fuzz

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import ad_eslestir, yaz  # noqa: E402
from build_prototype import parti_takma_adlari  # noqa: E402
from match_mahalle import norm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
STG = SD / "staging" / "ysk_2007_tutanak"
OUT = SD / "sonuc" / "mv2007"
PARTI = {"ADALET VE KALKINMA PARTİSİ": "AK PARTİ", "CUMHURİYET HALK PARTİSİ": "CHP", "MİLLİYETÇİ HAREKET PARTİSİ": "MHP",
         "DEMOKRAT PARTİ": "DP", "GENÇ PARTİ": "GENÇ PARTİ", "SAADET PARTİSİ": "SAADET", "BAĞIMSIZ TÜRKİYE PARTİSİ": "BTP",
         "HALKIN YÜKSELİŞİ PARTİSİ": "HYP", "İŞÇİ PARTİSİ": "İP", "AYDINLIK TÜRKİYE PARTİSİ": "ATP", "LİBERAL DEMOKRAT PARTİ": "LDP",
         "ÖZGÜRLÜK VE DAYANIŞMA PARTİSİ": "ÖDP", "EMEK PARTİSİ": "EMEP", "TÜRKİYE KOMÜNİST PARTİSİ": "TKP",
         # bazı il dosyalarında DP başlığı "( DYP )" ekiyle (2007 DP'si DYP'nin yeni adıdır)
         "DEMOKRAT PARTİ ( DYP )": "DP"}
ULKE_SIRASI = ["AYDINLIK TÜRKİYE PARTİSİ", "BAĞIMSIZ TÜRKİYE PARTİSİ", "SAADET PARTİSİ", "İŞÇİ PARTİSİ", "CUMHURİYET HALK PARTİSİ",
               "HALKIN YÜKSELİŞİ PARTİSİ", "ÖZGÜRLÜK VE DAYANIŞMA PARTİSİ", "GENÇ PARTİ", "DEMOKRAT PARTİ", "LİBERAL DEMOKRAT PARTİ",
               "MİLLİYETÇİ HAREKET PARTİSİ", "ADALET VE KALKINMA PARTİSİ", "EMEK PARTİSİ", "TÜRKİYE KOMÜNİST PARTİSİ"]
HAVUZ_ADI = {("İSTANBUL", "EMİNÖNÜ"): ["FATİH"], ("DENİZLİ", "AKKÖY"): ["DENİZLİ MERKEZ"]}  # 2008de kaldırılanlar
NEDEN = "2007_ad_eslesmedi"
KEY = ["il_klasor", "ilce_dosya", "sandik_no"]
META = ["secmen", "oy_kullanan", "itirazsiz", "itirazli", "gecerli", "gecersiz"]


def k(ad):
    """Eşleme anahtarı: parantez içi ("ÜÇTEPE (MUSULU)"), "B.M." (bucak merkezi), tür eki, boşluk ve noktalama atılır."""
    if not isinstance(ad, str):
        return ""
    ad = re.sub(r"\(.*?\)", " ", ad)
    ad = re.sub(r"\bB\.\s?M\.?(?=\s|$)", " ", ad)
    return norm(ad)[0].replace(" ", "")


def sozcukler(ad):
    return " ".join(sorted(norm(re.sub(r"\(.*?\)", " ", ad))[0].replace("KOY", " ").split())) if isinstance(ad, str) else ""


def birim(g, oy):
    return {"secmen": int(g.secmen.sum()), "oy_kullanan": int(g.oy_kullanan.sum()), "gecerli": int(g.gecerli.sum()),
            "gecersiz": int(g.gecersiz.sum()), "sandik": int(len(g)), "fazla_oy_sandik": int((g.oy_kullanan > g.secmen).sum()),
            "oylar": [[a, int(v)] for a, v in oy.sort_values(ascending=False).items() if v > 0]}


def oku():
    rap = json.loads((ROOT / "logs/mv2007_tutanak_tarama.json").read_text(encoding="utf-8"))
    dosya_ilce = {}
    for il, ilceler in rap["bulunan"].items():
        for ilce, dosyalar in ilceler.items():
            for d in dosyalar:
                klasor, ad = d.split("/")
                stem = re.fullmatch(r"(.+?)(\d*)(?:-(P|B)\d*)?\.pdf", ad).group(1)
                dosya_ilce[(klasor, stem)] = (il, ilce)
    s = pd.read_parquet(STG / "sandik.parquet")
    o = pd.read_parquet(STG / "sandik_oy.parquet")
    # Aynı ilçenin bağımsız aday tutanağı bazen iki kez yayımlanmış (İstanbul/Adalar: adalar-B.pdf ile adalar-B1.pdf baytça
    # farklı, içerikçe aynı; ayrıştırma ikisine de aynı parça numarasını verir). İkinci kopya sayılırsa adayın oyu iki kez
    # eklenir (oy toplamı > geçerli oy). Aynı sandıkta aynı adın ikinci satırı atılır; atılanlar ilçe ilçe raporlanır.
    tek_ = o.duplicated(["il_klasor", "ilce_dosya", "tur", "sandik_no", "aday"])
    print("mükerrer aday satırı atıldı:", o[tek_].groupby(["il_klasor", "ilce_dosya", "tur"]).size().to_dict())
    o = o[~tek_]
    s["il"], s["ilce07"] = zip(*[dosya_ilce[(a, b)] for a, b in zip(s.il_klasor, s.ilce_dosya)])
    # P/B: aynı sandığın meta değerleri iki dosyada aynı olmalı
    tek = s.drop_duplicates(KEY + META)
    print(f"sandık: {s[KEY].drop_duplicates().shape[0]:,} · P/B meta çelişkisi: {int(tek.duplicated(KEY, keep=False).sum())}")
    sk = tek[~tek.duplicated(KEY)].copy()
    # başlığı okunamayan dosyalar → ülke sırası
    for d, g in o.groupby(["il_klasor", "ilce_dosya", "parca", "tur"]):
        adlar = list(dict.fromkeys(g.aday))
        if any(a not in PARTI and "PART" in a and "PARTİ" not in a for a in adlar):
            assert len(adlar) == 14, (d, adlar)
            o.loc[g.index, "aday"] = g.aday.map(dict(zip(adlar, ULKE_SIRASI)))
            print("başlık ülke sırasıyla:", d)
    o["ad"] = o.aday.map(lambda a: PARTI.get(a, a))
    fark = o.groupby(KEY).oy.sum().reindex(sk.set_index(KEY).index).fillna(0).values - sk.gecerli.values
    sk["oy_farki"] = fark
    print(f"oy toplamı ≠ geçerli olan sandık: {int((fark != 0).sum())} · {sk.loc[fark != 0, KEY + ['ad', 'gecerli', 'oy_farki']].head(6).values.tolist()}")
    return rap, sk, o


def bagla(rap, sk):
    s9 = pd.read_parquet(SD / "staging/ysk_2009/sandik.parquet",
                         columns=["il_ID", "il_ADI", "ilce_ID", "ilce_ADI", "muhtarlik_ID", "muhtarlik_ADI", "cezaevi_ID"])
    es = ad_eslestir(s9.copy(), 2009)
    m9 = s9[s9.cezaevi_ID == 0].drop_duplicates("muhtarlik_ID").copy()
    m9["ilce"] = m9.ilce_ADI.str.split(" - ").str[0]
    m9["k"] = m9.muhtarlik_ADI.map(k)
    m9["mid24"] = m9.muhtarlik_ID.map(lambda x: es.get(x, x))
    s24 = pd.read_parquet(ROOT / "data/staging/ysk_2024/sandik.parquet", columns=["muhtarlik_ID", "ilce_ID"]).drop_duplicates("muhtarlik_ID")
    mid_ilce24 = dict(zip(s24.muhtarlik_ID, s24.ilce_ID))
    bulunan = {(il, i) for il, d in rap["bulunan"].items() for i in d}
    eslesme = {}
    sk["k"] = sk.ad.map(k)
    sk["cezaevi"] = sk.ad.str.contains("CEZA|TUTUKEV", regex=True)
    for (il, ilce07), g in sk[~sk.cezaevi].groupby(["il", "ilce07"]):
        if (il, ilce07) in HAVUZ_ADI:
            adlar = HAVUZ_ADI[(il, ilce07)]
        elif ilce07 == "MERKEZ" and not (m9.il_ADI.eq(il) & m9.ilce.eq("MERKEZ")).any():
            adlar = sorted({i for i in m9.loc[m9.il_ADI == il, "ilce"] if (il, i) not in bulunan})
        else:
            adlar = [ilce07]
        h = m9[(m9.il_ADI == il) & m9.ilce.isin(adlar)]
        hk = h.groupby("k").muhtarlik_ID.apply(list).to_dict()
        # ikinci anahtar: adın kendisindeki "köy" eki ("GÖKÇE KÖY" ↔ "GÖKÇEKÖY KÖYÜ")
        hk2 = h.assign(k2=h.k.str.removesuffix("KOY")).groupby("k2").muhtarlik_ID.apply(list).to_dict()
        hs = h.assign(sz=h.muhtarlik_ADI.map(sozcukler)).groupby("sz").muhtarlik_ID.apply(list).to_dict()
        for ad, kk in g[["ad", "k"]].drop_duplicates().itertuples(index=False):
            if kk in hk and len(hk[kk]) == 1:
                eslesme[(il, ilce07, ad)] = (hk[kk][0], "ad")
                continue
            k2 = kk.removesuffix("KOY")
            if k2 in hk2 and len(hk2[k2]) == 1:
                eslesme[(il, ilce07, ad)] = (hk2[k2][0], "ad")
                continue
            sz = sozcukler(ad)  # sözcük sırası farkı ("NAZIMBEY YENİKÖY" ↔ "YENİKÖYNAZIMBEY")
            if sz and sz in hs and len(hs[sz]) == 1:
                eslesme[(il, ilce07, ad)] = (hs[sz][0], "ad")
                continue
            puan = sorted(((fuzz.ratio(kk, x), x) for x in hk), reverse=True)
            if puan and puan[0][0] >= 88 and len(hk[puan[0][1]]) == 1 and (len(puan) == 1 or puan[0][0] - puan[1][0] >= 6):
                eslesme[(il, ilce07, ad)] = (hk[puan[0][1]][0], "yakin_ad")
                continue
            # 2009'da tek mahalleye dönüşmüş belde: "ÇATALAN-CEVHERLİ MAH." → "ÇATALAN MAH." (belde adı tekilse)
            if "-" in ad:
                kb = k(ad.split("-", 1)[0])
                if kb and kb in hk and len(hk[kb]) == 1:
                    eslesme[(il, ilce07, ad)] = (hk[kb][0], "belde_birlesik")
    e = [eslesme.get((a, b, c), (None, None)) for a, b, c in zip(sk.il, sk.ilce07, sk.ad)]
    sk["mid09"], sk["eslesme"] = [x[0] for x in e], [x[1] for x in e]
    m9i = m9.set_index("muhtarlik_ID")
    sk["mid24"] = sk.mid09.map(lambda x: m9i.mid24.get(x) if pd.notna(x) else None)
    sk["ilce24"] = sk.mid24.map(lambda x: mid_ilce24.get(x) if pd.notna(x) else None)
    print(f"2024 muhtarlığına bağlanan seçmen: %{100 * sk.loc[sk.ilce24.notna(), 'secmen'].sum() / sk.secmen.sum():.1f} · "
          f"eşleşme türü (sandık): {sk.eslesme.value_counts().to_dict()}")
    print("eşleşmeyen örnek:", sk.loc[sk.mid09.isna() & ~sk.cezaevi, ["il", "ilce07", "ad"]].drop_duplicates().head(12).values.tolist())
    return sk, s9


def uret(sk, o, s9):
    OUT.mkdir(parents=True, exist_ok=True)
    s9i = s9[["il_ID", "il_ADI", "ilce_ID", "ilce_ADI"]].drop_duplicates().copy()
    il_id = dict(s9i.drop_duplicates("il_ADI")[["il_ADI", "il_ID"]].values)
    s9i["ilce"] = s9i.ilce_ADI.str.split(" - ").str[0]
    il24 = json.loads((SD / "sonuc/2024/iller.json").read_text(encoding="utf-8"))["iller"]
    ilc24 = json.loads((SD / "sonuc/2024/ilceler.json").read_text(encoding="utf-8"))["ilceler"]
    tek24 = {(a, b): int(c) for a, b, c in s9i.drop_duplicates(["il_ADI", "ilce"])[["il_ADI", "ilce", "ilce_ID"]].values if str(c) in ilc24}
    bbox = json.loads((ROOT / "data/staging/national/bbox.json").read_text(encoding="utf-8"))
    sinir = pd.read_parquet(ROOT / "data/staging/national/sinir_tablosu.parquet").set_index("muhtarlik_ID")
    sk = sk.copy()
    sk["plaka"] = sk.il.map(il_id).astype(int)
    # ilçe (2024): eşleşen muhtarlığın ilçesi; eşleşmeyende dosya ilçesi bugün tek ilçeye karşılık geliyorsa o
    sk["ilce24"] = [int(x) if pd.notna(x) else tek24.get((a, b)) for x, a, b in zip(sk.ilce24, sk.il, sk.ilce07)]
    sk["birim"] = [str(int(m)) if pd.notna(m) else None for m in sk.mid24]
    yok = sk.birim.isna()
    sira = {t: i for i, t in enumerate(sorted({(a, b, c) for a, b, c in zip(sk.loc[yok, "il"], sk.loc[yok, "ilce07"], sk.loc[yok, "ad"])}))}
    sk.loc[yok, "birim"] = [f"x{sira[(a, b, c)]}" for a, b, c in zip(sk.loc[yok, "il"], sk.loc[yok, "ilce07"], sk.loc[yok, "ad"])]
    ov = o.merge(sk[KEY + ["plaka", "ilce24", "birim"]], on=KEY)
    iller_out = {"yil": 2007, "anahtar": "mv2007", "genel": True, "tutanak": True,
                 "secim": "22 Temmuz 2007 Milletvekili Genel Seçimi (23. dönem)",
                 "kaynak": "YSK ilçe birleştirme tutanakları (sandık satırlı PDF)",
                 "kaynak_url": "https://www.ysk.gov.tr/tr/22-temmuz-2007-xxiii-donem-milletvekili-genel-secimi/5001",
                 "tur_ad": {"8": "Milletvekili Genel Seçimi"}, "partiler": sorted(set(PARTI.values())),
                 "parti_takma": {kk: sorted(v) for kk, v in parti_takma_adlari().items()}, "aday_secimi": False,
                 "iller": {}, "turkiye": {}, "notlar": []}
    ilceler_out = {}
    for plk, si in sk.groupby("plaka"):
        plk = int(plk)
        oi = ov[ov.plaka == plk]
        iller_out["iller"][plk] = {"ad": il24[str(plk)]["ad"], "bb": False, "ana": 8, "bbox": bbox["il"].get(str(plk)),
                                   "ilce_sayisi": int(si.ilce07.nunique()), "ana_sonuc": birim(si, oi.groupby("ad").oy.sum())}
        il_obj = {"il": plk, "ad": il24[str(plk)]["ad"], "ana": 8, "yil": "mv2007", "birimler": {"ana": {}}, "adaylar": {"ana": {}},
                  "muhtarlik": {}, "sinirsiz": [], "beldeler": {}}
        for ilce, sc in si[si.ilce24.notna()].groupby("ilce24"):
            ilce = int(ilce)
            if str(ilce) not in ilc24:
                continue
            e = ilc24[str(ilce)]
            ilceler_out[ilce] = {"il": plk, "ad": e["ad"], "bbox": bbox["ilce"].get(str(ilce)), "ik": e.get("ik"),
                                 "ana_sonuc": birim(sc, oi[oi.ilce24 == ilce].groupby("ad").oy.sum()), "belde_sayisi": 0}
        vot = {b: g.groupby("ad").oy.sum() for b, g in oi.groupby("birim")}
        for b, g in si.groupby("birim"):
            u = birim(g, vot.get(b, pd.Series(dtype=int)))
            u["ik"] = ""
            il_obj["birimler"]["ana"][b] = u
            r = g.iloc[0]
            m = {"ad": r.ad, "ilce": r.ilce07, "ilce_id": int(r.ilce24) if pd.notna(r.ilce24) else None, "belde_id": 0}
            if b.startswith("x"):
                m.update({"kalite": "yok", "yalniz_bu_yil": True})
                if r.cezaevi:
                    m["cezaevi"] = True
                il_obj["sinirsiz"].append({"id": b, "neden": "cezaevi" if r.cezaevi else NEDEN})
            else:
                mid = int(b)
                m["eslesme"] = r.eslesme if r.eslesme in ("yakin_ad", "belde_birlesik") else "tutanak_ad"
                if mid in sinir.index:
                    x = sinir.loc[mid]
                    m.update({"sinir": x.sinir_kaynagi if isinstance(x.sinir_kaynagi, str) else None, "kalite": x.sinir_kalite,
                              "iou": None if pd.isna(x.iou) else float(x.iou), "cakisma": x.cakisma if isinstance(x.cakisma, str) else None,
                              "bbox": list(x.bbox) if x.bbox is not None else None,
                              "osm": None if pd.isna(x.osm_id_pbf) else f"{x.osm_type}{int(x.osm_id_pbf)}",
                              "tkgm": None if pd.isna(x.tkgm_mahalle_id) else int(x.tkgm_mahalle_id)})
                    if x.sinir_kalite == "yok":
                        il_obj["sinirsiz"].append({"id": b, "neden": x.sinir_neden})
                else:
                    m["kalite"] = "yok"
                    il_obj["sinirsiz"].append({"id": b, "neden": "2024te_yok"})
            il_obj["muhtarlik"][b] = m
        yaz(OUT / f"il{plk:02d}.json", il_obj)
    yi = birim(sk, ov.groupby("ad").oy.sum()) | {"il_sayisi": int(sk.plaka.nunique())}
    iller_out["turkiye"]["8"] = yi
    # ---- dış denetimler ----
    tuik = pd.read_csv(SD / "staging/tuik_mv/mv_il.csv.gz")
    tuik = tuik[(tuik.yil == 2007) & (tuik.kalem == "gecerli") & (tuik.il != "TÜRKİYE")]
    tk = {k(a.replace(" (İÇEL)", "")): int(v) for a, v in zip(tuik.il, tuik.deger)}
    il_fark = {u["ad"]: u["ana_sonuc"]["gecerli"] - tk[k(u["ad"])] for u in iller_out["iller"].values()
               if k(u["ad"]) in tk and tk[k(u["ad"])] != u["ana_sonuc"]["gecerli"]}
    il_eksik = [u["ad"] for u in iller_out["iller"].values() if k(u["ad"]) not in tk]
    metin = pypdf.PdfReader(str(ROOT / "data/raw/ysk_arsiv/mv2007/gumrukharic.pdf")).pages[0].extract_text()
    ysk = {}
    for ln in metin.splitlines():
        mm = re.match(r"^(.+?) ([\d.,]+) %[\d,]+\s*$", ln.strip())
        if mm:
            ysk[re.sub(r"\s+", "", mm.group(1))] = int(mm.group(2).replace(".", "").replace(",", ""))
    ysk["EMEKPARTİSİ"] = 25770  # tabloda "25,77" basılmış; parti toplamı ile geçerli oy farkından 25.770
    ben = dict(yi["oylar"])
    tr_fark = {kisa: ben.get(kisa, 0) - ysk[uzun.replace(" ", "")] for uzun, kisa in PARTI.items()
               if uzun.replace(" ", "") in ysk and ysk[uzun.replace(" ", "")] != ben.get(kisa, 0)}
    bag = sum(v for a, v in ben.items() if a not in PARTI.values())
    if bag != ysk.get("BAĞIMSIZLAR"):
        tr_fark["bağımsızlar"] = bag - ysk.get("BAĞIMSIZLAR", 0)
    cizilen = sk[sk.birim.str.isdigit()]
    cizilen = cizilen[cizilen.birim.astype(int).isin(sinir.index[sinir.sinir_kalite != "yok"])]
    pay = 100 * cizilen.secmen.sum() / sk.secmen.sum()
    iller_out["denetim"] = {"il_gecerli_tuik_farki": il_fark, "tuik_eslesmeyen_il": il_eksik, "turkiye_parti_ysk_farki": tr_fark,
                            "oy_toplami_ne_gecerli_sandik": int((sk.oy_farki != 0).sum())}
    iller_out["notlar"] = [
        "Kaynak: YSK ilçe birleştirme tutanakları (sandık satırlı). Tutanaklarda muhtarlık kimliği yok; köy/mahalle adları aynı "
        "ilçedeki 2009 YSK muhtarlıklarına adla bağlandı, oradan 2024 sınırlarına. Bağlanamayan sandıklar il toplamındadır.",
        "Gümrük kapısı oyları dahil değildir (yalnız toplam olarak yayımlandı); 2007'de yurt dışında oy kullanılmadı.",
        f"Haritada çizilebilen seçmen: %{pay:.1f}."]
    yaz(OUT / "iller.json", iller_out)
    yaz(OUT / "ilceler.json", {"yil": "mv2007", "ilceler": ilceler_out})
    print(f"iller {len(iller_out['iller'])} · ilçe {len(ilceler_out)} · çizilebilen seçmen %{pay:.1f}")
    print("il geçerli ↔ TÜİK farkı:", il_fark, "· TÜİK'te eşi yok:", il_eksik)
    print("Türkiye parti ↔ YSK (gümrük hariç) farkı:", tr_fark)


def main():
    rap, sk, o = oku()
    sk, s9 = bagla(rap, sk)
    sk.to_parquet(STG / "sandik_bagli.parquet", index=False)
    uret(sk, o, s9)


if __name__ == "__main__":
    main()
