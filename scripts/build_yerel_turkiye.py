"""1963–1977 mahalli idareler seçimleri: yalnız Türkiye toplamı (YSK seçim arşivi, Kesin Seçim Sonuçları).

Kaynak: YSK sunucusundaki tek sayfalık PDF'ler (scripts/fetch_ysk_arsiv.py, data/raw/ysk_arsiv/{yıl}/): her yarış için
kayıtlı seçmen, oy kullanan, geçerli oy ve partilerin oyu ile kazandığı üyelik/başkanlık sayısı. İl, ilçe ve belediye
ayrıntısı bu PDF'lerde yok; çevrim içi bir kaynakta da bulunamadı (DİE'nin basılı "Mahalli Seçimler Sonuçları" ciltleri
il tablolarını içerir, dijital kopyası bulunamadı — 26.10.2026). Harita bu yıllarda boyanmaz; kartta Türkiye toplamı.

Çıktı: sonuc/{yıl}/iller.json — "yalniz_turkiye": true, "iller": {}, "turkiye": {"4"|"2"|"3": birim}; birimde
"sandalye" (kazanılan üyelik/başkanlık) ve "sandalye_ad". Parti adları milletvekili verisindeki kısaltmalara çevrilir.
Kullanım: python scripts/build_yerel_turkiye.py
"""
import json
import os
import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc"
BASE = "https://www.ysk.gov.tr/doc/dosyalar/docs/Mahalli"
SECIM = {1963: "17 Kasım 1963", 1968: "2 Haziran 1968", 1973: "9 Aralık 1973", 1977: "11 Aralık 1977"}
KISA = {"Adalet Partisi": "AP", "Cumhuriyet Halk Partisi": "CHP", "Cumhuriyetçi Köylü Millet Partisi": "CKMP",
        "Millet Partisi": "MİLLET PARTİSİ (1962)", "Türkiye İşçi Partisi": "TİP", "Yeni Türkiye Partisi": "YTP",
        "Birlik Partisi": "BİRLİK PARTİSİ (1966)", "Güven Partisi": "GÜVEN PARTİSİ (1967)", "Cumhuriyetçi Güven Partisi": "CGP",
        "Demokratik Parti": "DEMOKRATİK PARTİ", "Milli Selamet Partisi": "MSP", "Milliyetçi Hareket Partisi": "MHP",
        "Türkiye Birlik Partisi": "TBP", "Türkiye Sosyalist İşçi Partisi": "TÜRKİYE SOSYALİST İŞÇİ PARTİSİ",
        "Sosyalist Devrim Partisi": "SOSYALİST DEVRİM PARTİSİ", "Türkiye Ulusal Kadınlar Partisi": "TÜRKİYE ULUSAL KADINLAR PARTİSİ",
        "Bağımsızlar": "Bağımsız adayların toplamı"}
TUR = {"Il_Genel_Meclisi": "4", "İl_Genel_Meclisi": "4", "Belediye_Baskanligi": "2", "Belediye_Baskanlıgı": "2", "Belediye_Başkanligi": "2", "Belediye_Meclis": "3"}
sayi = lambda s: int(s.replace(".", ""))


def oku(pdf):
    t = pdfplumber.open(pdf).pages[0].extract_text()
    bas = lambda kalip: sayi(re.search(kalip + r"\s*:?\s*([\d.]+)", t, re.I).group(1))
    u = {"secmen": bas(r"(?:Kayıtlı seçmen|Seçmen) Sayısı"), "oy_kullanan": bas(r"(?:Oy Kullanan|Oyunu Kullanan) Seçmen Sayısı"),
         "gecerli": bas(r"Geçerli (?:Sayılan )?Oy Sayısı"), "gecersiz": None, "sandik": None, "fazla_oy_sandik": None}
    oy, koltuk, bilinmeyen = [], {}, []
    for satir in t.split("\n"):
        m = re.fullmatch(r"(.+?) ([\d.]+)(?: ([\d.]+|-))?", satir.strip())
        if not m or m.group(1) not in KISA:
            if m and not re.search(r"Sayısı|SEÇİM", satir):
                bilinmeyen.append(satir)
            continue
        ad = KISA[m.group(1)]
        oy.append([ad, sayi(m.group(2))])
        if m.group(3) and m.group(3) != "-":
            koltuk[ad] = sayi(m.group(3))
    assert not bilinmeyen, (pdf, bilinmeyen)
    u["oylar"] = sorted(oy, key=lambda x: -x[1])
    u["sandalye"] = koltuk
    u["sandalye_ad"] = "başkanlık" if "BAŞKANLIĞI" in t else "üyelik"
    u["il_sayisi"] = None
    fark = sum(o for _, o in oy) - u["gecerli"]
    if fark:
        u["kaynak_notu"] = f"Kaynakta parti oylarının toplamı geçerli oydan {fark:+,} farklı; değerler kaynakta olduğu gibi.".replace(",", ".")
    eksik = [a for a, _ in oy if a not in koltuk]
    return u, eksik


def main():
    for yil, tarih in SECIM.items():
        d = ROOT / "data" / "raw" / "ysk_arsiv" / str(yil)
        turkiye, url, notlar = {}, None, []
        for pdf in sorted(d.glob("*.pdf")):
            tur = next(v for k, v in TUR.items() if k in pdf.name)
            u, eksik = oku(pdf)
            turkiye[tur] = u
            if tur == "4":
                url = f"{BASE}/{yil}/KesinSecimSonuclari/" + pdf.name.replace("İl", "%C4%B0l").replace("ı", "%C4%B1")
            print(f"{yil} t{tur}: geçerli {u['gecerli']:,} · parti toplamı {sum(o for _, o in u['oylar']):,} · {len(u['oylar'])} satır"
                  + (f" · koltuk sayısı yazılmamış: {eksik}" if eksik else ""))
        partiler = sorted({a for u in turkiye.values() for a, _ in u["oylar"] if not a.startswith("Bağımsız")})
        notlar = [f"{yil} sonuçları YSK seçim arşivindeki Kesin Seçim Sonuçları tablolarından (Türkiye toplamı, tek sayfa). "
                  "İl, ilçe ve belediye ayrıntısı bu tablolarda yok ve çevrim içi bir kaynakta bulunamadı; harita bu yıl boyanmaz.",
                  "Ana yarış il genel meclisidir (büyükşehir belediyesi yoktu). Belediye başkanlığı ve belediye meclisi toplamları, "
                  "ayrı ayrı yapılan belediye yarışlarının oy toplamıdır; tek bir yarış değildir.",
                  "Tabloda partilerin kazandığı üyelik/başkanlık sayıları da var; kartta oyların yanında verilir."]
        if "2" not in turkiye:
            notlar.append(f"{yil} belediye başkanlığı tablosu YSK sunucusunda bulunamadı; bu yarış bu yıl için gösterilmez.")
        cikti = {"yil": yil, "secim": f"{tarih} Mahalli İdareler Seçimi", "arsiv": True, "sadece_il": True, "yalniz_turkiye": True,
                 "duzey_en_alt": "turkiye", "kaynak": "YSK seçim arşivi, Kesin Seçim Sonuçları (Türkiye toplamı)", "kaynak_url": url,
                 "tur_ad": {"4": "İl Genel Meclisi", "2": "Belediye Başkanlığı", "3": "Belediye Meclisi"},
                 "partiler": partiler, "parti_takma": {}, "notlar": notlar, "iller": {}, "turkiye": turkiye, "il_surum": "1957"}
        (SD / str(yil)).mkdir(parents=True, exist_ok=True)
        yaz(SD / str(yil) / "iller.json", cikti)


if __name__ == "__main__":
    main()
