"""Üretilmiş sonuç verisinin denetimi: iç tutarlılık + resmî Türkiye sonuçlarıyla karşılaştırma.

Okur: SECIM_DATA/sonuc/*/iller.json, ilceler.json, SECIM_DATA/sinir_tarih/il_*.json, data/raw/tuik_mahalli/igm_1984_2009.xls
Denetimler (her biri BAŞARILI / HATA satırı yazar; bir hata varsa çıkış kodu 1):
  1. il birimlerinde parti oyları toplamı ≈ geçerli oy (fark %0,5'ten büyükse o il için il notu olmalı: kaynak tutarsızlığı
     açıklanmış olmalı). Oranı yayından gelen (1950–57, "oran") ve sandalye yılları atlanır.
  2. oy kullanan ≤ kayıtlı seçmen
  3. il_surum varsa sınır dosyası vardır ve özellik kimlikleri il listesiyle birebir aynıdır
  4. ilçe kayıtlarının ili o yılın il listesinde vardır
  5. Türkiye toplamları resmî sonuçlarla (YSK ilanları; tolerans 0,02 puan)
  6. Yerel seçim İGM parti payları TÜİK tablosuyla (1984–2009; tolerans 0,3 puan — 1984'te iç tutarsız Şanlıurfa satırı
     toplama katılmadığı için ANAP farkı ~0,25 puandır)
Kullanım: python -X utf8 tests/veri_denetim.py
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
hatalar, basarili = [], []


def kontrol(ad, kosul, ayrinti=""):
    (basarili if kosul else hatalar).append(f"{ad}{(' — ' + ayrinti) if ayrinti else ''}")


def pay(u, ad, takma):
    adlar = {ad, *takma.get(ad, [])}
    return 100 * sum(v for a, v in u["oylar"] if a in adlar) / u["gecerli"]


# Resmî Türkiye sonuçları (yurt içi + yurt dışı toplamı; YSK kesin sonuç ilanları)
RESMI = {
    ("cb2023a", "9_toplam", "RECEP TAYYİP ERDOĞAN"): 49.52,
    ("cb2023b", "9_toplam", "RECEP TAYYİP ERDOĞAN"): 52.18,
    ("cb2018", "9_toplam", "RECEP TAYYİP ERDOĞAN"): 52.59,
    ("cb2014", "9_toplam", "RECEP TAYYİP ERDOĞAN"): 51.79,
    ("ref2017", "7_toplam", "EVET"): 51.41,
    ("ref2010", "7_toplam", "EVET"): 57.88,
    ("mv2015k", "8_toplam", "AK PARTİ"): 49.50,
    ("mv2015h", "8_toplam", "AK PARTİ"): 40.87,
    ("mv2011", "8_toplam", "AK PARTİ"): 49.83,
}
TUIK_YIL = {1984: 2, 1989: 3, 1994: 4, 1999: 5, 2004: 6, 2009: 7}  # xls sütunu


def main():
    anahtarlar = sorted(p.name for p in (SD / "sonuc").iterdir() if (p / "iller.json").exists())
    for k in anahtarlar:
        oz = json.loads((SD / "sonuc" / k / "iller.json").read_text(encoding="utf-8"))
        notlu = set(oz.get("il_notlari", {}))
        tutarsiz, fazla = [], []
        for p, i in oz["iller"].items():
            for alan in ("ana_sonuc", "igm_sonuc", "s2", "s3"):
                u = i.get(alan)
                if not u or not u.get("oylar") or u.get("oran") or u.get("sandalye_verisi") or not u.get("gecerli"):
                    continue
                f = sum(v for _, v in u["oylar"]) - u["gecerli"]
                if abs(f) > 0.005 * u["gecerli"] and p not in notlu:
                    tutarsiz.append(f"{i['ad']}/{alan} {f:+}")
                if u.get("oy_kullanan") is not None and u.get("secmen") and u["oy_kullanan"] > u["secmen"]:
                    fazla.append(f"{i['ad']}/{alan}")
        kontrol(f"{k}: parti toplamı = geçerli (açıklanmamış fark yok)", not tutarsiz, ", ".join(tutarsiz[:5]))
        kontrol(f"{k}: oy kullanan ≤ seçmen", not fazla, ", ".join(fazla[:5]))
        if oz.get("il_surum") and not oz.get("yalniz_turkiye"):  # 1963–1977: il sonucu yok, sınır yalnız gri zemin
            f = SD / "sinir_tarih" / f"il_{oz['il_surum']}.json"
            ok = f.exists()
            ids = {ft["id"] for ft in json.loads(f.read_text(encoding="utf-8"))["features"]} if ok else set()
            kontrol(f"{k}: il sınırları ({oz['il_surum']}) il listesiyle birebir", ok and ids == {int(p) for p in oz["iller"]},
                    "" if ok else "dosya yok")
        ic = SD / "sonuc" / k / "ilceler.json"
        if ic.exists():
            ilc = json.loads(ic.read_text(encoding="utf-8"))["ilceler"]
            yok = [e.get("ad") for e in ilc.values() if str(e["il"]) not in oz["iller"]]
            kontrol(f"{k}: ilçelerin ili il listesinde", not yok, ", ".join(map(str, yok[:5])))
    # resmî Türkiye sonuçları
    takma_hepsi = {}
    for (k, t, ad), resmi in RESMI.items():
        oz = json.loads((SD / "sonuc" / k / "iller.json").read_text(encoding="utf-8"))
        bizim = pay(oz["turkiye"][t], ad, {})
        kontrol(f"{k}: {ad} %{bizim:.2f} (resmî %{resmi:.2f})", abs(bizim - resmi) <= 0.02)
    # TÜİK İGM tablosu (yerel seçimler)
    x = pd.read_excel(ROOT / "data/raw/tuik_mahalli/igm_1984_2009.xls", header=None)
    gecerli = {y: int(x.iloc[10, c]) for y, c in TUIK_YIL.items()}
    for i in range(len(x)):
        r = x.iloc[i]
        if not (isinstance(r[0], str) and r[1] == "A" and "(" in r[0]):
            continue
        kisa = r[0][r[0].rfind("(") + 1:r[0].rfind(")")].strip()
        for y, c in TUIK_YIL.items():
            if r[c] == "-" or not isinstance(r[c], (int, float)):
                continue
            tp = 100 * r[c] / gecerli[y]
            if tp < 3:
                continue
            oz = json.loads((SD / "sonuc" / str(y) / "iller.json").read_text(encoding="utf-8"))
            takma = {a: set(v) for a, v in oz.get("parti_takma", {}).items()}
            u = oz["turkiye"]["4"]
            adlar = [a for a, _ in u["oylar"]]
            ad = kisa if kisa in adlar else next((a for a in adlar if kisa in takma.get(a, set()) or a.startswith(kisa)), None)
            if ad is None:
                kontrol(f"{y} İGM: {kisa} TÜİK %{tp:.1f} — bizde yok", False)
                continue
            bp = pay(u, ad, takma)
            kontrol(f"{y} İGM: {ad} %{bp:.2f} (TÜİK %{tp:.2f})", abs(bp - tp) <= 0.3)
    # YSK ilanlarıyla seçmen (cezaevi sandıklarının seçmeni hariç) ve 2 Haziran 2024 yenilemesi
    oku = lambda k, ad: json.loads((SD / "sonuc" / k / ad).read_text(encoding="utf-8"))
    # cezaevi seçmeni 2014 yerel dahil ve öncesinde dahil, 2014 CB ve sonrasında hariç (YSK kitapları; sayfa build_national_results'ta)
    for k, alan, il, beklenen in [("cb2023b", "9", None, 60771236), ("ref2017", "7", None, 55319222),
                                  ("2024", "6", None, 47867134), ("2019", None, "34", 10560963),
                                  ("mv2011", "8", None, 50237343), ("ref2010", "7", None, 49495493), ("2014", "6", None, 40727194),
                                  ("cb2014", "9", None, 52894115), ("mv2015h", "8", None, 53741838), ("mv2018", "8", None, 56322632),
                                  ("2019", "6", None, 44212704), ("mv2023", "8", None, 60721745),
                                  ("2009", "4", None, 48049250)]:  # TÜİK 48.049.446; açık veride 5 sandık eksik (kartta not)
        oz = oku(k, "iller.json")
        u = oz["iller"][il]["ana_sonuc"] if il else oz["turkiye"][alan]
        kontrol(f"{k}{'/' + il if il else ''}: seçmen YSK ilanıyla aynı ({beklenen:,})", u["secmen"] == beklenen, f"bizde {u['secmen']:,}")
    ilc09 = oku("2009", "ilceler.json")["ilceler"]
    kontrol("2009: 7 Haziran yenilemesi — sonucu açık veride olmayan 6 ilçe belediyesi işaretli",
            sum(1 for e in ilc09.values() if e.get("yenileme_yok")) == 6)
    kontrol("2009: açık veri–TÜİK farkı ve 7 Haziran 2009 yenilemesi notta", sum("TÜİK" in n for n in oku("2009", "iller.json")["notlar"]) >= 2)
    for k in ("ref2010", "cb2018", "cb2014", "cb2023b"):  # açık veri ≠ ilan: fark kayıtlı ve kartta görünür
        kontrol(f"{k}: YSK ilanıyla kaynak farkı kayıtlı", bool(oku(k, "iller.json")["turkiye"].get("resmi_fark")))
    pin = oku("2024", "ilceler.json")["ilceler"]["469"]["2"]
    oy = dict(pin["oylar"])
    kontrol("2024 Pınarbaşı: 2 Haziran yenilemesi (CHP 6.827, MHP 6.509, seçmen 18.960)",
            oy.get("CHP") == 6827 and oy.get("MHP") == 6509 and pin["secmen"] == 18960 and pin.get("yenileme", {}).get("tarih") == "2 Haziran 2024")
    kontrol("2024 Pınarbaşı: iptal edilen 31 Mart sonucu arşivde (CHP 5.082)", dict(pin["yenileme"]["iptal"]["oylar"]).get("CHP") == 5082)
    # Bütün birimlerde (Türkiye/il/ilçe/belde/mahalle × yarış) parti oyları toplamı = geçerli oy; farklı olanlar yalnız bilinen
    # kaynak farkları kaydında olabilir (tests/toplam_istisna.json). Yeni bir fark ya da kayıtta olup artık görülmeyen fark: hata.
    sys.path.insert(0, str(Path(__file__).parent))
    import toplam_tara
    gercek = {tuple(r[:4]) + (r[6],) for r in toplam_tara.hepsi()}
    kayit = {(k["yil"], k["duzey"], k["anahtar"], k["yaris"], k["fark"]) for k in json.loads((Path(__file__).parent / "toplam_istisna.json").read_text(encoding="utf-8"))["birimler"]}
    yeni, kayip = sorted(gercek - kayit), sorted(kayit - gercek)
    kontrol(f"bütün birimler: parti toplamı = geçerli oy ({len(gercek)} bilinen kaynak farkı dışında)", not yeni and not kayip,
            f"yeni: {yeni[:5]} · kayıtta olup yok: {kayip[:5]}")
    # Yerel 1963–1977: YSK arşivi, yalnız Türkiye toplamı (scripts/build_yerel_turkiye.py); PDF'teki değerler
    t73 = oku("1973", "iller.json")
    u73 = t73["turkiye"]["4"]
    kontrol("1973 İGM: AP 3.208.235, CHP 3.726.041, geçerli 9.973.499, 1.915 üyelik (YSK arşivi)",
            dict(u73["oylar"]).get("AP") == 3208235 and dict(u73["oylar"]).get("CHP") == 3726041 and u73["gecerli"] == 9973499
            and sum(u73["sandalye"].values()) == 1915 and t73["yalniz_turkiye"] and t73["iller"] == {})
    kontrol("1963–1977: dört yıl × üç yarış (İGM, belediye başkanlığı, belediye meclisi)",
            all(set(oku(str(y), "iller.json")["turkiye"]) == {"2", "3", "4"} for y in (1963, 1968, 1973, 1977)))
    kontrol("1963 belediye: parti toplamı geçerli oydan az (kaynakta), notlu",
            all(oku("1963", "iller.json")["turkiye"][t].get("kaynak_notu") for t in ("2", "3")))
    # Kaynak dizini (scripts/build_kaynak_dizini.py): açık veri yıllarında sonucu olan her muhtarlık × yarışın sonucunu veren
    # YSK sorgusu kayıtlı; yanıtın adresi, zamanı ve SHA-256'sı var
    for y in ("2024", "2019", "2014", "2009", "ref2010", "mv2011", "cb2014", "mv2015h", "mv2015k", "ref2017", "mv2018", "cb2018", "mv2023", "cb2023a", "cb2023b"):
        top = eks = bozuk = 0
        for il in range(1, 82):
            kf, f = SD / "sonuc" / y / f"kaynak{il:02d}.json", SD / "sonuc" / y / f"il{il:02d}.json"
            if not f.exists():
                continue
            if not kf.exists():
                eks += 1; continue
            k, d = json.loads(kf.read_text(encoding="utf-8")), json.loads(f.read_text(encoding="utf-8"))
            bozuk += sum(1 for r in k["y"] if not (r[0].startswith("https://acikveri.ysk.gov.tr/api/") and r[1] and len(r[2]) == 64))
            for tur, bir in d["birimler"].items():
                tk = (str(d.get("ana") or 4) if tur == "ana" else tur) if set(k["t"]) <= {"2", "3", "4", "6"} else next(iter(k["t"]))
                ms = k["t"].get(tk, {}).get("m", {})
                for mid in bir:
                    if not mid.endswith("_cezaevi"):
                        top += 1; eks += mid not in ms
        kontrol(f"{y}: her muhtarlık sonucunun YSK sorgusu kaynak dizininde ({top:,} birim × yarış)", top > 0 and eks == 0 and bozuk == 0,
                f"eksik {eks}, bozuk kayıt {bozuk}")
    # Eşleştirme sicili: her yılda dosya var; 2009'da adla ve bağlanamayan birimler, 2024'te istisna yok
    sic = {y: (SD / "sonuc" / y / "eslesme.csv") for y in ("2009", "2024", "mv2007", "1999")}
    kontrol("eşleştirme sicili: 2009/2024/2007/1999 dosyaları var", all(p.exists() for p in sic.values()))
    if all(p.exists() for p in sic.values()):
        satir = {y: p.read_text(encoding="utf-8-sig").splitlines()[1:] for y, p in sic.items()}
        kontrol("eşleştirme sicili: 2024'te istisna yok, 2009'da adla ve bağlanamayan birimler kayıtlı",
                not satir["2024"] and any(";adla;" in s for s in satir["2009"]) and any(";bağlanamadı;" in s for s in satir["2009"]))
    for s in basarili:
        print("BAŞARILI", s)
    for s in hatalar:
        print("HATA    ", s)
    print(f"\n{len(basarili)} başarılı, {len(hatalar)} hata")
    sys.exit(1 if hatalar else 0)


if __name__ == "__main__":
    main()
