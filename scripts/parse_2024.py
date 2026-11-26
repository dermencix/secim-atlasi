"""Ham YSK 2024 yanıtlarını (data/raw/ysk_2024) analiz edilebilir Parquet tablolara dönüştürür.

Çıktılar (data/staging/ysk_2024/):
    sandik.parquet        — sandık başına tek satır (geniş format, ham sütun adları korunur)
    sandik_oy.parquet     — uzun format: sandık × aday/parti oy (yalnızca başlıkta tanımlı slotlar)
    baslik.parquet        — seçim çevresi başına slot → parti/aday adı eşlemesi
    belediye_agg.parquet  — YSK'nın kendi il-sorgusu toplamları (QA karşılaştırması için)
    ilce_cevre.parquet    — ilçe/belde → seçim çevresi listesi
Hiçbir değer düzeltilmez; tutarsızlıklar qa_2024.py ile raporlanır.
"""
import gzip
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "ysk_2024"
OUT = ROOT / "data" / "staging" / "ysk_2024"
TUR_ADI = {2: "belediye_baskanligi", 3: "belediye_meclisi", 4: "il_genel_meclisi", 6: "buyuksehir_baskanligi",
           7: "halkoylamasi", 8: "milletvekili", 9: "cumhurbaskani"}


def records():
    for tdir in sorted(RAW.glob("t*")):
        t = int(tdir.name[1:])
        for f in sorted(tdir.glob("il*.jsonl.gz")):
            if f.name.startswith("il_list"):
                continue
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    r = json.loads(line)
                    yield t, r
    # Ek taramalar (crawl_eksik_belde.py): seçim çevresi bilinmeyen belde sandıkları; tür params["tur"]'da
    for f in sorted((RAW / "ek").glob("*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                yield r["params"]["tur"], r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sandik, baslik, agg, cevre = [], [], [], []
    for t, r in records():
        body = json.loads(r["body"])
        p = r["params"]
        if r["kind"] == "sandik":
            for row in body:
                row = dict(row)
                row["_cevre_id"] = p["cevre"] if p["cevre"] is not None else -1  # -1: çevre bilinmiyor (ek tarama)
                row["_retrieved_at"] = r["retrieved_at"]
                sandik.append(row)
        elif r["kind"] == "baslik":
            for h in body:
                baslik.append({"secim_turu": t, "il_id": p["il"], "cevre_id": p["cevre"], **h})
        elif r["kind"] == "il_agg":
            for row in body:
                agg.append({"secim_turu": t, **row})
        elif r["kind"] == "ilce_list":
            for u in body:
                cevre.append({"secim_turu": t, "il_id": p["il"], **u})

    df = pd.DataFrame(sandik)
    df["secim_turu_adi"] = df["secim_TURU"].map(TUR_ADI)
    df.to_parquet(OUT / "sandik.parquet", index=False)
    bdf = pd.DataFrame(baslik).drop_duplicates()
    bdf.to_parquet(OUT / "baslik.parquet", index=False)
    pd.DataFrame(agg).to_parquet(OUT / "belediye_agg.parquet", index=False)
    pd.DataFrame(cevre).to_parquet(OUT / "ilce_cevre.parquet", index=False)

    # Uzun format: yalnızca o çevrenin başlığında adı olan slotlar
    vote_cols = [c for c in df.columns if c.endswith("_ALDIGI_OY")]
    id_cols = ["secim_TURU", "il_ID", "ilce_ID", "belde_ID", "_cevre_id", "muhtarlik_ID", "sandik_ID", "sandik_NO"]
    long = df[id_cols + vote_cols].melt(id_vars=id_cols, var_name="column_NAME", value_name="oy")
    # Başlık (tür, çevre, sütun) başına tek satır olmalı: cumhurbaşkanı/halkoylamasında bütün ülke tek çevredir ve
    # başlık her il için yeniden gelir; ayrıca bazı başlıklarda aynı sütuna (bagimsiz_ALDIGI_OY, sira_NO=0) birden çok
    # ad düşer. Tek ada inmeyen sütun adsız bırakılır (tahmin yok) → oyu "Adı YSK'da yok" olarak kalır.
    bm = bdf.drop_duplicates(["secim_turu", "cevre_id", "column_NAME", "ad"])
    cok = bm.groupby(["secim_turu", "cevre_id", "column_NAME"]).ad.transform("nunique") > 1
    if cok.any():
        print("tek ada inmeyen başlık sütunları:", bm.loc[cok, ["secim_turu", "column_NAME"]].drop_duplicates().values.tolist())
    bm = bm.assign(ad=bm.ad.where(~cok)).drop_duplicates(["secim_turu", "cevre_id", "column_NAME"])
    long = long.merge(
        bm.rename(columns={"secim_turu": "secim_TURU", "cevre_id": "_cevre_id"})[
            ["secim_TURU", "_cevre_id", "column_NAME", "ad", "sira_NO"]],
        on=["secim_TURU", "_cevre_id", "column_NAME"], how="left")
    long["ad_kaynagi"] = long["ad"].notna().map({True: "baslik", False: None})
    # Başlıkta adı olmayan parti sütunları (ek tarama satırları dahil), o yılın o türdeki ülke geneli sabit parti
    # eşlemesiyle adlandırılır (her parti sütunu tek ada karşılık gelmeli — assert); bağımsız sütunlar adsız kalır
    parti = bdf[bdf.column_NAME.str.startswith("parti")].drop_duplicates(["secim_turu", "column_NAME", "ad"])
    tekil = parti.groupby(["secim_turu", "column_NAME"]).ad.nunique()
    assert (tekil == 1).all(), "parti sütunu ülke genelinde sabit değil"
    pmap = {(r.secim_turu, r.column_NAME): (r.ad, r.sira_NO) for r in parti.itertuples()}
    # çevresi bilinmeyen satırlar + başlıkta adı olmayan parti sütunları (parti sütunları ülke genelinde sabit)
    ek = long["ad"].isna() & long["column_NAME"].str.startswith("parti")
    eslesen = [pmap.get((t, c)) for t, c in zip(long.loc[ek, "secim_TURU"], long.loc[ek, "column_NAME"])]
    long.loc[ek, "ad"] = [x[0] if x else None for x in eslesen]
    long["sira_NO"] = long["sira_NO"].astype("float64")
    long.loc[ek, "sira_NO"] = [float(x[1]) if x else float("nan") for x in eslesen]
    long.loc[ek & long["ad"].notna(), "ad_kaynagi"] = "ulusal_parti_eslemesi"
    # Başlıkta olmayan ama sıfır olmayan slot = QA sorunu; bunları ayrı saklarız, silmeyiz
    long["baslikta_var"] = long["ad"].notna()
    long = long[long["baslikta_var"] | (long["oy"].fillna(0) != 0)]
    long.to_parquet(OUT / "sandik_oy.parquet", index=False)
    print(f"sandık satırı: {len(df):,}  uzun-format satır: {len(long):,}  başlık: {len(bdf):,}")
    print(df.groupby("secim_turu_adi").size())


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2:  # ör. 2019: data/raw/ysk_2019 %USERPROFILE%/secim-data/staging/ysk_2019
        RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
        RAW = RAW if RAW.is_absolute() else ROOT / RAW
    main()
