"""Türetilmiş çıktılar ve insan tarafından incelenebilir örnekler.

data/processed/2024_muhtarlik_oy.parquet  — muhtarlık × seçim türü × aday/parti oy toplamı (sandıkların toplamı)
data/processed/2024_muhtarlik_ozet.parquet — muhtarlık × seçim türü: seçmen, oy kullanan, geçerli, sandık sayısı,
                                             geometri eşleşme bilgisi
data/samples/*.csv                          — Bayburt (69) ve Ordu (52) için okunabilir örnek tablolar
data/staging/ysk_2024/istatistik.json       — rapordaki sayıların kaynağı
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
STG = ROOT / "data" / "staging"
PROC = ROOT / "data" / "processed"
SAMP = ROOT / "data" / "samples"
TUR = {2: "belediye_baskanligi", 3: "belediye_meclisi", 4: "il_genel_meclisi", 6: "buyuksehir_baskanligi"}


def main():
    PROC.mkdir(parents=True, exist_ok=True)
    SAMP.mkdir(parents=True, exist_ok=True)
    s = pd.read_parquet(STG / "ysk_2024" / "sandik.parquet")
    lo = pd.read_parquet(STG / "ysk_2024" / "sandik_oy.parquet")
    match = pd.read_parquet(STG / "match" / "muhtarlik_birlesik.parquet")
    s["cezaevi_sandigi"] = s["cezaevi_ID"].fillna(0) != 0

    keys = ["secim_TURU", "il_ID", "il_ADI", "ilce_ID", "belde_ID", "muhtarlik_ID", "muhtarlik_ADI"]
    oz = (s.groupby(keys, dropna=False)
           .agg(sandik_sayisi=("sandik_ID", "nunique"), secmen=("secmen_SAYISI", "sum"),
                oy_kullanan=("oy_KULLANAN_SECMEN_SAYISI", "sum"), gecerli=("gecerli_OY_TOPLAMI", "sum"),
                gecersiz=("gecersiz_OY_TOPLAMI", "sum"), cezaevi=("cezaevi_sandigi", "any"))
           .reset_index())
    oz["secim_turu_adi"] = oz["secim_TURU"].map(TUR)
    oz = oz.merge(match[["muhtarlik_ID", "tkgm_mahalle_id", "method", "tkgm_geometri_var", "osm_id", "kaynak"]]
                  .rename(columns={"method": "tkgm_eslesme"}), on="muhtarlik_ID", how="left")
    oz.to_parquet(PROC / "2024_muhtarlik_ozet.parquet", index=False)

    lo2 = lo[lo["baslikta_var"]].merge(s[["secim_TURU", "sandik_ID", "muhtarlik_ID"]], on=["secim_TURU", "sandik_ID", "muhtarlik_ID"])
    mo = (lo2.groupby(["secim_TURU", "il_ID", "ilce_ID", "belde_ID", "_cevre_id", "muhtarlik_ID", "column_NAME", "ad"], dropna=False)["oy"]
             .sum().reset_index().rename(columns={"_cevre_id": "secim_cevresi_id", "ad": "aday_parti"}))
    mo.to_parquet(PROC / "2024_muhtarlik_oy.parquet", index=False)

    # Okunabilir örnekler: sandık düzeyi, parti adları sütun başlığı olarak
    for il in (69, 52):
        for t in sorted(s.loc[s.il_ID == il, "secim_TURU"].unique()):
            sub = s[(s.il_ID == il) & (s.secim_TURU == t)]
            base = sub[["il_ADI", "ilce_ADI", "belde_ID", "muhtarlik_ID", "muhtarlik_ADI", "sandik_NO", "sandik_ID",
                        "secmen_SAYISI", "oy_KULLANAN_SECMEN_SAYISI", "gecerli_OY_TOPLAMI", "gecersiz_OY_TOPLAMI"]]
            v = lo[(lo.secim_TURU == t) & lo.sandik_ID.isin(sub.sandik_ID) & lo.baslikta_var]
            wide = v.pivot_table(index="sandik_ID", columns="ad", values="oy", aggfunc="sum")
            base.merge(wide, left_on="sandik_ID", right_index=True, how="left").to_csv(
                SAMP / f"2024_{TUR[t]}_il{il:02d}_sandik.csv", index=False, encoding="utf-8-sig")
    oz[oz.il_ID.isin([69, 52])].to_csv(SAMP / "2024_muhtarlik_ozet_il69_il52.csv", index=False, encoding="utf-8-sig")

    stats = {
        "sandik_satiri_tur": s.groupby("secim_TURU").size().to_dict(),
        "tekil_sandik_yurtici": int(s["sandik_ID"].nunique()),
        "tekil_muhtarlik": int(s["muhtarlik_ID"].nunique()),
        "cezaevi_muhtarlik_kaydi": int(s.loc[s.cezaevi_sandigi, "muhtarlik_ID"].nunique()),
        "secim_cevresi_sayisi_tur": s.groupby("secim_TURU")["_cevre_id"].nunique().to_dict(),
        "il_sayisi_tur": s.groupby("secim_TURU")["il_ID"].nunique().to_dict(),
        "sandik_per_muhtarlik": s.drop_duplicates("sandik_ID").groupby("muhtarlik_ID")["sandik_ID"].nunique().describe().round(2).to_dict(),
        "tek_sandikli_muhtarlik": int((s.drop_duplicates("sandik_ID").groupby("muhtarlik_ID")["sandik_ID"].nunique() == 1).sum()),
        "secmen_toplam_yurtici": int(s.drop_duplicates("sandik_ID")["secmen_SAYISI"].sum()),
        "sandik_secmen": s.drop_duplicates("sandik_ID")["secmen_SAYISI"].describe().round(1).to_dict(),
    }
    (STG / "ysk_2024" / "istatistik.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
