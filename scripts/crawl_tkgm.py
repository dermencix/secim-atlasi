"""TKGM CBS API'den il / ilçe / mahalle-köy sınırlarını (GeoJSON) indirir.

Kaynak: https://cbsapi.tkgm.gov.tr/megsiswebapi.v3.1/api/idariYapi/...
(parselsorgu.tkgm.gov.tr uygulamasının kullandığı açık uç noktalar; resmî olarak
belgelenmiş bir API değildir, davranışı haber verilmeden değişebilir.)

Çıktı: data/raw/tkgm/mahalle/il{tkgm_il_id}.jsonl.gz — her satır bir HTTP yanıtı
({"source_url","retrieved_at","http_status","sha256","kind","params","body"}).
"""
import gzip
import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "https://cbsapi.tkgm.gov.tr/megsiswebapi.v3.1/api/idariYapi/"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "tkgm" / "mahalle"
HEADERS = {"User-Agent": "Mozilla/5.0 (secim-harita veri kesfi)", "Referer": "https://parselsorgu.tkgm.gov.tr/"}
_local = threading.local()


def get(path, kind, params):
    url = BASE + path
    s = getattr(_local, "s", None) or requests.Session()
    _local.s = s
    for attempt in range(6):
        try:
            r = s.get(url, headers=HEADERS, timeout=180)
            if r.status_code == 200:
                body = r.content.decode("utf-8")
                json.loads(body)
                time.sleep(0.3)
                return {"source_url": url,
                        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "http_status": 200, "sha256": hashlib.sha256(r.content).hexdigest(),
                        "kind": kind, "params": params, "body": body}
            err = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            err = repr(e)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{url}: {err}")


def run_il(il_id, il_name):
    path = OUT / f"il{il_id}.jsonl.gz"
    if path.exists():
        return f"il{il_id} zaten var"
    recs = [get(f"ilceListe/{il_id}", "ilce_list", {"il": il_id, "il_adi": il_name})]
    ilceler = json.loads(recs[0]["body"])["features"]
    n = 0
    for f in ilceler:
        p = f["properties"]
        rec = get(f"mahalleListe/{p['id']}", "mahalle_list", {"il": il_id, "ilce": p["id"], "ilce_adi": p["text"]})
        n += len(json.loads(rec["body"])["features"])
        recs.append(rec)
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)
    return f"il{il_id} {il_name}: {len(ilceler)} ilçe, {n} mahalle/köy"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    il_rec = get("ilListe", "il_list", {})
    with gzip.open(OUT / "il_list.jsonl.gz", "wt", encoding="utf-8") as fh:
        fh.write(json.dumps(il_rec, ensure_ascii=False) + "\n")
    iller = [(f["properties"]["id"], f["properties"]["text"]) for f in json.loads(il_rec["body"])["features"]]
    fails = []
    with ThreadPoolExecutor(2) as ex:
        futs = {ex.submit(run_il, i, n): i for i, n in iller}
        for fu, i in futs.items():
            try:
                print(fu.result(), flush=True)
            except Exception as e:
                fails.append(i)
                print("HATA", i, e, flush=True)
    print("BİTTİ. Başarısız:", fails, flush=True)


if __name__ == "__main__":
    main()
