"""YSK Açık Veri Portalı API istemcisi.

Her yanıtı data/raw/ysk_api/ altına ham haliyle yazar ve
data/raw/MANIFEST.jsonl dosyasına kaynak URL, indirme zamanı (UTC), HTTP durumu,
bayt sayısı ve SHA-256 kaydı ekler. Ham dosyalar sonradan değiştirilmez.

Kullanım:
    py scripts/ysk_fetch.py <endpoint?query> [cikti_adi.json]
"""
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "https://acikveri.ysk.gov.tr/api/"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "ysk_api"
MANIFEST = ROOT / "data" / "raw" / "MANIFEST.jsonl"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (secim-harita veri kesfi)",
    "Accept": "application/json",
    "Referer": "https://acikveri.ysk.gov.tr/",
}
_session = requests.Session()


def safe_name(endpoint: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_=-]+", "_", endpoint).strip("_")
    return name[:180] + ".json"


def fetch(endpoint: str, out_name: str | None = None, retries: int = 3, sleep: float = 0.3):
    url = BASE + endpoint
    out = RAW / (out_name or safe_name(endpoint))
    out.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(retries):
        try:
            r = _session.get(url, headers=HEADERS, timeout=120)
            break
        except requests.RequestException as e:  # ağ hatası: tekrar dene
            last_err = e
            time.sleep(2 * (attempt + 1))
    else:
        raise last_err
    body = r.content
    out.write_bytes(body)
    rec = {
        "source_url": url,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "http_status": r.status_code,
        "content_type": r.headers.get("content-type"),
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "path": out.relative_to(ROOT).as_posix(),
    }
    with MANIFEST.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    time.sleep(sleep)
    try:
        return r.status_code, json.loads(body.decode("utf-8"))
    except ValueError:
        return r.status_code, None


if __name__ == "__main__":
    status, data = fetch(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(status, type(data).__name__, (len(data) if hasattr(data, "__len__") else ""))
