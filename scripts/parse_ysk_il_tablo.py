"""YSK arşivindeki "Kesin Seçim Sonuçları" il tablolarını (1984, 1989, 1994 mahalli idareler; il başına bir satır)
satır/sütun tablosuna çevirir.

Biçim: dört meta sütun (sandık, seçmen, oy kullanan, geçerli oy; bu sırayla) ve parti adları; her il bir satır. Sıfır
oylu hücreler "-" ya da boş. Sütun merkezleri sayıların kendisinden kümelenir (sayılar başlık altında ortalı); küme sayısı
4 + parti sayısı değilse durur. Parti adları başlıktan soldan sağa okunur (çok satırlı adlar x örtüşmesiyle birleşir).
Denetimler (sessizce düzeltmez; *.denetim.json): satır parti toplamı == geçerli oy, il sayısı, Türkiye satırı varsa
iller toplamı == Türkiye.

Kullanım: python -I -X utf8 scripts/parse_ysk_il_tablo.py <pdf> <out.csv.gz>
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

META_SOZ = {"SANDIK", "SAYISI", "SEÇMEN", "OY", "KULLANAN", "GEÇERLI", "GEÇERLİ", "TOPLAMI", "İL", "ADI"}
UST_SOZ = {"SEÇİME", "KATILAN", "SİYASİ", "PARTİLERİN", "VE", "BAĞIMSIZLARIN", "ALDIĞI"}


def sayi(t):
    t = t.strip()
    if t in ("-", "–"):
        return 0
    if re.fullmatch(r"\d{1,3}(\.\d{3})*", t):
        return int(t.replace(".", ""))
    if re.fullmatch(r"\d{1,3}(\.\d{3})*,0", t):
        return int(t[:-2].replace(".", ""))
    if re.fullmatch(r"\d+", t):
        return int(t)
    raise ValueError(t)


def sayfa(pg):
    ws = pg.extract_words(x_tolerance=1.5)
    # il adıyla bitişik basılmış sandık sayısı ("AFYONKARAHİSAR546"): ayrılır, sayı sandık sütununa zorlanır
    ayrik = []
    for w in ws:
        m = re.fullmatch(r"([^\d.,]+?)(\d[\d.]*)", w["text"])
        if m and w["x0"] < 150:
            ayrik += [dict(w, text=m.group(1)), dict(w, text=m.group(2), zorla="sandik")]
        else:
            ayrik.append(w)
    ws = ayrik
    sayisal = lambda w: re.fullmatch(r"[\d.,]+|-|–", w["text"]) is not None
    satirlar = {}
    for w in sorted(ws, key=lambda w: w["top"]):
        k = next((t for t in satirlar if abs(t - w["top"]) < 2.5), w["top"])
        satirlar.setdefault(k, []).append(w)
    # veri satırı: solda harfli ad + en az 4 sayı
    veri = {t: s for t, s in satirlar.items() if sum(map(sayisal, s)) >= 4 and any(not sayisal(w) for w in s)}
    if not veri:
        return None, []
    veri_ust = min(veri)
    # parti adları: "SEÇİME KATILAN …" satırının altı, ilk veri satırının üstü; meta sözcükler hariç; x örtüşenler birleşir
    ust = max((w["top"] for w in ws if w["text"] in ("KATILAN", "SİYASİ") and w["top"] < veri_ust), default=0)
    adlar = sorted([w for w in ws if ust + 2 < w["top"] < veri_ust - 3 and not sayisal(w)
                    and w["text"] not in META_SOZ and w["text"] not in UST_SOZ], key=lambda w: w["top"])
    parti = []
    for w in adlar:
        m = next((c for c in parti if w["x0"] < c["x1"] and w["x1"] > c["x0"]), None)
        if m:
            m["ad"].append(w["text"]); m["x0"] = min(m["x0"], w["x0"]); m["x1"] = max(m["x1"], w["x1"])
        else:
            parti.append({"ad": [w["text"]], "x0": w["x0"], "x1": w["x1"]})
    partiler = [" ".join(c["ad"]) for c in sorted(parti, key=lambda c: c["x0"])]
    # sütun merkezleri sayıların kendisinden: merkezler sıralanır, 9 px'ten büyük boşlukta yeni sütun
    ad_x1 = {t: max((w["x1"] for w in s if not sayisal(w)), default=0) for t, s in veri.items()}
    merk = sorted((w["x0"] + w["x1"]) / 2 for t, s in veri.items() for w in s if sayisal(w) and w["x0"] > ad_x1[t])
    kume = [[merk[0]]]
    for m in merk[1:]:
        if m - kume[-1][-1] <= 9:
            kume[-1].append(m)
        else:
            kume.append([m])
    merkez = [sum(k) / len(k) for k in kume]
    isimler = ["sandik", "secmen", "oy_kullanan", "gecerli", *partiler]
    if len(merkez) < len(isimler) and len(merkez) >= 4:
        # sayfada bir partinin hiç oyu yoksa sütunu boştur: parti kümeleri başlıktaki ad merkezine en yakın partiye
        pm = {" ".join(c["ad"]): (c["x0"] + c["x1"]) / 2 for c in parti}
        eslesen = [min(partiler, key=lambda a: abs(pm[a] - x)) for x in merkez[4:]]
        if len(set(eslesen)) != len(eslesen) or any(abs(pm[a] - x) > 15 for a, x in zip(eslesen, merkez[4:])):
            raise ValueError(("boş sütun eşleşmedi", pg.page_number, eslesen, [round(x) for x in merkez]))
        isimler = ["sandik", "secmen", "oy_kullanan", "gecerli", *eslesen]
    if len(merkez) != len(isimler):
        raise ValueError(("sütun sayısı tutmuyor", pg.page_number, len(merkez), isimler, [round(x) for x in merkez]))
    out = []
    for t in sorted(veri):
        s = sorted(veri[t], key=lambda w: w["x0"])
        ad = " ".join(w["text"] for w in s if not sayisal(w))
        rec = {"il": ad}
        for w in s:
            if w.get("zorla"):
                rec[w["zorla"]] = sayi(w["text"])
                continue
            if not sayisal(w) or w["x0"] <= ad_x1[t]:
                continue
            i = min(range(len(merkez)), key=lambda i: abs(merkez[i] - (w["x0"] + w["x1"]) / 2))
            if isimler[i] in rec:
                raise ValueError(("iki sayı bir sütunda", pg.page_number, ad, isimler[i], w["text"]))
            rec[isimler[i]] = sayi(w["text"])
        out.append(rec)
    return partiler, out


def main():
    pdf_yol, out_yol = sys.argv[1], Path(sys.argv[2])
    rows, partiler = [], None
    with pdfplumber.open(pdf_yol) as pdf:
        baslik = (pdf.pages[0].extract_text() or "").splitlines()[0].strip()
        for pg in pdf.pages:
            ps, r = sayfa(pg)
            if ps is None:
                continue
            if partiler is None:
                partiler = ps
            elif ps != partiler:
                raise ValueError(("parti başlığı sayfada farklı", pg.page_number, ps, partiler))
            rows += r
    df = pd.DataFrame(rows)
    for p in partiler:
        if p not in df:
            df[p] = 0
    df[partiler] = df[partiler].fillna(0).astype("int64")
    df = df[["il", "sandik", "secmen", "oy_kullanan", "gecerli", *partiler]]
    tr = df[df.il.str.contains("TOPLAM|TÜRKİYE", regex=True)]
    iller = df[~df.index.isin(tr.index)]
    fark = iller[partiler].sum(axis=1) - iller.gecerli
    hata = {"satir_parti_toplami": iller.loc[fark != 0, ["il"]].assign(fark=fark[fark != 0]).to_dict("records")}
    if len(tr):
        sut = ["sandik", "secmen", "oy_kullanan", "gecerli", *partiler]
        d = tr.iloc[0][sut] - iller[sut].sum()
        hata["turkiye_eq_iller"] = {k: int(v) for k, v in d.items() if v}
    out_yol.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_yol, index=False, compression="gzip")
    ozet = {"pdf": pdf_yol, "baslik": baslik, "il": len(iller), "turkiye_satiri": len(tr) > 0, "partiler": partiler,
            "hata_sayisi": {k: len(v) for k, v in hata.items() if v}}
    Path(str(out_yol).replace(".csv.gz", ".denetim.json")).write_text(
        json.dumps({"ozet": ozet, "hata": {k: v for k, v in hata.items() if v}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == "__main__":
    main()
