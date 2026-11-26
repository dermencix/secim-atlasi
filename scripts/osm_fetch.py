"""Overpass API'den OSM verisi indirir; ham yanıtı ve provenance kaydını saklar (ODbL lisanslı)."""
import gzip, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "raw" / "MANIFEST.jsonl"
import os
URL = os.environ.get("OVERPASS_URL", "https://overpass-api.de/api/interpreter")


def fetch(query, out_name):
    r = requests.post(URL, data={"data": query}, headers={"User-Agent": "secim-harita-veri-kesfi"}, timeout=900)
    r.raise_for_status()
    out = ROOT / "data" / "raw" / "osm" / out_name
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wb") as f:
        f.write(r.content)
    rec = {"source_url": URL, "query": query, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "http_status": r.status_code, "bytes": len(r.content), "sha256": hashlib.sha256(r.content).hexdigest(),
           "path": out.relative_to(ROOT).as_posix(), "license": "ODbL 1.0 (© OpenStreetMap contributors)"}
    with MANIFEST.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return r.json()


if __name__ == "__main__":
    q = sys.argv[1]
    d = fetch(q, sys.argv[2])
    print(len(d.get("elements", [])))
