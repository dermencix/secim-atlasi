"""TKGM CBS API (parselsorgu altyapısı) idari yapı uç noktaları için provenance kayıtlı indirici."""
import hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
import requests

BASE = "https://cbsapi.tkgm.gov.tr/megsiswebapi.v3.1/api/"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "tkgm"
MANIFEST = ROOT / "data" / "raw" / "MANIFEST.jsonl"
HEADERS = {"User-Agent": "Mozilla/5.0 (secim-harita veri kesfi)", "Referer": "https://parselsorgu.tkgm.gov.tr/"}


def fetch(path, out_name):
    url = BASE + path
    r = requests.get(url, headers=HEADERS, timeout=120)
    out = RAW / out_name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(r.content)
    rec = {"source_url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "http_status": r.status_code, "content_type": r.headers.get("content-type"), "bytes": len(r.content),
           "sha256": hashlib.sha256(r.content).hexdigest(), "path": out.relative_to(ROOT).as_posix()}
    with MANIFEST.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return r.status_code, (r.json() if r.status_code == 200 else None)


if __name__ == "__main__":
    st, d = fetch(sys.argv[1], sys.argv[2])
    print(st, len(d.get("features", [])) if isinstance(d, dict) else d)
