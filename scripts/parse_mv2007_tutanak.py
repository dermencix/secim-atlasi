"""2007 milletvekili seçimi ilçe birleştirme tutanaklarını (crawl_mv2007_tutanak.py) sandık satırlarına çevirir.

PDF yapısı (YSK "Örnek 90" birleştirme tutanağı, yatay A4):
  satır: KÖY/MAHALLE ADI · sandık no · seçmen · oy kullanan · itirazsız geçerli · itirazlı geçerli · geçerli toplam ·
         geçersiz · aday sütunları (dolu sütun sayısı kadar değer; boş sütunlar yalnız TOPLAM satırlarında 0 yazılır)
  başlık: aday sütunlarının adları dikey ve harfleri ters (ör. "TEDAAS İSİTRAP" = SAADET PARTİSİ); "Aldığı" etiketinin
          x konumuna göre sütunlanır, kelimeler ters çevrilip alt-satır (x) ve yukarıdan aşağı (top) sırasıyla birleştirilir.
  dosyalar: {ilçe}-P (partiler), {ilçe}-B (bağımsızlar; aynı sandık satırları), {ilçe}.pdf (ikisi tek dosyada);
            büyük ilçeler {ilçe}1-P, {ilçe}2-P … parçalı.
İki satıra taşan mahalle adları harf konumlarından yeniden kurulur.
Denetimler (çıktıda raporlanır, düzeltilmez):
  - her sandık: P + B oy toplamı = geçerli oy (P ve B ayrıysa birleştirildikten sonra)
  - her dosya: sandık satırları toplamı = dosyadaki GENEL TOPLAM satırı
Kullanım: python -I -X utf8 scripts/parse_mv2007_tutanak.py <ham klasör> <çıktı klasörü>
Çıktı: sandik.parquet (sandık × meta), sandik_oy.parquet (sandık × aday/parti), dosya_denetim.json
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

GENEL = {"Siyasi", "Partinin", "Adı", "Adayın", "Soyadı", "ve", "Aldığı", "Oy", "Sayısı", "Rakamla"}
BOLUM = {"SİYASİ", "PARTİLER", "BAĞIMSIZ", "ADAYLAR"}


def sayi(t):
    t = t.replace(".", "")
    assert re.fullmatch(r"\d+", t), t
    return int(t)


def basliklar(pg):
    ws = pg.extract_words(x_tolerance=1.5)
    # "Aldığı" (bazı dosyalarda yazı tipinde İ/Ğ/Ş/ı yok → "Ald…")
    ald = sorted([w for w in ws if w["text"].startswith("Ald") and w["upright"]], key=lambda w: w["x0"])
    if not ald:
        return None
    ust = min(w["top"] for w in ald)
    kol = []
    for a in ald:
        cx = a["x0"]
        # aday/parti adları dikey yazılıdır (upright=False); yatay gözlemci listesi ve bölüm başlıkları dışarıda kalır
        hw = sorted([w for w in ws if cx - 6 <= w["x0"] <= cx + 14 and 120 < w["top"] < ust - 2 and not w["upright"]
                     and w["text"] not in GENEL and w["text"][::-1] not in GENEL], key=lambda w: w["x0"])
        gr = []
        for w in hw:
            if gr and abs(w["x0"] - gr[-1][0]["x0"]) < 2.5:
                gr[-1].append(w)
            else:
                gr.append([w])
        sozc = [x["text"][::-1] for g in gr for x in sorted(g, key=lambda w: -w["top"])]
        while sozc and (sozc[-1] in BOLUM or sozc[-1][::-1] in BOLUM):  # bölüm başlığı (yatay ya da dikey) ("SİYASİ PARTİLER", "BAĞIMSIZ ADAYLAR") karışmış
            sozc.pop()
        kol.append((a["x0"], " ".join(sozc)))
    return [(x, ad) for x, ad in kol if ad]


def adlari_kur(pg, capalar, x_son):
    """Ad sütunundaki metin satırları en yakın çapa satırına (sandık ya da ara toplam) atanır; iki satıra taşan adlar
    birleştirilir ve komşu sandıkların satırları karışmaz. Dönüş: {çapa sırası: ad}."""
    if not capalar:
        return {}
    ust = min(c[0] for c in capalar) - 15
    ch = [c for c in pg.chars if c["x1"] <= x_son and c["top"] > ust]
    satirlar = []
    for c in sorted(ch, key=lambda c: c["top"]):
        if satirlar and abs(c["top"] - satirlar[-1][0]["top"]) < 2.5:
            satirlar[-1].append(c)
        else:
            satirlar.append([c])
    atama = {}
    for s in satirlar:
        orta = sum((c["top"] + c["bottom"]) / 2 for c in s) / len(s)
        i = min(range(len(capalar)), key=lambda j: abs((capalar[j][0] + capalar[j][1]) / 2 - orta))
        if abs((capalar[i][0] + capalar[i][1]) / 2 - orta) <= 12:
            atama.setdefault(i, []).append(s)
    return {i: metin_satirlari(v) for i, v in atama.items()}


def metin_satirlari(satirlar):
    satirlar = sorted(satirlar, key=lambda s: min(c["top"] for c in s))
    parca = []
    for s in satirlar:
        s = sorted(s, key=lambda c: c["x0"])
        t = s[0]["text"]
        for a, b in zip(s, s[1:]):
            t += (" " if b["x0"] - a["x1"] > 1.2 else "") + b["text"]
        parca.append(t.strip())
    return re.sub(r"\s+", " ", " ".join(parca)).strip()


def dosya_oku(yol):
    satirlar, genel, adaylar = [], None, None
    with pdfplumber.open(yol) as pdf:
        for pg in pdf.pages:
            b = basliklar(pg)
            if b:
                if adaylar is None:
                    adaylar = [ad for _, ad in b]
                elif [ad for _, ad in b] != adaylar:
                    raise ValueError(("sayfada farklı başlık", yol, pg.page_number))
            ws = pg.extract_words(x_tolerance=1.5)
            rows = {}
            for w in ws:
                k = next((t for t in rows if abs(t - w["top"]) < 2.5), w["top"])
                rows.setdefault(k, []).append(w)
            capalar, sandiklar = [], []
            for top in sorted(rows):
                toks = sorted(rows[top], key=lambda w: w["x0"])
                metin = " ".join(w["text"] for w in toks)
                alt = max(w["bottom"] for w in toks)
                if metin.startswith("GENEL TOPLAM "):
                    say = [w["text"] for w in toks if re.fullmatch(r"[\d.]+", w["text"])]
                    genel = [sayi(x) for x in say]
                    capalar.append((top, alt, None))
                    continue
                if toks[0]["text"] == "TOPLAM":  # ara toplam (ör. "TOPLAMALAR KÖYÜ" bir köy adıdır)
                    capalar.append((top, alt, None))
                    continue
                # sandık satırı: ad bölgesinin sağında 4 basamaklı sandık no (x ≈ 85-100), ardından sayılar
                say = [w for w in toks if re.fullmatch(r"[\d.]+", w["text"]) and w["x0"] > 78]
                if len(say) < 8 or not (78 < say[0]["x0"] < 102) or not re.fullmatch(r"\d{3,5}", say[0]["text"]):
                    continue
                vals = [sayi(w["text"]) for w in say]
                capalar.append((top, alt, len(sandiklar)))
                sandiklar.append({"sayfa": pg.page_number, "ad": "", "sandik_no": vals[0], "secmen": vals[1], "oy_kullanan": vals[2],
                                  "itirazsiz": vals[3], "itirazli": vals[4], "gecerli": vals[5], "gecersiz": vals[6], "oylar": vals[7:],
                                  "_x": say[0]["x0"]})
            if sandiklar:
                adlar = adlari_kur(pg, [(a, b) for a, b, _ in capalar], min(x["_x"] for x in sandiklar) - 1)
                for i, (_, _, j) in enumerate(capalar):
                    if j is not None:
                        sandiklar[j]["ad"] = adlar.get(i, "")
                for x in sandiklar:
                    del x["_x"]
                satirlar += sandiklar
    return adaylar, satirlar, genel


def guvenli_oku(f):
    try:
        return f, dosya_oku(f), None
    except Exception as e:  # dosya düzeyinde hata: raporla, devam et
        return f, None, repr(e)[:300]


def main():
    from concurrent.futures import ProcessPoolExecutor
    RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    tum, oylar, denetim = [], [], {}
    dosyalar = sorted(RAW.rglob("*.pdf"))
    with ProcessPoolExecutor(6) as ex:
        sonuclar = list(ex.map(guvenli_oku, dosyalar, chunksize=4))
    for i, (f, okunan, hata) in enumerate(sonuclar):
        il = f.parent.name
        m = re.fullmatch(r"(.+?)(\d*)(?:-(P|B)\d*)?", f.stem)
        ilce, parca, tur = m.group(1), m.group(2) or "0", m.group(3) or "T"
        if hata:
            denetim[str(f.relative_to(RAW))] = {"hata": hata}
            continue
        adaylar, satir, genel = okunan
        d = {"satir": len(satir), "aday": len(adaylar or [])}
        bad = [s["sandik_no"] for s in satir if len(s["oylar"]) != len(adaylar or [])]
        if bad:
            d["sutun_sayisi_uyusmayan_sandik"] = bad[:20]
        if genel:
            top = [len(satir)] + [sum(s[k] for s in satir) for k in ("secmen", "oy_kullanan", "itirazsiz", "itirazli", "gecerli", "gecersiz")]
            top += [sum(s["oylar"][j] for s in satir if len(s["oylar"]) > j) for j in range(len(adaylar or []))]
            g = genel[:len(top)]
            # GENEL TOPLAM'da boş aday sütunları 0 yazılır; dolu sütunlar sırayla eşleşir (bağımsızlar en sonda olabilir)
            g = g[:7] + [v for v in genel[7:] if v] if len([v for v in genel[7:] if v]) <= len(adaylar or []) else g
            if top[:7] != g[:7]:
                d["genel_toplam_farki_meta"] = [a - b for a, b in zip(top[:7], g[:7])]
            if [v for v in top[7:] if v] != [v for v in g[7:] if v]:
                d["genel_toplam_farki_aday"] = True
        denetim[str(f.relative_to(RAW))] = d
        for s in satir:
            key = {"il_klasor": il, "ilce_dosya": ilce, "parca": int(parca), "tur": tur, "sandik_no": s["sandik_no"]}
            tum.append({**key, **{k: v for k, v in s.items() if k != "oylar"}})
            for ad, v in zip(adaylar or [], s["oylar"]):
                oylar.append({**key, "aday": ad, "oy": v})
        if i % 50 == 0:
            print(f"{i}/{len(dosyalar)} {f.relative_to(RAW)}: {len(satir)} sandık, {len(adaylar or [])} aday", flush=True)
    pd.DataFrame(tum).to_parquet(OUT / "sandik.parquet", index=False)
    pd.DataFrame(oylar).to_parquet(OUT / "sandik_oy.parquet", index=False)
    (OUT / "dosya_denetim.json").write_text(json.dumps(denetim, ensure_ascii=False, indent=1), encoding="utf-8")
    sorunlu = {k: v for k, v in denetim.items() if set(v) - {"satir", "aday"}}
    print(f"dosya {len(dosyalar)} · sandık satırı {len(tum):,} · sorunlu dosya {len(sorunlu)}")
    for k, v in list(sorunlu.items())[:15]:
        print("  ", k, v)


if __name__ == "__main__":
    main()
