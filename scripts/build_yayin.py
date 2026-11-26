"""Yayın paketi: Cloudflare Workers statik varlıkları için klasör hazırlar (OneDrive dışında).

Kullanım: python scripts/build_yayin.py [hedef] [--karolar URL] [--ad secim-atlasi]; yükleme: hedef klasörde `cf deploy`
  hedef      varsayılan %USERPROFILE%/secim-yayin
  --karolar  turkiye.pmtiles'ın yayın adresi (R2). Verilmezse dosya pakete konur — ama 25 MiB
             sınırını aştığı için Cloudflare yüklemesi reddeder; yerel deneme içindir.

Pakete girenler: Türkiye sayfası (index.html olarak), sonuç JSON'ları, tarihsel il sınırları, maske.
Girmeyenler: .gz kopyalar (Cloudflare kendisi sıkıştırır), CSV yan çıktılar (eslesme.csv sicili ve indir/ analist dosyaları hariç), ham/ara veri, prototip sayfalar.
"""
import argparse
import datetime
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERI = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
SINIR_DOSYA = 20_000           # Workers Free: sürüm başına dosya
SINIR_BOYUT = 25 * 1024 * 1024  # Workers Free: dosya başına


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hedef", nargs="?", default=str(Path.home() / "secim-yayin"))
    ap.add_argument("--karolar")
    ap.add_argument("--ad", default="secim-atlasi", help="Worker adı (adres: <ad>.<hesap>.workers.dev)")
    a = ap.parse_args()
    hedef = Path(a.hedef)
    site = hedef / "public"
    if site.exists():
        shutil.rmtree(site)
    ulusal = site / "data" / "national"
    ulusal.mkdir(parents=True)

    html = (ROOT / "web/turkiye.html").read_text(encoding="utf-8")
    if a.karolar:
        html = html.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n  <meta name="karolar" content="{a.karolar}">', 1)
    # veri sürümü: paket tarihi + kodun commit'i (kartlardaki kaynak bölümünde gösterilir)
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = "?"
    html = html.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n  <meta name="veri-surumu" content="{datetime.date.today().isoformat()} · {commit}">', 1)
    (site / "index.html").write_text(html, encoding="utf-8", newline="\n")
    for f in ("turkiye.css", "sw.js", "manifest.webmanifest", "ikon-192.png", "ikon-512.png"):
        shutil.copy2(ROOT / "web" / f, site / f)
    (site / "js").mkdir()
    for f in sorted((ROOT / "web" / "js").glob("*.js")):  # uygulama, sırayla yüklenen klasik betikler (turkiye.html)
        shutil.copy2(f, site / "js" / f.name)

    for kaynak in (VERI / "sonuc").rglob("*.json"):
        hedef_dosya = ulusal / kaynak.relative_to(VERI)
        hedef_dosya.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(kaynak, hedef_dosya)
    for kaynak in (VERI / "indir").rglob("*"):  # analist indirmeleri (build_indirme.py): Parquet, CSV.gz, manifest
        if kaynak.is_file():
            hedef_dosya = ulusal / "indir" / kaynak.relative_to(VERI / "indir")
            hedef_dosya.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef_dosya)
    for kaynak in (VERI / "sonuc").glob("*/eslesme.csv"):  # eşleştirme sicili (kartlardan indirilir)
        shutil.copy2(kaynak, ulusal / kaynak.relative_to(VERI))
    (ulusal / "sinir_tarih").mkdir()
    for kaynak in (VERI / "sinir_tarih").glob("*.json"):
        shutil.copy2(kaynak, ulusal / "sinir_tarih" / kaynak.name)
    shutil.copy2(VERI / "maske.json", ulusal / "maske.json")
    if not a.karolar:
        shutil.copy2(VERI / "turkiye.pmtiles", ulusal / "turkiye.pmtiles")

    # Cloudflare (cf) ayarı: yalnız statik varlıklar, Worker kodu yok
    (hedef / "cloudflare.config.ts").write_text(f'''import {{ defineConfig }} from "cf/config";

export default defineConfig({{
  worker: {{
    "name": "{a.ad}",
    "compatibilityDate": "2026-10-06"
  }}
}});
''', encoding="utf-8", newline="\n")
    (hedef / "wrangler.config.ts").write_text('''import { defineWranglerConfig } from "wrangler/experimental-config";

export default defineWranglerConfig({
  "assetsDirectory": "public"
});
''', encoding="utf-8", newline="\n")

    # cf deploy Wrangler'a devreder; ikisi de klasörde yerel bağımlılık olmalı (ilk kez: npm install)
    if not (hedef / "package.json").exists():
        (hedef / "package.json").write_text('''{
  "name": "secim-atlasi",
  "private": true,
  "type": "module",
  "devDependencies": {
    "cf": "1.0.0-beta.18",
    "wrangler": "^4.151.1"
  }
}
''', encoding="utf-8", newline="\n")

    dosyalar = [p for p in site.rglob("*") if p.is_file()]
    buyuk = [p for p in dosyalar if p.stat().st_size > SINIR_BOYUT]
    toplam = sum(p.stat().st_size for p in dosyalar)
    print(f"{site}: {len(dosyalar)} dosya, {toplam / 1e6:.0f} MB")
    if len(dosyalar) > SINIR_DOSYA:
        print(f"HATA: {SINIR_DOSYA} dosya sınırı aşıldı")
    for p in buyuk:
        print(f"HATA: 25 MiB üstü, Cloudflare'e yüklenemez: {p.relative_to(site)}")
    if len(dosyalar) > SINIR_DOSYA or buyuk:
        sys.exit(1)  # yayinla.py durur (önceden yalnız uyarıydı, yükleme Cloudflare'de reddediliyordu)


if __name__ == "__main__":
    main()
