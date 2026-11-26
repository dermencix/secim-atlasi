"""YSK Açık Veri Portalı tam sandık taraması (varsayılan: 31 Mart 2024; --secim ile başka seçim).

Seçim türleri (YSK secim_TURU_KODU):
    2 = Belediye Başkanlığı, 3 = Belediye Meclisi, 4 = İl Genel Meclisi,
    6 = Büyükşehir Belediye Başkanlığı, 7 = Halkoylaması, 8 = Milletvekili, 9 = Cumhurbaşkanı
Genel oylamalarda (7, 8, 9) ayrıca yurt dışı/gümrük toplamları (yurtIciDisi=2: ülkeler + gümrük kapıları;
yurtIciDisi=3: yurt içi + yurt dışı) t{tür}/yurtdisi.jsonl.gz'ye yazılır; bu oylar sandık/muhtarlık düzeyinde yoktur.

Çıktı: data/raw/ysk_2024/t{tür}/il{il_ID:02d}.jsonl.gz
    Her satır bir HTTP yanıtıdır: {"source_url", "retrieved_at", "http_status",
    "sha256" (gövdenin), "kind", "params", "body" (ham JSON metni, değiştirilmemiş)}.
Bir il dosyası yalnızca o ildeki bütün istekler başarılı olunca .part uzantısından
kalıcı ada taşınır; bu sayede tarama kesilirse kaldığı yerden devam eder.

Kullanım:
    py scripts/crawl_2024.py [--types 2,3,4,6] [--iller 69,52] [--workers 3]
"""
import argparse
import gzip
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

SECIM_ID = 20260
BASE = "https://acikveri.ysk.gov.tr/api/"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "ysk_2024"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (secim-harita veri kesfi)",
    "Accept": "application/json",
    "Referer": "https://acikveri.ysk.gov.tr/",
}
_local = threading.local()


def session():
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
    return _local.s


def get(endpoint, kind, params, delay):
    url = BASE + endpoint
    for attempt in range(6):
        try:
            r = session().get(url, headers=HEADERS, timeout=180)
            if r.status_code == 200:
                body = r.content.decode("utf-8")
                json.loads(body)  # geçerli JSON mu
                time.sleep(delay)
                return {
                    "source_url": url,
                    "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "http_status": r.status_code,
                    "sha256": hashlib.sha256(r.content).hexdigest(),
                    "kind": kind,
                    "params": params,
                    "body": body,
                }
            err = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            err = repr(e)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{url}: {err}")


def sandik_ep(t, il, ilce="", belde="", cevre=""):
    return (f"getSecimSandikSonucList?secimId={SECIM_ID}&secimTuru={t}&ilId={il}&ilceId={ilce}"
            f"&beldeId={belde}&birimId=&muhtarlikId=&cezaeviId=&sandikTuru=&sandikNoIlk=&sandikNoSon="
            f"&ulkeId=&disTemsilcilikId=&gumrukId=&yurtIciDisi=1&sandikRumuzIlk=&sandikRumuzSon="
            f"&secimCevresiId={cevre}&sandikId=&sorguTuru=")


def baslik_ep(t, il, cevre):
    return (f"getSandikSecimSonucBaslikList?secimId={SECIM_ID}&secimCevresiId={cevre}&ilId={il}"
            f"&bagimsiz=1&secimTuru={t}&yurtIciDisi=1")


def crawl_il(t, il, il_cevre, delay):
    """Bir il için: ilçe/çevre listesi, il toplamı, her çevre için başlık + sandık sonuçları."""
    recs = []
    # Büyükşehir ve genel oylamalarda (7, 8, 9) ilçe listesi yalnız çevre kimliğiyle döner
    cev_param = il_cevre if t in (6, 7, 8, 9) else ""
    ilce_rec = get(
        f"getIlceListWithSecim?secimId={SECIM_ID}&secimTuru={t}&ilId={il}&secimCevresiId={cev_param}"
        f"&sandikTuru=0&yurtIciDisi=1", "ilce_list", {"il": il}, delay)
    recs.append(ilce_rec)
    recs.append(get(sandik_ep(t, il, cevre=cev_param), "il_agg", {"il": il}, delay))
    units = json.loads(ilce_rec["body"])
    if t == 6:
        recs.append(get(baslik_ep(t, il, il_cevre), "baslik", {"il": il, "cevre": il_cevre}, delay))
    seen_cevre = set()
    for u in units:
        ilce, belde, cevre = u["ilce_ID"], u["belde_ID"], u["secim_CEVRESI_ID"]
        p = {"il": il, "ilce": ilce, "belde": belde, "cevre": cevre}
        if t != 6 and cevre not in seen_cevre:
            recs.append(get(baslik_ep(t, il, cevre), "baslik", p, delay))
            seen_cevre.add(cevre)
        recs.append(get(sandik_ep(t, il, ilce, belde, cevre), "sandik", p, delay))
    return recs


def yurtdisi(t, delay):
    path = OUT / f"t{t}" / "yurtdisi.jsonl.gz"
    if path.exists():
        return
    recs = [get(sandik_ep(t, "").replace("yurtIciDisi=1", f"yurtIciDisi={y}"), f"toplam_yid{y}", {"yurtIciDisi": y}, delay) for y in (2, 3)]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def run_il(t, il, il_cevre, delay):
    # Genel oylamalarda dosya çevre başına (milletvekili: İstanbul-1/2/3 … ayrı çevre)
    path = OUT / f"t{t}" / (f"il{il:02d}_c{il_cevre}.jsonl.gz" if t in (7, 8, 9) else f"il{il:02d}.jsonl.gz")
    if path.exists():
        return f"t{t} il{il:02d} zaten var"
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    recs = crawl_il(t, il, il_cevre, delay)
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)
    n_sandik = sum(len(json.loads(r["body"])) for r in recs if r["kind"] == "sandik")
    return f"t{t} il{il:02d}: {len(recs)} istek, {n_sandik} sandık satırı, {time.time() - t0:.0f}s"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--types", default="2,3,4,6")
    ap.add_argument("--iller", default="")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--delay", type=float, default=0.25)
    ap.add_argument("--secim", type=int, default=20260, help="YSK secim_ID (2024=20260, 2019=16400, İst. yenileme=16643)")
    ap.add_argument("--out", default="", help="çıktı klasörü (varsayılan data/raw/ysk_2024)")
    a = ap.parse_args()
    global SECIM_ID, OUT
    SECIM_ID = a.secim
    if a.out:
        OUT = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    only = {int(x) for x in a.iller.split(",") if x}
    jobs = []
    for t in [int(x) for x in a.types.split(",")]:
        il_rec = get(f"getIlList?secimId={SECIM_ID}&secimTuru={t}&sandikTuru=&yurtIciDisi=1", "il_list", {}, 0)
        (OUT / f"t{t}").mkdir(parents=True, exist_ok=True)
        with gzip.open(OUT / f"t{t}" / "il_list.jsonl.gz", "wt", encoding="utf-8") as f:
            f.write(json.dumps(il_rec, ensure_ascii=False) + "\n")
        for x in json.loads(il_rec["body"]):
            # Milletvekili seçiminde çok çevreli iller (İstanbul-1/2/3 …) çevre başına ayrı satırla gelir → çevre başına iş
            if not only or x["il_ID"] in only:
                jobs.append((t, x["il_ID"], x["secim_CEVRESI_ID"]))
        if t in (7, 8, 9) and not only:
            yurtdisi(t, a.delay)
    print(f"{len(jobs)} il-iş", flush=True)
    failures = []
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(run_il, t, il, c, a.delay): (t, il) for t, il, c in jobs}
        for fu, key in futs.items():
            try:
                print(fu.result(), flush=True)
            except Exception as e:  # bir il başarısızsa diğerleri devam etsin
                failures.append(key)
                print(f"HATA t{key[0]} il{key[1]:02d}: {e}", flush=True)
    print("BİTTİ. Başarısız:", failures, flush=True)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
