"""Tek parti dönemi (1923–1943) ve 1946 milletvekili dağılımlarını (TÜİK yayını Tablo 5 ve 6) harita biçimine çevirir.

Bu seçimlerde il bazında OY sonucu yoktur:
  - 1923–1943: iki dereceli seçim; yayın yalnız illerin çıkardığı milletvekili sayısını verir, parti dağılımını vermez
    (1931 ve 1935'te CHF bağımsız adaylara da yer açmıştı; sandalyeler partiye yazılmaz).
  - 1946: yayın il bazında oy verisine ulaşamadığını belirtir; partilere göre milletvekili sayısı vardır.
Çıktı: SECIM_DATA/sonuc/mv{yıl}/ — yalnız il; birimde oylar boş, `mv` (milletvekili) ve 1946'da `sandalye` (partiye göre).
Bugün il olmayan eski iller (Çatalca, Ergani, …) çizilmez; bugün bulundukları ille birlikte listelenir. 1923–1931'de ayrı
olan Mersin ve İçel bugünkü Mersin alanında toplanır ve not edilir. Kaynak etiketleri ("Adana (Seyhan)") korunur.
Denetim: il sayıları toplamı = yayının Toplam satırı; 1946'da CHP + DP + BĞMZ = il toplamı (assert).
Kullanım: python -I -X utf8 scripts/build_tuik_sandalye.py
"""
import json
import os
import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402
from build_prototype import parti_takma_adlari  # noqa: E402
from match_mahalle import norm, tr_upper  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
PDF = ROOT / "data/raw/ysk_arsiv/mv/1923-2011-MVSecimleri-Tuik.pdf"
KAYNAK_URL = "https://www.ysk.gov.tr/doc/dosyalar/1923-2011-MVSecimleri-Tuik.pdf"
CID = {"(cid:248)": "İ", "(cid:247)": "ğ", "(cid:250)": "ş", "(cid:246)": "Ğ", "(cid:249)": "Ş", "(cid:251)": "ı"}
TEK = [1923, 1927, 1931, 1935, 1939, 1943]
TARIH = {1923: "1923", 1927: "1927", 1931: "1931", 1935: "1935", 1939: "1939", 1943: "1943", 1946: "21 Temmuz 1946"}
# Bugün il olmayan eski iller → bugün bulundukları il (plaka); çizilmez, o ilin ve Türkiye kartında listelenir
ESKI_IL = {"Çatalca": 34, "Ergani": 21, "Gelibolu": 17, "Kozan": 1, "Siverek": 63, "Şebinkarahisar": 28, "Cebelibereket": 80}
IL_TAKMA = {"İÇEL": "MERSİN", "MARAŞ": "KAHRAMANMARAŞ", "URFA": "ŞANLIURFA", "AFYON": "AFYONKARAHİSAR"}


def fx(t):
    for k, v in CID.items():
        t = t.replace(k, v)
    return t


def sayi(s):
    return 0 if s == "-" else int(s)


def main():
    with pdfplumber.open(PDF) as pdf:
        t5 = fx(pdf.pages[24].extract_text())
        t6 = fx(pdf.pages[25].extract_text())
    assert "5. Tek parti döneminde" in t5 and "6. Siyasi parti" in t6 and "1946" in t6
    il24 = json.loads((SD / "sonuc/2024/iller.json").read_text(encoding="utf-8"))["iller"]
    bbox = json.loads((ROOT / "data/staging/national/bbox.json").read_text(encoding="utf-8"))
    key = lambda s: norm(s)[0].replace(" ", "")
    plaka = {key(v["ad"]): int(k) for k, v in il24.items()}

    def plk(etiket):
        ad = etiket.split("(")[0].strip()
        if ad in ESKI_IL:
            return None, ad
        p = plaka.get(key(IL_TAKMA.get(tr_upper(ad), tr_upper(ad))))
        assert p, etiket
        return p, ad

    # ---- Tablo 5: tek parti dönemi ----
    tek = {y: {} for y in TEK}
    toplam5 = None
    for ln in t5.splitlines():
        m = re.fullmatch(r"(.+?)((?: (?:\d+|-)){6})", ln.strip())
        if not m or ln.startswith("İl 1923"):
            continue
        ad, vals = m.group(1).strip(), [sayi(x) for x in m.group(2).split()]
        if ad == "Toplam":
            toplam5 = dict(zip(TEK, vals))
            continue
        for y, v in zip(TEK, vals):
            if v:
                tek[y][ad] = v
    for y in TEK:
        assert sum(tek[y].values()) == toplam5[y], (y, sum(tek[y].values()), toplam5[y])
    # ---- Tablo 6: 1946, iki sütunlu sayfa ----
    v46, toplam6 = {}, None
    for ln in t6.splitlines():
        for m in re.finditer(r"([^\d\-][^\d]*?) (\d+|-) (\d+|-) (\d+|-) (\d+|-)(?= |$)", ln.strip()):
            ad, vals = m.group(1).strip(), [sayi(x) for x in m.groups()[1:]]
            if ad == "Toplam":
                toplam6 = vals
                continue
            assert vals[0] == sum(vals[1:]), (ad, vals)
            v46[ad] = vals
    assert [sum(v[i] for v in v46.values()) for i in range(4)] == toplam6, toplam6
    print("Tablo 5 toplamları:", toplam5, "· 1946:", toplam6, f"({len(v46)} il)")

    yillar = {y: {a: {"mv": n} for a, n in tek[y].items()} for y in TEK}
    yillar[1946] = {a: {"mv": v[0], "sandalye": {k: n for k, n in zip(("CHP", "DEMOKRAT PARTİ (1946)", "Bağımsızlar (toplam)"), v[1:]) if n}}
                    for a, v in v46.items()}
    for yil, veri in yillar.items():
        anahtar = f"mv{yil}"
        OUT = SD / "sonuc" / anahtar
        OUT.mkdir(parents=True, exist_ok=True)
        iller, eski, birlesik = {}, [], {}
        for etiket, d in veri.items():
            p, ad = plk(etiket)
            if p is None:
                eski.append({"ad": etiket, "mv": d["mv"], "bugun_il": p_ad(il24, ESKI_IL[ad]), "bugun_plaka": ESKI_IL[ad]})
                continue
            birlesik.setdefault(p, []).append((etiket, d))
        for p, parcalar in birlesik.items():
            mv = sum(d["mv"] for _, d in parcalar)
            sand = {}
            for _, d in parcalar:
                for k, n in d.get("sandalye", {}).items():
                    sand[k] = sand.get(k, 0) + n
            oylar = sorted(sand.items(), key=lambda x: -x[1])
            u = {"secmen": None, "oy_kullanan": None, "gecerli": mv if sand else None, "gecersiz": None, "sandik": None,
                 "fazla_oy_sandik": None, "mv": mv, "sandalye": sand, "oylar": [[k, n] for k, n in oylar], "sandalye_verisi": True}
            etiketler = [e for e, _ in parcalar]
            iller[p] = {"ad": tr_upper(" + ".join(etiketler)), "kaynak_etiket": etiketler,
                        "bb": False, "ana": 8, "bbox": bbox["il"].get(str(p)), "ilce_sayisi": None, "ana_sonuc": u}
            if len(etiketler) > 1:
                iller[p]["birlesik_not"] = f"{' ve '.join(etiketler)} o yıl ayrı illerdi (1933'te İçel adıyla birleşti); bugünkü Mersin alanında toplam."
            yaz(OUT / f"il{p:02d}.json", {"il": p, "ad": iller[p]["ad"], "ana": 8, "yil": anahtar, "mahalle_yok": True, "sadece_il": True,
                                          "birimler": {}, "adaylar": {}, "muhtarlik": {}, "sinirsiz": [], "beldeler": {}, "haritada_yok": []})
        for e in eski:
            if e["bugun_plaka"] in iller:
                iller[e["bugun_plaka"]].setdefault("eski_iller", []).append(e)
        top_mv = sum(d["mv"] for d in veri.values())
        tsand = {}
        for d in veri.values():
            for k, n in d.get("sandalye", {}).items():
                tsand[k] = tsand.get(k, 0) + n
        tr = {"secmen": None, "oy_kullanan": None, "gecerli": top_mv if tsand else None, "gecersiz": None, "sandik": None,
              "fazla_oy_sandik": None, "mv": top_mv, "sandalye": tsand, "oylar": sorted([[k, n] for k, n in tsand.items()], key=lambda x: -x[1]),
              "sandalye_verisi": True, "il_sayisi": len(veri)}
        notlar = ["Kaynak: TÜİK, Milletvekili Genel Seçimleri 1923–2011. Bu seçimde il bazında oy sonucu yoktur; yalnız illerin "
                  "çıkardığı milletvekili sayısı" + (" ve partilere dağılımı." if yil == 1946 else ".")]
        if yil < 1946:
            notlar.append("Tek parti dönemi: iki dereceli seçim (halk ikinci seçmenleri, onlar milletvekillerini seçer). Yayın sandalyelerin "
                          "partiye dağılımını vermez; 1931 ve 1935'te CHF bağımsız adaylara da yer açmıştı.")
            if yil <= 1931:
                notlar.append("1934'e kadar kadınlar seçme ve seçilme hakkına sahip değildi.")
        else:
            notlar.append("1946: tek dereceli çoğunluk sistemi, açık oy-gizli tasnif. Yayın il bazında oy verisine ulaşılamadığını "
                          "belirtir; harita milletvekili çoğunluğuna göredir (oy değildir).")
        notlar.append("İller 2024 sınırlarıyla çizilir; il adları kaynaktaki gibidir (ör. Adana (Seyhan)). O yıl il olmayan yerler boştur.")
        if eski:
            notlar.append("Bugün il olmayan eski iller: " + ", ".join(f"{e['ad']} ({e['mv']}; bugün {e['bugun_il']})" for e in eski) + ".")
        iller_out = {"yil": yil, "anahtar": anahtar, "genel": True, "arsiv": True, "sadece_il": True, "duzey_en_alt": "il",
                     "sandalye_yili": True, "oy_yok": True, "parti_yok": yil < 1946,
                     "secim": f"{TARIH[yil]} Milletvekili Seçimi" + (" (tek parti dönemi)" if yil < 1946 else ""),
                     "kaynak": "TÜİK, Milletvekili Genel Seçimleri 1923–2011", "kaynak_url": KAYNAK_URL,
                     "tur_ad": {"8": "Milletvekili Genel Seçimi"}, "notlar": notlar,
                     "partiler": sorted(k for k in tsand if not k.startswith("Bağımsız")),
                     "parti_takma": {k: sorted(v) for k, v in parti_takma_adlari().items()}, "aday_secimi": False,
                     "iller": iller, "turkiye": {"8": tr}, "eski_iller": eski}
        yaz(OUT / "iller.json", iller_out)
        yaz(OUT / "ilceler.json", {"yil": anahtar, "ilceler": {}})
        print(f"{anahtar}: {len(iller)} il alanı · {len(eski)} eski il · toplam {top_mv} milletvekili" + (f" · {tsand}" if tsand else ""))


def tr_baslik(s):
    """Türkçe baş harf büyük: DİYARBAKIR → Diyarbakır (str.title() İ/ı'yı bozar)."""
    alt = s.replace("I", "ı").replace("İ", "i").lower()
    return " ".join(w[:1].replace("i", "İ").replace("ı", "I").upper() + w[1:] for w in alt.split(" "))


def p_ad(il24, p):
    return tr_baslik(il24[str(p)]["ad"]) if str(p) in il24 else str(p)


if __name__ == "__main__":
    main()
