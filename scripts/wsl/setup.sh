#!/usr/bin/env bash
# WSL (Ubuntu) içinde ülke geneli sınır işleme ortamını kurar. Yönetici (sudo) gerektirmez.
#   - uv (Astral): kullanıcı dizinine kurulur, kendi Python'unu yönetir
#   - ~/secim-build/.venv: pyosmium, shapely, pandas, pyarrow, rapidfuzz
# Büyük ara dosyalar ~/secim-build altında (WSL ext4; OneDrive dışında) tutulur.
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
uv --version
mkdir -p "$HOME/secim-build"
cd "$HOME/secim-build"
[ -x .venv/bin/python ] || uv venv -q --python 3.13 .venv
uv pip install -q --python .venv/bin/python osmium shapely pyarrow pandas numpy rapidfuzz pmtiles
.venv/bin/python -c "import osmium, shapely, pandas; print('ortam hazır: shapely', shapely.__version__, 'pandas', pandas.__version__)"
tippecanoe --version
