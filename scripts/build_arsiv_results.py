"""1994, 1999 ve 2004 yerel seçim sonuçlarını (YSK arşiv PDF'leri → parse_ysk_arsiv.py) harita biçimine dönüştürür.

Bu iki yıl YSK Açık Veri API'sinde yoktur; arşivdeki en ayrıntılı resmî tablo il / ilçe / belediye düzeyidir.
MAHALLE DÜZEYİ VERİ YOKTUR; il dosyalarında birim tablosu boştur, harita ilçe düzeyinde durur.

Eşleme (2024 sınırları):
  il   → plaka, ad ile (Afyon = Afyonkarahisar, İçel = Mersin). O yıl il olmayan bugünkü iller (1999: Düzce; 1994: Yalova,
         Karabük, Kilis, Osmaniye, Düzce) o yılın il düzenine göre (build_il_tarih.il_duzeni) önceki ilinin altındadır.
  ilçe → İGM ve belediye tablolarındaki ilçe satırları ortak anahtarla birleştirilir (dipnot işareti "(1)", sondaki
         noktalama ve bilinen yazım farkı atılır). AYNI İLDE (1999 Bolu için Bolu + Düzce) tekil adla 2024 ilçesine
         bağlanır; olmazsa kaynağın kendi parantez içi adıyla ("Merkez (Adapazarı)" → Adapazarı). Sonradan adı değişen ya da
         bölünen ilçeler (ör. 2012'de Ordu "Merkez" → Altınordu) BAĞLANMAZ; "haritada gösterilemeyen" diye listelenir.
         2024'te olup o yıl eşleşmeyen ilçeler "sonra kurulan / adı değişen" diye il kaydına yazılır.
  Büyükşehir başkanlığı satırları belediyeye göredir; ilçe merkez belediyesi adıyla ilçeye, alt kademe belediyesi
  belediye tablolarındaki üst ilçesiyle ilçeye toplanır.
İGM onarımı: bir ilçe satırının parti toplamı geçerli oya eşit değilse ama kaynaktaki kendi şehir + köy alt satırları
tutarlıysa ilçe değeri şehir + köy toplamıdır (1994 Kayseri/Felahiye: satır 10 kat ve ANAP hücresi boş basılmış); il satırı
için aynısı ilçelerin toplamıyla. Onarılan satırlar il notunda yazılır.
Değerler kaynakta olduğu gibidir; kaynaktaki iç tutarsızlıklar (ör. il toplamı ≠ belediyelerin toplamı) düzeltilmez,
denetim dosyalarında (staging/arsiv/*.denetim.json) listelenir. Tek açık ad düzeltmesi AD_DUZELT'tedir.

Kullanım: python -X utf8 scripts/build_arsiv_results.py --yil 1999
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import TUR_AD, yaz  # noqa: E402
from build_prototype import parti_takma_adlari  # noqa: E402
from build_il_tarih import YEREL_TARIHI, il_duzeni, olaylari_oku  # noqa: E402
from match_mahalle import norm, tr_upper  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SECIM_AD = {2004: "28 Mart 2004 Mahalli İdareler Genel Seçimi", 1999: "18 Nisan 1999 Mahalli İdareler Genel Seçimi",
            1994: "27 Mart 1994 Mahalli İdareler Genel Seçimi"}
IL_TAKMA = {"AFYON": "AFYONKARAHİSAR", "İÇEL": "MERSİN"}
# PDF başlığındaki kısaltma → haritada kullanılan ad. Aynı parti başka yıllarda başka yazımla geçiyorsa o yazım
# (2009 API: "SAADET", "MİLLET"); farklı partiler aynı kısaltmayı paylaşıyorsa ayırt edici ad.
PARTI_AD = {"SAADET PARTİSİ": "SAADET", "MİLLET PARTİSİ": "MİLLET"}
PARTI_AD_YIL = {
    # 1999'daki DTP = Demokrat Türkiye Partisi (1997); 2005-2009'daki DTP (Demokratik Toplum Partisi) ile ilgisi yok
    1999: {"DTP": "DEMOKRAT TÜRKİYE (DTP)"},
}
BAGIMSIZ = "BAĞIMSIZLAR"
BAGIMSIZ_AD = "Bağımsız adayların toplamı"
KAYNAK_URL = {
    1999: "https://www.ysk.gov.tr/tr/18-nisan-1999-mahalli-idareler-genel-secimi/2805",
    2004: "https://www.ysk.gov.tr/tr/28-mart-2004-mahalli-idareler-genel-secimleri/2818",
    1994: "https://www.ysk.gov.tr/doc/dosyalar/docs/Mahalli/1994/KesinSecimSonuclari/1994-Il-Genel-Meclisi-Uyeligi-Secimleri-Sonucu.pdf",
}
DIPNOT = re.compile(r"\s*\(\d+\)\s*$")
# Kaynak hataları için açık düzeltmeler: (yıl, il_cevre, kaynaktaki ad) → doğru ad
AD_DUZELT = {
    # 2004 İGM tablosunda Samsun "19 Mayıs" ilçesi "42.143" basılmış: Excel'in adı tarihe çevirmesi (42143 = 19.05.2015
    # seri günü); tablodaki alfabetik sıra ve belediye tablosundaki "19 Mayıs" satırı bunu doğrular.
    (2004, "Samsun", "42.143"): "19 Mayıs",
    (1999, "Samsun", "42.143"): "19 Mayıs",
}
# Tablolar arasında ve 2024'e göre yazım farkları (katlanmış anahtar → kanonik anahtar); aynı ilçe, farklı yazım
YAZIM = {"DEVRAKANI": "DEVREKANI", "SULEOGLU": "SULOGLU", "ARAPKIR": "ARAPGIR", "POTURGE": "PUTURGE",
         "SAMANDAGI": "SAMANDAG", "MEREGLISI": "MARMARAEREGLISI", "DOGUBEYAZIT": "DOGUBAYAZIT"}
# Sonradan adı değişen ilçeler (il plakası, eski anahtar) → 2024 adı. Yalnız ad değişikliği; bölünen/birleşen ilçeler
# (ör. 2012'de il merkezi "Merkez" ilçelerinin ikiye bölünmesi, 2008'de Eminönü'nün Fatih'e katılması) burada YOK.
AD_DEGISIKLIGI = {(6, "KAZAN"): "KAHRAMANKAZAN", (7, "KALE"): "DEMRE", (34, "EYUP"): "EYÜPSULTAN",
                  (25, "ILICA"): "AZİZİYE", (56, "AYDINLAR"): "TİLLO", (3, "SINCANLI"): "SİNANPAŞA",
                  (9, "YENIHISAR"): "DİDİM"}  # Didim: 1999'a kadar Yenihisar (https://en.wikipedia.org/wiki/Didim)


def yil_de(y):
    """Yıl + bulunma eki: 1994'te, 1999'da, 2004'te, 1980'de."""
    s = str(y)
    son = {"1": "de", "2": "de", "3": "te", "4": "te", "5": "te", "6": "da", "7": "de", "8": "de", "9": "da"}
    onlar = {"1": "da", "2": "de", "3": "da", "4": "ta", "5": "de", "6": "ta", "7": "te", "8": "de", "9": "da"}
    ek = son.get(s[-1]) or onlar.get(s[-2]) or "de"
    return f"{s}'{ek}"


def baslik_tr(s):
    return " ".join(w[:1] + w[1:].replace("I", "ı").replace("İ", "i").lower() for w in s.split())


def anahtar(s):
    return norm(s)[0].replace(" ", "") if isinstance(s, str) else ""


def temiz(ad):
    return DIPNOT.sub("", str(ad)).strip().rstrip(",;.").strip()


def ikey(ad):
    """(ana anahtar, parantez içi anahtar): "Merkez (Adapazarı)" → (MERKEZ, ADAPAZARI); "Kepez(1)" → (KEPEZ, None)."""
    t = temiz(ad)
    i = t.find("(")
    ana, alt = (t[:i], t[i + 1:].rstrip(")")) if i > 0 else (t, None)
    k, a = anahtar(ana), (anahtar(alt) if alt else None)
    return YAZIM.get(k, k), (YAZIM.get(a, a) if a else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yil", type=int, required=True)
    yil = ap.parse_args().yil
    SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
    STG = SD / "staging" / "arsiv"
    OUT = SD / "sonuc" / str(yil)
    OUT.mkdir(parents=True, exist_ok=True)
    bbox = json.loads((ROOT / "data/staging/national/bbox.json").read_text(encoding="utf-8"))
    il24 = json.loads((SD / "sonuc/2024/iller.json").read_text(encoding="utf-8"))["iller"]
    ilc24 = json.loads((SD / "sonuc/2024/ilceler.json").read_text(encoding="utf-8"))["ilceler"]
    plaka = {anahtar(v["ad"]): int(k) for k, v in il24.items()}

    T = {t: pd.read_csv(STG / f"{yil}_t{t}.csv.gz") for t in (2, 3, 4, 6)}
    meta = {"il_cevre", "duzey", "ilce", "ad", "sayfa", "sandik", "secmen", "oy_kullanan", "gecerli", "plaka"}
    ad_map = PARTI_AD | PARTI_AD_YIL.get(yil, {})
    partiler = set()
    for t, d in T.items():
        d.rename(columns=lambda c: BAGIMSIZ_AD if c == BAGIMSIZ else ad_map.get(c, c), inplace=True)
        partiler |= {c for c in d.columns if c not in meta and c != BAGIMSIZ_AD}
        d["plaka"] = d.il_cevre.map(lambda s: plaka.get(anahtar(IL_TAKMA.get(tr_upper(s), s))))
        assert d.plaka.notna().all(), d.loc[d.plaka.isna(), "il_cevre"].unique()
        d["plaka"] = d.plaka.astype(int)
        for (yy, il_ad, eski), dogru in AD_DUZELT.items():
            if yy == yil and not pd.api.types.is_float_dtype(d.ilce):
                d.loc[(d.il_cevre == il_ad) & (d.ilce == eski), "ilce"] = dogru
    for d in T.values():
        d.drop(columns=[c for c in ("kaydirma", "ad_kaynagi") if c in d.columns], inplace=True)
    oy_kol = {t: [c for c in d.columns if c not in meta] for t, d in T.items()}
    t4, t6, t2, t3 = T[4], T[6], T[2], T[3]
    # ---- İGM onarımı: tutarsız ilçe/il satırı, kaynaktaki tutarlı alt satırların toplamıyla ----
    sut4 = ["sandik", "secmen", "oy_kullanan", "gecerli", *oy_kol[4]]
    tutarli = lambda r: int(r[oy_kol[4]].sum()) == int(r.gecerli)
    onarim = {}
    for r in t4[t4.duzey == "ilce"].itertuples():
        satir = t4.loc[r.Index]
        if tutarli(satir):
            continue
        alt = t4[(t4.plaka == r.plaka) & (t4.ilce == r.ilce) & t4.duzey.isin(["ilce_sehir", "ilce_koy"])]
        s = alt[sut4].sum()
        if len(alt) and all(tutarli(t4.loc[i]) for i in alt.index) and tutarli(s):
            t4.loc[r.Index, sut4] = s.values
            onarim.setdefault(r.plaka, []).append(f"{temiz(r.ilce)} ilçesi (İGM satırı kaynakta tutarsız; şehir + köy alt satırlarının toplamı kullanıldı)")
    for r in t4[t4.duzey == "il"].itertuples():
        if tutarli(t4.loc[r.Index]):
            continue
        s = t4[(t4.plaka == r.plaka) & (t4.duzey == "ilce")][sut4].sum()
        if tutarli(s):
            t4.loc[r.Index, sut4] = s.values
            onarim.setdefault(r.plaka, []).append("il toplamı (İGM satırı kaynakta tutarsız; ilçelerin toplamı kullanıldı)")
    # o yılın il düzeni: 2024 ilçesi → o yılki il
    duzen, _ = il_duzeni(YEREL_TARIHI[yil], olaylari_oku(ilc24, il24)[0], ilc24)
    yok_iller = {q for q in map(int, il24) if q not in set(duzen.values())}

    def birim(r, t):
        oy = sorted(((c, int(r[c])) for c in oy_kol[t] if r[c] > 0), key=lambda x: -x[1])
        return {"secmen": int(r.secmen), "oy_kullanan": int(r.oy_kullanan), "gecerli": int(r.gecerli), "gecersiz": None,
                "sandik": int(r.sandik), "fazla_oy_sandik": None, "oylar": [list(x) for x in oy]}

    def topla(df, t):
        return birim(df[["sandik", "secmen", "oy_kullanan", "gecerli", *oy_kol[t]]].sum(), t)

    bb_iller = set(t6.loc[t6.duzey == "il", "plaka"])
    # ---- ilçe evreni: İGM + belediye tablolarındaki ilçe satırları, ortak anahtarla ----
    evren = {}  # plaka → {anahtar: {"ad", "alt", 2/3/4: satır indeksi}}
    for t, td in ((4, t4), (2, t2), (3, t3)):
        for r in td[td.duzey == "ilce"].itertuples():
            k, alt = ikey(r.ilce)
            x = evren.setdefault(r.plaka, {}).setdefault(k, {"ad": temiz(r.ilce).split("(")[0].strip(), "alt": None})
            assert t not in x, (yil, t, r.il_cevre, r.ilce)
            x[t] = r.Index
            x["alt"] = x["alt"] or alt
    # ---- 2024 ilce_ID: aynı il (1999 Bolu: + Düzce) içinde tekil ad; olmazsa kaynaktaki parantez içi ad ----
    aday_il = {p: [p] for p in plaka.values()}
    for k, p in duzen.items():  # o yıl il olmayan bugünkü illerin ilçeleri önceki ilinde aranır (1999 Bolu: + Düzce)
        q = ilc24[str(k)]["il"]
        if q != p and q not in aday_il[p]:
            aday_il[p].append(q)
    ix24 = {}
    for k, v in ilc24.items():
        ix24.setdefault((v["il"], ikey(v["ad"])[0]), []).append(int(k))
    eslesme, eslesmeyen = {}, []
    for plk, ev in evren.items():
        for k, x in ev.items():
            yollar = [("ad", k, aday_il[plk]), ("parantez", x["alt"], aday_il[plk])]
            if k == "MERKEZ":  # 2024'te il merkezi "{İL} MERKEZ"; yalnız o yılın kendi ili
                yollar.insert(0, ("ad", ikey(il24[str(plk)]["ad"] + " MERKEZ")[0], [plk]))
            for p in aday_il[plk]:  # 1999 Bolu: "Düzce" ilçesi → 2024 Düzce ilinin merkez ilçesi (1994: Karabük, Kilis …)
                if k == ikey(il24[str(p)]["ad"])[0] and p != plk:
                    yollar.append(("il_merkezi", ikey(il24[str(p)]["ad"] + " MERKEZ")[0], [p]))
            if (plk, k) in AD_DEGISIKLIGI:
                yollar.append(("ad_degisikligi", ikey(AD_DEGISIKLIGI[(plk, k)])[0], aday_il[plk]))
            for yol, kk, iller_ in yollar:
                h = [i for p in iller_ for i in ix24.get((p, kk), [])] if kk else []
                if len(h) == 1:
                    eslesme[(plk, k)] = (h[0], yol)
                    break
            else:
                eslesmeyen.append((plk, x["ad"]))
    cift = pd.Series([v[0] for v in eslesme.values()]).value_counts()
    assert (cift == 1).all(), cift[cift > 1]

    iller_out = {"yil": yil, "secim": SECIM_AD[yil], "arsiv": True, "duzey_en_alt": "ilce",
                 "kaynak": "YSK seçim arşivi PDF tabloları (il, ilçe ve belediye toplamları; TÜİK birleştirme tutanaklarından)",
                 "kaynak_url": KAYNAK_URL[yil], "tur_ad": TUR_AD, "partiler": sorted(partiler),
                 "parti_takma": {k: sorted(v) for k, v in parti_takma_adlari().items()},
                 "notlar": [f"{yil} sonuçları YSK Açık Veri'de yok; YSK arşivindeki il/ilçe/belediye tablolarından alındı. "
                            "Mahalle/köy ve sandık düzeyinde sonuç yayımlanmamış; harita ilçe düzeyinde durur.",
                            "İlçeler 2024 sınırlarıyla, aynı ildeki aynı adla çizilir; aradaki düzenlemeler (yeni kurulan ilçeler, "
                            "2008 ve 2012 yasaları) nedeniyle o yılki ilçe alanı farklı olabilir.",
                            "Bağımsız adayların oyları kaynakta tek sütunda toplanmıştır; aday adları yoktur."],
                 "iller": {}, "turkiye": {}, "il_notlari": {}}
    if yok_iller:
        ust = {}
        for k, p in duzen.items():
            q = ilc24[str(k)]["il"]
            if q in yok_iller:
                ust.setdefault(q, set()).add(p)
        iller_out["notlar"].append(f"{yil_de(yil)} il olmayan bugünkü iller: " + ", ".join(
            f"{baslik_tr(il24[str(q)]['ad'])} ({' ve '.join(baslik_tr(il24[str(p)]['ad']) for p in sorted(ps))} içinde)" for q, ps in sorted(ust.items()))
            + "; bu illerin ilçelerinin sonuçları o yılki illerinin altındadır.")
        for q, ps in ust.items():
            for p in ps:
                tum = all(duzen[int(k)] == p for k, v in ilc24.items() if v["il"] == q)
                iller_out["il_notlari"].setdefault(str(p), []).append(
                    f"{yil_de(yil)} bu il, bugünkü {baslik_tr(il24[str(q)]['ad'])} ilinin {'alanını' if tum else 'bir kısmını'} da "
                    "kapsıyordu; il toplamını sonraki yıllarla karşılaştırırken dikkat.")
    for plk, xs in onarim.items():
        iller_out["il_notlari"].setdefault(str(plk), []).append("Onarılan kaynak satırı: " + "; ".join(xs) + ".")
    if yil == 1999:
        iller_out["notlar"].append("1999'daki DTP, Demokrat Türkiye Partisi'dir (2005-2009'daki DTP ile ilgisi yoktur); "
                                   "haritada \"DEMOKRAT TÜRKİYE (DTP)\" adıyla gösterilir.")
    ilceler_out = {}
    # Büyükşehir illerinde merkez ilçenin ilk kademe/belde belediyeleri tabloda ilçe satırlarından ÖNCE, il altında verilir
    # (merkez ilçenin kendi "merkez belediye" satırı yoktur; merkez belediye büyükşehirdir). Bu beldeler, İGM'de olup
    # belediye tablosunda ilçe satırı olmayan TEK ilçeye (Merkez / İzmit) bağlanır; tek değilse hata.
    for td in (t2, t3):
        bos = (td.duzey == "belde") & td.ilce.isna()
        for plk in td.loc[bos, "plaka"].unique():
            m = [x["ad"] for k, x in evren[plk].items() if 4 in x and 2 not in x]
            assert len(m) == 1, (yil, plk, m)
            td.loc[bos & (td.plaka == plk), "ilce"] = m[0]
    # belde → üst ilçe anahtarı (alt kademe belediyelerini büyükşehir ilçesine toplamak ve "sonra kurulan" ilçeler için)
    belde_ust = {}
    for td in (t2, t3):
        for r in td[td.duzey == "belde"].itertuples():
            belde_ust.setdefault((r.plaka, ikey(r.ad)[0]), ikey(r.ilce)[0])
    for plk in sorted(evren):
        ana = 6 if plk in bb_iller else 4
        r4 = t4[(t4.plaka == plk) & (t4.duzey == "il")].iloc[0]
        igm = birim(r4, 4)
        il_unit = birim(t6[(t6.plaka == plk) & (t6.duzey == "il")].iloc[0], 6) if ana == 6 else igm
        ev = evren[plk]
        iller_out["iller"][plk] = {"ad": tr_upper(r4.il_cevre), "bb": ana == 6, "ana": ana, "bbox": bbox["il"].get(str(plk)),
                                   **({"igm_sonuc": igm} if ana == 6 else {}), "ilce_sayisi": len(ev), "ana_sonuc": il_unit}
        il_obj = {"il": plk, "ad": tr_upper(r4.il_cevre), "ana": ana, "yil": yil, "mahalle_yok": True, "birimler": {}, "adaylar": {},
                  "muhtarlik": {}, "sinirsiz": [], "beldeler": {}, "haritada_yok": []}
        bb_ilce = {}
        if ana == 6:  # büyükşehir: belediye satırları (ilçe merkez + alt kademe) ilçeye toplanır
            for r in t6[(t6.plaka == plk) & (t6.duzey == "belediye")].itertuples():
                k = ikey(r.ad)[0]
                k = k if k in ev else belde_ust.get((plk, k))
                assert k in ev, (yil, plk, r.ad)
                bb_ilce.setdefault(k, []).append(r.Index)
        for k, x in ev.items():
            e = {"il": plk, "ad": tr_upper(x["ad"]), "ik": k, "belde_sayisi": 0}
            u4 = birim(t4.loc[x[4]], 4) if 4 in x else None
            if ana == 6:
                e["ana_sonuc"] = topla(t6.loc[bb_ilce[k]], 6) if k in bb_ilce else None
                e["bb_belediye_sayisi"] = len(bb_ilce.get(k, []))
                e["4"] = u4
            else:
                e["ana_sonuc"] = u4
            bl = []
            for t, td in ((2, t2), (3, t3)):
                e[str(t)] = birim(td.loc[x[t]], t) if t in x else None
                bel = td[(td.plaka == plk) & (td.duzey == "belde")]
                for b in bel[[ikey(i)[0] == k for i in bel.ilce]].itertuples():
                    ad = tr_upper(temiz(b.ad))
                    y = next((z for z in bl if ikey(z["ad"])[0] == ikey(ad)[0]), None)
                    if y is None:
                        y = {"belde_id": len(bl) + 1, "ad": ad}
                        bl.append(y)
                    y[str(t)] = birim(td.loc[b.Index], t)
            e["belde_sayisi"] = len(bl)
            hid, yol = eslesme.get((plk, k), (None, None))
            if hid is None:
                il_obj["haritada_yok"].append({"ad": e["ad"], "ana_sonuc": e["ana_sonuc"], "2": e["2"], "3": e["3"],
                                               **({"4": e["4"]} if "4" in e else {}), "beldeler": bl})
                continue
            if bl:
                il_obj["beldeler"][hid] = bl
            e["bbox"] = bbox["ilce"].get(str(hid))
            if yol != "ad":
                e["eslesme"] = yol
            if ilc24[str(hid)]["il"] != plk:
                e["il_2024"] = ilc24[str(hid)]["il"]
            if ikey(ilc24[str(hid)]["ad"])[0] != k:
                e["ad_2024"] = ilc24[str(hid)]["ad"]
            ilceler_out[hid] = e
        yaz(OUT / f"il{plk:02d}.json", il_obj)
    # 2024'te olup bu yıl eşleşmeyen ilçeler: sonradan kurulmuş ya da adı değişmiş
    for k, v in ilc24.items():
        p = duzen[int(k)]
        if int(k) in ilceler_out:
            continue
        ust = belde_ust.get((p, ikey(v["ad"])[0]))
        ust = evren[p][ust]["ad"] if ust in evren.get(p, {}) else None
        iller_out["iller"][p].setdefault("sonra", []).append({"ad": v["ad"], "id": int(k), **({"belde_ust": tr_upper(ust)} if ust else {})})
    for t, td in T.items():
        tr = td[td.duzey == "turkiye"]
        il_t = td[td.duzey == "il"]
        resmi = tr.iloc[0] if len(tr) else None
        u = birim(resmi, t) if resmi is not None else topla(il_t, t)
        u["il_sayisi"] = int(il_t.plaka.nunique())
        if resmi is not None:
            fark = int(resmi.gecerli) - int(il_t.gecerli.sum())
            u["kaynak_notu"] = ("Türkiye toplamı kaynağın Türkiye satırıdır (Resmî Gazete)"
                                + (f"; il toplamlarının toplamından geçerli oyda {fark:+,} farklıdır (kaynakta)".replace(",", ".") if fark else "") + ".")
        iller_out["turkiye"][str(t)] = u
    n1, g1 = yaz(OUT / "iller.json", iller_out)
    n2, g2 = yaz(OUT / "ilceler.json", {"yil": yil, "ilceler": ilceler_out})
    haritada_yok = [x for p in iller_out["iller"] for x in json.loads((OUT / f"il{int(p):02d}.json").read_text(encoding="utf-8"))["haritada_yok"]]
    sec_h = sum((e["ana_sonuc"] or {}).get("secmen", 0) for e in ilceler_out.values())
    sec_y = sum((x["ana_sonuc"] or {}).get("secmen", 0) for x in haritada_yok)
    rap = {"yil": yil, "il": len(iller_out["iller"]), "bb_il": len(bb_iller), "ilce_yil": sum(len(v) for v in evren.values()),
           "ilce_haritada": len(ilceler_out),
           "ozel_eslesme": [f"{e['eslesme']}: {e['ad']} → {e.get('ad_2024', '')}" for e in ilceler_out.values() if e.get("eslesme")],
           "eslesmeyen": [f"{iller_out['iller'][p]['ad']}: {n}" for p, n in eslesmeyen],
           "secmen_haritada_ana_pct": round(100 * sec_h / (sec_h + sec_y), 1),
           "sonra_kurulan_2024_ilce": sum(len(v.get("sonra", [])) for v in iller_out["iller"].values())}
    (OUT / "eslesme_raporu.json").write_text(json.dumps(rap, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{yil}: {rap['il']} il ({rap['bb_il']} BB) · {rap['ilce_yil']} ilçe, haritada {rap['ilce_haritada']} · "
          f"ana yarışta ilçelere düşen seçmenin %{rap['secmen_haritada_ana_pct']}'i çizilebilir · "
          f"2024'te olup bu yıl eşleşmeyen ilçe {rap['sonra_kurulan_2024_ilce']}")
    print(f"iller.json gz {g1 / 1024:.0f} KB · ilceler.json gz {g2 / 1024:.0f} KB")
    print("özel eşleşme:", rap["ozel_eslesme"])
    print("eşleşmeyen:", rap["eslesmeyen"])


if __name__ == "__main__":
    main()
