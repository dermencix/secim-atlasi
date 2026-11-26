"""Milletvekili sandalye dağılımı (2007–2023): Türkiye ve il bazında; iller.json'lara "sandalye" ve "mv" ekler.

2007, 2011: TÜİK "Milletvekili Genel Seçimleri 1923–2011" yayınının il tablosu (sandalye sütunu; parse_tuik_mv.py).
2011–2023: seçim çevresi sonuçlarından (iller.json il/çevre birimleri, YSK sandık toplamları) yeniden hesap:
  · çevre sandalye sayısı: YSK getIlList "secilecek_ADAY_SAYISI" (ham il_list.jsonl.gz)
  · ülke barajı: 2023'te %7, öncesinde %10; Türkiye geçerli oyu (yurt içi + yurt dışı + gümrük) üzerinden. İttifaktaki
    partiler için baraj ittifakın toplam oyuna uygulanır (2018 ve sonrası; ittifak oyu = üye partiler + yalnız ittifak oyu)
  · yurt dışı/gümrük oyları çevrelere dağıtılır: 2015 ve sonrası her partinin yurt dışı oyu, çevrenin yurt içi geçerli
    oyunun Türkiye yurt içi geçerli oyuna oranında; 2011'de (yalnız gümrük oyu) partinin çevredeki oyu oranında.
    Bağımsızlar yalnız çevredeki oyla yarışır. (Bu iki kural resmî sonucu birebir veren biçimlerdir; ikisi de denendi.)
  · her çevrede d'Hondt: barajı geçen listeler ve bağımsızlar (tek bölüm). 2018'de ittifak tek liste sayılır, ittifakın
    sandalyeleri üyeler arasında yine d'Hondt ile; 2023'te (2022 yasa değişikliği) ittifak yalnız barajı belirler,
    sandalye her partinin kendi oyuyla (yalnız ittifak oyu üyelere parti oyları oranında eklenir)
  · seçim sonrası YSK kararıyla değişen sandalyeler SONRAKI_KARAR'da (2011 Diyarbakır, Hatip Dicle)
  · ittifak üyelikleri aşağıda (YSK'ya bildirilen ittifak protokolleri); küçük ittifaklar barajı geçmediği için sonucu
    etkilemez
Denetim: hesap, resmî Türkiye dağılımıyla birebir aynı olmalı; 2011'de ayrıca TÜİK'in il il sandalyeleriyle. Tutmazsa durur.
  2011: TÜİK yayını · Haz. 2015, Kas. 2015, 2018: TESAV "Milletvekili genel seçim sonuçları grafikleri 1950–2018"
  (https://www.tesav.org.tr/wp-content/uploads/2018/11/7.-milletvekiligenelsecimsonuclarigrafikleri-1950-2018.pdf) ·
  2023: YSK kesin sonuç ilanı (RG 30.5.2023; https://www.ntv.com.tr/turkiye/milletvekili-secimi-kesin-sonuclari-aciklandi-hangi-partide-kac-milletvekili-yer-alacak,FSbRAZhOLEO9-AqLPatS_A)
Kullanım: python -X utf8 scripts/build_sandalye.py   (build_genel_results.py, build_mv2007.py, build_tuik_mv.py'den SONRA)
"""
import gzip
import heapq
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402
from match_mahalle import norm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
BAGIMSIZ = "Bağımsızlar (toplam)"
ITT_EK = " (yalnız ittifak)"
# (ham klasör, baraj, yurt dışı/gümrük dağıtımı, partinin kendi listesi mi)
YILLAR = {"mv2011": ("2011", 0.10, "parti", False), "mv2015h": ("2015h", 0.10, "cevre", False),
          "mv2015k": ("2015k", 0.10, "cevre", False), "mv2018": ("2018", 0.10, "cevre", False),
          "mv2023": ("2023", 0.07, "cevre", True)}
# Seçim sonrası YSK kararıyla değişen sandalye: 2011 Diyarbakır'da seçilen bağımsız Hatip Dicle'nin milletvekilliği
# YSK kararıyla (21.6.2011) düşürüldü, sandalye AK PARTİ listesinin sıradaki adayına geçti (TÜİK il tablosu da böyle).
SONRAKI_KARAR = {"mv2011": [(21, BAGIMSIZ, "AK PARTİ", "Hatip Dicle'nin milletvekilliği YSK kararıyla (21.6.2011) düşürüldü; sandalye AK PARTİ'ye geçti.")]}
ITTIFAK = {
    "mv2018": {"CUMHUR İTTİFAKI": ["AK PARTİ", "MHP"], "MİLLET İTTİFAKI": ["CHP", "İYİ PARTİ", "SAADET"]},
    "mv2023": {"CUMHUR İTTİFAKI": ["AK PARTİ", "MHP", "YENİDEN REFAH", "BBP"], "MİLLET İTTİFAKI": ["CHP", "İYİ PARTİ"],
               "EMEK VE ÖZGÜRLÜK İTTİFAKI": ["YEŞİL SOL PARTİ", "TİP"], "ATA İTTİFAKI": ["ZAFER PARTİSİ", "AP"],
               "SOSYALİST GÜÇ BİRLİĞİ İTTİFAKI": ["TKP", "SOL PARTİ", "TKH"]},
}
RESMI = {
    "mv2011": {"AK PARTİ": 327, "CHP": 135, "MHP": 53, BAGIMSIZ: 35},
    "mv2015h": {"AK PARTİ": 258, "CHP": 132, "MHP": 80, "HDP": 80},
    "mv2015k": {"AK PARTİ": 317, "CHP": 134, "HDP": 59, "MHP": 40},
    "mv2018": {"AK PARTİ": 295, "CHP": 146, "HDP": 67, "MHP": 49, "İYİ PARTİ": 43},
    "mv2023": {"AK PARTİ": 268, "CHP": 169, "YEŞİL SOL PARTİ": 61, "MHP": 50, "İYİ PARTİ": 43, "YENİDEN REFAH": 5, "TİP": 4},
}


def dhondt(oylar, n, tek=()):
    """oylar: {ad: oy}; n sandalye; 'tek' içindekiler (bağımsızlar) en çok 1 sandalye alır. Eşitlikte çok oy önce."""
    h = [(-v / 1, -v, ad, 1) for ad, v in oylar.items() if v > 0]
    heapq.heapify(h)
    s = {}
    for _ in range(n):
        if not h:
            break
        _, nv, ad, b = heapq.heappop(h)
        s[ad] = s.get(ad, 0) + 1
        if ad not in tek:
            heapq.heappush(h, (nv / (b + 1), nv, ad, b + 1))
    return s


def hesapla(anahtar, yd_yontem="parti", parti_listesi=False):
    kl, baraj = YILLAR[anahtar][:2]
    oz = json.loads((SD / "sonuc" / anahtar / "iller.json").read_text(encoding="utf-8"))
    partiler = set(oz["partiler"])
    itt = ITTIFAK.get(anahtar, {})
    uye = {p: a for a, ps in itt.items() for p in ps}
    ilist = [json.loads(json.loads(l)["body"]) for l in gzip.open(ROOT / f"data/raw/ysk_{kl}/t8/il_list.jsonl.gz", "rt", encoding="utf-8")][0]
    koltuk = {(x["il_ID"], x["il_ADI"]): x["secilecek_ADAY_SAYISI"] for x in ilist}
    # çevre birimleri
    cevre = []
    for p, i in oz["iller"].items():
        birimler = [(c["ad"], c["ana_sonuc"]) for c in i["cevreler"]] if i.get("cevreler") else [(i["ad"], i["ana_sonuc"])]
        for ad, u in birimler:
            n = koltuk.get((int(p), ad))
            assert n, (anahtar, p, ad)
            cevre.append((int(p), ad, n, dict(u["oylar"])))
    assert len(cevre) == len(koltuk), (anahtar, len(cevre), len(koltuk))
    yd = dict(oz["turkiye"]["8_yurtdisi"]["oylar"]) if "8_yurtdisi" in oz["turkiye"] else {}
    toplam_gecerli = oz["turkiye"]["8_toplam"]["gecerli"] if "8_toplam" in oz["turkiye"] else oz["turkiye"]["8"]["gecerli"]
    # yurt içi parti toplamları ve yurt dışının çevrelere dağıtımı (parti oyları oranında)
    yi_top = {}
    for *_, o in cevre:
        for a, v in o.items():
            yi_top[a] = yi_top.get(a, 0) + v
    ulusal = {a: yi_top.get(a, 0) + yd.get(a, 0) for a in set(yi_top) | set(yd)}
    yi_gecerli = sum(yi_top.values())
    def itt_toplam(a):
        return sum(ulusal.get(p, 0) for p in itt[a]) + ulusal.get(a + ITT_EK, 0)
    gecen_itt = {a for a in itt if itt_toplam(a) >= baraj * toplam_gecerli}
    gecen_parti = {p for p in partiler if p not in uye and ulusal.get(p, 0) >= baraj * toplam_gecerli}
    il_s, tr_s = {}, {}
    for p, ad, n, o in cevre:
        if yd_yontem == "parti":  # partinin yurt dışı oyu, partinin çevre oyları oranında
            oy = {a: v + (yd.get(a, 0) * v / yi_top[a] if yi_top.get(a) else 0) for a, v in o.items()}
        else:  # yurt dışı oyları, çevrenin yurt içi geçerli oyunun Türkiye yurt içi geçerli oyuna oranında
            pay = sum(o.values()) / yi_gecerli
            oy = {a: v + yd.get(a, 0) * pay for a, v in o.items()}
            for a, v in yd.items():
                if a not in oy and (a in partiler or a.endswith(ITT_EK)):
                    oy[a] = v * pay
        liste, tek = {}, set()
        for a, v in oy.items():
            if a.endswith(ITT_EK):
                if parti_listesi:  # yalnız ittifak oyu üyelere parti oyları oranında
                    ia = a[: -len(ITT_EK)]
                    if ia in gecen_itt:
                        top = sum(oy.get(q, 0) for q in itt[ia]) or 1
                        for q in itt[ia]:
                            liste[q] = liste.get(q, 0) + v * oy.get(q, 0) / top
                    continue
                if a[: -len(ITT_EK)] in gecen_itt:
                    liste[a[: -len(ITT_EK)]] = liste.get(a[: -len(ITT_EK)], 0) + v
            elif a in uye:
                if uye[a] in gecen_itt:
                    if parti_listesi:  # 2022 sonrası: ittifak yalnız baraj için; sandalye partinin kendi oyuyla
                        liste[a] = liste.get(a, 0) + v
                    else:
                        liste[uye[a]] = liste.get(uye[a], 0) + v
            elif a in partiler:
                if a in gecen_parti:
                    liste[a] = v
            else:  # bağımsız aday
                liste["B:" + a] = v
                tek.add("B:" + a)
        s = dhondt(liste, n, tek)
        sonuc = {}
        for a, k in s.items():
            if a in itt:  # ittifakın sandalyeleri üyeler arasında
                for q, kk in dhondt({q: oy.get(q, 0) for q in itt[a]}, k).items():
                    sonuc[q] = sonuc.get(q, 0) + kk
            elif a.startswith("B:"):
                sonuc[BAGIMSIZ] = sonuc.get(BAGIMSIZ, 0) + k
            else:
                sonuc[a] = sonuc.get(a, 0) + k
        assert sum(sonuc.values()) == n, (anahtar, ad, sonuc, n)
        for a, k in sonuc.items():
            il_s.setdefault(p, {})[a] = il_s.setdefault(p, {}).get(a, 0) + k
            tr_s[a] = tr_s.get(a, 0) + k
    for p, eski, yeni, _ in SONRAKI_KARAR.get(anahtar, []):
        for s in (il_s[p], tr_s):
            s[eski] -= 1
            s[yeni] = s.get(yeni, 0) + 1
            if not s[eski]:
                del s[eski]
    return oz, il_s, tr_s, sum(n for _, _, n, _ in cevre)


def tuik_sandalye(yil):
    """TÜİK il tablosu: {il adı (yayındaki): {parti: sandalye}}, Türkiye."""
    d = pd.read_csv(SD / "staging/tuik_mv/mv_il.csv.gz")
    x = d[(d.yil == yil) & (d.kalem == "C")].dropna(subset=["deger"])
    out = {}
    for r in x.itertuples():
        if r.deger > 0:
            out.setdefault(r.il, {})[BAGIMSIZ if r.parti == "BĞMZ" else r.parti] = int(r.deger)
    return out


def plaka_bul(oz, ad):
    k = norm(ad.split("(")[0])[0].replace(" ", "")
    es = {"AFYON": "AFYONKARAHISAR", "ICEL": "MERSIN", "KMARAS": "KAHRAMANMARAS", "URFA": "SANLIURFA"}
    k = es.get(k, k)
    m = [p for p, i in oz["iller"].items() if norm(i["ad"])[0].replace(" ", "") == k]
    assert len(m) == 1, (ad, m)
    return m[0]


def yaz_sandalye(anahtar, oz, il_s, tr_s, toplam):
    for p, s in il_s.items():
        u = oz["iller"][str(p)]["ana_sonuc"]
        u["sandalye"] = dict(sorted(s.items(), key=lambda x: -x[1]))
        u["mv"] = sum(s.values())
    for t in ("8", "8_toplam"):
        if t in oz["turkiye"]:
            oz["turkiye"][t]["sandalye"] = dict(sorted(tr_s.items(), key=lambda x: -x[1]))
            oz["turkiye"][t]["mv"] = toplam
    yaz(SD / "sonuc" / anahtar / "iller.json", oz)


def main():
    hata = []
    # 2007: TÜİK il sandalyeleri (sandık verisi tutanaktan; sandalye yayından)
    oz = json.loads((SD / "sonuc/mv2007/iller.json").read_text(encoding="utf-8"))
    t = tuik_sandalye(2007)
    tr = t.pop("TÜRKİYE")
    il_s = {int(plaka_bul(oz, ad)): s for ad, s in t.items()}
    assert sum(sum(s.values()) for s in il_s.values()) == sum(tr.values()) == 550
    yaz_sandalye("mv2007", oz, il_s, tr, 550)
    print("mv2007 (TÜİK):", tr)
    for anahtar in YILLAR:
        _, _, yd_yontem, parti_listesi = YILLAR[anahtar]
        oz, il_s, tr_s, toplam = hesapla(anahtar, yd_yontem, parti_listesi)
        for p, _, _, not_ in SONRAKI_KARAR.get(anahtar, []):
            oz.setdefault("il_notlari", {}).setdefault(str(p), [])
            if not_ not in oz["il_notlari"][str(p)]:
                oz["il_notlari"][str(p)].append(not_)
        resmi = RESMI[anahtar]
        ok = tr_s == resmi
        print(f"{anahtar}: hesap {dict(sorted(tr_s.items(), key=lambda x: -x[1]))} · resmî {'AYNI' if ok else resmi}")
        if not ok:
            hata.append(anahtar)
        if anahtar == "mv2011":  # TÜİK il il
            t = tuik_sandalye(2011)
            t.pop("TÜRKİYE")
            tu = {int(plaka_bul(oz, ad)): s for ad, s in t.items()}
            fark = {p: (il_s.get(p), tu.get(p)) for p in set(il_s) | set(tu) if il_s.get(p) != tu.get(p)}
            print("   2011 il il TÜİK ile:", "AYNI" if not fark else fark)
            if fark:
                hata.append("mv2011 il")
        if anahtar not in hata:
            yaz_sandalye(anahtar, oz, il_s, tr_s, toplam)
    if hata:
        raise SystemExit(f"resmî dağılımla tutmayan: {hata} (yazılmadı)")


if __name__ == "__main__":
    main()
