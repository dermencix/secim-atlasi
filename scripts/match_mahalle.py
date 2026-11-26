"""YSK muhtarlıklarını TKGM mahalle/köy poligonlarıyla eşleştirir (2024).

Hiyerarşi: il (ad) → ilçe (ad) → muhtarlık (ad). Kimlikler farklı sistemlerden
geldiği için (YSK il_ID = plaka, TKGM il id ≠ plaka; YSK muhtarlik_ID ≠ TKGM id)
eşleştirme normalize ad ile yapılır. Yöntem ve güven sınıfı her satıra yazılır:
    exact        — ilçe içinde normalize ad tekil ve birebir eşit
    exact_type   — ad eşit fakat tür eki (mah./köy) farklı ya da eksik
    fuzzy        — RapidFuzz benzerliği >= 92 ve tek aday (insan kontrolü önerilir)
    ambiguous    — ilçe içinde aynı normalize ada sahip birden çok aday
    unmatched    — aday bulunamadı
Çıktılar: data/staging/match/{muhtarlik_tkgm.parquet, ilce_match.parquet, tkgm_mahalle.parquet}
"""
import gzip
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parent.parent
TKGM = ROOT / "data" / "raw" / "tkgm" / "mahalle"
STG = ROOT / "data" / "staging"
OUT = STG / "match"

TR_UPPER = str.maketrans({"i": "İ", "ı": "I"})
FOLD = str.maketrans({"İ": "I", "I": "I", "Ş": "S", "Ğ": "G", "Ü": "U", "Ö": "O", "Ç": "C", "Â": "A", "Î": "I", "Û": "U"})
TYPE_RE = re.compile(r"\b(MAHALLESI|MAHALLE|MAH|KOYU|KOY|MEZRASI|MEZRA)\b\.?")


def tr_upper(s: str) -> str:
    return unicodedata.normalize("NFC", s).translate(TR_UPPER).upper()


def norm(s: str) -> tuple[str, str]:
    """(anahtar, tür) döndürür. Ham ad ayrıca saklanır; burada yalnızca eşleştirme anahtarı üretilir."""
    u = tr_upper(s).translate(FOLD)
    u = re.sub(r"[^A-Z0-9 ]", " ", u)
    kind = "koy" if re.search(r"\bKOY(U)?\b", u) else ("mah" if re.search(r"\bMAH", u) else "")
    key = re.sub(r"\s+", " ", TYPE_RE.sub(" ", u)).strip()
    return key, kind


def ilce_key(s: str) -> str:
    k, _ = norm(s)
    return k


def load_tkgm():
    rows, ilce_rows = [], []
    il_list = json.loads(json.loads(gzip.open(TKGM / "il_list.jsonl.gz", "rt", encoding="utf-8").readline())["body"])
    il_names = {f["properties"]["id"]: f["properties"]["text"] for f in il_list["features"]}
    for f in sorted(TKGM.glob("il[0-9]*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if r["kind"] != "mahalle_list":
                    continue
                p = r["params"]
                ilce_rows.append({"tkgm_il_id": p["il"], "tkgm_ilce_id": p["ilce"], "tkgm_ilce_adi": p["ilce_adi"]})
                for feat in json.loads(r["body"])["features"]:
                    pr = feat["properties"]
                    rows.append({"tkgm_il_id": p["il"], "tkgm_il_adi": il_names.get(p["il"]),
                                 "tkgm_ilce_id": p["ilce"], "tkgm_ilce_adi": p["ilce_adi"],
                                 "tkgm_mahalle_id": pr["id"], "tkgm_mahalle_adi": pr["text"],
                                 "geometry_geojson": json.dumps(feat["geometry"])})
    m = pd.DataFrame(rows)
    il = pd.DataFrame([{"tkgm_il_id": k, "tkgm_il_adi": v} for k, v in il_names.items()])
    return m, pd.DataFrame(ilce_rows).drop_duplicates(), il


def ysk_muhtarlik():
    s = pd.read_parquet(STG / "ysk_2024" / "sandik.parquet",
                        columns=["secim_TURU", "il_ID", "il_ADI", "ilce_ID", "ilce_ADI", "belde_ID",
                                 "muhtarlik_ID", "muhtarlik_ADI", "secmen_SAYISI", "sandik_ID"])
    # Muhtarlık evreni: dört türün birleşimi (tür 4+6 neredeyse tümünü kapsar; Bozcaada ve
    # Gökçeada sandıkları İGM verisinde yok, yalnız belediye seçimlerinde var).
    s = s.drop_duplicates("sandik_ID")
    g = (s.groupby(["il_ID", "il_ADI", "ilce_ID", "ilce_ADI", "belde_ID", "muhtarlik_ID", "muhtarlik_ADI"], dropna=False)
          .agg(sandik_sayisi=("sandik_ID", "nunique"), secmen=("secmen_SAYISI", "sum")).reset_index())
    return g


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tk, tk_ilce, tk_il = load_tkgm()
    tk["key"], tk["kind"] = zip(*tk["tkgm_mahalle_adi"].map(norm))
    tk.drop(columns=["geometry_geojson"]).to_parquet(OUT / "tkgm_mahalle_attrs.parquet", index=False)
    tk[["tkgm_mahalle_id", "geometry_geojson"]].to_parquet(OUT / "tkgm_mahalle_geom.parquet", index=False)

    ys = ysk_muhtarlik()
    ys["key"], ys["kind"] = zip(*ys["muhtarlik_ADI"].fillna("").map(norm))

    # İl eşleştirme (ad)
    tk_il["k"] = tk_il["tkgm_il_adi"].map(ilce_key)
    il_map = dict(zip(tk_il["k"], tk_il["tkgm_il_id"]))
    ys["tkgm_il_id"] = ys["il_ADI"].map(lambda x: il_map.get(ilce_key(x)))

    # İlçe eşleştirme: YSK "BAYBURT MERKEZ" ↔ TKGM "Merkez"; diğerleri ad eşitliği
    tk_ilce["k"] = tk_ilce["tkgm_ilce_adi"].map(ilce_key)
    ilce_lookup = {(r.tkgm_il_id, r.k): r.tkgm_ilce_id for r in tk_ilce.itertuples()}
    # Belde sandıklarında ilce_ADI "BESNİ - KESMETEPE" biçimindedir; ilçe adı " - " öncesidir.
    ys["ilce_ADI_saf"] = ys["ilce_ADI"].str.split(" - ").str[0].str.strip()
    ilceler = (ys[["il_ID", "il_ADI", "ilce_ID", "ilce_ADI_saf", "tkgm_il_id"]]
               .drop_duplicates("ilce_ID").rename(columns={"ilce_ADI_saf": "ilce_ADI"}))

    def match_ilce(r):
        k = ilce_key(r.ilce_ADI)
        il_k = ilce_key(r.il_ADI)
        for cand in (k, k.replace(il_k + " ", "", 1).strip()):
            if (r.tkgm_il_id, cand) in ilce_lookup:
                return ilce_lookup[(r.tkgm_il_id, cand)], "exact"
        opts = tk_ilce[tk_ilce["tkgm_il_id"] == r.tkgm_il_id]
        if len(opts):
            best = process.extractOne(k, opts["k"].tolist(), scorer=fuzz.ratio)
            if best and best[1] >= 85:
                return opts.iloc[best[2]]["tkgm_ilce_id"], "fuzzy"
        return None, "unmatched"

    ilceler[["tkgm_ilce_id", "ilce_method"]] = ilceler.apply(lambda r: pd.Series(match_ilce(r)), axis=1)
    ilceler.to_parquet(OUT / "ilce_match.parquet", index=False)
    ys = ys.merge(ilceler[["ilce_ID", "tkgm_ilce_id", "ilce_method"]], on="ilce_ID", how="left")

    # Muhtarlık eşleştirme.
    # Anahtar boşluksuz karşılaştırılır ("AŞAĞIBAŞKÖY" = "Aşağı Başköy").
    # Belde mahalleleri YSK'da "AYDINLAR-İSMET PAŞA MAH.", TKGM'de "Kilinçaslan/Cumhuriyet" ya da
    # yalnızca "Cumhuriyet" olabilir; her iki taraf için alternatif anahtarlar üretilir.
    def alt_keys_ysk(name, belde_id):
        k, _ = norm(name)
        keys = [k]
        if belde_id and "-" in name:
            keys.append(norm(name.split("-", 1)[1])[0])
        return [x.replace(" ", "") for x in keys if x]

    def alt_keys_tkgm(name):
        k, _ = norm(name)
        keys = [k]
        if "/" in name:
            keys.append(norm(name.split("/", 1)[1])[0])
            keys.append(norm(name.replace("/", " "))[0])
        return [x.replace(" ", "") for x in keys if x]

    tk["keys"] = tk["tkgm_mahalle_adi"].map(alt_keys_tkgm)
    tk["key"] = tk["keys"].str[0]
    tk_by_ilce = {k: g for k, g in tk.groupby("tkgm_ilce_id")}
    out = []
    for r in ys.itertuples():
        g = tk_by_ilce.get(r.tkgm_ilce_id)
        res = {"tkgm_mahalle_id": None, "tkgm_mahalle_adi": None, "method": "unmatched", "score": None, "n_candidates": 0}
        ykeys = alt_keys_ysk(r.muhtarlik_ADI or "", r.belde_ID)
        if g is not None and ykeys:
            # Öncelik: tam anahtar; bulunamazsa belde öneki atılmış / "/" sonrası anahtarlar
            same = g[g["keys"].map(lambda ks: ykeys[0] in ks)]
            if len(same) == 0 and len(ykeys) > 1:
                same = g[g["keys"].map(lambda ks: ykeys[1] in ks)]
            if len(same) > 1 and r.kind:
                same_t = same[same["kind"] == r.kind]
                same = same_t if len(same_t) else same
            if len(same) == 1:
                c = same.iloc[0]
                res.update(tkgm_mahalle_id=c.tkgm_mahalle_id, tkgm_mahalle_adi=c.tkgm_mahalle_adi, score=100,
                           method="exact" if (c.kind == r.kind or (c.kind == "" and r.kind == "mah")) else "exact_type",
                           n_candidates=1)
            elif len(same) > 1:
                res.update(method="ambiguous", n_candidates=len(same))
            else:
                best = process.extract(ykeys[-1], g["key"].tolist(), scorer=fuzz.ratio, limit=2)
                if best and best[0][1] >= 92 and (len(best) == 1 or best[1][1] < best[0][1]):
                    c = g.iloc[best[0][2]]
                    res.update(tkgm_mahalle_id=c.tkgm_mahalle_id, tkgm_mahalle_adi=c.tkgm_mahalle_adi,
                               method="fuzzy", score=best[0][1], n_candidates=1)
        out.append(res)
    ys = pd.concat([ys.reset_index(drop=True), pd.DataFrame(out)], axis=1)
    has_geom = set(tk.loc[tk["geometry_geojson"] != "null", "tkgm_mahalle_id"])
    ys["tkgm_geometri_var"] = ys["tkgm_mahalle_id"].isin(has_geom)
    ys.to_parquet(OUT / "muhtarlik_tkgm.parquet", index=False)

    # TKGM tarafında eşleşmeyen / birden çok kez eşleşen poligonlar
    used = ys["tkgm_mahalle_id"].dropna().value_counts()
    tk["ysk_eslesme_sayisi"] = tk["tkgm_mahalle_id"].map(used).fillna(0).astype(int)
    tk.drop(columns=["geometry_geojson"]).to_parquet(OUT / "tkgm_mahalle_attrs.parquet", index=False)

    print("YSK muhtarlık:", len(ys), "| TKGM poligon:", len(tk))
    print(ys["method"].value_counts().to_string())
    print("seçmen ağırlıklı:", (ys.groupby("method")["secmen"].sum() / ys["secmen"].sum()).round(4).to_string())
    print("ilçe eşleşme:", ilceler["ilce_method"].value_counts().to_dict())
    print("TKGM poligon kullanım:", tk["ysk_eslesme_sayisi"].value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
