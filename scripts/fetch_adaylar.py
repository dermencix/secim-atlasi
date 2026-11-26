"""2024 aday listelerini 81 il için indirir (YSK Açık Veri API). Var olan dosyalar atlanır.

Çıktı: data/raw/ysk_aday/2024_{uç_nokta}_il{il}.json + data/raw/MANIFEST.jsonl satırları.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ysk_fetch  # noqa: E402

ysk_fetch.RAW = ysk_fetch.ROOT / "data" / "raw" / "ysk_aday"
UCLAR = ("getBuyuksehirBelediyeBaskanligiAdayListesi", "getIlceBelediyeBaskanligiAdayListesi",
         "getBeldeBelediyeBaskanligiAdayListesi", "getIlceBelediyeMeclisiAdayListesi",
         "getBeldeBelediyeMeclisiAdayListesi")

import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--secim", type=int, default=20260)
ap.add_argument("--yil", default="2024", help="dosya adı öneki (ör. 2024, 2019, 2019ist)")
ap.add_argument("--iller", default="")
A = ap.parse_args()
ILLER = [int(x) for x in A.iller.split(",") if x] or range(1, 82)

hatalar = []
for il in ILLER:
    for ep in UCLAR:
        out = f"{A.yil}_{ep}_il{il}.json"
        if (ysk_fetch.RAW / out).exists():
            continue
        for deneme in range(5):
            try:
                st, d = ysk_fetch.fetch(f"{ep}?secimId={A.secim}&ilId={il}", out)
                if st == 200 and d is not None:
                    break
            except Exception as e:  # bağlantı sıfırlaması: bekle ve tekrar dene
                print("  tekrar", il, ep, repr(e)[:60], flush=True)
            time.sleep(4 * (deneme + 1))
        else:
            hatalar.append((il, ep))
    print(f"il {il} tamam", flush=True)
print("BİTTİ. Hatalı:", hatalar)
