"""Genel oylamaların hepsini sırayla tarar, ayrıştırır ve harita biçimine çevirir (var olan adımlar atlanır).

Tarama tek tek (API'ye aynı anda tek oylama); ham veri data/raw/{klasör}, staging %USERPROFILE%/secim-data/staging/{klasör},
sonuç %USERPROFILE%/secim-data/sonuc/{anahtar}. Bir oylama başarısız olursa diğerleriyle devam edilir.
Kullanım: python -X utf8 scripts/genel_hepsi.py [anahtar ...]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
SD = Path.home() / "secim-data"
# klasör, secim_ID, türler, [(anahtar, tür, yıl, ad)]
OYLAMALAR = [
    ("ysk_2023", 20230, "8,9", [("mv2023", 8, 2023, "14 Mayıs 2023 Milletvekili Genel Seçimi (28. dönem)"),
                                ("cb2023a", 9, 2023, "14 Mayıs 2023 Cumhurbaşkanı Seçimi (1. tur)")]),
    ("ysk_2023_2tur", 20240, "9", [("cb2023b", 9, 2023, "28 Mayıs 2023 Cumhurbaşkanı Seçimi (2. tur)")]),
    ("ysk_2018", 16300, "8,9", [("mv2018", 8, 2018, "24 Haziran 2018 Milletvekili Genel Seçimi (27. dönem)"),
                                ("cb2018", 9, 2018, "24 Haziran 2018 Cumhurbaşkanı Seçimi")]),
    ("ysk_2015k", 14868, "8", [("mv2015k", 8, 2015, "1 Kasım 2015 Milletvekili Genel Seçimi (26. dönem)")]),
    ("ysk_2015h", 13884, "8", [("mv2015h", 8, 2015, "7 Haziran 2015 Milletvekili Genel Seçimi (25. dönem)")]),
    ("ysk_2014_cb", 13340, "9", [("cb2014", 9, 2014, "10 Ağustos 2014 Cumhurbaşkanı Seçimi")]),
    ("ysk_2017_ref", 15575, "7", [("ref2017", 7, 2017, "16 Nisan 2017 Halkoylaması")]),
    ("ysk_2011", 7468, "8", [("mv2011", 8, 2011, "12 Haziran 2011 Milletvekili Genel Seçimi (24. dönem)")]),
    ("ysk_2010_ref", 6522, "7", [("ref2010", 7, 2010, "12 Eylül 2010 Halkoylaması")]),
]


def calis(args, log):
    print(">>", " ".join(map(str, args[1:])), flush=True)
    with open(log, "a", encoding="utf-8") as f:
        r = subprocess.run([str(x) for x in args], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise RuntimeError(f"çıkış kodu {r.returncode}: {args[1]}")


secili = set(sys.argv[1:])
for klasor, sid, turler, ciktilar in OYLAMALAR:
    if secili and not secili & {c[0] for c in ciktilar}:
        continue
    log = ROOT / "logs" / f"genel_{klasor}.log"
    try:
        raw, stg = ROOT / "data" / "raw" / klasor, SD / "staging" / klasor
        calis([PY, "-X", "utf8", "scripts/crawl_2024.py", "--secim", sid, "--types", turler, "--out", f"data/raw/{klasor}",
               "--workers", "2", "--delay", "0.4"], log)
        if not (stg / "sandik_oy.parquet").exists() or (stg / "sandik_oy.parquet").stat().st_mtime < max(
                f.stat().st_mtime for f in raw.rglob("*.jsonl.gz")):
            calis([PY, "-I", "-X", "utf8", "scripts/parse_2024.py", f"data/raw/{klasor}", str(stg)], log)
        for anahtar, tur, yil, ad in ciktilar:
            calis([PY, "-X", "utf8", "scripts/build_genel_results.py", "--anahtar", anahtar, "--tur", tur, "--yil", yil,
                   "--secim-ad", ad, "--staging", str(stg), "--raw", f"data/raw/{klasor}"], log)
            with open(log, encoding="utf-8") as f:
                son = [x for x in f.read().splitlines() if x.startswith(("Türkiye", anahtar + ":"))][-2:]
            print("   ", anahtar, "TAMAM", *son, flush=True)
    except Exception as e:
        print("   HATA", klasor, e, flush=True)
print("HEPSİ BİTTİ", flush=True)
