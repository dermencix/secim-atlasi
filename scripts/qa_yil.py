"""Bir seçim yılının ara tabloları için iç tutarlılık ve 2024 ile kimlik örtüşmesi kontrolü.

Kullanım: python scripts/qa_yil.py <staging_klasörü> [rapor.json]
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
stg = Path(sys.argv[1])
s = pd.read_parquet(stg / "sandik.parquet")
lo = pd.read_parquet(stg / "sandik_oy.parquet")
named = lo[lo.baslikta_var].groupby(["secim_TURU", "sandik_ID"]).oy.sum()
j = s.set_index(["secim_TURU", "sandik_ID"]).gecerli_OY_TOPLAMI.to_frame().join(named)
r = {
    "sandik_satiri": int(len(s)), "tur_satir": s.groupby("secim_TURU").size().to_dict(),
    "aday_toplami_ne_gecerli": int((j.oy.fillna(0) != j.gecerli_OY_TOPLAMI).sum()),
    "tanimsiz_slotta_oy": int((~lo.baslikta_var & (lo.oy != 0)).sum()),
    "tekrar": int(s.duplicated(["secim_TURU", "sandik_ID"]).sum()),
    "gecerli_gecersiz_ne_kullanan": int(((s.gecerli_OY_TOPLAMI + s.gecersiz_OY_TOPLAMI) != s.oy_KULLANAN_SECMEN_SAYISI).sum()),
    "oy_kullanan_gt_secmen": int((s.oy_KULLANAN_SECMEN_SAYISI > s.secmen_SAYISI).sum()),
    "parti_adlari": sorted(set(lo.loc[lo.column_NAME.str.startswith("parti") & lo.baslikta_var, "ad"].dropna())),
}
s24 = pd.read_parquet(ROOT / "data/staging/ysk_2024/sandik.parquet",
                      columns=["ilce_ID", "muhtarlik_ID", "muhtarlik_ADI", "secmen_SAYISI", "cezaevi_ID", "sandik_ID"])


def uni(d):
    d = d[d.cezaevi_ID == 0].drop_duplicates("sandik_ID")
    return d.groupby("muhtarlik_ID").agg(ad=("muhtarlik_ADI", "first"), ilce=("ilce_ID", "first"), secmen=("secmen_SAYISI", "sum"))


a, b = uni(s24), uni(s)
ortak = a.index.intersection(b.index)
oran = a.loc[ortak, "secmen"] / b.loc[ortak, "secmen"]
r.update({
    "muhtarlik": int(len(b)), "muhtarlik_2024": int(len(a)), "ortak_id": int(len(ortak)),
    "secmen_ortak_pay": round(float(b.loc[ortak, "secmen"].sum() / b.secmen.sum()), 4),
    "ortakta_ad_ayni": round(float((a.loc[ortak, "ad"] == b.loc[ortak, "ad"]).mean()), 4),
    "ortakta_ilce_ayni": round(float((a.loc[ortak, "ilce"] == b.loc[ortak, "ilce"]).mean()), 4),
    "secmen_oran_lt_0_6": int((oran < 0.6).sum()), "secmen_oran_gt_1_6": int((oran > 1.6).sum()),
    "ilce": int(s.ilce_ID.nunique()), "ilce_ortak_2024": int(len(set(s.ilce_ID) & set(s24.ilce_ID))),
    "ad_farkli_ornek": list(zip(b.loc[ortak[a.loc[ortak, "ad"] != b.loc[ortak, "ad"]], "ad"][:5],
                                a.loc[ortak[a.loc[ortak, "ad"] != b.loc[ortak, "ad"]], "ad"][:5])),
    "yalniz_bu_yil_ornek": b.drop(ortak).sort_values("secmen", ascending=False).head(5)[["ad", "secmen"]].values.tolist(),
})
print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
