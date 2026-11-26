# Arşiv yılları, analist indirmeleri, çevrimdışı kullanım

*26 Ekim 2026. İnceleme raporunun 5. maddesi.*

## 1. Arşiv yılları: yerel 1963, 1968, 1973, 1977

**Bulunan:** YSK sunucusunda sayfadan bağlantısız "Kesin Seçim Sonuçları" PDF'leri
(`docs/Mahalli/{yıl}/KesinSecimSonuclari/…`; adlar Wayback CDX dökümünden, 1973 için Vikipedi kaynakçası iz verdi).
Her yıl üç yarış: il genel meclisi, belediye başkanlığı, belediye meclisi — 12 PDF, `scripts/fetch_ysk_arsiv.py`,
`data/raw/ysk_arsiv/{yıl}/`, MANIFEST'te adres/zaman/SHA-256. Dosya adlarının yazımı yıla göre değişiyor
(1963 `İl`, 1968 `Başkanligi`, 1973 `Baskanlığı`).

**İçerik:** yalnız Türkiye toplamı — kayıtlı seçmen, oy kullanan, geçerli oy; partilerin oyu ve kazandığı üyelik/başkanlık
sayısı. `scripts/build_yerel_turkiye.py` → `sonuc/{yıl}/iller.json` (`yalniz_turkiye: true`, `iller: {}`). Parti adları
milletvekili verisindeki kısaltmalarla (AP, CHP, CKMP, YTP, CGP, MSP, MHP, TBP, …) renk ve seri sürekliliği için.

**Bulunamayan (açıkça):** 1963–1977 il, ilçe ve belediye sonuçları. DİE'nin basılı "Mahalli Seçimler Sonuçları"
ciltlerinde il tabloları var; dijital kopyası çevrim içi bulunamadı (TÜİK kütüphanesi, YSK, Wayback). Bu yüzden harita
bu yıllarda boyanmaz; kart, lejant ve düzey notu bunu söyler; değişim ve sürgüde bu yıllar listelenmez. 1930–1960 yerel
seçim sonuçları için hiçbir çevrim içi kaynak bulunamadı.

**Kaynak tutarsızlığı:** 1963 belediye başkanlığı ve belediye meclisi tablolarında parti satırlarının toplamı geçerli
oydan az (−75.938 ve −185.299); tablodaki bütün satırlar okundu. Değerler kaynaktaki gibi, kartta uyarı, denetimde kayıtlı
istisna (`tests/toplam_istisna.json`).

**Denetim:** 1973 İGM değerleri PDF ile (AP 3.208.235, CHP 3.726.041, geçerli 9.973.499, 1.915 üyelik); dört yıl × üç yarış.

## 2. Analist indirmeleri

`scripts/build_indirme.py` → `SECIM_DATA/indir/` (yayında `data/national/indir/`, her dosya < 25 MB, sitenin kendisinden):

- `{anahtar}/{anahtar}.parquet` — bütün düzeyler (Türkiye, il, ilçe, belde, mahalle), zstd.
- `{anahtar}/{anahtar}_{düzey}.csv.gz` — düzey başına CSV (UTF-8, virgül, nokta ondalık).
- `manifest.json` — dosyalar (satır, bayt, SHA-256), sütun açıklamaları, kaynaklar ve sınırlar.

Biçim: uzun (bir satır = birim × yarış × parti); sütunlar: seçim, yarış kodu/adı, düzey, il/ilçe/belde/muhtarlık kimliği ve
adı, o yılın kaynak kimliği ve 2024'e eşleştirme yöntemi, seçmen/oy kullanan/geçerli/geçersiz/sandık, parti, oy, oran,
aday, sandalye (milletvekili/üyelik/başkanlık), yenileme tarihi. Değerler sitedekiyle aynı (aynı dosyalardan); 2024'te
mahalle toplamları il toplamlarıyla birebir (denetlendi). 46 seçim, 166 MB; en büyüğü 2024 mahalle CSV'si (14 MB).

**Verilmeyen:** sınır geometrisi (GeoParquet). Mahalle sınırlarının bir bölümü TKGM'den ve yeniden dağıtım izni teyit
edilmedi (`data/raw/README.md`); birimler harita kimlikleriyle verilir, sınırla birleştirme kullanıcıya kalır.
Yenilenen seçimlerin iptal edilen ilk sonucu dosyada yok (sitede kartta var).

Arayüz: başlıktaki ↓ düğmesi → "İndir ve çevrimdışı" penceresi (seçili seçim önce, bütün seçimler, sütunlar, sınırlar).

## 3. Çevrimdışı kullanım

`web/sw.js` (service worker) ve `manifest.webmanifest` (ana ekrana eklenebilir uygulama, `ikon-192/512.png`).

| İstek | Yöntem |
|---|---|
| Sayfa | önce ağ, yoksa önbellek (yeni yayın hemen gelir) |
| `js/*.js?v=`, `turkiye.css?v=`, MapLibre, pmtiles, yazı tipi | önce önbellek (sürümlü adresler) |
| Sonuç verisi (`data/national/**`) | önbellekten hemen, arkada güncellenir |
| Sınır karoları (PMTiles, Range) | önce önbellek; anahtar `adres?__aralik=bytes=a-b` (Cache API 206 ve `#` parçasını saklamadığı için gövde 200 olarak saklanır, 206 olarak döner) |
| Altlık (OpenFreeMap) | gezilen karolar saklanır; stil yoksa ve ağ yoksa düz zemin stili, karo yoksa boş yanıt |

**Bu ili kaydet** (pencerede): ilin bütün seçimlerdeki `iller.json`, `ilceler.json`, `il{NN}.json` dosyaları ve 2024 il
kutusundaki z5–12 sınır karoları kalıcı önbelleğe (`karo-kayit`) alınır; daha yakın zoomda z12 karoları büyütülür.
Altlık toplu indirilmez (OpenFreeMap'e yük bindirmemek için); yalnız gezilen yerler. Gezinme önbellekleri sınırlıdır
(karo 4.000, altlık 3.000 kayıt; en eskisi silinir). "Hepsini sil" bütün veri önbelleklerini temizler.

İlk ziyarette sayfa service worker devreye girmeden yüklenir; service worker hazır olunca sayfa o ana kadar yüklediği
kaynakları bildirir ve önbelleğe alınır (yoksa bağlantısız ilk açılışta betikler ve altlık stili bulunamıyordu).

**Bilinen sınırlar:** veri "arkada güncellenir": yeni bir veri yayınından sonra ilk açılışta bir önceki veri görünebilir,
ikinci açılışta yenisi. Kaydedilen il listesi tarayıcı deposundadır (cihaz başına). Tarayıcı depolama baskısında
önbelleği silebilir; `navigator.storage.persist()` istenir.

**Denetim:** `tests/cevrimdisi.py` — Bayburt kaydedilir, ağ kesilir, sayfa 2019 il kartıyla yeniden açılır, mahalle
yakınlığında sınırlar çizilir ve boyanır (26 Ekim: 7/7).

## Yeniden üretme

```
python -X utf8 scripts/fetch_ysk_arsiv.py
python -X utf8 scripts/build_yerel_turkiye.py
python -X utf8 scripts/build_eslesme_sicili.py 1963 1968 1973 1977
python -X utf8 scripts/build_indirme.py          # bütün seçimler (≈ 4 dk)
python -X utf8 tests/cevrimdisi.py
```
