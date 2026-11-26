"""Tarihsel eşleştirme sicili: her seçim yılında sonucu 2024 sınırlarına kimlik dışında bir yolla bağlanan (ya da hiç
bağlanamayan) birimlerin kaydı.

Varsayılan bağlantı aynı YSK kimliğidir (muhtarlık, ilçe; il için plaka kodu) ve sicile yazılmaz; sicil yalnız istisnaları
tutar. Kaynak: üretilmiş sonuç dosyaları (sonuc/{yıl}/il{NN}.json "muhtarlik", ilceler.json, iller.json) — bağlantılar
oradaki build betiklerince kurulmuştur, bu betik yalnız dışa döker. Resmî bir bölünme/birleşme (soy ağacı) kaydı değildir:
YSK ve TÜİK böyle bir tablo yayımlamıyor; "adla" bağlantılar tekil ad kuralıyla kurulmuş tahmini eşleşmelerdir.

Çıktı: sonuc/{yıl}/eslesme.csv (UTF-8 BOM, ";" ayraç) — düzey; il; ilçe; o yılki ad; o yılki kimlik; harita kimliği (2024);
yöntem; not (yalnız satıra özgü bilgi); seçmen (o yıl, birimin en büyük yarışı). Yöntemlerin açıklaması: YONTEM ve
docs/eslesme-sicili.md (her satırda tekrarlanınca 2007 dosyası 11 MB oluyordu).
Kullanım: python scripts/build_eslesme_sicili.py [yıl …]
"""
import csv
import io
import json
import os
import sys
from pathlib import Path

SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc"

YONTEM = {
    "ad": ("adla", "Yılın YSK muhtarlık kimliği 2024'te yok; aynı ilçede tekil adla 2024 muhtarlığına bağlandı (çoğunlukla köy → mahalle dönüşümü)."),
    "ad_il": ("adla (il içinde)", "Kimlik 2024'te yok; ilçesi sonradan bölünen/adı değişen il merkeziydi: aynı ilde, sonradan kurulan ilçelerde tekil adla bağlandı."),
    "tutanak_ad": ("tutanak adıyla", "2007 tutanağında muhtarlık kimliği yok; aynı ilçedeki 2009 YSK muhtarlığına adla, oradan 2024 kimliğine bağlandı."),
    "yakin_ad": ("yakın adla", "2007 tutanağındaki ad yazım farkıyla (yakın ad) 2009 YSK muhtarlığına bağlandı."),
    "belde_birlesik": ("belde adıyla", "2007'de belde olan, 2009'da tek mahalleye dönüşen birim; sonuç bugünkü alanın yalnız bir parçasına ait."),
    "yok": ("bağlanamadı", "Bu yılın birimi 2024'te yok (birleşmiş, kaldırılmış ya da adı değişmiş); haritada çizilemez, sonucu tabloda."),
    "ad_degisikligi": ("adla (ad değişikliği)", "İlçe o yıl başka adla; sonradan adı değişen 2024 ilçesine bağlandı."),
    "parantez": ("adla (parantez içi ad)", "Kaynak tablodaki parantez içi adla 2024 ilçesine bağlandı."),
    "il_merkezi": ("il merkezi", "O yılki merkez ilçe bugünkü il merkezi ilçesine bağlandı."),
    "sonra": ("o yıl yok", "2024 ilçesi o yıl yoktu (sonradan kuruldu); sonucu o yılki ilçesinin içinde."),
    "ek_alan": ("o yılın iline dahil", "Bugünkü il o yıl başka ilin parçasıydı; sonucu o ilin toplamında, harita o yılın il düzeniyle."),
}
BASLIK = ["Düzey", "İl", "İlçe", "O yılki ad", "O yılki kimlik", "Harita kimliği (2024)", "Yöntem", "Not", "Seçmen"]


def secmen(il_f, k):
    return max((b.get(k, {}).get("secmen") or 0 for b in il_f.get("birimler", {}).values()), default=0) or ""


def main(yil):
    d = SD / yil
    if not (d / "iller.json").exists():
        return
    oz = json.loads((d / "iller.json").read_text(encoding="utf-8"))
    iller = oz["iller"]
    satir = []
    for il, i in iller.items():
        for ek in i.get("ek_alan") or []:
            satir.append(["il", i["ad"], "", ek, "", "", YONTEM["ek_alan"][0], "", ""])
        for s in i.get("sonra") or []:
            ac = f"aynı adlı belde {s['belde_ust']} ilçesine bağlıydı" if s.get("belde_ust") else ""
            satir.append(["ilçe", i["ad"], s["ad"], "", "", s["id"], YONTEM["sonra"][0], ac, ""])
    if (d / "ilceler.json").exists():
        for k, c in json.loads((d / "ilceler.json").read_text(encoding="utf-8"))["ilceler"].items():
            if c.get("eslesme") or c.get("ad_2024"):
                y = YONTEM.get(c.get("eslesme"), ("adla",))[0]
                satir.append(["ilçe", iller.get(str(c["il"]), {}).get("ad", ""), c.get("ad_2024") or c["ad"], c["ad"], "", k, y, "",
                              (c.get("ana_sonuc") or {}).get("secmen") or ""])
    for f in sorted(d.glob("il[0-9][0-9].json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        for k, m in x.get("muhtarlik", {}).items():
            if k.endswith("_cezaevi"):
                continue
            e = "yok" if m.get("yalniz_bu_yil") else m.get("eslesme")
            if not e:
                continue
            satir.append(["mahalle/köy", x.get("ad", ""), m.get("ilce", ""), m.get("ad", ""), m.get("kaynak_id") or k,
                          "" if e == "yok" else k, YONTEM[e][0], "", secmen(x, k)])
    b = io.StringIO()
    w = csv.writer(b, delimiter=";", lineterminator="\r\n")
    w.writerow(BASLIK)
    w.writerows(satir)
    (d / "eslesme.csv").write_text("﻿" + b.getvalue(), encoding="utf-8", newline="")
    say = {}
    for s in satir:
        say[s[6]] = say.get(s[6], 0) + 1
    print(f"{yil}: {len(satir):,} istisna · " + ", ".join(f"{k} {v:,}" for k, v in sorted(say.items(), key=lambda t: -t[1])))


if __name__ == "__main__":
    yillar = sys.argv[1:] or sorted(p.name for p in SD.iterdir() if p.is_dir() and (p / "iller.json").exists())
    for y in yillar:
        main(y)
