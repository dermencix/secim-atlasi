"""TÜİK Veri Portalı'ndan mahalli idareler seçimi tablolarını indirir (1999 ve 2004 için il düzeyi kaynak).

Kaynak sayfa: https://veriportali.tuik.gov.tr/tr/statistical-themes → Adalet ve Seçim → Seçim İstatistikleri
→ Tablolar ve Grafikler → Mahalli İdareler Seçimi. Bağlantılar portalın kendi indirme uç noktasıdır (şifreli p= parametresi).
Çıktı: data/raw/tuik_mahalli/*.{xls,xlsx} + data/raw/MANIFEST.jsonl satırları.
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
API = "https://veriportali.tuik.gov.tr/api/tr/data/downloads?t=i&p="
TABLOLAR = {
    "igm_1984_2009": "jeBW9dHbbKMuyqKT2qj4Vt992I%2B0x5zhZZRdqkMFAOMpkNTM5dICffJ9uJBQzogg9JTW3Q6hgIpbnNy3Z%2BoDiG16qVN9tKpHvkvNya0ulP7EdgDMBozz%2FnGuPqv3sH22",
    "igm_2014": "cI1VDIW%2FxjJU15MQIMilLg66jTWvi1WxxZmBxB6L6H487kRX%2BAsLlK8nfgqvHt1nfFnFESrUCBDn83%2B7OydX2h31Um7pA1isOUDTEnZUnM65lpB7WUmKVOw9YQejqFN2",
    "parti_oy": "TFSefMhUSXk%2BD3r%2FX2VsOf4JLI17SzlYnyGsPhf8UTFHEtZD7dZv57fFCjTKIbPj8IeU1yCmSWobxromChWrjFb1liOBkHrzt4PRtySQ2u02R%2BC%2Bp0J8%2BtdMZhK3bwSJ8272WODiJfH%2FvOrv%2FREUZG2ODUBE1Vds2LxZJP0ykOY9nW7wIcvZS%2BWitUIYW1Ba",
}
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0 Safari/537.36",
     "Referer": "https://veriportali.tuik.gov.tr/tr/statistical-themes"}

out_dir = ROOT / "data" / "raw" / "tuik_mahalli"
out_dir.mkdir(parents=True, exist_ok=True)
for ad, p in TABLOLAR.items():
    url = API + p
    r = requests.get(url, headers=H, timeout=120)
    r.raise_for_status()
    cd = r.headers.get("content-disposition", "")
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', cd)
    uz = Path(m.group(1)).suffix if m else ""
    if not uz:
        uz = ".xlsx" if r.content[:2] == b"PK" else ".xls" if r.content[:4] == b"\xd0\xcf\x11\xe0" else ".bin"
    out = out_dir / f"{ad}{uz}"
    out.write_bytes(r.content)
    rec = {"source_url": url, "kaynak_sayfa": H["Referer"],
           "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "http_status": r.status_code, "content_type": r.headers.get("content-type"), "content_disposition": cd,
           "bytes": len(r.content), "sha256": hashlib.sha256(r.content).hexdigest(), "path": out.relative_to(ROOT).as_posix()}
    with (ROOT / "data" / "raw" / "MANIFEST.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(ad, out.name, len(r.content), r.headers.get("content-type"))
