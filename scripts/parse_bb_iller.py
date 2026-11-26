"""1994 büyükşehir belediye başkanlığı: YSK arşivinde toplu "Tumu" PDF'i yok; il il PDF'ler parse_ysk_arsiv.py (tür 6) ile
ayrıştırılıp tek tabloda birleştirilir.

Bu dosyalarda il toplamı satırı il adıyla basılmıştır (1999 toplu dosyasında adsızdı); her dosyanın ilk satırı il toplamı
sayılır ve belediye satırlarının toplamıyla denetlenir (fark varsa yazılır, düzeltilmez).

Kullanım: python -X utf8 scripts/parse_bb_iller.py <yıl> <pdf_klasörü> <out.csv.gz>
"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

yil, klasor, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
tmp = out.parent / f"bb{yil}"
tmp.mkdir(parents=True, exist_ok=True)
parcalar, denetim = [], {}
for pdf in sorted(klasor.glob(f"{yil}Mahalli-Buyuksehir-*.pdf")):
    if pdf.stem.endswith("-Tumu"):
        continue
    csv = tmp / (pdf.stem + ".csv.gz")
    subprocess.run([sys.executable, "-I", "-X", "utf8", str(Path(__file__).parent / "parse_ysk_arsiv.py"), str(pdf), str(csv), "6"],
                   check=True, capture_output=True)
    d = pd.read_csv(csv)
    d.loc[d.index[0], "duzey"] = "il"
    sut = [c for c in d.columns if c not in ("il_cevre", "duzey", "ilce", "ad", "sayfa", "kaydirma", "ad_kaynagi")]
    fark = d[sut].iloc[0] - d[sut].iloc[1:].sum()
    denetim[d.il_cevre.iloc[0]] = {"belediye": len(d) - 1, "il_eq_belediyeler": {k: int(v) for k, v in fark.items() if v}}
    parcalar.append(d)
pd.concat(parcalar).to_csv(out, index=False, compression="gzip")
Path(str(out).replace(".csv.gz", ".denetim.json")).write_text(json.dumps(denetim, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(parcalar)} il · fark olan: {[k for k, v in denetim.items() if v['il_eq_belediyeler']]}")
