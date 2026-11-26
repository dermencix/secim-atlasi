"""22 Temmuz 2007 milletvekili seçiminin ilçe birleştirme tutanaklarını (sandık satırlı PDF) YSK sunucusundan indirir.

Dosyalar sayfalardan bağlantısızdır; arama motorunda dizinli örneklerden (…/docs/SandikSonuclari/Bitlis/mutki-B.pdf)
çıkarılan kalıpla bulunur:
    SandikSonuclari/{İl}/{ilçe}[n]-P.pdf   parti oyları (büyük ilçelerde n = 1, 2, 3 … parça)
    SandikSonuclari/{İl}/{ilçe}[n]-B.pdf   bağımsız adayların oyları (bağımsız aday olan illerde)
    SandikSonuclari/{İl}/{ilçe}[n].pdf     tek dosya (bağımsız aday olmayan illerde)
    SandikSonuclari/{İl}/{ilçe}[n]-B{m}.pdf  bağımsız aday çok olduğunda sütun parçaları (m = 1, 2 …; ör. kadikoy1-B2)
İlçe listesi: 2009 YSK verisindeki ilçeler (2008'de kurulanlar 2007'de yoktu → bulunamaz, raporlanır) + Eminönü.
Çıktı: %USERPROFILE%/secim-data/raw/ysk_2007_tutanak/{İl}/… + data/raw/MANIFEST.jsonl satırları,
       logs/mv2007_tutanak_tarama.json (bulunan / bulunamayan ilçeler).
Kullanım: python -X utf8 scripts/crawl_mv2007_tutanak.py [--sadece-yokla] [--iller 52,69]
"""
import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
SD = Path.home() / "secim-data"
OUT = SD / "raw" / "ysk_2007_tutanak"
BASE = "https://www.ysk.gov.tr/doc/dosyalar/docs/SandikSonuclari/"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0 Safari/537.36", "Referer": "https://www.ysk.gov.tr/"}
# 2009 listesinde olmayan 2007 ilçeleri: Eminönü (2008'de Fatih'e katıldı) ve 2008'de bölünen il merkezleri ("Merkez")
EK_ILCE = {34: ["EMİNÖNÜ"], 20: ["AKKÖY"], 7: ["MERKEZ"], 21: ["MERKEZ"], 25: ["MERKEZ"], 26: ["MERKEZ"], 33: ["MERKEZ"], 55: ["MERKEZ"],
           54: ["MERKEZ"], 41: ["MERKEZ"]}
# Sonradan adı değişen ilçeler → 2007 dosya adı; il klasör adları
AD_2007 = {"EYÜPSULTAN": "EYÜP", "KAHRAMANKAZAN": "KAZAN", "AZİZİYE": "ILICA", "TİLLO": "AYDINLAR",
           "DOĞUBAYAZIT": "DOĞUBEYAZIT", "DEMRE": "KALE", "SAMANDAĞ": "SAMANDAĞI", "YAYLADAĞI": "YAYLADAĞ"}
KLASOR_TAKMA = {"AFYONKARAHİSAR": ["Afyon"], "MERSİN": ["Mersin", "Icel"]}


def ascii_(s):
    s = s.replace("ı", "i").replace("İ", "I").replace("ğ", "g").replace("Ğ", "G").replace("ş", "s").replace("Ş", "S")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def slugs(ad):
    ad = AD_2007.get(ad, ad)
    if ad.endswith(" MERKEZ"):  # 2009 verisinde "BİTLİS MERKEZ"; dosya adı "merkez"
        ad = "MERKEZ"
    a = ascii_(ad).lower().strip()
    out = [a.replace(" ", ""), a.replace(" ", "_"), a.replace(" ", "-")]
    return list(dict.fromkeys(out))


def il_klasor(ad):
    a = ascii_(ad).lower()
    t = a[:1].upper() + a[1:]
    return list(dict.fromkeys([t, t.replace(" ", ""), a.upper(), a, a.title().replace(" ", "")]))


S = requests.Session()


def var(yol):
    for i in range(4):
        try:
            r = S.head(BASE + yol, headers=H, timeout=40, allow_redirects=True)
            return r.status_code == 200 and "pdf" in (r.headers.get("content-type") or "")
        except requests.RequestException:
            time.sleep(3 * (i + 1))
    raise RuntimeError(yol)


def ilce_dosyalari(klasor, ad):
    """Bu ilçenin bütün dosyaları (parçalar dahil)."""
    for s in slugs(ad):
        bulunan = []
        for ek in ("-P", "-B", ""):
            if var(f"{klasor}/{s}{ek}.pdf"):
                bulunan.append(f"{klasor}/{s}{ek}.pdf")
            n = 1
            while var(f"{klasor}/{s}{n}{ek}.pdf"):
                bulunan.append(f"{klasor}/{s}{n}{ek}.pdf")
                n += 1
        bulunan += b_parcalari(klasor, [d[len(klasor) + 1:-6] for d in bulunan if d.endswith("-P.pdf")])
        if bulunan:
            return bulunan
    return []


def b_parcalari(klasor, p_onekleri):
    """Her parti dosyası öneki için sütun parçalı bağımsız dosyaları ({önek}-B1, -B2 …)."""
    out = []
    for on in p_onekleri:
        m = 1
        while var(f"{klasor}/{on}-B{m}.pdf"):
            out.append(f"{klasor}/{on}-B{m}.pdf")
            m += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sadece-yokla", action="store_true")
    ap.add_argument("--ek-bagimsiz", action="store_true", help="kayıtlı taramadaki P dosyaları için yalnız -B{m} parçalarını ekle")
    ap.add_argument("--iller", default="")
    a = ap.parse_args()
    s9 = pd.read_parquet(SD / "staging/ysk_2009/sandik.parquet", columns=["il_ID", "il_ADI", "ilce_ADI"]).drop_duplicates()
    s9["ilce"] = s9.ilce_ADI.str.split(" - ").str[0]
    iller = s9.drop_duplicates(["il_ID", "ilce"]).groupby(["il_ID", "il_ADI"]).ilce.apply(lambda x: sorted(set(x))).reset_index()
    sec = {int(x) for x in a.iller.split(",") if x}
    rapor = {"bulunan": {}, "bulunamayan": {}, "klasor": {}}
    if a.ek_bagimsiz:
        rapor = json.loads((ROOT / "logs" / "mv2007_tutanak_tarama.json").read_text(encoding="utf-8"))
        eklenen = 0
        for il, ilceler in rapor["bulunan"].items():
            for ad, dosyalar in ilceler.items():
                if any(re.search(r"-B\d+\.pdf$", d) for d in dosyalar):
                    continue
                kl = rapor["klasor"][il]
                ek = b_parcalari(kl, [d[len(kl) + 1:-6] for d in dosyalar if d.endswith("-P.pdf")])
                dosyalar += ek
                eklenen += len(ek)
        print("eklenen -B{m} dosyası:", eklenen, flush=True)
        iller = iller.iloc[0:0]
    for r in iller.itertuples():
        if sec and r.il_ID not in sec:
            continue
        adlar = list(r.ilce) + EK_ILCE.get(r.il_ID, [])
        # il klasörü: ilk birkaç ilçeyle dene
        klasor = None
        for k in KLASOR_TAKMA.get(r.il_ADI, []) + il_klasor(r.il_ADI):
            if any(ilce_dosyalari(k, ad) for ad in adlar[:3]):
                klasor = k
                break
        if not klasor:
            rapor["bulunamayan"][r.il_ADI] = ["(il klasörü bulunamadı)"]
            print(r.il_ADI, "KLASÖR YOK", flush=True)
            continue
        rapor["klasor"][r.il_ADI] = klasor
        with ThreadPoolExecutor(3) as ex:
            sonuc = list(ex.map(lambda ad: (ad, ilce_dosyalari(klasor, ad)), adlar))
        for ad, dosyalar in sonuc:
            (rapor["bulunan"] if dosyalar else rapor["bulunamayan"]).setdefault(r.il_ADI, {} if dosyalar else [])
            if dosyalar:
                rapor["bulunan"][r.il_ADI][ad] = dosyalar
            else:
                rapor["bulunamayan"][r.il_ADI].append(ad)
        print(f"{r.il_ADI} ({klasor}): {sum(1 for _, d in sonuc if d)}/{len(adlar)} ilçe, {sum(len(d) for _, d in sonuc)} dosya", flush=True)
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "mv2007_tutanak_tarama.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.sadece_yokla:
        return
    dosyalar = [d for il in rapor["bulunan"].values() for ds in il.values() for d in ds]
    print("indirilecek dosya:", len(dosyalar), flush=True)
    man = (ROOT / "data" / "raw" / "MANIFEST.jsonl").open("a", encoding="utf-8")

    def indir(yol):
        hedef = OUT / yol
        if hedef.exists():
            return 0
        hedef.parent.mkdir(parents=True, exist_ok=True)
        for i in range(5):
            try:
                r = S.get(BASE + yol, headers=H, timeout=120)
                if r.status_code == 200 and r.content[:4] == b"%PDF":
                    break
            except requests.RequestException:
                pass
            time.sleep(4 * (i + 1))
        else:
            raise RuntimeError(yol)
        hedef.write_bytes(r.content)
        man.write(json.dumps({"source_url": BASE + yol, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                              "http_status": r.status_code, "bytes": len(r.content), "sha256": hashlib.sha256(r.content).hexdigest(),
                              "path": f"%USERPROFILE%/secim-data/raw/ysk_2007_tutanak/{yol}"}, ensure_ascii=False) + "\n")
        man.flush()
        time.sleep(0.3)
        return len(r.content)

    with ThreadPoolExecutor(2) as ex:
        top = sum(ex.map(indir, dosyalar))
    print(f"indirildi: {top / 1e6:.0f} MB", flush=True)


if __name__ == "__main__":
    sys.exit(main())
