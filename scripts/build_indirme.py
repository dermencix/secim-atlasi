"""Analist indirmeleri: her seçim için bütün düzeylerin sonuçları, uzun biçimde (birim × yarış × parti bir satır).

Kaynak: sitenin kullandığı sonuç dosyaları (sonuc/{anahtar}/iller.json, ilceler.json, il{NN}.json) — haritada ve kartlarda
görünen değerlerin aynısı; yeni hesap yok. Çıktı (SECIM_DATA/indir/, yayında R2 deposunda):
  {anahtar}/{anahtar}.parquet            bütün düzeyler (sütun "duzey"), zstd
  {anahtar}/{anahtar}_{düzey}.csv.gz     düzey başına CSV (UTF-8, "," ayraç, "." ondalık)
  manifest.json                          dosyalar (satır, bayt, SHA-256), sütun açıklamaları, kaynak ve sınırlar
Sınır geometrisi dağıtılmaz: mahalle sınırlarının bir bölümü TKGM'den; yeniden dağıtım için hukuki teyit yok
(data/raw/README.md). Birimler harita kimlikleriyle (2024 YSK muhtarlık/ilçe kimliği, il plaka kodu) verilir.
Kullanım: python scripts/build_indirme.py [anahtar …]
"""
import gzip
import hashlib
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
VERI = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
SD, OUT = VERI / "sonuc", VERI / "indir"

SUTUN = {
    "secim_anahtari": "Sitedeki seçim anahtarı (2024, mv2023, cb2023b, ref2017, 1973 …)",
    "secim": "Seçimin adı ve tarihi",
    "yaris_kodu": "YSK seçim türü: 2 belediye başkanlığı, 3 belediye meclisi, 4 il genel meclisi, 6 büyükşehir belediye başkanlığı, 7 halkoylaması, 8 milletvekili, 9 cumhurbaşkanı; '8_yurtdisi' / '8_toplam' gibi ekler Türkiye satırlarında yurt dışı ve toplam",
    "yaris": "Yarışın adı",
    "duzey": "turkiye, il, ilce, belde, mahalle",
    "il_kodu": "İl plaka kodu (tarihsel il düzeni yıllarında o yılın il kimliği; 80+ eski iller)",
    "il": "İl adı (o yılın verisindeki gibi)",
    "ilce_kimligi": "YSK ilçe kimliği (2024 ilçesi; arşiv yıllarında 2024 ilçesine bağlanan kimlik)",
    "ilce": "İlçe adı (o yılın verisindeki gibi)",
    "belde_kimligi": "YSK belde kimliği",
    "belde": "Belde adı",
    "muhtarlik_kimligi": "Harita kimliği: 2024 YSK muhtarlık kimliği (sınırlarla birleştirmek için)",
    "muhtarlik": "Mahalle/köy adı (o yılın verisindeki gibi)",
    "kaynak_kimligi": "O yılın YSK muhtarlık kimliği, harita kimliğinden farklıysa (adla bağlanan birimler)",
    "eslesme": "2024 sınırına bağlantı: boş = aynı kimlik; ad, ad_il, tutanak_ad, yakin_ad, belde_birlesik; yok = 2024'te karşılığı yok (bkz. eslesme.csv)",
    "secmen": "Kayıtlı seçmen", "oy_kullanan": "Oy kullanan", "gecerli": "Geçerli oy", "gecersiz": "Geçersiz oy",
    "sandik": "Sandık sayısı (sandık düzeyi verisi olan yıllarda)",
    "parti": "Parti, aday (cumhurbaşkanı) ya da seçenek (halkoylaması); bağımsızlar kaynaktaki gibi",
    "oy": "Oy (1950–1957 milletvekili: kaynaktaki aday başına ortalama oy; oran sütununa bakın)",
    "oran": "Geçerli oya oranı, % (1950–1957'de yayının verdiği oran)",
    "aday": "Başkanlık yarışlarında partinin adayı (kaynakta varsa)",
    "sandalye": "Kazanılan milletvekili / üyelik / başkanlık (kaynakta varsa)",
    "yenileme": "Sonuç bir yenileme seçimine aitse tarihi (iptal edilen ilk sonuç dosyada yok)",
}


def satirlar(anahtar):
    oz = json.loads((SD / anahtar / "iller.json").read_text(encoding="utf-8"))
    ilc = json.loads((SD / anahtar / "ilceler.json").read_text(encoding="utf-8"))["ilceler"] if (SD / anahtar / "ilceler.json").exists() else {}
    tur_ad = {str(k): v for k, v in oz.get("tur_ad", {}).items()}
    out = []

    def ekle(u, yaris, duzey, adaylar=None, **yer):
        if not u or not (u.get("oylar") or u.get("sandalye") or u.get("mv")):
            return
        tk = yaris.split("_")[0]
        ad = tur_ad.get(tk, "") + {"_yurtdisi": " (yurt dışı)", "_toplam": " (yurt içi + yurt dışı)"}.get(yaris[len(tk):], "")
        ortak = {"secim_anahtari": anahtar, "secim": oz.get("secim", ""), "yaris_kodu": yaris, "yaris": ad, "duzey": duzey,
                 "il_kodu": None, "il": None, "ilce_kimligi": None, "ilce": None, "belde_kimligi": None, "belde": None,
                 "muhtarlik_kimligi": None, "muhtarlik": None, "kaynak_kimligi": None, "eslesme": None, **yer,
                 "secmen": u.get("secmen"), "oy_kullanan": u.get("oy_kullanan"), "gecerli": u.get("gecerli"),
                 "gecersiz": u.get("gecersiz"), "sandik": u.get("sandik"), "yenileme": (u.get("yenileme") or {}).get("tarih")}
        adaylar = adaylar or u.get("adaylar") or {}
        koltuk = u.get("sandalye") or {}
        oran = u.get("oran") or {}
        partiler = [a for a, _ in u.get("oylar") or []] or list(koltuk)
        oy = dict(u.get("oylar") or [])
        if not partiler and u.get("mv"):  # 1923–1943: yalnız milletvekili sayısı
            out.append({**ortak, "parti": None, "oy": None, "oran": None, "aday": None, "sandalye": u["mv"]}); return
        for p in partiler:
            o = oy.get(p)
            r = oran.get(p) if oran else (round(100 * o / u["gecerli"], 4) if o is not None and u.get("gecerli") else None)
            out.append({**ortak, "parti": p, "oy": o, "oran": r, "aday": (adaylar.get(p) or {}).get("aday"), "sandalye": koltuk.get(p)})

    for k, u in oz.get("turkiye", {}).items():
        ekle(u, str(k), "turkiye")
    for il, i in oz.get("iller", {}).items():
        yer = {"il_kodu": int(il), "il": i.get("ad")}
        ekle(i.get("ana_sonuc"), str(i.get("ana") or next(iter(tur_ad))), "il", **yer)
        ekle(i.get("igm_sonuc"), "4", "il", **yer)
        for t in ("2", "3"):
            ekle(i.get("s" + t), t, "il", **yer)
    for k, c in ilc.items():
        il = oz["iller"].get(str(c["il"]), {})
        yer = {"il_kodu": c["il"], "il": il.get("ad"), "ilce_kimligi": int(k), "ilce": c.get("ad")}
        ekle(c.get("ana_sonuc"), str(il.get("ana") or next(iter(tur_ad))), "ilce", **yer)
        for t in ("2", "3", "4"):
            if t in c and str(il.get("ana")) != t:
                ekle(c[t], t, "ilce", **yer)
    for f in sorted((SD / anahtar).glob("il[0-9][0-9].json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        il, ilad = d.get("il"), oz["iller"].get(str(d.get("il")), {}).get("ad")
        aday = d.get("adaylar") or {}
        for ic, bl in (d.get("beldeler") or {}).items():
            for b in bl:
                yer = {"il_kodu": il, "il": ilad, "ilce_kimligi": int(ic), "ilce": (ilc.get(ic) or {}).get("ad"), "belde_kimligi": b.get("belde_id"), "belde": b.get("ad")}
                for t in ("2", "3", "4"):
                    ekle(b.get(t), t, "belde", **yer)
        mu = d.get("muhtarlik") or {}
        for bk, birim in (d.get("birimler") or {}).items():
            yaris = str(d.get("ana") or next(iter(tur_ad))) if bk == "ana" else bk
            for mid, u in birim.items():
                m = mu.get(mid) or {}
                yer = {"il_kodu": il, "il": ilad, "ilce_kimligi": m.get("ilce_id"), "ilce": m.get("ilce"), "belde_kimligi": m.get("belde_id") or None,
                       "muhtarlik_kimligi": None if m.get("yalniz_bu_yil") or mid.endswith("_cezaevi") else mid,
                       "muhtarlik": m.get("ad") or ("cezaevi" if mid.endswith("_cezaevi") else None),
                       "kaynak_kimligi": m.get("kaynak_id") or (mid if m.get("yalniz_bu_yil") else None),
                       "eslesme": "yok" if m.get("yalniz_bu_yil") else m.get("eslesme")}
                ekle(u, yaris, "mahalle", adaylar=(aday.get(bk) or {}).get(u.get("ik")), **yer)
    return oz, out


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(anahtarlar):
    OUT.mkdir(exist_ok=True)
    mf = OUT / "manifest.json"
    eski = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {"dosyalar": []}
    dosyalar = [d for d in eski["dosyalar"] if d["anahtar"] not in anahtarlar]
    for a in anahtarlar:
        oz, rows = satirlar(a)
        df = pd.DataFrame(rows, columns=list(SUTUN))
        for c in ("il_kodu", "ilce_kimligi", "belde_kimligi", "secmen", "oy_kullanan", "gecerli", "gecersiz", "sandik", "oy", "sandalye"):
            df[c] = df[c].astype("Int64")
        for c in ("muhtarlik_kimligi", "kaynak_kimligi", "yaris_kodu"):  # kimlikler metin (kaynakta int/str karışık)
            df[c] = df[c].map(lambda v: None if v is None or v != v else str(v)).astype("string")
        hedef = OUT / a
        hedef.mkdir(exist_ok=True)
        for eskidosya in hedef.glob("*"):
            eskidosya.unlink()
        pq = hedef / f"{a}.parquet"
        df.to_parquet(pq, compression="zstd", index=False)
        yeni = [(pq, "parquet", "hepsi", len(df))]
        for duzey, g in df.groupby("duzey", sort=False):
            cp = hedef / f"{a}_{duzey}.csv.gz"
            with gzip.open(cp, "wt", encoding="utf-8", newline="", compresslevel=9) as f:
                g.drop(columns=[c for c in g.columns if g[c].isna().all()]).to_csv(f, index=False)
            yeni.append((cp, "csv.gz", duzey, len(g)))
        for p, bicim, duzey, n in yeni:
            dosyalar.append({"anahtar": a, "secim": oz.get("secim", ""), "yol": f"{a}/{p.name}", "bicim": bicim, "duzey": duzey,
                             "satir": n, "bayt": p.stat().st_size, "sha256": sha(p)})
        print(f"{a}: {len(df):,} satır · " + ", ".join(f"{p.name} {p.stat().st_size / 1e6:.1f} MB" for p, *_ in yeni))
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = "?"
    sira = {k: i for i, k in enumerate(sorted({d["anahtar"] for d in dosyalar}, key=lambda k: (not str(k)[0].isdigit(), str(k))))}
    dosyalar.sort(key=lambda d: (sira[d["anahtar"]], d["bicim"] != "parquet", d["yol"]))
    mf.write_text(json.dumps({
        "olusturma": date.today().isoformat(), "kod_surumu": commit,
        "aciklama": "Sitede gösterilen sonuçların tamamı, uzun biçimde: her satır bir birim × yarış × parti. Değerler kaynaktaki gibidir "
                    "(tahmin, dağıtım ya da düzeltme yok). Kaynaklar: YSK Açık Veri Portalı (2009–2024), YSK ilçe tutanakları (2007), "
                    "YSK seçim arşivi PDF tabloları (1963–2004), TÜİK Milletvekili Genel Seçimleri 1923–2011 yayını (1923–2002).",
        "sinirlar": ["Sınır geometrisi dağıtılmaz (TKGM kaynaklı sınırlar için yeniden dağıtım izni teyit edilmedi); birimler harita kimlikleriyle verilir.",
                     "Kaynak toplamları tutarsız birimler düzeltilmemiştir (bkz. sitedeki uyarılar).",
                     "Yenilenen seçimlerde yenileme sonucu verilir; iptal edilen ilk sonuç dosyada yok.",
                     "Yurt dışı ve gümrük oyları yalnız Türkiye satırlarında ('_yurtdisi', '_toplam' yarış kodları)."],
        "sutunlar": SUTUN, "dosyalar": dosyalar}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    hepsi = sorted(p.name for p in SD.iterdir() if (p / "iller.json").exists())
    main(sys.argv[1:] or hepsi)
