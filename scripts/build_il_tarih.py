"""Tarihsel il sınırları: her il düzeyi milletvekili seçimi için o yılın illerini 2024 il/ilçe poligonlarından kurar.

Girdi:
  data/reference/il_tarihce.json       1950 sonrası kurulan illerin kuruluş tarihleri ve ilçelerinin önceki illeri (kaynaklı)
  data/reference/il_tarihce_1923.json  1923–1939 kanunları (877, 2197, 2885, 3711 …): kaldırılan/kurulan iller ve kaza
                                       aktarımları, eski iller (Çatalca, Ergani, Gelibolu, Kozan, Siverek, Şebinkarahisar,
                                       Cebelibereket) ve Türkiye dışındaki alan (1939 öncesi Hatay)
  ~/secim-build/out/il.geojsonl, ilce.geojsonl  2024 il ve ilçe poligonları (build_national_boundaries.py; WSL)
  SECIM_DATA/sonuc/mv{yıl}/iller.json  o yılın il listesi (TÜİK yayını) — tutarlılık denetimi
Kural: her olay, 2024 ilçelerinin olaydan hemen önceki ilini verir. Bir seçim için seçim tarihinden SONRAKİ olaylar yeniden
eskiye uygulanır (en eski olayın "önceki" değeri kalır). onceki = null: o yıl Türkiye dışında (çizilmez). Sonuçta çıkan il
listesi o yılın TÜİK il listesiyle (eski iller dahil) birebir aynı olmalı (assert).
Geometri: tarihsel il = 2024 il poligonlarının birleşimi (haritada bugün çizilen sınırlar). Bölünen bir 2024 ili (ör. Eşme
Manisa'ya, kalan Uşak Kütahya'ya) ilçe poligonlarıyla kesilir: azınlık parçası il ∩ ilçeler, kalan il − parçalar. TKGM il ve
ilçe poligonları birbirini tam örtmediği için ilçelerden doğrudan birleştirme iller arasında boşluk bırakır; bu yol bırakmaz.
Sınırlama: ilçe/kaza sınırlarının kendi değişiklikleri kapsanmaz; o dönemin kazası bugünkü ilçelerle yaklaşık temsil edilir.
Çıktı: SECIM_DATA/sinir_tarih/il_{sürüm}.json (GeoJSON; + .gz, serve.py gzip için .json); ilgili iller.json'lara
"il_surum", il başına "ek_alan", "ek_dogrulanmadi" ve birleşik sınırdan "bbox". Eski iller iller.json'a kendi kimlikleriyle
(Cebelibereket 80, diğerleri 101–106) birim olarak eklenir ve il{kimlik}.json yazılır. Bugünkü il düzenine eşit yıllar
sürüm almaz.
Kullanım: python -X utf8 scripts/build_il_tarih.py   (build_tuik_mv.py / build_tuik_sandalye.py'den SONRA)
"""
import gzip
import getpass
import json
import os
import sys
from pathlib import Path

from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_national_results import yaz  # noqa: E402
from build_tuik_mv import TARIH  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SD = Path(os.environ.get("SECIM_DATA", Path.home() / "secim-data"))
GEO_DIR = Path(os.environ.get("SINIR_OUT", rf"\\wsl.localhost\Ubuntu\home\{os.environ.get('WSL_USER', getpass.getuser())}\secim-build\out"))
KIRINTI = 3e-3  # kesimde ilçe/il poligon uyumsuzluğundan kalan küçük parçalar (~30 km² altı) komşu parçaya verilir
DISARI = "dışarı"  # onceki = null (Türkiye dışında) için iç anahtar


def parcala(g):
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and not x.is_empty]


def kirinti_ver(pp):
    """{hedef il: geometri} — her parçanın en büyüğü dışındaki küçük bileşenleri, en uzun ortak kenarı paylaştığı parçaya."""
    for p in list(pp):
        bil = sorted(parcala(pp[p]), key=lambda x: -x.area)
        kucuk = [x for x in bil[1:] if x.area < KIRINTI]
        for x in kucuk:
            komsu = max((q for q in pp if q != p), key=lambda q: x.buffer(1e-4).intersection(pp[q]).area, default=None)
            if komsu is not None and x.buffer(1e-4).intersects(pp[komsu]):
                pp[komsu] = unary_union([pp[komsu], x])
                pp[p] = pp[p].difference(x.buffer(1e-9))
    return pp


def delik_doldur(g, digerleri):
    """Birleşen 2024 illerinin arasında kalan iç boşluklar: başka bir ilin alanı değilse doldurulur."""
    out = []
    for x in parcala(g):
        ic = []
        for r in x.interiors:
            h = Polygon(r)
            if digerleri.intersection(h).area > 0.5 * h.area:  # gerçek iç bölge (başka il)
                ic.append(r)
        out.append(Polygon(x.exterior, ic))
    return unary_union(out)


AY = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6, "Temmuz": 7, "Ağustos": 8, "Eylül": 9,
      "Ekim": 10, "Kasım": 11, "Aralık": 12}
SECIM_TARIHI = {1946: "1946-07-21"}
for y, t in TARIH.items():
    g, a, yy = t.split()
    SECIM_TARIHI[y] = f"{yy}-{AY[a]:02d}-{int(g):02d}"
# yerel seçimler (anahtar = yıl): il düzeyi yıllar ve il listesi bugünkünden farklı olan yıllar
YEREL_TARIHI = {1984: "1984-03-25", 1989: "1989-03-26", 1994: "1994-03-27", 1999: "1999-04-18", 2004: "2004-03-28"}


def il_duzeni(tarih, olaylar, ilc24):
    """O tarihteki il düzeni: {2024 ilçe kimliği: il (plaka / eski il kimliği / DISARI)}, {ilçe: doğrulanmadı mı}."""
    atama = {int(k): v["il"] for k, v in ilc24.items()}
    dogr = {}
    for t, _, akt in sorted(olaylar, key=lambda e: e[0], reverse=True):
        if t <= tarih:
            continue
        for k, onceki, d in akt:
            atama[k] = onceki
            dogr[k] = d
    return atama, dogr


def olaylari_oku(ilc24, il24):
    """İki referans dosyasını tek biçime çevirir: [(tarih, ad, [(ilçe_id, önceki, doğrulanmadı)])]."""
    ref = json.loads((ROOT / "data/reference/il_tarihce.json").read_text(encoding="utf-8"))["olaylar"]
    eski = json.loads((ROOT / "data/reference/il_tarihce_1923.json").read_text(encoding="utf-8"))
    kim = {(il24[str(v["il"])]["ad"], v["ad"]): int(k) for k, v in ilc24.items()}
    olaylar = []
    for e in ref:  # il kuruluşları: ilin bütün 2024 ilçeleri
        adlar = {v["ad"] for v in ilc24.values() if v["il"] == e["il"]}
        for a in list(e.get("ilceler", {})) + e.get("dogrulanmadi", []):
            assert a in adlar, (e["ad"], a, sorted(adlar))
        akt = [(int(k), e.get("ilceler", {}).get(v["ad"], e["varsayilan_onceki"]), v["ad"] in e.get("dogrulanmadi", []))
               for k, v in ilc24.items() if v["il"] == e["il"]]
        olaylar.append((e["tarih"], e["ad"], akt))
    for e in eski["olaylar"]:  # kaza aktarımları
        akt, gorulen = [], set()
        for a in e["aktarim"]:
            for ad in a["ilceler"]:
                il_ad, ilce_ad = ad.split("/", 1)
                k = kim.get((il_ad, ilce_ad))
                assert k is not None, (e["ad"], ad)
                assert k not in gorulen, (e["ad"], "iki kez", ad)
                gorulen.add(k)
                akt.append((k, DISARI if a["onceki"] is None else a["onceki"], bool(a.get("dogrulanmadi"))))
        olaylar.append((e.get("harita_tarihi", e["tarih"]), e["ad"], akt))
    for y, t in eski["secim_tarihleri"].items():
        if y.isdigit():
            SECIM_TARIHI.setdefault(int(y), t)
    return olaylar, {int(k): v for k, v in eski["eski_iller"].items()}


def main():
    ilc24 = json.loads((SD / "sonuc/2024/ilceler.json").read_text(encoding="utf-8"))["ilceler"]
    il24 = json.loads((SD / "sonuc/2024/iller.json").read_text(encoding="utf-8"))["iller"]
    olaylar, eski_iller = olaylari_oku(ilc24, il24)
    eski_tuik = {v["tuik"]: k for k, v in eski_iller.items()}

    def oku(ad):
        with open(GEO_DIR / ad, encoding="utf-8") as f:
            return {int(ft["id"]): shape(ft["geometry"]) for ft in map(json.loads, f)}
    geo, ilgeo = oku("ilce.geojsonl"), oku("il.geojsonl")
    assert len(geo) == len(ilc24) and len(ilgeo) == 81, (len(geo), len(ilc24), len(ilgeo))
    OUT = SD / "sinir_tarih"
    OUT.mkdir(parents=True, exist_ok=True)
    surumler = {}
    secimler = sorted([(t, f"mv{y}") for y, t in SECIM_TARIHI.items()] + [(t, str(y)) for y, t in YEREL_TARIHI.items()])
    for tarih, anahtar in secimler:
        yil = int(anahtar.removeprefix("mv"))
        f = SD / "sonuc" / anahtar / "iller.json"
        if not f.exists():
            continue
        atama, dogr = il_duzeni(tarih, olaylar, ilc24)
        imza = tuple(sorted(atama.items(), key=str))
        oz = json.loads(f.read_text(encoding="utf-8"))
        if all(p == ilc24[str(k)]["il"] for k, p in atama.items()):  # bugünkü il düzeni: 2024 sınırları kullanılır
            if oz.pop("il_surum", None) is not None:
                for u in oz["iller"].values():
                    u.pop("ek_alan", None); u.pop("ek_dogrulanmadi", None)
                yaz(f, oz)
            print(f"{anahtar}: bugünkü il düzeni")
            continue
        # TÜİK il listesi: iller + bugün il olmayan eski iller (kimlikleriyle)
        tuik = {int(p) for p in oz["iller"]} | {eski_tuik[e["ad"]] for e in oz.get("eski_iller", [])}
        bizim = {p for p in atama.values() if p != DISARI}
        assert tuik == bizim, (yil, "TÜİK'te olup bizde olmayan", sorted(tuik - bizim), "bizde olup TÜİK'te olmayan", sorted(bizim - tuik))
        surum = next((s for s, (im, *_) in surumler.items() if im == imza), None)
        if surum is None:
            surum = str(yil)
            parcalar = {}
            for q, g24 in ilgeo.items():  # 2024 ili q'nun alanı o yılın hangi il(ler)ine düşüyor
                hedef = {}
                for k, v in ilc24.items():
                    if v["il"] == q:
                        hedef.setdefault(atama[int(k)], []).append(int(k))
                if len(hedef) == 1:
                    parcalar.setdefault(next(iter(hedef)), []).append(g24)
                    continue
                ana = max(hedef, key=lambda p: sum(geo[k].area for k in hedef[p]))
                pp = {p: g24.intersection(unary_union([geo[k] for k in ks])) for p, ks in hedef.items() if p != ana}
                pp[ana] = g24.difference(unary_union(list(pp.values())))
                for p, g in kirinti_ver(pp).items():
                    parcalar.setdefault(p, []).append(g)
            parcalar.pop(DISARI, None)
            fts, bbox = [], {}
            surumler[surum] = (imza, [], bbox)
            birlesik = {p: unary_union(v) for p, v in parcalar.items()}
            for p in sorted(birlesik):
                g = delik_doldur(birlesik[p], unary_union([v for q, v in birlesik.items() if q != p]))
                bbox[p] = [round(x, 4) for x in g.bounds]
                fts.append({"type": "Feature", "id": p, "properties": {"plaka": p}, "geometry": mapping(g)})
            b = json.dumps({"type": "FeatureCollection", "features": fts}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            (OUT / f"il_{surum}.json").write_bytes(b)
            (OUT / f"il_{surum}.json.gz").write_bytes(gzip.compress(b, 9, mtime=0))
            print(f"sürüm {surum}: {len(fts)} il · {len(b) / 1e6:.1f} MB (gz {len(gzip.compress(b, 9)) / 1e6:.2f} MB)")
        surumler[surum][1].append(anahtar)
        # eski iller: iller.json'a birim olarak (milletvekili sayısı) + boş il dosyası
        for e in oz.get("eski_iller", []):
            p = eski_tuik[e["ad"]]
            if str(p) in oz["iller"] and not oz["iller"][str(p)].get("eski_il"):
                raise SystemExit(f"{anahtar}: {p} hem il hem eski il")
            ornek = next(u for u in oz["iller"].values() if not u.get("eski_il"))["ana_sonuc"]
            oz["iller"][str(p)] = {"ad": eski_iller[p]["ad"], "kaynak_etiket": [e["ad"]], "bb": False, "ana": 8, "bbox": None,
                                   "ilce_sayisi": None, "eski_il": True, "bugun_il": e["bugun_il"],
                                   "ana_sonuc": {**{k: None for k in ornek}, "mv": e["mv"], "sandalye": {}, "oylar": [], "sandalye_verisi": True}}
            fil = SD / "sonuc" / anahtar / f"il{p:02d}.json"
            yaz(fil, {"il": p, "ad": eski_iller[p]["ad"], "ana": 8, "yil": anahtar, "mahalle_yok": True, "sadece_il": True,
                      "birimler": {}, "adaylar": {}, "muhtarlik": {}, "sinirsiz": [], "beldeler": {}, "haritada_yok": []})
        # iller.json: sürüm ve il başına bugünkü başka illerden gelen alan
        oz["il_surum"] = surum
        # "İller 2024 sınırlarıyla çizilir" notu (build_tuik_mv / build_tuik_sandalye) bu yıllarda geçersiz
        eski = [n for n in oz["notlar"] if n.startswith(("İller 2024 sınırlarıyla", "İl sınırları o yılın il düzenine"))]
        yeni_not = (f"İl sınırları o yılın il düzenine göre ({len(tuik)} il"
                    f"{', bugün il olmayan eski iller dahil' if oz.get('eski_iller') else ''}): bugünkü il ve ilçe sınırları, "
                    "kanunlarla belirlenen bağlılıklara göre birleştirildi (data/reference/il_tarihce*.json). İlçe/kaza "
                    "sınırlarının kendi değişiklikleri kapsanmaz; bu yüzden il alanları yaklaşıktır.")
        if any(p == DISARI for p in atama.values()):
            yeni_not += " O yıl Türkiye dışında kalan alan (1939 öncesi Hatay'ın büyük kısmı) çizilmez."
        if any("il adları kaynaktaki gibidir" in n for n in eski):
            yeni_not += " İl adları kaynaktaki gibidir (ör. Adana (Seyhan))."
        oz["notlar"] = [n for n in oz["notlar"] if n not in eski]
        oz["notlar"].insert(1, yeni_not)
        for p_str, u in oz["iller"].items():
            p = int(p_str)
            u["bbox"] = surumler[surum][2][p]
            ek, dg = {}, []
            for k, q in atama.items():
                il_simdi = ilc24[str(k)]["il"]
                if q == p and (il_simdi != p or u.get("eski_il")):
                    ek.setdefault(il24[str(il_simdi)]["ad"], []).append(ilc24[str(k)]["ad"])
                if q == p and dogr.get(k):
                    dg.append(f"{ilc24[str(k)]['ad']} ({il24[str(il_simdi)]['ad']})")
            if ek:
                tum = {ad: sum(1 for v in ilc24.values() if il24[str(v["il"])]["ad"] == ad) for ad in ek}
                u["ek_alan"] = [ad if len(ilc) == tum[ad] else f"{ad} ({', '.join(sorted(ilc))})" for ad, ilc in sorted(ek.items())]
            else:
                u.pop("ek_alan", None)
            if dg:
                u["ek_dogrulanmadi"] = sorted(dg)
            else:
                u.pop("ek_dogrulanmadi", None)
        yaz(f, oz)
    (OUT / "surumler.json").write_text(json.dumps({s: v[1] for s, v in surumler.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("sürümler:", {s: v[1] for s, v in surumler.items()})


if __name__ == "__main__":
    main()
