"""Aday dizini: yerel seçimlerde (2009–2024) başkan adaylarını adla aramak için küçük bir dizin.

Kaynak: harita biçimindeki sonuç dosyaları (sonuc/{yıl}/iller.json, ilceler.json, il{NN}.json) — aday adları zaten
oradadır (YSK aday listeleri). Büyükşehir başkan adayları (tür 6) il düzeyinde, ilçe ve belde belediye başkan adayları
(tür 2) kendi belediyelerinde. Meclis listeleri ve genel seçim adayları dizinde yoktur.

Çıktı: sonuc/{yıl}/adaylar.json(.gz) — {"yil", "adaylar": [[ad, parti, tür, il, ilçe|null, belde|null, oran, kazandı, belde adı|null], …],
"beldeler": [[belde adı, il, ilçe, belde_id], …]} — beldeler ülke çapında yer aramasına girer (il dosyası yüklenmeden).
Arşiv yıllarında (1994–2004) yalnız beldeler (aday adı yok).
Kullanım: python scripts/build_aday_dizini.py [yıl …]
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402

SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc"


def oran(u, parti):
    oy = dict(u.get("oylar") or [])
    return round(100 * oy[parti] / u["gecerli"], 2) if parti in oy and u.get("gecerli") else None


def kazanan(u):
    return u["oylar"][0][0] if u and u.get("oylar") else None


def main(yil):
    d = SD / str(yil)
    iller = json.loads((d / "iller.json").read_text(encoding="utf-8"))
    ilceler = json.loads((d / "ilceler.json").read_text(encoding="utf-8"))["ilceler"]
    ik_ilce = {(e["il"], e["ik"]): int(k) for k, e in ilceler.items()}
    out, beldeler = [], []
    for il, i in iller["iller"].items():
        il = int(il)
        u = i.get("ana_sonuc") or {}
        if i.get("ana") == 6:  # büyükşehir başkan adayları
            for parti, a in (u.get("adaylar") or {}).items():
                if a.get("aday"):
                    out.append([a["aday"], parti, 6, il, None, None, oran(u, parti), kazanan(u) == parti, None])
        f = d / f"il{il:02d}.json"
        if not f.exists():
            continue
        ilf = json.loads(f.read_text(encoding="utf-8"))
        # ilçe (merkez) belediye başkan adayları
        for ik, ad_map in (ilf.get("adaylar", {}).get("2") or {}).items():
            if "|" in ik:
                continue  # belde: aşağıda kendi biriminden
            ilce = ik_ilce.get((il, ik))
            uu = (ilceler.get(str(ilce)) or {}).get("2") if ilce else None
            for parti, a in ad_map.items():
                if a.get("aday") and ilce:
                    out.append([a["aday"], parti, 2, il, ilce, None, oran(uu or {}, parti), kazanan(uu) == parti, None])
        # belde belediye başkan adayları
        for ilce, bl in (ilf.get("beldeler") or {}).items():
            for b in bl:
                beldeler.append([b["ad"], il, int(ilce), b["belde_id"]])
                ub = b.get("2")
                for parti, a in ((ub or {}).get("adaylar") or {}).items():
                    if a.get("aday"):
                        out.append([a["aday"], parti, 2, il, int(ilce), b["belde_id"], oran(ub, parti), kazanan(ub) == parti, b["ad"]])
    n, g = yaz(d / "adaylar.json", {"yil": yil, "adaylar": out, "beldeler": beldeler})
    print(f"{yil}: {len(out):,} aday, {len(beldeler):,} belde · {n / 1024:.0f} KB (gz {g / 1024:.0f} KB)")


if __name__ == "__main__":
    for y in (sys.argv[1:] or ["1994", "1999", "2004", "2009", "2014", "2019", "2024"]):
        main(int(y))
