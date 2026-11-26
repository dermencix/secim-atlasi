"""Yerel seçim sonuçlarını Türkiye geneli harita için il → ilçe → mahalle yapısına dönüştürür (2024, 2019 …).

Kullanım:
    python scripts/build_national_results.py                                  # 2024
    python scripts/build_national_results.py --yil 2019 --staging %USERPROFILE%/secim-data/staging/ysk_2019 \
        --yenileme-staging %USERPROFILE%/secim-data/staging/ysk_2019_ist_yenileme --yenileme-aday 2019ist

Çıktı: SECIM_DATA/sonuc/{yil}/ (varsayılan %USERPROFILE%/secim-data; OneDrive dışında), her dosyanın .gz kopyasıyla
    iller.json   — 81 il "ana yarış" sonuçları (+ BB aday adları), Türkiye toplamları. Açılışta yüklenen tek dosya.
    ilceler.json — 973 ilçe: ana yarış, ilçe (merkez) belediye başkanlığı/meclisi; kazanan aday adı, belde sayısı.
                   Aday listeleri ve belde ayrıntıları burada YOK (il dosyalarında) → küçük kalır.
    il{NN}.json  — mahalle/köy birimleri, aday adları (çevre başına), belde belediyeleri, sınır bilgisi.

Gösterim kuralı (kullanıcı onayı, 17.10.2026): ana yarış = BB illerinde Büyükşehir Belediye Başkanlığı (6), diğer
illerde İl Genel Meclisi (4); belediye başkanlığı (2) ve meclisi (3) ilçe ve mahalle düzeyinde; ilçe düzeyinde ilçe
(merkez) belediyesi, beldeler ayrı. 2019'da İstanbul BB için 23 Haziran 2019 yenileme seçimi kullanılır (31 Mart
sonucu YSK kararıyla iptal edildi).
Bütün değerler sandık toplamıdır; her toplam YSK'nın kendi belediye/ilçe toplamıyla karşılaştırılır (assert).
Sınırlar 2024 muhtarlık kimliğine bağlıdır; başka yıllarda aynı muhtarlik_ID aynı sınıra çizilir.
"""
import argparse
import gzip
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_prototype import aday_sozlugu, ilce_key, parti_takma_adlari  # noqa: E402
from match_mahalle import norm, tr_upper  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TUR_AD = {6: "Büyükşehir Belediye Başkanlığı", 4: "İl Genel Meclisi", 2: "Belediye Başkanlığı", 3: "Belediye Meclisi"}
SAYI = ["secmen_SAYISI", "oy_KULLANAN_SECMEN_SAYISI", "gecerli_OY_TOPLAMI", "gecersiz_OY_TOPLAMI"]
SECIM_AD = {2024: "31 Mart 2024 Mahalli İdareler Genel Seçimi", 2019: "31 Mart 2019 Mahalli İdareler Genel Seçimi"}


# Cezaevi sandıklarının seçmeni il/ilçe/Türkiye seçmenine katılır mı? YSK yöntemi 2014'te değişmiş; her seçimde ilanla
# doğrulanan tanım kullanılır (YSK 2009–2019 ve 2020–2024 istatistik kitapları, kesin sonuç ilanları; docs/national-results.md):
#   dahil: 2010 halkoylaması (kitap s. 54), 2011 milletvekili (2011/1070 kararı s. 2: "Cezaevi Dahil"), 2014 yerel (BB, kitap s. 292)
#   hariç: 2014 CB ve sonrası — 2015 (iki seçim), 2017, 2018, 2019 yerel ve İstanbul yenilemesi, 2023 (üç oylama), 2024 yerel
#   2009 yerel de dahil: TÜİK 13.3_2 tablosu (YSK ilanından) İGM seçmeni 48.049.446; açık veri dahil 48.049.250 (5 sandık eksik)
# Oylar (oy kullanan, geçerli) her durumda dahildir. Yalnız cezaevi sandıklarından oluşan birim kendi seçmeniyle.
CEZAEVI_SECMEN_DAHIL = False


def birim(df, votes):
    cz = df.cezaevi_ID != 0
    secmen = df.secmen_SAYISI.sum() if CEZAEVI_SECMEN_DAHIL or cz.all() else df.secmen_SAYISI[~cz].sum()
    return {"secmen": int(secmen), "oy_kullanan": int(df.oy_KULLANAN_SECMEN_SAYISI.sum()),
            "gecerli": int(df.gecerli_OY_TOPLAMI.sum()), "gecersiz": int(df.gecersiz_OY_TOPLAMI.sum()),
            "sandik": int(df.sandik_ID.nunique()), "fazla_oy_sandik": int((df.oy_KULLANAN_SECMEN_SAYISI > df.secmen_SAYISI).sum()),
            "oylar": [[a, int(o)] for a, o in votes.sort_values(ascending=False).items() if o > 0]}


# Açık veride sonucu olmayan yenilenen yarışlar. 2009: YSK Açık Veri'de 7 Haziran 2009 yenilemesi yok; yenilenen belediyelerin
# o yarışı veride hiç yer almıyor (ne iptal edilen 29 Mart sonucu ne yenileme). Hangi yarışın eksik olduğu veriden çıkar
# (meclisi/İGM'si olan ama başkanlığı olmayan birim); "yenileme yüzünden" olduğu basın listesiyle eşleşenlere yazılır.
# Basın listesi (YSK'ya dayanarak): NTV "Yenileme seçimleri sonuçları" ve Cumhuriyet "Yenilenen seçim sonuçları", 7–8 Haziran 2009;
# iki kaynak birleştirildi (biri ilçe, öteki belde adı veriyordu). Sayılar resmî olmadığı için kullanılmaz.
YENILEME_SONUCSUZ = {2009: {"tarih": "7 Haziran 2009", "iptal_tarih": "29 Mart 2009", "yerler": {
    ("SAKARYA", "AKYAZI"), ("ISPARTA", "ŞARKİKARAAĞAÇ"), ("ÇORUM", "MECİTÖZÜ"), ("ELAZIĞ", "AĞIN"), ("AYDIN", "KOÇARLI"),
    ("YOZGAT", "KADIŞEHRİ"), ("ŞANLIURFA", "BİRECİK - AYRAN"), ("MARDİN", "NUSAYBİN - GİRMELİ"), ("KÜTAHYA", "GEDİZ - FIRDAN"),
    ("GİRESUN", "GİRESUN MERKEZ - DUROĞLU"), ("ADIYAMAN", "BESNİ - ÇAKIRHÜYÜK"), ("SAKARYA", "KARASU - KURUDERE"),
    ("GÜMÜŞHANE", "GÜMÜŞHANE MERKEZ - TEKKE"), ("AFYONKARAHİSAR", "BOLVADİN - ÖZBURUN"), ("ORDU", "FATSA - ASLANCAMİ"),
    ("KONYA", "AKŞEHİR - ENGİLİ"), ("KIRŞEHİR", "ÇİÇEKDAĞI - KÖSELİ"), ("ADANA", "YUMURTALIK - KALDIRIM"), ("NİĞDE", "BOR - KIZILCA"),
    ("GAZİANTEP", "NİZİP - SALKIM"), ("TRABZON", "TRABZON MERKEZ - GÜRBULAK"), ("MUĞLA", "FETHİYE - SEKİ"),
    ("KAYSERİ", "TOMARZA - DADALOĞLU"), ("AKSARAY", "AKSARAY MERKEZ - SULTANHANI"), ("AYDIN", "SÖKE - BAĞARASI"),
    ("YOZGAT", "SORGUN - GÜLŞEHRİ")}}}


def yen_ozet(y):
    """Yenilenen yarış: tarih + iptal edilen sonucun özeti (arşiv; toplamlara girmez)."""
    i = y["iptal"]
    return {"tarih": y["tarih"], "iptal_tarih": y["iptal_tarih"],
            "iptal": {k: i[k] for k in ("secmen", "oy_kullanan", "gecerli", "sandik")} | {"oylar": i["oylar"][:6]}}


def oy_ser(lo_sub):
    return lo_sub.groupby("ad")["oy"].sum()


def adaylar_esle(adaylar, t, ik, adlar):
    kaynak = {tr_upper(k): v for k, v in adaylar.get((t, ik), {}).items()}
    out = {n: kaynak[tr_upper(n)] for n in adlar if tr_upper(n) in kaynak}
    return out, [n for n in adlar if tr_upper(n) not in kaynak]


def yaz(path, obj):
    b = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")  # NaN → hata
    path.write_bytes(b)
    gz = gzip.compress(b, 9, mtime=0)
    (path.parent / (path.name + ".gz")).write_bytes(gz)
    return len(b), len(gz)


def yukle(staging):
    s = pd.read_parquet(staging / "sandik.parquet",
                        columns=["secim_TURU", "il_ID", "il_ADI", "ilce_ID", "ilce_ADI", "belde_ID", "muhtarlik_ID",
                                 "muhtarlik_ADI", "sandik_ID", "cezaevi_ID", "_cevre_id"] + SAYI)
    lo = pd.read_parquet(staging / "sandik_oy.parquet", columns=["secim_TURU", "sandik_ID", "ad", "oy", "baslikta_var", "column_NAME"])
    # Başlıkta adı olmayan sütundaki oylar atılmaz (ör. 2014 Kadıköy: bagimsiz1 sütununda 91 oy, başlıkta ad yok);
    # aday tahmin edilmez, "Adı YSK'da yok (bağımsız 1)" etiketiyle tutulur → aday toplamı = geçerli oy korunur
    adsiz = ~lo.baslikta_var & (lo.oy != 0)
    sutun = lo.loc[adsiz, "column_NAME"].map(
        lambda c: c.replace("_ALDIGI_OY", "").replace("bagimsiz", "bağımsız ").replace("parti", "parti ").replace("ittifak", "ittifak "))
    lo.loc[adsiz, "ad"] = "Adı YSK'da yok (" + sutun + ")"
    lo = lo[lo.baslikta_var | adsiz].drop(columns="baslikta_var")
    agg = pd.read_parquet(staging / "belediye_agg.parquet")
    # Belediye yarışlarında (2, 3) belde kimliği, sandığın sayıldığı seçim çevresinden alınır. Nadiren satırdaki belde_ID
    # çevreyle çelişir (ör. 2009 Alanya meclisi: Alanya merkez çevresinden gelen sandıklarda belde_ID = Mahmutlar);
    # YSK'nın kendi belediye toplamı çevreye göredir. Çevresi bilinmeyen ek tarama satırları (-1) olduğu gibi kalır.
    cv = pd.read_parquet(staging / "ilce_cevre.parquet", columns=["secim_turu", "secim_CEVRESI_ID", "belde_ID"])
    cv = cv[cv.secim_turu.isin([2, 3])].drop_duplicates(["secim_turu", "secim_CEVRESI_ID"])
    cmap = {(t, c): b for t, c, b in zip(cv.secim_turu, cv.secim_CEVRESI_ID, cv.belde_ID)}
    yeni = [cmap.get((t, c), b) if t in (2, 3) else b for t, c, b in zip(s.secim_TURU, s._cevre_id, s.belde_ID)]
    degisen = int((pd.Series(yeni, index=s.index) != s.belde_ID).sum())
    if degisen:
        print(f"  belde kimliği çevreye göre düzeltilen sandık-satırı: {degisen}")
    s["belde_ID"] = yeni
    return s, lo, agg


def ad_eslestir(s, yil):
    """Bu yılın 2024'te bulunmayan muhtarlık kimliklerini, AYNI İLÇEDE 2024'te yeni kimlikle görülen birimlere adla bağlar.

    Tipik durum: 2012 büyükşehir yasasıyla köyün mahalleye dönüşmesi ("X KÖYÜ" → "X MAH.", yeni kimlik).
    Kurallar: normalize ad (tür eki ve boşluk atılmış; belde öneki atılmış ikinci anahtar) her iki tarafta ilçe içinde
    TEKİL olmalı; 2024 birimi bu yılın verisinde kimliğiyle bulunmamalı. Belirsizse eşleştirme yapılmaz.
    Dönüş: {bu_yıl_id: 2024_id}
    """
    if yil == 2024:
        return {}
    def key(n):
        return norm(n)[0].replace(" ", "") if isinstance(n, str) else ""
    def uni(d):
        d = d[d.cezaevi_ID == 0].drop_duplicates("muhtarlik_ID")
        return d[["muhtarlik_ID", "muhtarlik_ADI", "ilce_ID", "il_ID"]].set_index("muhtarlik_ID")
    a = uni(pd.read_parquet(ROOT / "data/staging/ysk_2024/sandik.parquet",
                            columns=["muhtarlik_ID", "muhtarlik_ADI", "ilce_ID", "il_ID", "cezaevi_ID"]))
    b = uni(s)
    bx, ax = b[~b.index.isin(a.index)].copy(), a[~a.index.isin(b.index)].copy()
    bx["k"] = bx.muhtarlik_ADI.map(key)
    bx["k2"] = [key(n.split("-", 1)[1]) if isinstance(n, str) and "-" in n else "" for n in bx.muhtarlik_ADI]
    ax["k"] = ax.muhtarlik_ADI.map(key)
    a_ix = {k: g.index.tolist() for k, g in ax.groupby(["ilce_ID", "k"])}
    b_cnt = pd.concat([bx[["ilce_ID", "k"]], bx[["ilce_ID", "k2"]].rename(columns={"k2": "k"})]).value_counts()
    out, kullanilan = {}, set()
    for mid, r in bx.iterrows():
        for k in (r.k, r.k2):
            if not k:
                continue
            hedef = a_ix.get((r.ilce_ID, k), [])
            if len(hedef) == 1 and b_cnt.get((r.ilce_ID, k), 0) == 1 and hedef[0] not in kullanilan:
                out[mid] = hedef[0]
                kullanilan.add(hedef[0])
                break
    # ---- 2. aşama: ilçesi 2024'te olmayan birimler (2012'de adı değişen/bölünen il merkezleri, ör. Ordu Merkez →
    # Altınordu) AYNI İLDE, bu yılın verisinde olmayan (sonradan kurulan) 2024 ilçelerinde aranır. Aynı kurallar:
    # ad iki tarafta da il içindeki bu havuzlarda tekil olmalı; belirsizse eşleştirme yapılmaz.
    il_ici = set()
    b_ilce, a_ilce = set(b.ilce_ID), set(a.ilce_ID)
    bx2 = bx[~bx.index.isin(list(out)) & ~bx.ilce_ID.isin(a_ilce)]
    ax2 = ax[~ax.ilce_ID.isin(b_ilce) & ~ax.index.isin(list(kullanilan))]
    a_ix2 = {k: g.index.tolist() for k, g in ax2.groupby(["il_ID", "k"])}
    b_cnt2 = pd.concat([bx2[["il_ID", "k"]], bx2[["il_ID", "k2"]].rename(columns={"k2": "k"})]).value_counts()
    for mid, r in bx2.iterrows():
        for k in (r.k, r.k2):
            if not k:
                continue
            hedef = a_ix2.get((r.il_ID, k), [])
            if len(hedef) == 1 and b_cnt2.get((r.il_ID, k), 0) == 1 and hedef[0] not in kullanilan:
                out[mid] = hedef[0]
                kullanilan.add(hedef[0])
                il_ici.add(mid)
                break
    ad_eslestir.il_ici = il_ici  # 2. aşamada (il içinde, yeni ilçeye) bağlananlar — kartta ayrıca belirtilir
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yil", type=int, default=2024)
    ap.add_argument("--staging", default=str(ROOT / "data/staging/ysk_2024"))
    ap.add_argument("--yenileme-staging", default="", help="İstanbul BB yenileme seçimi (2019) staging klasörü")
    ap.add_argument("--yenileme-aday", default="", help="yenileme aday dosyası yıl öneki (ör. 2019ist)")
    ap.add_argument("--belediye-yenileme", default="",
                    help="belediye yenileme seçimi: STAGING;TARİH;İPTAL_TARİHİ;ADAY_ÖNEKİ (ör. 2 Haziran 2024 yenilemesi)")
    a = ap.parse_args()
    global CEZAEVI_SECMEN_DAHIL
    CEZAEVI_SECMEN_DAHIL = a.yil <= 2014
    OUT = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data")) / "sonuc" / str(a.yil)
    OUT.mkdir(parents=True, exist_ok=True)
    STG = ROOT / "data" / "staging"

    s, lo, agg = yukle(Path(a.staging))
    notlar = []
    if a.yenileme_staging:
        # İstanbul BB (tür 6, il 34): 31 Mart sonucu iptal → yenileme seçimi sandıkları kullanılır
        ys, ylo, yagg = yukle(Path(a.yenileme_staging))
        ys, ylo = ys[(ys.secim_TURU == 6) & (ys.il_ID == 34)], ylo[ylo.secim_TURU == 6]
        drop = (s.secim_TURU == 6) & (s.il_ID == 34)
        lo = lo[~((lo.secim_TURU == 6) & lo.sandik_ID.isin(s.loc[drop, "sandik_ID"]))]
        s = pd.concat([s[~drop], ys], ignore_index=True)
        lo = pd.concat([lo, ylo[ylo.sandik_ID.isin(ys.sandik_ID)]], ignore_index=True)
        agg = pd.concat([agg[~((agg.secim_turu == 6) & (agg.il_ID == 34))], yagg[(yagg.secim_turu == 6) & (yagg.il_ID == 34)]])
        notlar.append("İstanbul Büyükşehir Belediye Başkanlığı: 23 Haziran 2019 yenileme seçimi (31 Mart 2019 sonucu YSK kararıyla iptal edildi).")
    # Belediye yenileme seçimi (2024: 2 Haziran; YSK secim_ID 20273): ilk seçimi iptal edilen ilçe/belde belediyelerinde
    # (tür 2 başkanlık, 3 meclis) yenilemenin sandıkları kullanılır. İptal edilen sonuç birimin "yenileme.iptal" alanında
    # arşiv olarak durur ve kartta etiketle gösterilir; toplamlara girmez.
    yenilenen, yen_aday = {}, ""
    if a.belediye_yenileme:
        y_stg, y_tarih, y_iptal, yen_aday = a.belediye_yenileme.split(";")
        ys, ylo, yagg = yukle(Path(y_stg))
        ys, yagg = ys[ys.secim_TURU.isin([2, 3])], yagg[yagg.secim_turu.isin([2, 3])]
        anahtar = lambda d, t="secim_TURU": list(zip(d[t], d.il_ID, d.ilce_ID, d.belde_ID))
        yk = set(anahtar(ys))
        dus = pd.Series([k in yk for k in anahtar(s)], index=s.index)
        for k in sorted(yk):
            so = s[dus & pd.Series([x == k for x in anahtar(s)], index=s.index)]
            assert len(so), f"yenilenen birim ilk seçimde yok: {k}"
            yenilenen[tuple(int(x) for x in k)] = {"tarih": y_tarih, "iptal_tarih": y_iptal,
                                                   "iptal": birim(so, oy_ser(lo[(lo.secim_TURU == k[0]) & lo.sandik_ID.isin(so.sandik_ID)]))}
        dus_sandik = set(zip(s.loc[dus, "secim_TURU"], s.loc[dus, "sandik_ID"]))
        lo = lo[[k not in dus_sandik for k in zip(lo.secim_TURU, lo.sandik_ID)]]
        s = pd.concat([s[~dus], ys], ignore_index=True)
        lo = pd.concat([lo, ylo[ylo.sandik_ID.isin(ys.sandik_ID)]], ignore_index=True)
        agg = pd.concat([agg[[k not in yk for k in anahtar(agg, "secim_turu")]], yagg])
        notlar.append(f"{y_tarih} yenileme seçimi: {len({k[1:] for k in yk})} belediyede {y_iptal} sonucu iptal edildi; "
                      f"bu belediyelerde yenileme sonucu gösterilir (iptal edilen sonuç kartta ayrıca).")
        print(f"belediye yenilemesi: {len(yk)} yarış ({y_tarih})")
    # Açık veri ile resmî yayın arasındaki bilinen farklar (kaynak farkı; düzeltilmez, kartta not)
    notlar += {2009: [
        "İl genel meclisi: TÜİK yayınında (Türkiye toplamları YSK'nın Resmî Gazete ilanından) 177.431 sandık, 48.049.446 seçmen, "
        "40.932.260 oy kullanan, 39.988.763 geçerli oy; YSK Açık Veri'de 177.426 sandık (5 sandık yok: 196 seçmen, 189 oy kullanan, 173 geçerli oy eksik).",
        "7 Haziran 2009 belediye yenileme seçimleri YSK Açık Veri'de yok: yenilenen 26 belediyede (20'sinde başkanlık, 6'sında başkanlık ve "
        "meclis) o yarışın sonucu veride hiç yer almıyor; kartta belirtilir (TÜİK yayını yenilemeye göre güncellenmiştir, il düzeyinde).",
    ]}.get(a.yil, [])
    sinir = pd.read_parquet(STG / "national" / "sinir_tablosu.parquet")
    bbox = json.loads((STG / "national" / "bbox.json").read_text(encoding="utf-8"))
    # Kimliği 2024'te olmayan muhtarlıklar: aynı ilçede tekil adla 2024 kimliğine bağlanır (ör. köy → mahalle)
    eslesen = ad_eslestir(s, a.yil)
    s["kaynak_mid"] = s.muhtarlik_ID
    s["muhtarlik_ID"] = s.muhtarlik_ID.map(lambda x: eslesen.get(x, x))
    if eslesen:
        notlar.append(f"{len(eslesen):,} muhtarlık kimliği 2024'te yok; aynı ilçede tekil adla 2024 birimine bağlandı "
                      "(çoğunlukla 2012 büyükşehir yasasıyla köyden mahalleye dönüşenler). Bu birimlerin kartında belirtilir.")
        print(f"ad eşleşmesi: {len(eslesen):,} muhtarlık")
    s["cezaevi"] = s.cezaevi_ID != 0
    s["ilce_saf"] = s.ilce_ADI.str.split(" - ").str[0]
    s["ik"] = [ilce_key(x) for x in s.ilce_ADI]
    bb_iller = set(s.loc[s.secim_TURU == 6, "il_ID"])
    # Parti / bağımsız ayrımı veriden: YSK başlığında partiN_ALDIGI_OY sütununa düşen adlar partidir
    partiler = sorted(set(lo.loc[lo.column_NAME.str.startswith("parti") & lo.ad.notna() & ~lo.ad.str.startswith("Adı YSK", na=False), "ad"]))
    lo = lo.drop(columns="column_NAME").merge(
        s[["secim_TURU", "sandik_ID", "il_ID", "ilce_ID", "belde_ID", "muhtarlik_ID", "cezaevi"]], on=["secim_TURU", "sandik_ID"])

    # ---------- YSK toplamlarıyla kontrol ----------
    a2 = agg.assign(t=agg.secim_turu)
    for t in (2, 3, 4, 6):
        keys = ["il_ID", "ilce_ID"] + ([] if t in (4, 6) else ["belde_ID"])
        mine = s[s.secim_TURU == t].groupby(keys)[SAYI].sum()
        ysk = a2[a2.t == t].groupby(keys)[SAYI].sum()
        j = mine.join(ysk, rsuffix="_y", how="outer").fillna(-1)
        bad = (j[SAYI].values != j[[c + "_y" for c in SAYI]].values).any(axis=1).sum()
        assert bad == 0, f"tür {t}: {bad} birimde YSK toplamıyla uyuşmazlık"
    print(f"{a.yil}: YSK belediye/ilçe toplamlarıyla kontrol — 4 tür, 0 uyuşmazlık")

    iller_out = {"yil": a.yil, "secim": SECIM_AD.get(a.yil, str(a.yil)),
                 "kaynak": "YSK Açık Veri Portalı (sandık düzeyi)", "tur_ad": TUR_AD, "notlar": notlar, "partiler": partiler,
                 "parti_takma": {k: sorted(v) for k, v in parti_takma_adlari().items()},
                 "iller": {}, "turkiye": {}}
    ilceler_out = {}
    eksik_aday = []
    sinir_ix = sinir.set_index("muhtarlik_ID")
    sizes = []

    for il, si in s.groupby("il_ID"):
        ana = 6 if il in bb_iller else 4
        adaylar = aday_sozlugu(il, a.yil)
        if yen_aday and any(k[1] == il for k in yenilenen):  # yenilenen yarışların aday listesi yenileme seçiminden
            for k, v in aday_sozlugu(il, yen_aday).items():
                adaylar[k] = v
        if a.yenileme_aday and il == 34:
            adaylar[(6, "*")] = aday_sozlugu(34, a.yenileme_aday).get((6, "*"), {})
        li = lo[lo.il_ID == il]
        il_ad = si.il_ADI.iloc[0]
        il_unit = birim(si[si.secim_TURU == ana], oy_ser(li[li.secim_TURU == ana]))
        if ana == 6:
            il_unit["adaylar"], eks = adaylar_esle(adaylar, 6, "*", [o[0] for o in il_unit["oylar"]])
            eksik_aday += [(il, 6, "*", e) for e in eks]
        igm_ek = ana == 6 and (si.secim_TURU == 4).any()  # BB ilinde il genel meclisi de yapılmış (2009)
        iller_out["iller"][int(il)] = {"ad": il_ad, "bb": ana == 6, "ana": ana, "bbox": bbox["il"].get(str(il)),
                                       **({"igm_sonuc": birim(si[si.secim_TURU == 4], oy_ser(li[li.secim_TURU == 4]))} if igm_ek else {}),
                                       "ilce_sayisi": int(si.ilce_ID.nunique()), "ana_sonuc": il_unit}

        il_obj = {"il": int(il), "ad": il_ad, "ana": ana, "yil": a.yil, "birimler": {}, "adaylar": {},
                  "muhtarlik": {}, "sinirsiz": [], "beldeler": {}}

        # ---- ilçeler (özet) + beldeler (il dosyası) ----
        for ilce, sc in si.groupby("ilce_ID"):
            lc = lc_all = li[li.ilce_ID == ilce]
            e = {"il": int(il), "ad": sc.ilce_saf.iloc[0], "bbox": bbox["ilce"].get(str(ilce)), "ik": sc.ik.iloc[0],
                 "ana_sonuc": birim(sc[sc.secim_TURU == ana], oy_ser(lc[lc.secim_TURU == ana])), "belde_sayisi": 0}
            if ana == 6 and e["ana_sonuc"]["oylar"]:
                k = il_unit.get("adaylar", {}).get(e["ana_sonuc"]["oylar"][0][0])
                e["ana_sonuc"]["kaz_aday"] = k.get("aday") if k else None
            ys_ = YENILEME_SONUCSUZ.get(a.yil)
            for t in (2, 3):
                mz = sc[(sc.secim_TURU == t) & (sc.belde_ID == 0)]
                if mz.empty:
                    e[str(t)] = None
                    if ys_ and (il_ad, e["ad"]) in ys_["yerler"]:
                        e.setdefault("yenileme_yok", {"tarih": ys_["tarih"], "iptal_tarih": ys_["iptal_tarih"], "turler": []})["turler"].append(t)
                    continue
                u = birim(mz, oy_ser(lc[(lc.secim_TURU == t) & (lc.belde_ID == 0)]))
                if (t, int(il), int(ilce), 0) in yenilenen:
                    u["yenileme"] = yen_ozet(yenilenen[(t, int(il), int(ilce), 0)])
                ad_map, eks = adaylar_esle(adaylar, t, e["ik"], [o[0] for o in u["oylar"]])
                eksik_aday += [(il, t, e["ik"], x) for x in eks]
                if u["oylar"]:
                    k = ad_map.get(u["oylar"][0][0], {})
                    u["kaz_aday"] = k.get("aday") or k.get("liste_basi")
                e[str(t)] = u
            bl = []
            for belde, sb in sc[(sc.belde_ID != 0) & sc.secim_TURU.isin([2, 3])].groupby("belde_ID"):
                b = {"belde_id": int(belde), "ad": sb.ilce_ADI.iloc[0].split(" - ", 1)[-1]}
                b["ik"] = e["ik"] + "|" + ilce_key(b["ad"])
                for t in (2, 3):
                    st = sb[sb.secim_TURU == t]
                    if len(st):
                        u = birim(st, oy_ser(lc_all[(lc_all.secim_TURU == t) & (lc_all.belde_ID == belde)]))
                        if (t, int(il), int(ilce), int(belde)) in yenilenen:
                            u["yenileme"] = yen_ozet(yenilenen[(t, int(il), int(ilce), int(belde))])
                        u["adaylar"], eks = adaylar_esle(adaylar, t, b["ik"], [o[0] for o in u["oylar"]])
                        eksik_aday += [(il, t, b["ik"], x) for x in eks]
                        b[str(t)] = u
                if ys_ and (il_ad, sb.ilce_ADI.iloc[0]) in ys_["yerler"]:
                    eks_t = [t for t in (2, 3) if str(t) not in b]
                    if eks_t:
                        b["yenileme_yok"] = {"tarih": ys_["tarih"], "iptal_tarih": ys_["iptal_tarih"], "turler": eks_t}
                bl.append(b)
            if ys_:
                var = {b["belde_id"] for b in bl}
                for belde, sb in sc[(sc.belde_ID != 0) & (sc.secim_TURU == 4)].groupby("belde_ID"):
                    if int(belde) not in var and (il_ad, sb.ilce_ADI.iloc[0]) in ys_["yerler"]:
                        ad_ = sb.ilce_ADI.iloc[0].split(" - ", 1)[-1]
                        bl.append({"belde_id": int(belde), "ad": ad_, "ik": e["ik"] + "|" + ilce_key(ad_),
                                   "yenileme_yok": {"tarih": ys_["tarih"], "iptal_tarih": ys_["iptal_tarih"], "turler": [2, 3]}})
            e["belde_sayisi"] = len(bl)
            if igm_ek and (sc.secim_TURU == 4).any():
                e["4"] = birim(sc[sc.secim_TURU == 4], oy_ser(lc[lc.secim_TURU == 4]))
            if bl:
                il_obj["beldeler"][int(ilce)] = bl
            ilceler_out[int(ilce)] = e

        # ---- mahalle/köy birimleri ----
        for t in sorted({ana, 2, 3} | ({4} if igm_ek else set())):
            st = si[si.secim_TURU == t].copy()
            if st.empty:
                continue
            st["birim"] = st.muhtarlik_ID.astype(str) + st.cezaevi.map({True: "_cezaevi", False: ""})
            lt = li[li.secim_TURU == t].merge(st[["sandik_ID", "birim"]], on="sandik_ID")
            votes = {b: g.groupby("ad").oy.sum() for b, g in lt.groupby("birim")}
            units = {}
            for b, g in st.groupby("birim"):
                u = birim(g, votes.get(b, pd.Series(dtype=int)))
                yk_ = (t, int(il), int(g.ilce_ID.iloc[0]), int(g.belde_ID.iloc[0]))
                if yk_ in yenilenen:
                    u["yenileme"] = {"tarih": yenilenen[yk_]["tarih"], "iptal_tarih": yenilenen[yk_]["iptal_tarih"]}
                u["ik"] = "*" if t == 6 else (g.ik.iloc[0] + ("|" + ilce_key(g.ilce_ADI.iloc[0].split(" - ", 1)[-1])
                                                            if g.belde_ID.iloc[0] else ""))
                units[b] = u
            key = "ana" if t == ana else str(t)
            il_obj["birimler"][key] = units
            ad_t = {}
            pairs = pd.DataFrame([(u["ik"], o[0]) for u in units.values() for o in u["oylar"]], columns=["ik", "ad"])
            for ik, grp in pairs.drop_duplicates().groupby("ik"):
                ad_t[ik], eks = adaylar_esle(adaylar, t, ik, list(grp.ad))
                if t != 4:
                    eksik_aday += [(il, t, ik, x) for x in eks]
            il_obj["adaylar"][key] = ad_t if t != 4 else {}
        for r in si.drop_duplicates(["muhtarlik_ID", "cezaevi"]).itertuples():
            mid = f"{r.muhtarlik_ID}_cezaevi" if r.cezaevi else str(r.muhtarlik_ID)
            m = {"ad": r.muhtarlik_ADI, "ilce": r.ilce_saf, "ilce_id": int(r.ilce_ID), "belde_id": int(r.belde_ID)}
            if r.kaynak_mid != r.muhtarlik_ID:
                m.update({"eslesme": "ad_il" if r.kaynak_mid in ad_eslestir.il_ici else "ad", "kaynak_id": int(r.kaynak_mid)})
            if r.cezaevi:
                m["cezaevi"] = True
            elif r.muhtarlik_ID in sinir_ix.index:
                x = sinir_ix.loc[r.muhtarlik_ID]
                m.update({"sinir": x.sinir_kaynagi if isinstance(x.sinir_kaynagi, str) else None, "kalite": x.sinir_kalite,
                          "iou": None if pd.isna(x.iou) else float(x.iou),
                          "cakisma": x.cakisma if isinstance(x.cakisma, str) else None,
                          "bbox": list(x.bbox) if x.bbox is not None else None,
                          "osm": None if pd.isna(x.osm_id_pbf) else f"{x.osm_type}{int(x.osm_id_pbf)}",
                          "tkgm": None if pd.isna(x.tkgm_mahalle_id) else int(x.tkgm_mahalle_id)})
                if x.sinir_kalite == "yok":
                    il_obj["sinirsiz"].append({"id": mid, "neden": x.sinir_neden})
            else:
                # Sınır tablosu 2024 muhtarlıklarından kurulu; bu yıla özgü (2024'te olmayan) birim çizilemez
                m.update({"kalite": "yok", "yalniz_bu_yil": True})
                il_obj["sinirsiz"].append({"id": mid, "neden": "2024te_yok"})
            il_obj["muhtarlik"][mid] = m
        n, g = yaz(OUT / f"il{int(il):02d}.json", il_obj)
        sizes.append(g)

    for t in (2, 3, 4, 6):
        st = s[s.secim_TURU == t]
        iller_out["turkiye"][str(t)] = birim(st, oy_ser(lo[lo.secim_TURU == t])) | {"il_sayisi": int(st.il_ID.nunique())}
    n1, g1 = yaz(OUT / "iller.json", iller_out)
    n2, g2 = yaz(OUT / "ilceler.json", {"yil": a.yil, "ilceler": ilceler_out})
    print(f"iller.json {n1 / 1024:.0f} KB (gz {g1 / 1024:.0f}) · ilceler.json {n2 / 1024:.0f} KB (gz {g2 / 1024:.0f}) · "
          f"il dosyaları gz medyan {sorted(sizes)[len(sizes) // 2] / 1024:.0f} KB, maks {max(sizes) / 1024:.0f} KB")
    e = pd.DataFrame(eksik_aday, columns=["il", "tur", "ik", "ad"]).drop_duplicates()
    e.to_csv(OUT / "eksik_aday.csv", index=False, encoding="utf-8-sig")
    print("aday listesinde bulunamayan (tekil):", len(e), e.head(6).values.tolist())


if __name__ == "__main__":
    main()
