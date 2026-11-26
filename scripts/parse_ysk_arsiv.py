"""YSK arşivindeki 1999/2004 mahalli idareler "Tumu" PDF'lerini satır/sütun tablosuna çevirir.

PDF'lerde sıfır oylu hücreler boş bırakıldığı için düz metin sırası partiyi belirlemez. Bu yüzden her sayı,
sayfadaki başlık konumlarına göre sütununa atanır (sayılar sağa hizalı; sütun = merkezi sayının sağ kenarından
küçük olan en sağdaki başlık). Satır düzeyi adın girintisinden çıkarılır:
  il adı  → "Seçim Çevresi:" ile aynı x · ilçe → "İlçe" başlığı x · belde/şehir/köy → "Belediye" başlığı x
  (İGM'de "Şehir"/"Köy" alt satırları ilçe girintisinin ~39 px sağında).
Her satırın altındaki yüzde ve üyelik/başkanlık sayısı satırları adsız olduğu için atlanır; il toplamı adsız olan
büyükşehir dosyasında sayfadaki ilk adsız tamsayı satırı il toplamıdır.

Kaynaktaki iki dizgi hatası için sınırlı geri dönüşler (1994 PDF'lerinde görüldü; her biri denetimle doğrulanır):
  · satırın sayıları bir sütun sağa kaymış basılmışsa (parti toplamı ≠ geçerli oy), sayılar bir sütun sola alınır ve
    yalnız parti toplamı o zaman geçerli oya EŞİTSE kabul edilir ("kaydirma" sütunu = 1)
  · ad, sayı satırının ±6 px içinde değil de altındaki yüzde satırına basılmışsa 18 px'e kadar en yakın boş ad alınır
  · belediye meclisi tablosunda adı hiç basılmamış belde satırı: 5. argüman olarak verilen başkanlık tablosunda
    (aynı il, ilçe, sandık ve seçmen sayısı) TEK eşleşme varsa ad oradan alınır ("ad_kaynagi" = baskanlik_tablosu)

Kullanım: python -I -X utf8 scripts/parse_ysk_arsiv.py <pdf> <out.csv.gz> <tur: 2|3|4|6> [başkanlık.csv.gz]
Denetimler (ihlal varsa ayrıca *.denetim.json yazar, sessizce düzeltmez):
  satır: parti oyları toplamı == geçerli oy · İGM: şehir+köy == ilçe · ilçeler (+beldeler) == il · iller == Türkiye
"""
import gzip
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

META = {"sandik": r"^Sandık", "secmen": r"^Kayıtlı", "oy_kullanan": r"^Oy kullanan", "gecerli": r"^Ge[cç]erli",
        "_sayi": r"^(Başkanlık|Üyelik)"}
ATLA = {"sayısı", "ve", "oranı", "(%)", "İlçe", "Belediye"}


def sayi(t):
    t = t.strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})*", t):
        return int(t.replace(".", ""))
    if re.fullmatch(r"\d+,0|\d{1,3}(\.\d{3})+,0", t):  # bazı satırlar "33301,0" / "6.847,0" biçiminde
        return int(t[:-2].replace(".", ""))
    if re.fullmatch(r"\d+", t):
        return int(t)
    raise ValueError(t)


def grupla(ws, bosluk):
    out = []
    for w in sorted(ws, key=lambda w: w["x0"]):
        if out and w["x0"] - out[-1]["x1"] <= bosluk:
            out[-1] = {**out[-1], "text": out[-1]["text"] + " " + w["text"], "x1": w["x1"]}
        else:
            out.append(dict(w))
    return out


def sayfa_coz(pg, tur, onceki, ad_ref=None):
    ws = pg.extract_words(x_tolerance=1.5, keep_blank_chars=False)
    sc = [w for w in ws if w["text"] == "Seçim" and any(v["text"] == "Çevresi:" and abs(v["top"] - w["top"]) < 2 for v in ws)]
    if not sc:
        return [], onceki, None
    sc = sc[0]
    il_ad = " ".join(w["text"] for w in sorted(ws, key=lambda w: w["x0"]) if abs(w["top"] - sc["top"]) < 2 and w["x0"] > sc["x0"] + 40)
    sayisi = [w for w in ws if w["text"] == "sayısı" and w["top"] > sc["top"]]
    alt = min(w["top"] for w in sayisi)
    bas = [w for w in ws if sc["top"] + 5 < w["top"] < alt - 1 and w["text"] not in ATLA]
    x_ilce = next((w["x0"] for w in ws if w["text"] == "İlçe" and sc["top"] < w["top"] < alt), None)
    x_bel = next((w["x0"] for w in ws if w["text"] == "Belediye" and sc["top"] < w["top"] < alt), None)
    gruplar = grupla(bas, 4)
    kol = []
    for g in gruplar:
        ad = next((k for k, rx in META.items() if re.match(rx, g["text"])), None)
        if ad is None:
            ad = re.sub(r"\s+", " ", g["text"]).replace("PART İSİ", "PARTİSİ").strip()
        kol.append((ad, (g["x0"] + g["x1"]) / 2))
    kol.sort(key=lambda k: k[1])
    meta_x0 = min(g["x0"] for g in gruplar)
    # veri satırları
    veri = [w for w in ws if w["top"] > alt + 3 and not w["text"].startswith("Not.")]
    not_top = min([w["top"] for w in ws if w["text"] == "Not."] + [1e9])
    veri = [w for w in veri if w["top"] < not_top - 1]
    adlar = [w for w in veri if w["x1"] < meta_x0 - 2]
    sayilar = [w for w in veri if w["x0"] >= meta_x0 - 30 and w not in adlar]
    satirlar = {}
    for w in sorted(sayilar, key=lambda w: w["top"]):
        k = next((t for t in satirlar if abs(t - w["top"]) < 2.5), w["top"])
        satirlar.setdefault(k, []).append(w)
    ad_satir = {}
    for w in sorted(adlar, key=lambda w: w["top"]):
        k = next((t for t in ad_satir if abs(t - w["top"]) < 2.5), w["top"])
        ad_satir.setdefault(k, []).append(w)
    kullanilan = set()
    out = []
    ctx = dict(onceki)
    if ctx.get("il") != il_ad:
        ctx = {"il": il_ad}
    ilk_adsiz = True
    partiler_sayfa = [k[0] for k in kol if k[0] not in META]

    def ata(toks, kayma):
        hucre = {}
        for w in toks:
            sol = [i for i, k in enumerate(kol) if k[1] < w["x1"] - 1]
            if not sol or sol[-1] - kayma < 0:
                raise ValueError(("sütun yok", il_ad, w))
            hucre.setdefault(kol[sol[-1] - kayma][0], []).append(w["text"])
        return hucre

    def tutarli(h):
        try:
            g = sayi("".join(h["gecerli"])) if "gecerli" in h else None
            return g is not None and sum(sayi("".join(h[c])) for c in partiler_sayfa if c in h) == g
        except ValueError:
            return False
    sayi_satirlari = sorted(t for t in satirlar if "secmen" in ata(sorted(satirlar[t], key=lambda w: w["x0"]), 0))
    for top in sorted(satirlar):
        toks = sorted(satirlar[top], key=lambda w: w["x0"])
        hucre = ata(toks, 0)
        if "secmen" not in hucre:
            continue  # yüzde ya da üyelik/başkanlık sayısı satırı (seçmen sütunu boş)
        kaydirma = 0
        if not tutarli(hucre) and "sandik" not in hucre:
            h2 = ata(toks, 1)
            if tutarli(h2):
                hucre, kaydirma = h2, 1
        # adı ±6 px içinde en yakın ad satırı; yoksa 18 px'e kadar (ad yüzde satırına basılmış), başka sayı satırına daha yakın değilse
        aday = [t for t in ad_satir if abs(t - top) <= 6 and t not in kullanilan]
        if not aday:
            aday = [t for t in ad_satir if abs(t - top) <= 18 and t not in kullanilan
                    and min(sayi_satirlari, key=lambda s: abs(s - t)) == top]
        ad, ax = None, None
        if aday:
            t = min(aday, key=lambda t: abs(t - top))
            kullanilan.add(t)
            aw = sorted(ad_satir[t], key=lambda w: w["x0"])
            ad, ax = " ".join(w["text"] for w in aw), aw[0]["x0"]
        ad_kaynagi = None
        if ad is None and tur == 3 and ad_ref is not None and ctx.get("ilce"):
            r = ad_ref[(ad_ref.il_cevre == il_ad) & (ad_ref.ilce == ctx["ilce"]) & (ad_ref.duzey == "belde")
                       & (ad_ref.sandik == sayi("".join(hucre.get("sandik", ["-1"])))) & (ad_ref.secmen == sayi("".join(hucre["secmen"])))]
            if len(r) == 1:
                ad, ax, ad_kaynagi = r.ad.iloc[0], x_bel, "baskanlik_tablosu"
        if ad is None:
            # büyükşehir dosyasında il toplamı adsızdır: sayfanın ilk sayı satırı
            if tur == 6 and ilk_adsiz:
                duzey = "il"
            else:
                raise ValueError(("adsız sayı satırı", il_ad, pg.page_number, [w["text"] for w in toks][:6]))
        else:
            if ad == "Türkiye":
                duzey = "turkiye"
            elif tur == 6:  # büyükşehir: belediye adları il girintisinde, il toplamı adsız
                duzey = "belediye"
            elif abs(ax - sc["x0"]) < 6:
                duzey = "il"
            elif x_ilce is not None and abs(ax - x_ilce) < 6:
                duzey = "ilce"
            elif ad in ("Şehir", "Köy") and tur == 4:
                duzey = "sehir_koy"
            elif x_bel is not None and abs(ax - x_bel) < 6:
                duzey = "belde"
            else:
                raise ValueError(("girinti", il_ad, ad, ax, sc["x0"], x_ilce, x_bel))
        ilk_adsiz = False
        rec = {}
        for c, v in hucre.items():
            if c == "_sayi":
                raise ValueError(("başkanlık/üyelik sütununda değer", il_ad, ad, v))
            if len(v) > 1:
                v = ["".join(v)]
            rec[c] = sayi(v[0])
        if duzey == "turkiye":
            ctx = {"il": il_ad, "ust": "turkiye"}
        elif duzey == "il":
            ctx = {"il": il_ad, "ust": "il"}
        elif duzey == "ilce":
            ctx = {"il": il_ad, "ilce": ad, "ust": "ilce"}
        if duzey == "sehir_koy":
            alt_ad = ad
            duzey = {"turkiye": "turkiye", "il": "il", "ilce": "ilce"}[ctx["ust"]] + "_" + ("sehir" if ad == "Şehir" else "koy")
        out.append({"il_cevre": il_ad, "duzey": duzey,
                    "ilce": ctx.get("ilce") if duzey in ("ilce", "ilce_sehir", "ilce_koy", "belde") else None,
                    "ad": ad, "sayfa": pg.page_number, "kaydirma": kaydirma, "ad_kaynagi": ad_kaynagi, **rec})
    return out, ctx, partiler_sayfa


def main():
    pdf_yol, out_yol, tur = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
    ad_ref = pd.read_csv(sys.argv[4]) if len(sys.argv) > 4 else None
    rows, ctx, parti_sirasi = [], {}, None
    with pdfplumber.open(pdf_yol) as pdf:
        for pg in pdf.pages:
            r, ctx, ps = sayfa_coz(pg, tur, ctx, ad_ref)
            if ps is None:
                continue
            if parti_sirasi is None:
                parti_sirasi = ps
            elif ps != parti_sirasi:
                # bazı sayfalarda başlık glifleri eksik çıkıyor ("İLLET PARTİ"); sıra ve alt dize uyuyorsa ilk sayfanın adı
                def uyar(a, b):
                    a, b = a.replace(" ", ""), b.replace(" ", "")
                    return a in b or b in a
                if len(ps) != len(parti_sirasi) or not all(uyar(a, b) for a, b in zip(ps, parti_sirasi)):
                    raise ValueError(("parti başlığı sayfada farklı", pg.page_number, ps))
                ad_map = dict(zip(ps, parti_sirasi))
                r = [{ad_map.get(k, k): v for k, v in x.items()} for x in r]
            rows += r
    df = pd.DataFrame(rows)
    for p in parti_sirasi:
        if p not in df:
            df[p] = 0
    df[parti_sirasi] = df[parti_sirasi].fillna(0).astype("int64")
    for c in ("sandik", "secmen", "oy_kullanan", "gecerli"):
        df[c] = df[c].astype("Int64")
    df = df[["il_cevre", "duzey", "ilce", "ad", "sayfa", "kaydirma", "ad_kaynagi", "sandik", "secmen", "oy_kullanan", "gecerli", *parti_sirasi]]
    hata = {}
    fark = df[parti_sirasi].sum(axis=1) - df.gecerli
    hata["satir_parti_toplami"] = df.loc[fark != 0, ["il_cevre", "duzey", "ilce", "ad", "sayfa"]].assign(fark=fark[fark != 0]).to_dict("records")
    sut = ["sandik", "secmen", "oy_kullanan", "gecerli", *parti_sirasi]

    def karsilastir(ad, a, b):
        d = (a[sut].fillna(0).astype("int64") - b[sut].fillna(0).astype("int64"))
        d = d.loc[:, (d != 0).any()] if len(d) else d
        if len(d.columns):
            hata[ad] = {str(k): {c: int(v) for c, v in r.items() if v} for k, r in d.iterrows() if (r != 0).any()}

    iller = df[df.duzey == "il"].set_index("il_cevre")
    if tur == 4:
        ic = df[df.duzey == "ilce"].set_index(["il_cevre", "ilce"])
        sk = df[df.duzey.isin(["ilce_sehir", "ilce_koy"])].groupby(["il_cevre", "ilce"])[sut].sum()
        karsilastir("ilce_eq_sehir_koy", ic[sut], sk.reindex(ic.index))
        karsilastir("il_eq_ilceler", iller[sut], ic.groupby(level=0)[sut].sum().reindex(iller.index))
    elif tur in (2, 3):
        alt = df[df.duzey.isin(["ilce", "belde"])].groupby("il_cevre")[sut].sum()
        karsilastir("il_eq_belediyeler", iller[sut], alt.reindex(iller.index))
    elif tur == 6:
        alt = df[df.duzey == "belediye"].groupby("il_cevre")[sut].sum()
        karsilastir("il_eq_belediyeler", iller[sut], alt.reindex(iller.index))
    tr = df[df.duzey == "turkiye"]
    if len(tr):
        karsilastir("turkiye_eq_iller", tr.iloc[[0]][sut].reset_index(drop=True), iller[sut].sum().to_frame().T)
    out_yol.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_yol, index=False, compression="gzip")
    ozet = {"pdf": pdf_yol, "tur": tur, "satir": len(df), "duzey": df.duzey.value_counts().to_dict(),
            "il": int((df.duzey == "il").sum()), "partiler": parti_sirasi,
            "hata_sayisi": {k: len(v) for k, v in hata.items() if v}, "kaydirma_duzeltilen": int(df.kaydirma.sum()),
            "ad_baskanlik_tablosundan": df.loc[df.ad_kaynagi.notna(), ["il_cevre", "ilce", "ad"]].to_dict("records")}
    Path(str(out_yol).replace(".csv.gz", ".denetim.json")).write_text(
        json.dumps({"ozet": ozet, "hata": {k: v for k, v in hata.items() if v}}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == "__main__":
    main()
