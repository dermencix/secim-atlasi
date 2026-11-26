"""Harita maskesi: Türkiye dışını soluklaştırmak için "dünya − Türkiye" çokgeni (yalnız görsel; veri değildir).

Türkiye şekli 2024 il poligonlarının birleşimidir; kapama işlemiyle (önce +0,45°, sonra −0,45° tampon) Marmara, İzmit Körfezi
gibi iç sular da şeklin içine alınır, sonra sadeleştirilir. Çıktı: SECIM_DATA/maske.json (+ .gz).
Kullanım: python -X utf8 scripts/build_maske.py
"""
import gzip
import getpass
import json
import os
from pathlib import Path

from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
GEO_DIR = Path(os.environ.get("SINIR_OUT", rf"\\wsl.localhost\Ubuntu\home\{os.environ.get('WSL_USER', getpass.getuser())}\secim-build\out"))

with open(GEO_DIR / "il.geojsonl", encoding="utf-8") as f:
    tr = unary_union([shape(json.loads(l)["geometry"]) for l in f])
tr = tr.buffer(0.45, resolution=8).buffer(-0.45, resolution=8).simplify(0.01, preserve_topology=True)
maske = box(5, 25, 65, 52).difference(tr)
b = json.dumps({"type": "Feature", "properties": {}, "geometry": mapping(maske)}, separators=(",", ":")).encode()
(SD / "maske.json").write_bytes(b)
(SD / "maske.json.gz").write_bytes(gzip.compress(b, 9, mtime=0))
print(f"maske.json {len(b) / 1024:.0f} KB · gz {len(gzip.compress(b, 9)) / 1024:.0f} KB")
