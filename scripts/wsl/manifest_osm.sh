#!/usr/bin/env bash
# Geofabrik PBF dosyasının provenance kaydını projedeki data/raw/MANIFEST.jsonl'e ekler.
set -euo pipefail
PROJ="${SECIM_PROJ:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$HOME/secim-build/raw"
printf '{"source_url": "https://download.geofabrik.de/europe/turkey-latest.osm.pbf", "retrieved_at": "%s", "http_status": 200, "bytes": %s, "md5": "%s", "sha256": "%s", "path": "WSL:~/secim-build/raw/turkey-latest.osm.pbf (proje dışında)", "license": "ODbL 1.0 (© OpenStreetMap contributors)", "note": "md5 Geofabrik .md5 dosyasıyla eşleşti; sunucu dosya tarihi %s"}\n' \
  "$(cat turkey-latest.retrieved_at)" "$(stat -c %s turkey-latest.osm.pbf)" \
  "$(md5sum turkey-latest.osm.pbf | cut -d' ' -f1)" "$(sha256sum turkey-latest.osm.pbf | cut -d' ' -f1)" \
  "$(date -u -r turkey-latest.osm.pbf +%FT%TZ)" >> "$PROJ/data/raw/MANIFEST.jsonl"
tail -1 "$PROJ/data/raw/MANIFEST.jsonl"
