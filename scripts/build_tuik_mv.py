"""1950–2007 milletvekili genel seçimlerini (TÜİK yayını, parse_tuik_mv.py) il düzeyinde harita biçimine çevirir.

Çıktı: SECIM_DATA/sonuc/mv{yıl}/ — genel oylama biçimi, yalnız il düzeyi (`sadece_il`): iller.json, boş ilceler.json,
küçük il{NN}.json. 2011 bu yayında da var ama API'den sandık düzeyinde alındığı için burada üretilmez (çapraz denetim
için kullanıldı: il geçerli oyları 81 ilin 80'inde birebir).

Kurallar:
  - Oylar yayındaki "alınan oy" (A); milletvekili sayıları (C) ayrıca. 1983 ve sonrasında il satırları gümrük
    kapılarında kullanılan oyları da içerir (toplam geçerli oy).
  - 1950, 1954, 1957: A, aday başına ORTALAMA oydur (yayın notu). Bu yıllarda oranlar yayının kendi yüzdeleridir (B);
    birimde "oran" olarak verilir, istemci bunları kullanır. Ortalama oylar bilgi amaçlı gösterilir.
  - Yayın dipnotu: 1954 TİP satırı = İşçi Partisi, 1957 YTP satırı = Vatan Partisi, 1969 CGP satırı = Güven
    Partisi, 1969 TBP satırı = Birlik Partisi. Bu satırlar gerçek parti adıyla yazılır.
  - Aynı kısaltmayı taşıyan farklı partiler ayrı ad alır (1946 Demokrat Parti ≠ sonraki DP; Millet Partisi 1948 /
    1962 / 1992). Tablo 24'teki adlar API yazımına çevrilir (SAADET PARTİSİ → SAADET, MİLLET PARTİSİ → MİLLET).
  - Kaynaktaki iç tutarsızlıklar (parti toplamı ≠ geçerli oy; il toplamları ≠ Türkiye satırı) düzeltilmez.
Kullanım: python -X utf8 scripts/build_tuik_mv.py
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402
from build_prototype import parti_takma_adlari  # noqa: E402
from match_mahalle import norm, tr_upper  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
KAYNAK_URL = "https://www.ysk.gov.tr/doc/dosyalar/1923-2011-MVSecimleri-Tuik.pdf"
TARIH = {1950: "14 Mayıs 1950", 1954: "2 Mayıs 1954", 1957: "27 Ekim 1957", 1961: "15 Ekim 1961", 1965: "10 Ekim 1965",
         1969: "12 Ekim 1969", 1973: "14 Ekim 1973", 1977: "5 Haziran 1977", 1983: "6 Kasım 1983", 1987: "29 Kasım 1987",
         1991: "20 Ekim 1991", 1995: "24 Aralık 1995", 1999: "18 Nisan 1999", 2002: "3 Kasım 2002", 2007: "22 Temmuz 2007"}
IL_TAKMA = {"AFYON": "AFYONKARAHİSAR", "İÇEL": "MERSİN", "MERSİN (İÇEL)": "MERSİN"}
DIPNOT = {(1954, "TİP"): "İŞÇİ PARTİSİ (İP, 1950)", (1957, "YTP"): "VATAN PARTİSİ (1954)",
          (1969, "CGP"): "GÜVEN PARTİSİ (1967)", (1969, "TBP"): "BİRLİK PARTİSİ (1966)"}


def parti_adi(tablo, yil, ad):
    ad = "YTP" if ad == "YTP(VP)" else ad  # bazı il sayfalarında YTP satırının etiketi (1957 notu)
    if (yil, ad) in DIPNOT:
        return DIPNOT[(yil, ad)]
    if ad == "BĞMZ":
        return "Bağımsızlar (toplam)"
    if tablo == 23:
        if ad == "DP":
            return "DEMOKRAT PARTİ (1946)"
        if ad == "MİLLET PARTİSİ":
            return "MİLLET PARTİSİ (1948)" if yil <= 1954 else "MİLLET PARTİSİ (1962)"
        return ad
    # 2002'deki YTP (Yeni Türkiye Partisi, 2002) 1961–1969 YTP'sinden farklı partidir
    return {"SAADET PARTİSİ": "SAADET", "MİLLET PARTİSİ": "MİLLET", "YTP": "YTP (2002)"}.get(ad, ad)


def main():
    df = pd.read_csv(SD / "staging" / "tuik_mv" / "mv_il.csv.gz")
    il24 = json.loads((SD / "sonuc/2024/iller.json").read_text(encoding="utf-8"))["iller"]
    bbox = json.loads((ROOT / "data/staging/national/bbox.json").read_text(encoding="utf-8"))
    key = lambda s: norm(s)[0].replace(" ", "")
    plaka = {key(v["ad"]): int(k) for k, v in il24.items()}
    df["plaka"] = df.il.map(lambda s: None if s == "TÜRKİYE" else plaka.get(key(IL_TAKMA.get(s, s))))
    assert df.loc[df.il != "TÜRKİYE", "plaka"].notna().all(), df.loc[df.plaka.isna() & (df.il != "TÜRKİYE"), "il"].unique()
    # Aynı il iki adla (AFYON/AFYONKARAHİSAR, İÇEL/MERSİN) yalnız farklı tablolarda geçer
    assert (df[df.il != "TÜRKİYE"].groupby(["tablo", "plaka"]).il.nunique() == 1).all()
    kal = df[df.parti.isna()].pivot_table(index=["il", "plaka", "yil"], columns="kalem", values="deger", aggfunc="first", dropna=False)
    par = df[df.parti.notna()].copy()
    par["ad"] = [parti_adi(t, y, a) for t, y, a in zip(par.tablo, par.yil, par.parti)]
    par = par.pivot_table(index=["il", "yil", "ad"], columns="kalem", values="deger", aggfunc="first").reset_index()
    partiler_hepsi = set()
    for yil in sorted(TARIH):
        anahtar = f"mv{yil}"
        OUT = SD / "sonuc" / anahtar
        OUT.mkdir(parents=True, exist_ok=True)
        ortalama = yil <= 1957
        k = kal.xs(yil, level="yil")
        k = k[k.secmen.notna()]  # o yıl var olan iller

        def birim(il_ad, r):
            g = par[(par.il == il_ad) & (par.yil == yil) & par.A.notna()]
            gec = (r.get("toplam_gecerli") if yil >= 1983 else r.get("gecerli"))
            gec = None if pd.isna(gec) else int(gec)
            u = {"secmen": int(r.secmen), "oy_kullanan": None if pd.isna(r.oy_kullanan) else int(r.oy_kullanan),
                 "gecerli": gec if gec is not None else int(g.A.sum()), "gecersiz": None, "sandik": None, "fazla_oy_sandik": None,
                 "mv": None if pd.isna(r.mv) else int(r.mv)}
            if ortalama:  # sıralama ve oran yayının yüzdesine göre; oylar aday başına ortalama
                g = g.sort_values("B", ascending=False)
                u["oran"] = {a: float(b) for a, b in zip(g.ad, g.B) if pd.notna(b)}
                u["ortalama_oy"] = True
            else:
                g = g.sort_values("A", ascending=False)
            u["oylar"] = [[a, int(v)] for a, v in zip(g.ad, g.A) if v > 0]
            u["sandalye"] = {a: int(c) for a, c in zip(g.ad, g.C) if pd.notna(c) and c > 0}
            return u

        iller, tr, il_notlari = {}, None, {}
        for (il_ad, plk), r in k.iterrows():
            if il_ad == "TÜRKİYE":
                tr = birim(il_ad, r)
                continue
            plk = int(plk)
            iller[plk] = {"ad": tr_upper(IL_TAKMA.get(il_ad, il_ad)).replace("MERSİN", "İÇEL" if yil < 2002 else "MERSİN"), "bb": False, "ana": 8,
                          "bbox": bbox["il"].get(str(plk)), "ilce_sayisi": None, "ana_sonuc": birim(il_ad, r)}
            u = iller[plk]["ana_sonuc"]
            fark = sum(v for _, v in u["oylar"]) - u["gecerli"]
            if not ortalama and abs(fark) > 0.005 * u["gecerli"]:
                # yayının kendi tutarsızlığı: parti oyları kendi yüzdeleriyle (B) tutar, yüzdelerin toplamı 100 değildir
                b = par[(par.il == il_ad) & (par.yil == yil)].B.sum()
                fs, bs = f"{fark:+,}".replace(",", "."), f"{b:.1f}".replace(".", ",")
                il_notlari[str(plk)] = [f"Yayında bu ilin parti oylarının toplamı geçerli oydan {fs} oy farklı (kaynakta)"
                                        + (f"; yayındaki parti yüzdelerinin toplamı da %{bs}" if abs(b - 100) > 0.3 else "")
                                        + ". Oranlar geçerli oya göredir."]
            yaz(OUT / f"il{plk:02d}.json", {"il": plk, "ad": iller[plk]["ad"], "ana": 8, "yil": anahtar, "mahalle_yok": True,
                                            "sadece_il": True, "birimler": {}, "adaylar": {}, "muhtarlik": {}, "sinirsiz": [],
                                            "beldeler": {}, "haritada_yok": []})
        partiler = sorted({a for u in iller.values() for a, _ in u["ana_sonuc"]["oylar"]} - {"Bağımsızlar (toplam)"})
        partiler_hepsi |= set(partiler)
        yok = sorted(v["ad"] for k_, v in il24.items() if int(k_) not in iller)
        notlar = [f"Kaynak: TÜİK, Milletvekili Genel Seçimleri 1923–2011 (YSK sunucusunda). Yalnız il düzeyi; ilçe ve sandık sonucu yok.",
                  "İller 2024 sınırlarıyla çizilir; o yıl il olmayan yerler boş görünür ve sonuçları o zamanki ilinin "
                  "toplamındadır. İl sınırları sonradan değiştiği için il alanları o yılki alandan farklı olabilir."]
        if ortalama:
            notlar.append("1950–1957'de çoğunluk (liste) sistemi: yayındaki oy sayıları partinin adayları başına ORTALAMA oydur; "
                          "oy oranları yayının kendi yüzdeleridir.")
        if yil >= 1983:
            notlar.append("İl oylarına gümrük kapılarında kullanılan oylar dahildir (yayının toplam geçerli oy satırı).")
        if any(y == yil for y, _ in DIPNOT):
            notlar.append("Yayın notu: " + "; ".join(f"{p} satırındaki oy {a}" for (y, p), a in DIPNOT.items() if y == yil) + ".")
        if yil == 1999:
            notlar.append("Düzce 1999 seçiminde henüz il değildi (Bolu'ya bağlı).")
        tr["il_sayisi"] = len(iller)
        iller_out = {"yil": yil, "anahtar": anahtar, "genel": True, "arsiv": True, "sadece_il": True, "duzey_en_alt": "il",
                     "secim": f"{TARIH[yil]} Milletvekili Genel Seçimi", "kaynak": "TÜİK, Milletvekili Genel Seçimleri 1923–2011",
                     "kaynak_url": KAYNAK_URL, "tur_ad": {"8": "Milletvekili Genel Seçimi"}, "notlar": notlar, "partiler": partiler,
                     "parti_takma": {k_: sorted(v) for k_, v in parti_takma_adlari().items()}, "aday_secimi": False,
                     "iller": iller, "turkiye": {"8": tr}, "o_yil_il_olmayan": yok, "il_notlari": il_notlari}
        n1, g1 = yaz(OUT / "iller.json", iller_out)
        yaz(OUT / "ilceler.json", {"yil": anahtar, "ilceler": {}})
        top = tr["oylar"][:4] if not ortalama else sorted(tr["oran"].items(), key=lambda x: -x[1])[:4]
        print(f"{anahtar}: {len(iller)} il · iller.json gz {g1 / 1024:.1f} KB · Türkiye: "
              + ", ".join(f"{a} {round(100 * v / tr['gecerli'], 2) if not ortalama else v}" for a, v in top))
    print("bütün parti adları:", sorted(partiler_hepsi))


if __name__ == "__main__":
    main()
