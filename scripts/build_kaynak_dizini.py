"""Kaynak dizini: haritadaki her sonucun hangi YSK Açık Veri sorgusundan geldiği (kart başına kaynak belge bağlantısı).

Ham veri (data/raw/ysk_*/t{tür}/*.jsonl.gz) her HTTP yanıtını adresi, indirme zamanı (UTC) ve gövdenin SHA-256 özetiyle
saklar (data/raw/README.md). Bu betik yanıtları il başına dizinler:

  sonuc/{yıl}/kaynak{NN}.json(.gz) = {
    "y": [[adres, indirme zamanı, sha256, başlık yanıtının sırası | null, etiket | null], …],   # yanıtlar
    "t": {"<YSK tür kodu>": {"il": [sıra, …],                 # il toplamı sorgusu (il_agg)
                             "ic": {"<ilçe>|<belde>": [sıra, …]},   # sandık sorguları (ilçe/belde/çevre başına)
                             "m": {"<muhtarlık>": [sıra, …]}}}}     # muhtarlık → sandık satırlarını içeren yanıt

  Muhtarlık anahtarı haritadaki anahtardır (2024 YSK kimliği; kimliği 2024'te olmayıp adla bağlanan birimlerde il
  dosyasındaki "kaynak_id" yıl kimliğidir, dizinde haritadaki anahtara çevrilir). Başlık yanıtı (getSandikSecimSonucBaslikList)
  sandık satırlarındaki "partiN_ALDIGI_OY" sütunlarının hangi partiye ait olduğunu verir; aynı ilçe/belde/çevre için olanı.
  Etiket: "yenileme" (2 Haziran 2024 / 23 Haziran 2019 yenileme seçimi yanıtları), "ek" (2009 belde kimliğiyle sorgu).

Kapsam: YSK Açık Veri'den gelen seçimler (yerel 2009–2024, genel 2010–2023) ve 2007 milletvekili (YSK ilçe birleştirme
tutanakları, PDF): 2007'de "t" = {"tutanak": {"il": [il'in bütün PDF'leri], "ilad": {"<2007 ilçe adı>": [sıra, …]}}}; etiket
"P" (parti) / "B" (bağımsız aday) tutanağı. Dosya → ilçe eşlemesi logs/mv2007_tutanak_tarama.json'dan (build_mv2007.py ile
aynı); adres, zaman ve SHA-256 data/raw/MANIFEST.jsonl'den. 1999/2004 ve öncesi (arşiv/TÜİK PDF) dizinde yok; onların
kartında yılın kaynak sayfası gösterilir.
Kullanım: python scripts/build_kaynak_dizini.py [anahtar …]
"""
import gzip
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc"

# anahtar → [(ham klasör, tür kodu, etiket)]
KAYNAK = {
    "2024": [("ysk_2024", t, None) for t in (2, 3, 4, 6)] + [("ysk_2024_yenileme", t, "yenileme") for t in (2, 3)],
    "2019": [("ysk_2019", t, None) for t in (2, 3, 4, 6)] + [("ysk_2019_ist_yenileme", 6, "yenileme")],
    "2014": [("ysk_2014", t, None) for t in (2, 3, 4, 6)],
    "2009": [("ysk_2009", t, None) for t in (2, 3, 4, 6)] + [("ysk_2009", "ek", "ek")],
    "ref2010": [("ysk_2010_ref", 7, None)], "mv2011": [("ysk_2011", 8, None)], "cb2014": [("ysk_2014_cb", 9, None)],
    "mv2015h": [("ysk_2015h", 8, None)], "mv2015k": [("ysk_2015k", 8, None)], "ref2017": [("ysk_2017_ref", 7, None)],
    "mv2018": [("ysk_2018", 8, None)], "cb2018": [("ysk_2018", 9, None)],
    "mv2023": [("ysk_2023", 8, None)], "cb2023a": [("ysk_2023", 9, None)], "cb2023b": [("ysk_2023_2tur", 9, None)],
}


def il_no(f):
    return int(f.name[2:4]) if f.name.startswith("il") and f.name[2:4].isdigit() else None


def main2007():
    d = SD / "mv2007"
    man = {}
    for satir in (RAW / "MANIFEST.jsonl").open(encoding="utf-8"):
        r = json.loads(satir)
        if "/SandikSonuclari/" in r["source_url"] and r.get("http_status") == 200:
            man[r["source_url"].split("/SandikSonuclari/", 1)[1]] = r
    plaka = {i["ad"]: int(k) for k, i in json.loads((d / "iller.json").read_text(encoding="utf-8"))["iller"].items()}
    rap = json.loads((ROOT / "logs/mv2007_tutanak_tarama.json").read_text(encoding="utf-8"))["bulunan"]
    toplam = 0
    for il_ad, ilceler in rap.items():
        il = plaka.get(il_ad)
        if il is None:
            print(f"  uyarı: 2007 il adı eşleşmedi: {il_ad}"); continue
        y, ilad = [], {}
        for ilce, dosyalar in ilceler.items():
            for dsy in dosyalar:
                r = man.get(dsy)
                if not r:
                    print(f"  uyarı: MANIFEST'te yok: {dsy}"); continue
                ilad.setdefault(ilce, []).append(len(y))
                y.append([r["source_url"], r["retrieved_at"], r["sha256"], None, "B" if re.search(r"-B\d*\.pdf$", dsy) else "P"])
        yaz(d / f"kaynak{il:02d}.json", {"il": il, "y": y, "t": {"tutanak": {"il": list(range(len(y))), "ic": {}, "m": {}, "ilad": ilad}}})
        toplam += len(y)
    print(f"mv2007: {len(rap)} il, {toplam:,} tutanak PDF'i dizinlendi")


def main(anahtar):
    if anahtar == "mv2007":
        return main2007()
    d = SD / anahtar
    if not d.exists():
        print(f"{anahtar}: sonuç klasörü yok, atlandı"); return
    # il → yanıt kayıtları
    kayit = defaultdict(list)
    for klasor, tur, etiket in KAYNAK[anahtar]:
        kd = RAW / klasor / (tur if tur == "ek" else f"t{tur}")
        if not kd.exists():
            print(f"  uyarı: {kd} yok"); continue
        for f in sorted(kd.glob("*.jsonl.gz")):
            for satir in gzip.open(f, "rt", encoding="utf-8"):
                r = json.loads(satir)
                p = r.get("params") or {}
                il = p.get("il") or il_no(f)
                if il is None or r.get("kind") not in ("sandik", "baslik", "il_agg") or r.get("http_status") != 200:
                    continue
                kayit[int(il)].append((tur if tur != "ek" else p.get("tur"), etiket, r))
    toplam = 0
    for il, rs in sorted(kayit.items()):
        f = d / f"il{il:02d}.json"
        if not f.exists():
            continue
        ild = json.loads(f.read_text(encoding="utf-8"))
        # yılın muhtarlık kimliği → haritadaki anahtar
        anah = {}
        for k, m in ild.get("muhtarlik", {}).items():
            if k.endswith("_cezaevi"):
                continue
            anah[int(m.get("kaynak_id") or k)] = k
        y, sira = [], {}
        basliklar = {}
        out = defaultdict(lambda: {"il": [], "ic": defaultdict(list), "m": defaultdict(list)})

        def ekle(r, b=None, etiket=None):
            if r["source_url"] not in sira:
                sira[r["source_url"]] = len(y)
                y.append([r["source_url"], r["retrieved_at"], r["sha256"], b, etiket])
            return sira[r["source_url"]]

        for tur, etiket, r in rs:
            if r["kind"] == "baslik":
                p = r["params"]
                basliklar[(tur, etiket, p.get("ilce"), p.get("belde"), p.get("cevre"))] = ekle(r, None, etiket)
        for tur, etiket, r in rs:
            p = r["params"]
            if r["kind"] == "il_agg":
                out[str(tur)]["il"].append(ekle(r, None, etiket))
            elif r["kind"] == "sandik":
                b = basliklar.get((tur, etiket, p.get("ilce"), p.get("belde"), p.get("cevre")))
                i = ekle(r, b, etiket)
                o = out[str(tur)]
                o["ic"][f"{p.get('ilce')}|{p.get('belde') or 0}"].append(i)
                govde = r.get("body")
                satirlar = json.loads(govde) if isinstance(govde, str) else (govde or [])
                for s in {int(x["muhtarlik_ID"]) for x in satirlar if x.get("muhtarlik_ID")}:
                    if s in anah and i not in o["m"][anah[s]]:
                        o["m"][anah[s]].append(i)
        veri = {"il": il, "y": y, "t": {t: {"il": v["il"], "ic": dict(v["ic"]), "m": dict(v["m"])} for t, v in out.items()}}
        yaz(d / f"kaynak{il:02d}.json", veri)
        toplam += len(y)
    print(f"{anahtar}: {len(kayit)} il, {toplam:,} yanıt dizinlendi")


if __name__ == "__main__":
    for a in (sys.argv[1:] or [*KAYNAK, "mv2007"]):
        main(a)
