"""Tarama sonrası eksik belde belediyelerini tamamlar.

Bazı yıllarda (ör. 2009) YSK'nın ilçe/çevre listesi (getIlceListWithSecim) bazı beldeleri döndürmüyor; ancak bu
beldelerin sandık sonuçları belde kimliğiyle (seçim çevresi verilmeden) sorgulanabiliyor ve YSK'nın kendi belde
toplamı mevcut. Bu betik, YSK il toplamında olup ayrıştırılmış sandık verisinde bulunmayan (tür, il, ilçe, belde)
birimlerini bulur ve sandık sonuçlarını indirir.

Çıktı: <ham_klasör>/ek/eksik_belde.jsonl.gz — her satır bir HTTP yanıtı (kind="sandik", params.cevre=None).
Seçim çevresi bilinmediği için başlık (aday adları) çekilemez; ayrıştırıcı parti sütunlarını o yılın ülke geneli
sabit parti eşlemesiyle adlandırır (doğrulandı), bağımsız sütunlar adsız kalır.

Kullanım: python scripts/crawl_eksik_belde.py --secim 4290 --raw data/raw/ysk_2009 --staging <staging_klasörü>
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crawl_2024 as C  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--secim", type=int, required=True)
ap.add_argument("--raw", required=True)
ap.add_argument("--staging", required=True)
a = ap.parse_args()
C.SECIM_ID = a.secim
stg = Path(a.staging)
s = pd.read_parquet(stg / "sandik.parquet", columns=["secim_TURU", "il_ID", "ilce_ID", "belde_ID"])
agg = pd.read_parquet(stg / "belediye_agg.parquet", columns=["secim_turu", "il_ID", "ilce_ID", "belde_ID", "il_ADI", "ilce_ADI"])
var = set(map(tuple, s[s.secim_TURU.isin([2, 3])][["secim_TURU", "il_ID", "ilce_ID", "belde_ID"]].drop_duplicates().values))
eksik = agg[agg.secim_turu.isin([2, 3]) & (agg.belde_ID != 0)].drop_duplicates(["secim_turu", "il_ID", "ilce_ID", "belde_ID"])
eksik = eksik[[(r.secim_turu, r.il_ID, r.ilce_ID, r.belde_ID) not in var for r in eksik.itertuples()]]
print(f"eksik belde-tür: {len(eksik)}", eksik[["secim_turu", "il_ADI", "ilce_ADI"]].values.tolist())
out = Path(a.raw) / "ek" / "eksik_belde.jsonl.gz"
out.parent.mkdir(parents=True, exist_ok=True)
n = 0
with gzip.open(out, "wt", encoding="utf-8") as f:
    for r in eksik.itertuples():
        rec = C.get(C.sandik_ep(int(r.secim_turu), int(r.il_ID), int(r.ilce_ID), int(r.belde_ID), ""), "sandik",
                    {"il": int(r.il_ID), "ilce": int(r.ilce_ID), "belde": int(r.belde_ID), "cevre": None,
                     "tur": int(r.secim_turu), "not": "ilçe/çevre listesinde yok; belde kimliğiyle sorgulandı"}, 0.4)
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += len(json.loads(rec["body"]))
print(f"{n} sandık satırı → {out}")
