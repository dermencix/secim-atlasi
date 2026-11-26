"""Güvenli yayın: test → paket → yayın → canlı denetim, tek komut. Bir adım düşerse durur (çıkış kodu 1).

  1. Ön koşul: çalışma ağacı temiz (sayfadaki veri sürümü commit'ten gelir; kaydedilmemiş değişiklikle yayın sürümü yanıltır)
  2. Testler: tests/veri_denetim.py, tests/ui_senaryolar.py, tests/cevrimdisi.py (yerel)
  3. Paket: scripts/build_yayin.py (Cloudflare sınırları aşılırsa hata)
  4. Yayın: %USERPROFILE%/secim-yayin içinde `npx cf deploy`
  5. Canlı denetim:
     · sayfa açılır, veri sürümü etiketi paketteki ile aynı
     · örnek dosyaların SHA-256'sı paketteki ile aynı: uygulama dosyaları, bütün iller.json'lar, indirme manifesti,
       commit'e bağlı rastgele 40 dosya (yayın yeni sürümü birkaç saniyede dağıtır: uyuşmazlıkta 3 kez yeniden denenir)
     · R2'deki karo arşivi: aralık isteği 206 ve PMTiles başlığı
     · canlı sitede çevrimdışı uçtan uca test (tests/cevrimdisi.py --adres)
  6. Kayıt: logs/yayin.log (zaman, commit, veri sürümü, Cloudflare sürüm kimliği, adım sonuçları)

Kullanım: python -X utf8 scripts/yayinla.py [--adres URL] [--kirli] [--yalniz-denetim]
  --kirli           kaydedilmemiş değişiklikle yayına izin ver (önerilmez)
  --yalniz-denetim  test/paket/yayın yapmadan yalnız canlı denetimi çalıştır (paket klasörü yerinde olmalı)
"""
import argparse
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
YAYIN = Path(os.environ.get("USERPROFILE", Path.home())) / "secim-yayin"
SITE = YAYIN / "public"
ADRES = "https://secim-atlasi.enes-dermenci3.workers.dev"
KAROLAR = "https://pub-1aff8749f97a4175886c0313280691de.r2.dev/turkiye.pmtiles"
KAYIT = ROOT / "logs" / "yayin.log"


def adim(ad, komut, cwd=ROOT, kabuk=False, zaman=3600):
    print(f"\n=== {ad} ===", flush=True)
    t0 = time.time()
    r = subprocess.run(komut, cwd=cwd, shell=kabuk, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=zaman)
    cikti = (r.stdout or "") + (r.stderr or "")
    satirlar = [l for l in cikti.splitlines() if l.strip()]
    print("\n".join(satirlar)[-1500:])
    if r.returncode != 0:  # düşen test satırları her zaman görünsün (son 1500 karakterde kalmayabilir)
        hata, ici = [], False
        for l in satirlar:
            ici = l.startswith("HATA") or (ici and l.startswith("   "))
            if ici:
                hata.append(l)
        if hata:
            print("düşenler:\n" + "\n".join(hata[:40]))
    print(f"--- {ad}: {'TAMAM' if r.returncode == 0 else 'HATA'} ({time.time() - t0:.0f} sn)", flush=True)
    return r.returncode == 0, cikti


def sha(b):
    return hashlib.sha256(b).hexdigest()


def canli_denetim(adres, commit):
    sorun = []
    ana = (SITE / "index.html").read_text(encoding="utf-8")
    surum = re.search(r'name="veri-surumu" content="([^"]+)"', ana)
    surum = surum.group(1) if surum else None
    for deneme in range(3):
        r = requests.get(adres + "/", timeout=60)
        canli = re.search(r'name="veri-surumu" content="([^"]+)"', r.content.decode("utf-8", "replace"))  # başlıkta charset yok: requests Latin-1 sanıyor
        if r.ok and canli and canli.group(1) == surum:
            break
        time.sleep(10)
    else:
        sorun.append(f"sayfa: durum {r.status_code}, canlı sürüm {canli and canli.group(1)!r}, paket {surum!r}")
    # örnek dosyalar: sabit liste + commit'e bağlı rastgele örnek
    tum = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file() and p.name != "index.html")
    sabit = [p for p in tum if (p.startswith("js/") or p in ("turkiye.css", "sw.js", "manifest.webmanifest", "data/national/indir/manifest.json"))
             or re.fullmatch(r"data/national/sonuc/[^/]+/iller\.json", p)]
    rnd = random.Random(commit)
    ornek = sabit + rnd.sample([p for p in tum if p not in sabit and not p.endswith(".parquet")], 40)
    farkli = []
    for yol in ornek:
        yerel = sha((SITE / yol).read_bytes())
        for deneme in range(3):
            try:
                r = requests.get(f"{adres}/{yol}", timeout=120)
                if r.ok and sha(r.content) == yerel:
                    break
            except requests.RequestException:
                pass
            time.sleep(5)
        else:
            farkli.append(yol)
    if farkli:
        sorun.append(f"{len(farkli)}/{len(ornek)} dosya paketle aynı değil: {farkli[:5]}")
    print(f"dosya özeti: {len(ornek) - len(farkli)}/{len(ornek)} aynı (SHA-256)")
    # karo arşivi (R2)
    try:
        r = requests.get(KAROLAR, headers={"Range": "bytes=0-126"}, timeout=60)
        if r.status_code != 206 or not r.content.startswith(b"PMTiles"):
            sorun.append(f"karolar: durum {r.status_code}, başlık {r.content[:7]!r}")
        else:
            print("karo arşivi: 206, PMTiles başlığı")
    except requests.RequestException as e:
        sorun.append(f"karolar: {e}")
    return sorun, surum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adres", default=ADRES)
    ap.add_argument("--kirli", action="store_true")
    ap.add_argument("--yalniz-denetim", action="store_true")
    a = ap.parse_args()
    adimlar = []
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    surum_id = None

    def bitir(ok, surum=None):
        KAYIT.parent.mkdir(exist_ok=True)
        with KAYIT.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"zaman": datetime.now().isoformat(timespec="seconds"), "commit": commit, "veri_surumu": surum,
                                "cloudflare_surum": surum_id, "sonuc": "TAMAM" if ok else "HATA", "adimlar": adimlar}, ensure_ascii=False) + "\n")
        print(f"\n{'YAYIN TAMAM' if ok else 'YAYIN DURDU'} · commit {commit}" + (f" · Cloudflare sürümü {surum_id}" if surum_id else ""))
        sys.exit(0 if ok else 1)

    if not a.yalniz_denetim:
        kirli = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if kirli and not a.kirli:
            print("Çalışma ağacında kaydedilmemiş değişiklik var (veri sürümü commit'ten gelir). Önce commit edin ya da --kirli.")
            print(kirli[:800])
            adimlar.append(["ön koşul", False]); bitir(False)
        for ad, komut in (("veri denetimi", [PY, "-X", "utf8", "tests/veri_denetim.py"]),
                          ("arayüz senaryoları", [PY, "-X", "utf8", "tests/ui_senaryolar.py"]),
                          ("çevrimdışı (yerel)", [PY, "-X", "utf8", "tests/cevrimdisi.py"])):
            ok, _ = adim(ad, komut)
            adimlar.append([ad, ok])
            if not ok:
                bitir(False)
        ok, _ = adim("paket", [PY, "-X", "utf8", "scripts/build_yayin.py", "--karolar", KAROLAR])
        adimlar.append(["paket", ok])
        if not ok:
            bitir(False)
        ok, cikti = adim("yayın", "npx cf deploy", cwd=YAYIN, kabuk=True)
        m = re.search(r"Version ID:\s*([0-9a-f-]{36})", cikti)
        surum_id = m.group(1) if m else None
        ok = ok and "Deploy complete" in cikti
        adimlar.append(["yayın", ok])
        if not ok:
            bitir(False)
    print("\n=== canlı denetim ===", flush=True)
    sorun, surum = canli_denetim(a.adres, commit)
    for s in sorun:
        print("HATA ", s)
    adimlar.append(["canlı dosyalar", not sorun])
    if sorun:
        bitir(False, surum)
    ok, _ = adim("çevrimdışı (canlı)", [PY, "-X", "utf8", "tests/cevrimdisi.py", f"--adres={a.adres}"])
    adimlar.append(["çevrimdışı (canlı)", ok])
    bitir(ok, surum)


if __name__ == "__main__":
    main()
