#!/usr/bin/env bash
# Ülke geneli PMTiles üretimi (WSL, tippecanoe v2.82+).
# Girdi : ~/secim-build/out/{il,ilce,mahalle}.geojsonl   (build_national_boundaries.py)
# Çıktı : ~/secim-build/out/turkiye.pmtiles  → projeye kopyalanır: web/data/turkiye.pmtiles
#
# Kararlar:
#  - Katman başına zoom aralığı: il z0–10, ilçe z3–12 (belediye seçimleri ülke görünümünde ilçe düzeyinde), mahalle z8–13 (z13 üstü istemcide büyütülür).
#  - --detect-shared-borders: komşu poligonların ortak kenarı aynı biçimde sadeleşir (boşluk/çakışma oluşmaz).
#  - --no-tiny-polygon-reduction: küçük mahalleler kare lekeye dönüşmez.
#  - Poligon DÜŞÜRÜLMEZ (--no-feature-limit --no-tile-size-limit): choropleth'te düşen poligon "veri yok" gibi görünür.
#  - Feature id (muhtarlik_ID / ilce_ID / plaka) korunur; renkler istemcide feature-state ile verilir.
set -euo pipefail
OUT="$HOME/secim-build/out"
PROJ="${SECIM_PROJ:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$OUT"
common=(--force --quiet -P --detect-shared-borders --no-tiny-polygon-reduction --no-feature-limit --no-tile-size-limit)
time tippecanoe "${common[@]}" -o il.pmtiles      -l il      -Z0 -z10 il.geojsonl
time tippecanoe "${common[@]}" -o ilce.pmtiles    -l ilce    -Z3 -z12 ilce.geojsonl
# Büyük poligon önce, küçük sonra yazılır: eski "kapsayan" poligon içindeki yeni mahalle üstte çizilir ve tıklanabilir.
time tippecanoe "${common[@]}" --order-largest-first -o mahalle.pmtiles -l mahalle -Z8 -z13 mahalle.geojsonl
time tile-join --force --quiet --no-tile-size-limit -o turkiye.pmtiles \
  -n "secim-turkiye-2024" -A "Sınırlar © OpenStreetMap katkıcıları (ODbL), TKGM" \
  il.pmtiles ilce.pmtiles mahalle.pmtiles
ls -la *.pmtiles
# Büyük arşiv OneDrive dışına kopyalanır; scripts/serve.py bunu /data/national/ altında sunar.
DATA_OUT="${SECIM_DATA:-/mnt/c/Users/${WIN_USER:-$USER}/secim-data}"  # Windows kullanıcı klasörü; farklıysa SECIM_DATA verin
mkdir -p "$DATA_OUT"
cp turkiye.pmtiles "$DATA_OUT/turkiye.pmtiles"
echo "kopyalandı: $DATA_OUT/turkiye.pmtiles"
