"""Çevrimdışı uçtan uca: bir ili kaydet, ağı kes, sayfayı yeniden aç; harita, kart ve mahalle sınırları gelmeli.

Gerçek tarayıcı (kurulu Edge, Playwright); sunucuyu kendisi başlatır (scripts/serve.py, veri SECIM_DATA'dan).
Sınır karoları yerelde data/national/turkiye.pmtiles (yayında R2) — service worker ikisinde de aynı yolu izler.
Kullanım: python -X utf8 tests/cevrimdisi.py [il kodu, varsayılan 69 Bayburt] [--adres https://…  canlı sitede dene]
"""
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ARG = [a for a in sys.argv[1:] if not a.startswith("--adres")]
ADRES = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--adres=")), None)
IL = int(ARG[0]) if ARG else 69
HAZIR = ("typeof S !== 'undefined' && typeof map === 'object' && map && map.isStyleLoaded && map.isStyleLoaded() && document.getElementById('loading').hidden")


def main():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "scripts/serve.py"), str(port), str(ROOT / "web")], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sonuc = []
    kontrol = lambda ad, k: (sonuc.append((ad, bool(k))), print(("BAŞARILI " if k else "HATA     ") + ad))
    try:
        time.sleep(1.5)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="msedge", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            ctx = b.new_context(viewport={"width": 1400, "height": 950})
            pg = ctx.new_page()
            hatalar = []
            pg.on("pageerror", lambda e: hatalar.append(str(e)))
            kok = ADRES.rstrip("/") + "/" if ADRES else f"http://127.0.0.1:{port}/turkiye.html"
            pg.goto(f"{kok}#yil=2024&secim=ana&mod=kazanan")
            pg.wait_for_function(HAZIR, timeout=60000)
            pg.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30000)
            kontrol("service worker sayfayı denetliyor", True)
            pg.click("#veriIndir")
            pg.wait_for_selector("#cdKaydet", timeout=30000)
            pg.select_option("#cdIl", str(IL))
            pg.click("#cdKaydet")
            pg.wait_for_function("/kaydedildi|Kaydedilemedi/.test(document.getElementById('cdDurum').textContent)", timeout=600000)
            durum = pg.inner_text("#cdDurum")
            print("  ", durum)
            kontrol("il kaydedildi, başarısız istek yok", "kaydedildi" in durum and "başarısız" not in durum)
            kayit = pg.evaluate("caches.open('karo-kayit').then(c => c.keys()).then(k => k.length)")
            kontrol(f"kalıcı karo önbelleği dolu ({kayit} kayıt)", kayit > 50)
            pg.keyboard.press("Escape")
            # ağ yok: sayfa yeniden açılır, il seçilir, mahalle düzeyine inilir
            ctx.set_offline(True)
            dusen = []
            pg.on("requestfailed", lambda r: dusen.append(r.url[:110]))
            pg.goto(f"{kok}#yil=2019&secim=ana&mod=kazanan&il={IL}")
            try:
                pg.wait_for_function("typeof S !== 'undefined' && typeof map === 'object' && map && map.isStyleLoaded && map.isStyleLoaded() && document.getElementById('loading').hidden", timeout=60000)
            except Exception as e:
                print("  çevrimdışı açılış takıldı:", str(e)[:200], "| düşen istekler:", dusen[:10], "| sayfa hataları:", hatalar[:5])
                raise
            pg.wait_for_timeout(1500)
            kontrol("çevrimdışı: sayfa açıldı, 2019 il kartı", "2019" in pg.inner_text("#kart") and pg.evaluate("S.sec.il") == IL)
            kontrol("çevrimdışı: bildirim ve işaret", pg.evaluate("document.body.classList.contains('cevrimdisi')"))
            pg.evaluate(f"(() => {{ const b = OZ(SINIR_YILI)?.iller[{IL}]?.bbox || OZ().iller[{IL}].bbox; map.jumpTo({{center: [(b[0]+b[2])/2, (b[1]+b[3])/2], zoom: 11}}); }})()")
            pg.wait_for_function("map.loaded() || true", timeout=10000)
            pg.wait_for_timeout(4000)
            n = pg.evaluate("map.queryRenderedFeatures({layers: ['m-fill']}).length")
            boyali = pg.evaluate("map.queryRenderedFeatures({layers: ['m-fill']}).filter(f => map.getFeatureState({source: 't', sourceLayer: 'mahalle', id: f.id}).renk).length")
            kontrol(f"çevrimdışı: mahalle sınırları çizildi ve boyandı ({boyali}/{n})", n > 20 and boyali > 10)
            kontrol("sayfa hatası yok", not hatalar)
            if hatalar:
                print("  ", hatalar[:3])
            ctx.set_offline(False)
            b.close()
    finally:
        srv.terminate()
    print(f"\n{sum(k for _, k in sonuc)}/{len(sonuc)} başarılı")
    sys.exit(0 if all(k for _, k in sonuc) else 1)


if __name__ == "__main__":
    main()
