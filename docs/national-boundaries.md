# Türkiye Geneli Sınır Katmanı (2024 muhtarlıkları)

*17 Ekim 2026 · Adım 1: ülke geneli mahalle/köy, ilçe ve il sınırları + tek PMTiles arşivi. Sonuçların ülke geneline taşınması (adım 2) bu belgenin kapsamında değil.*

## Özet

| Ölçüt | Değer |
|---|---|
| YSK muhtarlık (cezaevi hariç) | 50.326 |
| Sınırı çizilen muhtarlık | **43.720** |
| **Seçmen ağırlıklı kapsama** | **%91,1** |
| İl / ilçe poligonu | 81 / 973 (tamamı) |
| OSM–TKGM örtüşmesi (her ikisi varsa, medyan IoU) | 0,918 (n = 9.811) |
| Karo arşivi | `turkiye.pmtiles` 101 MB, z0–13, en büyük karo 178 KB (gzip) |
| Ülke görünümünde ilk yük | 5 istek, 63 KB |
| Tüm hattın süresi (WSL, 12 çekirdek) | OSM çıkarımı 34 sn + sınır seçimi ≈ 95 sn + tippecanoe ≈ 65 sn |

Kontrol sayfası: `web/sinir.html` (il kapsama haritası, mahalle sınır kaynağı, çakışma işaretleri, il tablosu).

## Kaynaklar

| Kaynak | Kullanım | Tarih |
|---|---|---|
| OSM — Geofabrik `turkey-latest.osm.pbf` (651 MB, md5 doğrulandı) | admin_level 8 (mahalle/köy) birincil; 4/6 yalnızca il/ilçe yedeği | 17.10.2026 |
| TKGM CBS API (önceden indirilmiş) | mahalle/köy yedeği; il ve ilçe sınırlarının ana kaynağı | 16.10.2026 |
| YSK 2024 sandık verisi | muhtarlık evreni ve seçmen ağırlıkları | 16.10.2026 |

Provenance: `data/raw/MANIFEST.jsonl` (Geofabrik satırı). Büyük dosyalar proje dışında: WSL `~/secim-build/`, karo arşivi `%USERPROFILE%\secim-data\turkiye.pmtiles`.

## Yöntem

1. **OSM çıkarımı** (`scripts/osm_extract_admin.py`, pyosmium): `boundary=administrative`, admin_level 4/6/8 alanları. 14.975 poligon; 2 ilişkinin geometrisi kurulamadı ve atlandı.
2. **Eşleştirme** (`scripts/build_national_boundaries.py`):
   - Her OSM mahalle poligonunun yüzey noktası bir TKGM ilçe poligonuna yerleştirilir.
   - Eşleştirme ilçe içinde normalize adla yapılır (Türkçe büyük harf, ASCII katlama, "MAH./KÖYÜ" ekleri atılır, boşluklar silinir).
   - Belde mahallelerinde "BELDE-" öneki atılmış ikinci bir anahtar da denenir. Birden çok aday varsa eşleşme yapılmaz.
   - OSM'de 13.864 mahalle poligonu var; 13.266 YSK muhtarlığı OSM'le eşleşti.
3. **Paylaşımlı poligon**:
   - Bir poligonu birden çok muhtarlık talep ederse, poligon tek "güçlü" adaya verilir: belde dışı ve tam adla (önek atılmadan) eşleşen, TKGM'de ise `exact` eşleşmiş olan.
   - Güçlü aday yoksa ya da birden fazlaysa poligon kimseye verilmez (158 muhtarlık).
4. **Seçim ve kalite sınıfı**: önce OSM, yoksa TKGM, ikisi de yoksa sınır yok. Sınıflar aşağıdaki tabloda.
5. **İlçe kadastro riski**: aşağıdaki iki koşuldan biri tutan 396 ilçede, yalnızca TKGM sınırı olan mahalleler `tkgm_riskli` olarak işaretlenir.
   - İlçede OSM ve TKGM sınırı birlikte olan mahallelerin medyan IoU'su < 0,6.
   - İlçedeki TKGM birim sayısı, YSK mahalle sayısının %70'inden az.
6. **Çakışma**:
   - Seçilen poligon çiftleri arasında, küçük poligonun %5'inden fazlası örtüşüyorsa işaretlenir: `kismi`, `kapsanan` ya da `kapsayan` (> %95 örtüşme).
   - Geometri değiştirilmez. Karoda büyük poligon önce yazılır (`--order-largest-first`); böylece eski üst poligonun içindeki yeni mahalle üstte görünür ve tıklanabilir kalır.
7. **İl/ilçe**:
   - Kaynak TKGM. TKGM geometrisi boş olanlar için OSM yedeği kullanıldı (aşağıdaki tabloda).
   - Kemalpaşa'nın iki OSM adayı vardı (İzmir ve Artvin); doğru olan, ilin içinde kalan seçilerek belirlendi.
8. **Karolar** (`scripts/wsl/build_tiles.sh`, tippecanoe 2.82):
   - Zoom aralıkları: il z0–10, ilçe z5–12, mahalle z8–13.
   - Ayarlar: `--detect-shared-borders`, `--no-tiny-polygon-reduction`, poligon düşürme kapalı.
   - Üç katman `tile-join` ile tek `turkiye.pmtiles` arşivinde birleştirilir.
   - Feature id'ler: mahalle = YSK `muhtarlik_ID`, ilçe = YSK `ilce_ID`, il = plaka.
   - Karodaki öznitelikler: `il`, `ilce`, `ad`, `k` (kalite sınıfı), `c` (çakışma türü).

| İl/ilçe | Kaynak |
|---|---|
| Kırşehir (il), Aksaray (il) | OSM r154452, r154454 (TKGM il geometrisi boş) |
| Kırşehir Merkez, Aksaray/Ortaköy | OSM r1830538, r1246396 (TKGM ilçe geometrisi boş) |
| Artvin/Kemalpaşa | OSM r8101358 (TKGM'de ilçe adı eşleşmedi) |

## Kalite sınıfları

| Sınıf | Anlamı | Muhtarlık | Seçmen payı |
|---|---|---:|---:|
| `osm_dogrulandi` | OSM, TKGM ile IoU ≥ 0,8 | 6.601 | %20,2 |
| `osm` | OSM (TKGM yok ya da uyumsuz) | 6.548 | %49,6 |
| `tkgm_koy` | yalnız TKGM, köy | 14.052 | %4,4 |
| `tkgm` | yalnız TKGM, mahalle, riskli olmayan ilçe | 10.511 | %10,7 |
| `tkgm_riskli` | yalnız TKGM, mahalle, kadastro riski taşıyan ilçe | 6.008 | %6,2 |
| `yok` | sınır yok | 6.606 | %8,9 |

Sınırsız kalma nedenleri:
- **Eşleşme yok:** 4.858 muhtarlık (seçmenlerin %6,5'i).
- **TKGM'de eşleşti ama geometri boş:** 1.412 (%1,8).
- **Paylaşımlı:** 158 (%0,2).
- **Belirsiz:** 178 (%0,4).

## İl bazında

- Medyan il kapsaması %87,2.
- 15 il %95'in üzerinde (İzmir %99,6, Ordu %99,5, İstanbul %98,9, Ankara %98,9, Gaziantep %98,8).
- 13 il %75'in altında. En düşükler: Kırşehir %61,7, Yalova %62,4, Aksaray %63,0, Yozgat %67,8, Iğdır %68,1, Muş %70,0, Siirt %70,5, Hatay %70,5.
- Tam tablo: `data/staging/national/il_kapsama.csv`.

Düşük kapsamanın tipik nedenleri:
- **Kırşehir merkez:** TKGM mahalle geometrileri boş, OSM'de de bu mahalleler yok.
- **Yalova/Çiftlikköy:** iki kaynakta da eşleşme yok.
- **Aksaray:** TKGM'de kadastro riski var, OSM payı düşük.

## Çözülmemiş sorunlar

1. **%8,9 seçmen sınırsız.** Sonuçları gösterilecek ama haritada çizilemeyecek; prototipteki "haritada gösterilemeyenler" listesi bu durumu zaten karşılıyor. Kapanması için şunlardan biri gerekiyor: TUCBS/MAKS ya da belediye CBS katmanı, il bazında OSM'ye katkı veya manuel sayısallaştırma.
2. **%6,2 seçmen kadastro riskli TKGM sınırında.** Sınır idari mahalleden farklı olabilir. Arayüzde uyarı olarak gösterilmeli.
3. **%49,6 seçmen yalnız OSM sınırında**; bu sınırlar resmî kaynakla doğrulanmadı. OSM'in güncelliği mahalleden mahalleye değişiyor.
4. **Çakışma:** 3.337 muhtarlık işaretli (kısmi 2.952, kapsanan 251, kapsayan 134). Kapsayan poligonlar büyük olasılıkla güncellenmemiş eski üst sınırlar. Geometri düzeltmesi bilinçli olarak yapılmadı.
5. **Karışık kaynak sınırları** (OSM komşusu TKGM olan mahalle) birebir oturmuyor; küçük şeritler ve boşluklar var. Bu topolojik olarak temiz bir kaplama değil.
6. **Lisans/hukuk:** OSM verisi ODbL (atıf ve aynı lisansla paylaşma şartı), TKGM'nin yeniden dağıtım statüsü belirsiz (14.10.2026 yönetmeliği). Kamuya açık yayından önce teyit edilmeli.

## Yeniden üretme

```bash
# WSL (Ubuntu) — bir kez
bash scripts/wsl/setup.sh
# OSM verisi (WSL): ~/secim-build/raw/turkey-latest.osm.pbf  ← https://download.geofabrik.de/europe/turkey-latest.osm.pbf
~/secim-build/.venv/bin/python scripts/osm_extract_admin.py
~/secim-build/.venv/bin/python scripts/build_national_boundaries.py
bash scripts/wsl/build_tiles.sh            # → %USERPROFILE%\secim-data\turkiye.pmtiles
~/secim-build/.venv/bin/python scripts/pmtiles_stats.py ~/secim-build/out/turkiye.pmtiles ~/secim-build/out/karo_istatistik.json
~/secim-build/.venv/bin/python scripts/build_sinir_meta.py
```

Windows'tan çalıştırırken Git Bash yol dönüşümünü kapatın:

```bash
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash /mnt/c/<proje klasörü>/scripts/wsl/build_tiles.sh
```

Sunucu (`scripts/serve.py`) `/data/national/…` yolunu `%USERPROFILE%\secim-data` klasöründen sunar (`SECIM_DATA` ortam değişkeniyle değiştirilebilir).
