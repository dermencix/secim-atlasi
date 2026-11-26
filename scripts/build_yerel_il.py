"""1984 ve 1989 yerel seçim sonuçlarını (YSK arşivi "Kesin Seçim Sonuçları" il tabloları → parse_ysk_il_tablo.py)
il düzeyinde harita biçimine dönüştürür.

Bu yıllar için YSK arşivinde yalnız il tabloları vardır (ilçe/belediye ayrıntılı "Tumu" PDF'leri sunucuda ve Wayback'te
bulunamadı); harita il düzeyinde durur ve o yılın il düzeniyle çizilir (build_il_tarih.py: 1984 ve 1989'da 67 il).
Dört yarış: il genel meclisi (4), büyükşehir belediye başkanlığı (6; 1984: 3, 1989: 8 il), belediye başkanlığı (2) ve
belediye meclisi (3). Ana yarış: büyükşehir illerinde büyükşehir başkanlığı, diğerlerinde İGM. Belediye başkanlığı ve
meclisi il satırı, ildeki bütün belediye yarışlarının oy toplamıdır (tek bir yarış değildir); il biriminde "s2"/"s3".
Değerler kaynakta olduğu gibidir. Kaynaktaki tutarsızlıklar düzeltilmez, il notu olarak yazılır:
  · parti oyları toplamı ≠ geçerli oy (fark %0,5'ten büyükse); fark %5'ten büyükse satır güvenilmez sayılır: o yarış
    için il sonucu gösterilmez ve Türkiye toplamına katılmaz (1984: Adana belediye meclisi +%1253, Kastamonu/K.Maraş
    belediye başkanlığı, Şanlıurfa İGM …)
  · oy kullanan > kayıtlı seçmen (dizgi hatası; o birimde oy kullanan gösterilmez, kaynak değeri notta)
Parti adları: 1984 tablosundaki "SDP" = Sosyal Demokrasi Partisi (SODEP; TÜİK de SODEP yazar). 1989 belediye meclisi
tablosunun başlığında "SODEP" basılıdır; SODEP 1985'te HP ile birleşip SHP olmuştu ve diğer üç 1989 tablosu SHP yazar →
SHP (notta belirtilir).
Türkiye toplamı: il satırlarının toplamı (tablolarda Türkiye satırı yok); İGM için TÜİK tablosuyla karşılaştırma notu.

Kullanım: python -X utf8 scripts/build_yerel_il.py --yil 1984
"""
import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import TUR_AD, yaz  # noqa: E402
from build_prototype import parti_takma_adlari  # noqa: E402
from match_mahalle import norm, tr_upper  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SECIM_AD = {1984: "25 Mart 1984 Mahalli İdareler Genel Seçimi", 1989: "26 Mart 1989 Mahalli İdareler Genel Seçimi"}
KAYNAK_URL = "https://www.ysk.gov.tr/doc/dosyalar/docs/Mahalli/{y}/KesinSecimSonuclari/{y}-Il-Genel-Meclisi-Uyeligi-Secimleri-Sonucu.pdf"
IL_TAKMA = {"AFYON": "AFYONKARAHİSAR", "İÇEL": "MERSİN", "K.MARAŞ": "KAHRAMANMARAŞ", "MARAŞ": "KAHRAMANMARAŞ", "URFA": "ŞANLIURFA"}
PARTI_AD = {"BAĞIMSIZLAR": "Bağımsız adayların toplamı", "SDP": "SODEP"}
PARTI_AD_TUR = {(1989, 3): {"SODEP": "SHP"}}
# TÜİK İGM tablosu (data/raw/tuik_mahalli/igm_1984_2009.xls) Türkiye geçerli oyu
TUIK_GECERLI = {1984: 17691253, 1989: 22147749}
META = ["sandik", "secmen", "oy_kullanan", "gecerli"]


def anahtar(s):
    return norm(s)[0].replace(" ", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yil", type=int, required=True)
    yil = ap.parse_args().yil
    SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
    STG = SD / "staging" / "arsiv"
    OUT = SD / "sonuc" / str(yil)
    OUT.mkdir(parents=True, exist_ok=True)
    il24 = json.loads((SD / "sonuc/2024/iller.json").read_text(encoding="utf-8"))["iller"]
    plaka = {anahtar(v["ad"]): int(k) for k, v in il24.items()}
    T, partiler = {}, set()
    for t in (4, 6, 2, 3):
        d = pd.read_csv(STG / f"{yil}_il_t{t}.csv.gz")
        d = d.rename(columns=lambda c: PARTI_AD_TUR.get((yil, t), {}).get(c, PARTI_AD.get(c, c)))
        d["plaka"] = d.il.map(lambda s: plaka.get(anahtar(IL_TAKMA.get(tr_upper(s).strip(), s))))
        assert d.plaka.notna().all(), (t, d.loc[d.plaka.isna(), "il"].tolist())
        d["plaka"] = d.plaka.astype(int)
        assert d.plaka.is_unique, t
        T[t] = d.set_index("plaka")
        partiler |= {c for c in d.columns if c not in META + ["il", "plaka"] and not c.startswith("Bağımsız")}
    assert set(T[2].index) == set(T[3].index) == set(T[4].index), "tablolar arasında il listesi farklı"
    assert set(T[6].index) <= set(T[4].index)
    notlar_il, hatali = {}, {}

    def birim(r, t, p):
        oy_kol = [c for c in T[t].columns if c not in META + ["il"]]
        oy = sorted(((c, int(r[c])) for c in oy_kol if r[c] > 0), key=lambda x: -x[1])
        u = {"secmen": int(r.secmen), "oy_kullanan": int(r.oy_kullanan), "gecerli": int(r.gecerli), "gecersiz": None,
             "sandik": None if pd.isna(r.sandik) else int(r.sandik), "fazla_oy_sandik": None, "oylar": [list(x) for x in oy]}
        if p is not None:
            if u["oy_kullanan"] > u["secmen"]:
                notlar_il.setdefault(p, []).append(f"{TUR_AD[t]}: kaynakta oy kullanan ({u['oy_kullanan']:,}) kayıtlı seçmenden "
                                                   f"({u['secmen']:,}) fazla basılmış (dizgi hatası); katılım gösterilmez.".replace(",", "."))
                u["oy_kullanan"] = None
            fark = sum(v for _, v in oy) - u["gecerli"]
            if abs(fark) > 0.05 * u["gecerli"]:
                fs = f"{fark:+,}".replace(",", ".")
                notlar_il.setdefault(p, []).append(f"{TUR_AD[t]}: kaynak satırı iç tutarsız (parti oylarının toplamı geçerli oydan "
                                                   f"{fs} oy, %{100 * fark / u['gecerli']:+.0f} farklı); bu yarışın il sonucu "
                                                   "gösterilmez ve Türkiye toplamına katılmaz.")
                hatali.setdefault(t, []).append(p)
                return None
            if abs(fark) > 0.005 * u["gecerli"]:
                notlar_il.setdefault(p, []).append(f"{TUR_AD[t]}: kaynakta parti oylarının toplamı geçerli oydan {fark:+,} "
                                                   "farklı; oranlar geçerli oya göre.".replace(",", "."))
        return u

    def turkiye(t):
        d = T[t].drop(index=hatali.get(t, []))
        s = d.drop(columns=["il"]).sum()
        u = birim(s, t, None)
        u["il_sayisi"] = len(d)
        u["kaynak_notu"] = "Türkiye toplamı il satırlarının toplamıdır (tabloda Türkiye satırı yok)." + (
            f" Kaynakta iç tutarsız {len(hatali[t])} il satırı ({', '.join(T[t].loc[hatali[t], 'il'])}) toplama katılmadı." if hatali.get(t) else "")
        if t == 4 and yil in TUIK_GECERLI:
            u["kaynak_notu"] += (f" TÜİK İGM tablosundaki Türkiye geçerli oyu {TUIK_GECERLI[yil]:,}; fark "
                                 f"{int(s.gecerli) - TUIK_GECERLI[yil]:+,}.").replace(",", ".")
        return u

    bbox = json.loads((ROOT / "data/staging/national/bbox.json").read_text(encoding="utf-8"))
    iller = {}
    for p in sorted(T[4].index):
        r4 = T[4].loc[p]
        ana = 6 if p in T[6].index else 4
        igm = birim(r4, 4, p)
        iller[str(p)] = {"ad": tr_upper(il24[str(p)]["ad"]), "kaynak_etiket": [r4.il], "bb": ana == 6, "ana": ana,
                         "bbox": bbox["il"].get(str(p)), "ilce_sayisi": None,
                         **({"igm_sonuc": igm} if ana == 6 else {}),
                         "ana_sonuc": birim(T[6].loc[p], 6, p) if ana == 6 else igm,
                         "s2": birim(T[2].loc[p], 2, p), "s3": birim(T[3].loc[p], 3, p)}
        yaz(OUT / f"il{p:02d}.json", {"il": p, "ad": iller[str(p)]["ad"], "ana": ana, "yil": yil, "mahalle_yok": True, "sadece_il": True,
                                      "birimler": {}, "adaylar": {}, "muhtarlik": {}, "sinirsiz": [], "beldeler": {}, "haritada_yok": []})
    notlar = [f"{yil} sonuçları YSK Açık Veri'de yok; YSK seçim arşivindeki il tablolarından (Kesin Seçim Sonuçları) alındı. "
              "İlçe, belediye ve sandık ayrıntısı arşivde bulunamadı; harita il düzeyinde durur.",
              f"Büyükşehir belediyesi olan iller ({len(T[6])}): " + ", ".join(sorted(iller[str(p)]["ad"] for p in T[6].index)) +
              ". Ana yarış bu illerde büyükşehir başkanlığı, diğerlerinde il genel meclisidir.",
              "Belediye başkanlığı ve belediye meclisi il değerleri, ildeki bütün belediye yarışlarının oy toplamıdır; tek bir yarış değildir.",
              "Bağımsız adayların oyları kaynakta tek sütunda toplanmıştır; aday adları yoktur."]
    if yil == 1984:
        notlar.append("Tablodaki \"SDP\", Sosyal Demokrasi Partisi'dir (SODEP; 1985'te HP ile birleşip SHP oldu). HP, Halkçı Parti'dir.")
    if yil == 1989:
        notlar.append("1989 belediye meclisi tablosunun başlığında \"SODEP\" basılıdır; SODEP 1985'te SHP'ye katılmıştı ve öteki üç tablo "
                      "aynı sütunu SHP diye verir. Haritada SHP adıyla gösterilir.")
    out = {"yil": yil, "secim": SECIM_AD[yil], "arsiv": True, "sadece_il": True, "duzey_en_alt": "il",
           "kaynak": "YSK seçim arşivi, Kesin Seçim Sonuçları il tabloları", "kaynak_url": KAYNAK_URL.format(y=yil),
           "tur_ad": TUR_AD, "partiler": sorted(partiler),
           "parti_takma": {k: sorted(v) for k, v in parti_takma_adlari().items()},
           "notlar": notlar, "iller": iller, "turkiye": {str(t): turkiye(t) for t in (4, 6, 2, 3)},
           "il_notlari": {str(p): v for p, v in notlar_il.items()}}
    n1, g1 = yaz(OUT / "iller.json", out)
    yaz(OUT / "ilceler.json", {"yil": yil, "ilceler": {}})
    print(f"{yil}: {len(iller)} il ({len(T[6])} BB) · iller.json gz {g1 / 1024:.0f} KB · il notu {len(notlar_il)} il")
    for t in (4, 6, 2, 3):
        tr = out["turkiye"][str(t)]
        print(f"  {TUR_AD[t]}: geçerli {tr['gecerli']:,} · ilk üç {[(a, round(100 * v / tr['gecerli'], 1)) for a, v in tr['oylar'][:3]]}")
    print("  ", out["turkiye"]["4"]["kaynak_notu"])


if __name__ == "__main__":
    main()
