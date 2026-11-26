"""Bütün birimlerde (Türkiye, il, ilçe, belde, mahalle × yarış) parti oyları toplamı = geçerli oy denetimi.

Oran tabanlı (TÜİK yüzdeleri), ortalama oy ve sandalye birimleri dışarıda. Çıktı: farklı olan her birim
(yıl, düzey, anahtar, yarış, geçerli, toplam, fark). veri_denetim.py bunu bilinen kaynak farkları kaydıyla
(tests/toplam_istisna.json) karşılaştırır. Tek başına: python tests/toplam_tara.py [yıl …]
"""
import json
import os
import sys
from pathlib import Path

SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc"


def fark(u):
    if not isinstance(u, dict) or not u.get("oylar") or u.get("oran") or u.get("ortalama_oy") or u.get("sandalye_verisi") or u.get("gecerli") is None:
        return None
    t = sum(o[1] for o in u["oylar"])
    return (u["gecerli"], t) if t != u["gecerli"] else None


def tara(yil):
    d = SD / str(yil)
    out = []
    ekle = lambda duzey, anahtar, yaris, u: (f := fark(u)) and out.append([str(yil), duzey, anahtar, yaris, f[0], f[1], f[1] - f[0]])
    oz = json.loads((d / "iller.json").read_text(encoding="utf-8"))
    for k, u in oz.get("turkiye", {}).items():
        ekle("turkiye", "-", k, u)
    for il, i in oz["iller"].items():
        for alan in ("ana_sonuc", "igm_sonuc", "s2", "s3"):
            ekle("il", il, alan, i.get(alan))
        for c in i.get("cevreler") or []:
            ekle("cevre", f"{il}/{c['ad']}", "ana_sonuc", c.get("ana_sonuc"))
    f = d / "ilceler.json"
    if f.exists():
        for k, e in json.loads(f.read_text(encoding="utf-8"))["ilceler"].items():
            for alan in ("ana_sonuc", "2", "3", "4"):
                ekle("ilce", k, alan, e.get(alan))
    for f in sorted(d.glob("il[0-9]*.json")):
        ilf = json.loads(f.read_text(encoding="utf-8"))
        il = str(ilf.get("il", f.stem[2:]))
        for ilce, bl in (ilf.get("beldeler") or {}).items():
            for b in bl:
                for t in ("2", "3"):
                    ekle("belde", f"{il}/{ilce}/{b['belde_id']}", t, b.get(t))
        for yaris, units in (ilf.get("birimler") or {}).items():
            for mid, u in units.items():
                ekle("mahalle", f"{il}/{mid}", yaris, u)
    return out


def hepsi():
    yillar = sorted(p.name for p in SD.iterdir() if (p / "iller.json").exists())
    return [r for y in yillar for r in tara(y)]


if __name__ == "__main__":
    rs = [r for y in (sys.argv[1:] or [p.name for p in sorted(SD.iterdir()) if (p / "iller.json").exists()]) for r in tara(y)]
    from collections import Counter
    print(len(rs), "birim farklı;", Counter((r[0], r[1]) for r in rs).most_common())
    for r in rs[:60]:
        print(r)
