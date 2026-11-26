"""TÜİK "Milletvekili Genel Seçimleri 1923-2011" yayınının il tablolarını (Tablo 23: 1950-1977, Tablo 24: 1983-2011)
uzun biçimli tabloya çevirir.

Kaynak: data/raw/ysk_arsiv/mv/1923-2011-MVSecimleri-Tuik.pdf (YSK sunucusunda yayımlanan TÜİK yayını).
Yapı: il başına sayfa(lar); 8 seçim yılı sütunu; satırlar kayıtlı seçmen, oy kullanan, geçerli oy (1983+: gümrük ve
toplam geçerli), milletvekili sayısı; ardından her parti için A (alınan oy), B (oy oranı), C (milletvekili sayısı).
Boş hücre "-". Sayılar sağa hizalı, binlik ayırıcı boşluk → her parça, sağ kenarı en yakın yıl sütununa atanır.
1950, 1954, 1957 için A, partinin/bağımsızların adayları başına ORTALAMA oydur (yayının açıklaması, s. XV); geçerli
oy bu yıllarda yayımlanmamış.

Denetimler (ihlaller *.denetim.json'a; düzeltilmez):
  il-yıl: parti A toplamı = toplam geçerli (1983+) / geçerli (1961-1977) · parti C toplamı = milletvekili sayısı
  yıl: illerin toplamı = TÜRKİYE satırları
Kullanım: python -I -X utf8 scripts/parse_tuik_mv.py <pdf> <çıktı.csv.gz>
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

CID = {"(cid:248)": "İ", "(cid:247)": "ğ", "(cid:250)": "ş", "(cid:246)": "Ğ", "(cid:249)": "Ş", "(cid:251)": "ı"}
KALEM = [("Kayıtlı seçmen", "secmen"), ("Oy kullanan", "oy_kullanan"), ("Katılım", None),
         ("Gümrük kapıları", "gumruk"), ("Toplam geçerli", "toplam_gecerli"), ("Geçerli oy", "gecerli"),
         ("Milletvekili sayısı", "mv")]


NOTLAR = []


def fx(t):
    for k, v in CID.items():
        t = t.replace(k, v)
    return t


def deger(parcalar, ondalik=False):
    s = "".join(parcalar)
    if s in ("-", ""):
        return None
    if ondalik:
        return float(s.replace(",", "."))
    if re.fullmatch(r"\d+,0", s):  # bazı tamsayı hücreleri "1,0" biçiminde (Excel kalıntısı)
        s = s[:-2]
    assert re.fullmatch(r"\d+", s), parcalar
    return int(s)


def sayfa(pg):
    metin = fx(pg.extract_text() or "")
    m = re.search(r"^(2[34])\. .*?sonuçları(?: \(devam\))? (.+)$", metin, re.M)
    if not m or "A. Alınan oy sayısı" not in metin:  # içindekiler sayfası da aynı başlığı taşır
        return None
    tablo, il = int(m.group(1)), m.group(2).strip()
    ws = [dict(w, text=fx(w["text"])) for w in pg.extract_words(x_tolerance=1.0)]
    yt = {}
    for w in ws:
        if re.fullmatch(r"(19|20)\d\d", w["text"]) and w["top"] < 130:
            yt.setdefault(round(w["top"]), []).append(w)
    yillar = sorted(next((v for v in yt.values() if len(v) == 8), []), key=lambda w: w["x0"])
    assert len(yillar) == 8, (pg.page_number, [w["text"] for w in yillar])
    kol = [(int(w["text"]), w["x1"]) for w in yillar]
    ust = max(w["bottom"] for w in yillar)
    satir = {}
    for w in ws:
        if w["top"] <= ust + 1 or w["text"].startswith("TÜİK") or re.fullmatch(r"\d{1,3}", w["text"]) and w["top"] > pg.height - 40:
            continue
        k = next((t for t in satir if abs(t - w["top"]) < 2.5), w["top"])
        satir.setdefault(k, []).append(w)
    sol_sinir = min(x for _, x in kol) - 30  # değer sütunlarının solu
    out, ad_bekleyen, parti = [], [], None
    for top in sorted(satir):
        toks = sorted(satir[top], key=lambda w: w["x0"])
        if any(w["text"].startswith("TÜİK") or w["text"] in ("1923-2011", "Seçimleri,") for w in toks):  # sayfa altlığı
            continue
        if top > pg.height - 90 and all(re.fullmatch(r"\d{1,3}", w["text"]) for w in toks):  # sayfa numarası
            continue
        isaret = next((w for w in toks if w["text"] in ("A", "B", "C") and w["x1"] < sol_sinir), None)
        etiket = " ".join(w["text"] for w in toks if w["x1"] < (isaret["x0"] if isaret else sol_sinir)).strip()
        vals = [w for w in toks if w["x0"] >= sol_sinir - 25 and w is not isaret and w["x1"] > sol_sinir]
        if any(not re.fullmatch(r"[\d,.\-]+", w["text"]) for w in vals):  # dipnot satırı
            NOTLAR.append((pg.page_number, " ".join(w["text"] for w in toks)))
            continue
        hucre = {y: [] for y, _ in kol}
        for w in vals:
            y = min(kol, key=lambda c: abs(c[1] - w["x1"]) if c[1] >= w["x1"] - 2 else 1e9)
            assert y[1] >= w["x1"] - 2 and y[1] - w["x1"] < 30, (pg.page_number, w)
            hucre[y[0]].append(w["text"])
        if isaret is None:
            kalem = next((k for p, k in KALEM if etiket.startswith(p)), "yok")
            if kalem == "yok":
                if etiket and not vals:  # çok satırlı parti adı ya da "Siyasi parti ve bağımsızlar" başlığı
                    if not etiket.startswith("Siyasi parti"):
                        ad_bekleyen.append(etiket)
                    continue
                if not etiket and not vals:
                    continue
                raise ValueError((pg.page_number, etiket, [w["text"] for w in vals]))
            if kalem:
                for y, _ in kol:
                    out.append({"tablo": tablo, "il": il, "yil": y, "kalem": kalem, "parti": None, "deger": deger(hucre[y]),
                                "sayfa": pg.page_number})
            continue
        h = isaret["text"]
        if h == "A":
            parti = " ".join(ad_bekleyen + ([etiket] if etiket else [])).strip()
            ad_bekleyen = []
            assert parti, (pg.page_number, top)
        for y, _ in kol:
            out.append({"tablo": tablo, "il": il, "yil": y, "kalem": h, "parti": parti, "deger": deger(hucre[y], h == "B"),
                        "sayfa": pg.page_number})
    return out


def main():
    pdf_yol, out = sys.argv[1], Path(sys.argv[2])
    rows = []
    with pdfplumber.open(pdf_yol) as pdf:
        for pg in pdf.pages:
            r = sayfa(pg)
            if r:
                rows += r
    df = pd.DataFrame(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, compression="gzip")
    # ---- denetimler ----
    k = df[df.parti.isna()].pivot_table(index=["il", "yil"], columns="kalem", values="deger", aggfunc="first")
    p = df[df.parti.notna()].pivot_table(index=["il", "yil", "parti"], columns="kalem", values="deger", aggfunc="first")
    pa = p["A"].groupby(level=[0, 1]).sum(min_count=1)
    pc = p["C"].groupby(level=[0, 1]).sum(min_count=1).fillna(0)
    hedef = k["toplam_gecerli"].where(k.index.get_level_values(1) >= 1983, k["gecerli"])
    hata = {}
    fa = (pa - hedef).dropna()
    hata["parti_oy_toplami_ne_gecerli"] = {f"{i} {y}": int(v) for (i, y), v in fa[fa != 0].items()}
    fc = (pc - k["mv"]).dropna()
    hata["parti_mv_ne_il_mv"] = {f"{i} {y}": int(v) for (i, y), v in fc[fc != 0].items()}
    iller = k[k.index.get_level_values(0) != "TÜRKİYE"].groupby(level=1).sum(min_count=1)
    tr = k.loc["TÜRKİYE"]
    hata["iller_ne_turkiye"] = {f"{y} {c}": int(iller.loc[y, c] - tr.loc[y, c]) for y in tr.index for c in ("secmen", "oy_kullanan", "gecerli", "toplam_gecerli", "mv")
                                if c in tr and pd.notna(tr.loc[y, c]) and pd.notna(iller.loc[y, c]) and iller.loc[y, c] != tr.loc[y, c]}
    hata["dipnotlar"] = NOTLAR
    ozet = {"satir": len(df), "il": int(df.il.nunique()), "il_yil": int(len(k)),
            "hata_sayisi": {a: len(b) for a, b in hata.items()}}
    Path(str(out).replace(".csv.gz", ".denetim.json")).write_text(json.dumps({"ozet": ozet, "hata": hata}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ozet, ensure_ascii=False))
    print("iller:", sorted(df.il.unique()))


if __name__ == "__main__":
    main()
