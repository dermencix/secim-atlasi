"""Genel oylamaların (milletvekili 8, cumhurbaşkanı 9, halkoylaması 7) YSK API kapsamını yoklar.

Her oylama için: il listesi (yurt içi / yurt dışı), çok çevreli iller, Bayburt (69) ilçe listesi, başlık ve bir ilçenin
sandık yanıtı. Ham yanıtlar data/raw/ysk_api/genel/{secim}_{tur}_*.json; özet logs/probe_genel.json.
Kullanım: python -X utf8 scripts/probe_genel.py
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crawl_2024 as C  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "ysk_api" / "genel"
OUT.mkdir(parents=True, exist_ok=True)
OYLAMALAR = [(20230, 8), (20230, 9), (20240, 9), (16300, 8), (16300, 9), (14868, 8), (13884, 8), (13340, 9),
             (7468, 8), (15575, 7), (6522, 7)]


def kaydet(ad, rec):
    (OUT / f"{ad}.json").write_text(rec["body"], encoding="utf-8")
    with (ROOT / "data" / "raw" / "MANIFEST.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"source_url": rec["source_url"], "retrieved_at": rec["retrieved_at"], "http_status": rec["http_status"],
                            "bytes": len(rec["body"].encode()), "sha256": rec["sha256"],
                            "path": (OUT / f"{ad}.json").relative_to(ROOT).as_posix()}, ensure_ascii=False) + "\n")
    return json.loads(rec["body"])


ozet = []
for sid, t in OYLAMALAR:
    C.SECIM_ID = sid
    o = {"secim": sid, "tur": t}
    il = kaydet(f"{sid}_t{t}_il_list", C.get(f"getIlList?secimId={sid}&secimTuru={t}&sandikTuru=&yurtIciDisi=1", "il_list", {}, 0.3))
    o["il_satir"] = len(il)
    o["il_ornek"] = il[:2]
    o["cok_cevreli"] = sorted({x["il_ADI"] for x in il if sum(y["il_ID"] == x["il_ID"] for y in il) > 1})
    try:
        yd = kaydet(f"{sid}_t{t}_il_list_yurtdisi", C.get(f"getIlList?secimId={sid}&secimTuru={t}&sandikTuru=&yurtIciDisi=2", "il_list", {}, 0.3))
        o["yurtdisi_il_list"] = yd[:3] if isinstance(yd, list) else yd
    except RuntimeError as e:
        o["yurtdisi_il_list"] = str(e)[:200]
    b = [x for x in il if x["il_ID"] == 69][0]
    cev = b["secim_CEVRESI_ID"]
    ilce = kaydet(f"{sid}_t{t}_il69_ilce_list", C.get(
        f"getIlceListWithSecim?secimId={sid}&secimTuru={t}&ilId=69&secimCevresiId={cev}&sandikTuru=0&yurtIciDisi=1", "ilce_list", {}, 0.3))
    o["bayburt_ilce"] = len(ilce)
    o["ilce_ornek"] = ilce[:1]
    bas = kaydet(f"{sid}_t{t}_il69_baslik", C.get(C.baslik_ep(t, 69, cev), "baslik", {}, 0.3))
    o["baslik"] = bas
    u = ilce[0]
    sd = kaydet(f"{sid}_t{t}_il69_ilce{u['ilce_ID']}_sandik", C.get(C.sandik_ep(t, 69, u["ilce_ID"], u.get("belde_ID") or "", cev), "sandik", {}, 0.3))
    o["sandik_satir"] = len(sd)
    o["sandik_alanlar"] = sorted(sd[0].keys()) if sd else []
    o["sandik_ornek"] = {k: v for k, v in (sd[0] if sd else {}).items() if v not in (None, 0, "")}
    o["muhtarlik_dolu"] = sum(1 for r in sd if r.get("muhtarlik_ID")) if sd else 0
    ozet.append(o)
    print(sid, t, "il satırı", len(il), "çok çevreli", o["cok_cevreli"], "Bayburt ilçe", len(ilce), "sandık", len(sd), "muhtarlık dolu", o["muhtarlik_dolu"], flush=True)
(ROOT / "logs").mkdir(exist_ok=True)
(ROOT / "logs" / "probe_genel.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
