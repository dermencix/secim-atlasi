"""2024 sandık verisi için otomatik tutarlılık kontrolleri. Hiçbir değeri düzeltmez, yalnızca raporlar.

Çıktı: data/staging/ysk_2024/qa_issues.parquet ve konsola özet (docs için).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
STG = ROOT / "data" / "staging" / "ysk_2024"


def main():
    s = pd.read_parquet(STG / "sandik.parquet").copy()
    lo = pd.read_parquet(STG / "sandik_oy.parquet")
    b = pd.read_parquet(STG / "baslik.parquet")
    agg = pd.read_parquet(STG / "belediye_agg.parquet")
    issues = []

    def add(rule, df, sev="warn"):
        n = len(df)
        print(f"[{sev}] {rule}: {n:,}")
        if n:
            d = df[["secim_TURU", "il_ID", "ilce_ID", "sandik_ID"]].copy() if "sandik_ID" in df else df.copy()
            d["rule"], d["severity"] = rule, sev
            issues.append(d)

    print("Satır sayıları (tür):", s.groupby("secim_TURU").size().to_dict())
    add("aynı (tür, sandik_ID) tekrar ediyor", s[s.duplicated(["secim_TURU", "sandik_ID"], keep=False)], "error")

    named = lo[lo["baslikta_var"]].groupby(["secim_TURU", "sandik_ID"])["oy"].sum().rename("aday_toplam")
    x = s.set_index(["secim_TURU", "sandik_ID"]).join(named).reset_index()
    add("Σ aday/parti oyu ≠ geçerli oy", x[x["aday_toplam"].fillna(0) != x["gecerli_OY_TOPLAMI"].fillna(0)], "error")
    add("geçerli + geçersiz ≠ oy kullanan",
        s[(s["gecerli_OY_TOPLAMI"].fillna(0) + s["gecersiz_OY_TOPLAMI"].fillna(0)) != s["oy_KULLANAN_SECMEN_SAYISI"].fillna(0)])
    add("oy kullanan > seçmen", s[s["oy_KULLANAN_SECMEN_SAYISI"] > s["secmen_SAYISI"]])
    add("itirazsız + itirazlı ≠ geçerli",
        s[(s["itirazsiz_GECERLI_OY_SAYISI"].fillna(0) + s["itirazli_GECERLI_OY_SAYISI"].fillna(0)) != s["gecerli_OY_TOPLAMI"].fillna(0)])
    add("muhtarlık kimliği boş", s[s["muhtarlik_ID"].isna() | (s["muhtarlik_ID"] == 0)])
    add("sonuç girilmemiş (oy kullanan boş/0)", s[s["oy_KULLANAN_SECMEN_SAYISI"].fillna(0) == 0])
    add("başlıkta tanımsız slotta oy", lo[~lo["baslikta_var"]].merge(s[["secim_TURU", "sandik_ID", "il_ID", "ilce_ID"]],
                                                                       on=["secim_TURU", "sandik_ID"], suffixes=("", "_s")), "error")
    add("negatif oy", lo[lo["oy"] < 0], "error")

    # Parti slotları ülke genelinde sabit mi? (bağımsızlar çevreye özgü)
    pb = b[b["column_NAME"].str.startswith("parti")]
    multi = pb.groupby("column_NAME")["ad"].nunique()
    print("Parti slotu → birden çok ad:", multi[multi > 1].to_dict() or "yok (slotlar ülke genelinde sabit)")
    print("Parti slot sözlüğü:", pb.drop_duplicates("column_NAME").sort_values("sira_NO")[["column_NAME", "ad"]]
          .set_index("column_NAME")["ad"].to_dict())

    # Aynı sandığın seçmen sayısı türler arasında aynı mı?
    pv = s.pivot_table(index="sandik_ID", columns="secim_TURU", values="secmen_SAYISI", aggfunc="first")
    diff = pv.nunique(axis=1)
    print("Türler arası seçmen sayısı farklı olan sandık:", int((diff > 1).sum()))

    # Sandık toplamları ↔ YSK'nın kendi belediye/ilçe toplamları
    keys = ["secim_TURU", "il_ID", "ilce_ID", "belde_ID"]
    cols = ["secmen_SAYISI", "oy_KULLANAN_SECMEN_SAYISI", "gecerli_OY_TOPLAMI", "gecersiz_OY_TOPLAMI"]
    print("il-sorgusu secim_TURU alanı değerleri (ham):", agg["secim_TURU"].value_counts().to_dict())
    agg2 = agg.assign(secim_TURU=agg["secim_turu"]).drop(columns=["secim_turu"])
    # İGM (4) ve BB (6) için YSK toplamı ilçe düzeyindedir (belde ayrı satır değil)
    s_k, a_k = s.copy(), agg2.copy()
    for d in (s_k, a_k):
        d.loc[d["secim_TURU"].isin([4, 6]), "belde_ID"] = 0
    sk = s_k.groupby(keys)[cols].sum()
    ak = a_k.groupby(keys)[cols].sum()
    j = sk.join(ak, rsuffix="_ysk", how="outer")
    mism = j[(j[cols].fillna(-1).values != j[[c + "_ysk" for c in cols]].fillna(-1).values).any(axis=1)]
    print(f"Sandık toplamı ≠ YSK il-sorgusu toplamı (birim sayısı): {len(mism):,} / {len(j):,}")
    if len(mism):
        print(mism.head(10).to_string())

    print("degisiklik_NEDENI dağılımı:", s["degisiklik_NEDENI"].value_counts(dropna=False).to_dict())
    print("versiyon dağılımı:", s["versiyon"].value_counts(dropna=False).head(8).to_dict())
    print("cezaevi sandığı:", int((s["cezaevi_ID"].fillna(0) != 0).sum()))
    print("son_ISLEM_TARIHI aralığı:", s["son_ISLEM_TARIHI"].min(), "→", s["son_ISLEM_TARIHI"].max())
    tot = s.groupby("secim_TURU")[cols].sum()
    print("Ülke toplamları:\n", tot.to_string())

    if issues:
        pd.concat(issues, ignore_index=True).to_parquet(STG / "qa_issues.parquet", index=False)


if __name__ == "__main__":
    main()


def detail_over_turnout():
    s = pd.read_parquet(STG / "sandik.parquet", columns=["secim_TURU", "il_ADI", "ilce_ADI", "muhtarlik_ADI", "sandik_NO",
                                                         "secmen_SAYISI", "oy_KULLANAN_SECMEN_SAYISI", "cezaevi_ID"])
    o = s[s["oy_KULLANAN_SECMEN_SAYISI"] > s["secmen_SAYISI"]].copy()
    o["fazla"] = o["oy_KULLANAN_SECMEN_SAYISI"] - o["secmen_SAYISI"]
    print("fazla oy dağılımı:", o["fazla"].describe().round(2).to_dict())
    print("fazla değer sıklığı:", o["fazla"].value_counts().head(8).to_dict())
    print(o.sort_values("fazla", ascending=False).head(5).to_string())
