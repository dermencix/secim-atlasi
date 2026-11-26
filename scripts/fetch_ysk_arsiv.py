"""YSK web sitesi seçim arşivinden 2004 ve 1999 mahalli idareler kesin sonuç PDF'lerini indirir.

Bu iki seçim YSK Açık Veri API'sinde yoktur. Arşiv sayfalarında yalnız özet PDF'ler bağlıdır
(2004: Türkiye toplamı, 1999: il satırları; 2004 sayfa notu: "TÜİK verileri esas alınarak hazırlanmıştır").
Belediye/ilçe ayrıntılı "Tumu" PDF'leri aynı sunucuda, sayfadan bağlantısız durur
(ör. arama motorunda dizinli .../Mahalli/1999/BelediyeBaskanligi/Pdf/1999Mahalli-BelediyeBsk-Tumu.pdf);
klasör/dosya adları bu kalıpla denenerek bulundu (17.10.2026).
Çıktı: data/raw/ysk_arsiv/{yil}/*.pdf + data/raw/MANIFEST.jsonl satırları.
"""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.ysk.gov.tr/doc/dosyalar/docs/"
KESIN = ["Il-Genel-Meclisi-Uyeligi", "Buyuksehir-Belediye-Baskanligi", "Belediye-Baskanligi", "Belediye-Meclis-Uyeligi"]
BB1994 = ['Adana', 'Ankara', 'Antalya', 'Bursa', 'Diyarbakir', 'Erzurum', 'Eskisehir', 'Gaziantep', 'icel', 'istanbul', 'izmir', 'Kayseri', 'Kocaeli', 'Konya', 'Samsun']
DOSYALAR = {
    2004: {"sayfa": "https://www.ysk.gov.tr/tr/28-mart-2004-mahalli-idareler-genel-secimleri/2818",
           "pdf": ["2004MahalliIdareler/ilgenel/ilGenel.pdf", "2004MahalliIdareler/buyuksehir/Buyuksehir.pdf",
                   "2004MahalliIdareler/belediyebsk/Belediyebsk.pdf",
                   "Mahalli/2004/ilGenel/Pdf/2004Mahalli-ilGenel-Tumu.pdf",
                   "Mahalli/2004/Buyuksehir/Pdf/2004Mahalli-Buyuksehir-Tumu.pdf",
                   "Mahalli/2004/BelediyeBaskanligi/Pdf/2004Mahalli-BelediyeBsk-Tumu.pdf",
                   "Mahalli/2004/BelediyeMeclis/Pdf/2004Mahalli-BelediyeMeclis-Tumu.pdf"]},
    1999: {"sayfa": "https://www.ysk.gov.tr/tr/18-nisan-1999-mahalli-idareler-genel-secimi/2805",
           "pdf": ["Mahalli/1999/KesinSecimsonuclar/Il-Genel-Meclisi-Uyeligi-Secimleri-Sonucu.pdf",
                   "Mahalli/1999/KesinSecimsonuclar/Buyuksehir-Belediye-Baskanligi-Secimleri-Sonucu.pdf",
                   "Mahalli/1999/KesinSecimsonuclar/Belediye-Baskanligi-Secimleri-Sonucu.pdf",
                   "Mahalli/1999/KesinSecimsonuclar/Belediye-Meclis-Uyeligi-Secimleri-Sonucu.pdf",
                   "Mahalli/1999/ilGenel/Pdf/1999Mahalli-ilGenel-Tumu.pdf",
                   "Mahalli/1999/Buyuksehir/Pdf/1999Mahalli-Buyuksehir-Tumu.pdf",
                   "Mahalli/1999/BelediyeBaskanligi/Pdf/1999Mahalli-BelediyeBsk-Tumu.pdf",
                   "Mahalli/1999/BelediyeMeclis/Pdf/1999Mahalli-BelediyeMeclis-Tumu.pdf"]},
    # 1984–1994: sayfa yok; dosya adları Wayback CDX dökümünden ve 1999 kalıbından (KesinSecimSonuclari) bulundu.
    # 1994 büyükşehir "Tumu" yok: il il dosyalar (parse_bb_iller.py birleştirir). 1984/1989 için yalnız il tabloları var.
    1994: {"sayfa": "https://www.ysk.gov.tr/tr/secim-arsivi/2612",
           "pdf": [*(f"Mahalli/1994/KesinSecimSonuclari/1994-{n}-Secimleri-Sonucu.pdf" for n in KESIN),
                   "Mahalli/1994/ilGenel/Pdf/1994Mahalli-ilGenel-Tumu.pdf",
                   "Mahalli/1994/BelediyeBaskanligi/Pdf/1994Mahalli-BelediyeBsk-Tumu.pdf",
                   "Mahalli/1994/BelediyeMeclis/Pdf/1994Mahalli-BelediyeMeclis-Tumu.pdf",
                   *(f"Mahalli/1994/Buyuksehir/Pdf/1994Mahalli-Buyuksehir-{c}.pdf" for c in BB1994)]},
    1989: {"sayfa": "https://www.ysk.gov.tr/tr/secim-arsivi/2612",
           "pdf": [f"Mahalli/1989/KesinSecimSonuclari/1989-{n}-Secimleri-Sonucu.pdf" for n in KESIN]},
    1984: {"sayfa": "https://www.ysk.gov.tr/tr/secim-arsivi/2612",
           "pdf": [f"Mahalli/1984/KesinSecimSonuclari/1984-{n}-Secimleri-Sonucu.pdf" for n in KESIN]},
}
# 1963–1977: sayfa yok; adlar Wayback CDX dökümünden (Vikipedi kaynakçası 1973'ü gösteriyordu), alt çizgili kalıp.
# Yazımlar yıla göre değişiyor (1963 "İl", 1968 "Başkanligi", 1973 "Baskanlığı").
ESKI = {1963: ["1963_%C4%B0l_Genel_Meclisi_Uyeligi", "1963_Belediye_Baskanligi", "1963_Belediye_Meclis_Uyeligi"],
        1968: ["1968_Il_Genel_Meclisi_Uyeligi", "1968_Belediye_Ba%C5%9Fkanligi", "1968_Belediye_Meclis_Uyeligi"],
        1973: ["1973_Il_Genel_Meclisi_Uyeligi", "1973_Belediye_Baskanl%C4%B1g%C4%B1", "1973_Belediye_Meclis_Uyeligi"],
        1977: ["1977_Il_Genel_Meclisi_Uyeligi", "1977_Belediye_Baskanligi", "1977_Belediye_Meclis_Uyeligi"]}
for _y, _adlar in ESKI.items():
    DOSYALAR[_y] = {"sayfa": "https://www.ysk.gov.tr/tr/secim-arsivi/2612",
                    "pdf": [f"Mahalli/{_y}/KesinSecimSonuclari/{a}_Secimleri_Sonucu.pdf" for a in _adlar]}
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
     "Accept": "application/pdf,*/*", "Accept-Language": "tr-TR,tr;q=0.9"}

def _ad(rel):  # yerel dosya adı: yüzde kodlaması çözülmüş (1963_İl_…, 1973_…_Baskanlığı_…)
    from urllib.parse import unquote
    return unquote(Path(rel).name)


for yil, d in DOSYALAR.items():
    out_dir = ROOT / "data" / "raw" / "ysk_arsiv" / str(yil)
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel in d["pdf"]:
        url = BASE + rel
        if (out_dir / _ad(rel)).exists():
            continue
        for deneme in range(5):  # sunucu bağlantıyı ara sıra kesiyor
            try:
                r = requests.get(url, headers={**H, "Referer": d["sayfa"]}, timeout=300)
                r.raise_for_status()
                break
            except requests.RequestException:
                if deneme == 4:
                    raise
                time.sleep(10 * (deneme + 1))
        assert r.headers.get("content-type", "").startswith("application/pdf"), (url, r.headers.get("content-type"))
        out = out_dir / _ad(rel)
        out.write_bytes(r.content)
        rec = {"source_url": url, "kaynak_sayfa": d["sayfa"],
               "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "http_status": r.status_code, "content_type": r.headers.get("content-type"), "bytes": len(r.content),
               "sha256": hashlib.sha256(r.content).hexdigest(), "path": out.relative_to(ROOT).as_posix()}
        with (ROOT / "data" / "raw" / "MANIFEST.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(yil, out.name, len(r.content))
