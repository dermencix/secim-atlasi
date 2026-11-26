# data/raw — ham veri ve kaynak kaydı

Bu klasördeki dosyalar indirildiği haliyle saklanır, **elle düzenlenmez**. Her HTTP yanıtı için
kaynak URL, indirme zamanı (UTC), HTTP durumu ve gövdenin SHA-256 özeti kaydedilir.

İndirme tarihi: **16 Ekim 2026** (10:26–11:20 UTC arası). Toplam ≈ 8.500 HTTP isteği.

| Klasör | Kaynak | İçerik | Biçim | İndiren betik |
|---|---|---|---|---|
| `ysk_2024/t2/` | YSK Açık Veri Portalı API — `https://acikveri.ysk.gov.tr/api/` | 31 Mart 2024, **belediye başkanlığı**, 81 il, sandık düzeyi | il başına `.jsonl.gz` | `scripts/crawl_2024.py` |
| `ysk_2024/t3/` | aynı | **belediye meclisi**, 81 il, sandık düzeyi | aynı | aynı |
| `ysk_2024/t4/` | aynı | **il genel meclisi**, 51 il (büyükşehir olmayan), sandık düzeyi | aynı | aynı |
| `ysk_2024/t6/` | aynı | **büyükşehir belediye başkanlığı**, 30 il, sandık düzeyi | aynı | aynı |
| `ysk_2019/t{2,3,4,6}/` | aynı (`secim_ID=16400`) | 31 Mart 2019, dört tür, sandık düzeyi (243 il-tür); 17.10.2026 | il başına `.jsonl.gz` | `scripts/crawl_2024.py --secim 16400` |
| `ysk_2014/t{2,3,4,6}/` | aynı (`secim_ID=11979`) | 30 Mart 2014, dört tür, sandık düzeyi (243 il-tür); 17.10.2026 | il başına `.jsonl.gz` | `scripts/crawl_2024.py --secim 11979` |
| `ysk_2009/t{2,3,4,6}/` | aynı (`secim_ID=4290`) | 29 Mart 2009, dört tür (İGM 81 il, BB 16 il), sandık düzeyi (259 il-tür); 17.10.2026 | il başına `.jsonl.gz` | `scripts/crawl_2024.py --secim 4290` |
| `ysk_2009/ek/` | aynı | 2009'da ilçe/çevre listesinde olmayan 5 belde (belde kimliğiyle sorgu, çevre bilinmiyor) | `.jsonl.gz` | `scripts/crawl_eksik_belde.py` |
| `ysk_2019_ist_yenileme/t6/` | aynı (`secim_ID=16643`) | 23 Haziran 2019 İstanbul BB yenileme seçimi, sandık düzeyi; 17.10.2026 | `.jsonl.gz` | `scripts/crawl_2024.py --secim 16643` |
| `ysk_2023/t{8,9}/` | YSK Açık Veri API (`secim_ID=20230`) | 14 Mayıs 2023 milletvekili (87 çevre) ve cumhurbaşkanı 1. tur (81 il), sandık düzeyi; dosya çevre başına `il{NN}_c{çevre}.jsonl.gz`; `yurtdisi.jsonl.gz`: yurt dışı ve gümrük toplamları (sandık düzeyi yok). 17.10.2026 | `.jsonl.gz` | `scripts/crawl_2024.py --secim 20230 --types 8,9` |
| `ysk_2023_2tur/`, `ysk_2018/`, `ysk_2015k/`, `ysk_2015h/`, `ysk_2014_cb/`, `ysk_2017_ref/`, `ysk_2011/`, `ysk_2010_ref/` | aynı (`secim_ID` 20240, 16300, 14868, 13884, 13340, 15575, 7468, 6522) | Diğer genel oylamalar, aynı yapı (çevre başına dosya + `yurtdisi.jsonl.gz`). 17.10.2026 | `.jsonl.gz` | `scripts/genel_hepsi.py` |
| `ysk_api/genel/` | aynı | Genel oylamaların (2010–2023) kapsam yoklaması: il listeleri, Bayburt örnekleri, temsilcilik/gümrük listeleri, yurt dışı toplamları. 17.10.2026 | `.json` | `scripts/probe_genel.py` |
| `ysk_arsiv/2004/`, `ysk_arsiv/1999/` | YSK web sitesi seçim arşivi — `https://www.ysk.gov.tr/doc/dosyalar/docs/…` (sayfalar: [2004](https://www.ysk.gov.tr/tr/28-mart-2004-mahalli-idareler-genel-secimleri/2818), [1999](https://www.ysk.gov.tr/tr/18-nisan-1999-mahalli-idareler-genel-secimi/2805)) | 28 Mart 2004 / 18 Nisan 1999 mahalli idareler kesin sonuçları. Sayfaya bağlı özet PDF'ler (2004: yalnız Türkiye toplamı; 1999: il satırları) ve sayfadan bağlantısız, aynı sunucudaki `*-Tumu.pdf` tabloları: İGM (il/ilçe, şehir/köy), büyükşehir başkanlığı (belediyelere göre), belediye başkanlığı ve meclisi (ilçe merkez + belde). Mahalle/sandık düzeyi yok. 1999 belediye meclisi PDF'inde Bartın yok. 17.10.2026 | `.pdf` | `scripts/fetch_ysk_arsiv.py` |
| `%USERPROFILE%/secim-data/raw/ysk_2007_tutanak/` (OneDrive dışında) | YSK sunucusu — `https://www.ysk.gov.tr/doc/dosyalar/docs/SandikSonuclari/{İl}/{ilçe}…pdf` (sayfalardan bağlantısız) | 22 Temmuz 2007 milletvekili seçimi ilçe birleştirme tutanakları, sandık satırlı: 81 il, 1.734 PDF, 287 MB. Horasan ve Çağlayancerit sunucuda yok. 18.10.2026 | `.pdf` | `scripts/crawl_mv2007_tutanak.py` |
| `ysk_arsiv/1994/`, `ysk_arsiv/1989/`, `ysk_arsiv/1984/` | YSK sunucusu — `https://www.ysk.gov.tr/doc/dosyalar/docs/Mahalli/{yıl}/…` (sayfa yok; adlar Wayback CDX dökümünden ve 1999 kalıbından) | Kesin seçim sonuçları il tabloları (4 yarış, üç yıl); 1994 için ayrıca İGM / belediye başkanlığı / belediye meclisi "Tumu" PDF'leri ve il il 15 büyükşehir dosyası. 1984/1989 ilçe ayrıntısı bulunamadı. 18.10.2026 | `.pdf` | `scripts/fetch_ysk_arsiv.py` |
| `ysk_arsiv/mv2007/` | YSK 2007 seçim sayfası | Türkiye toplamları: gümrük hariç / gümrük dahil (doğrulama için) | `.pdf` | elle (`curl`) |
| `ysk_arsiv/mv/` | YSK sunucusu — `https://www.ysk.gov.tr/doc/dosyalar/1923-2011-MVSecimleri-Tuik.pdf` | TÜİK, Milletvekili Genel Seçimleri 1923–2011 (278 s.): il tabloları 1950–2011 (oy, oran, milletvekili), tek parti dönemi milletvekili sayıları. 1946 il oyu yok. İlk istek bağlantı sıfırlamasıyla düştü, curl yeniden denemesiyle indi. 18.10.2026 | `.pdf` | elle (`curl`), MANIFEST'te |
| `tuik_mahalli/` | TÜİK Veri Portalı — Adalet ve Seçim → Seçim İstatistikleri → Mahalli İdareler Seçimi | İl genel meclisi sonuçları 1984–2009 (yalnız Türkiye toplamı; arşiv PDF'lerinin doğrulaması için). Aynı sayfadaki iki tablo indirmede yönlendirme sayfası döndürdü (`*.bin`, HTML; veri değil). 17.10.2026 | `.xls` | `scripts/fetch_tuik_mahalli.py` |
| `ysk_aday/` | aynı | aday listeleri, 81 il × 5 uç nokta (büyükşehir/ilçe/belde başkanlığı, ilçe/belde belediye meclisi): `2024_*`, `2019_*`, `2014_*`, `2009_*` (her biri 405), `2019ist_*` (İstanbul yenileme); 17.10.2026 | `.json` | `scripts/fetch_adaylar.py` |
| `ysk_api/` | aynı | Keşif sırasında yapılan tekil API çağrıları (seçim listesi, il/ilçe listeleri, Bayburt/Ordu örnekleri) | `.json` | `scripts/ysk_fetch.py`, `scripts/probe_*.py` |
| `tkgm/mahalle/` | TKGM CBS API — `https://cbsapi.tkgm.gov.tr/megsiswebapi.v3.1/api/idariYapi/` | 81 il, 973 ilçe, 49.825 mahalle/köy kaydı + GeoJSON geometri | il başına `.jsonl.gz` | `scripts/crawl_tkgm.py` |
| `tkgm/*.geojson` | aynı | Keşif sırasında indirilen il listesi ve Bayburt/Aydıntepe örnekleri | `.geojson` | `scripts/tkgm_fetch.py` |
| `osm/` | OpenStreetMap, Overpass API — `https://overpass-api.de/api/interpreter` | Türkiye `admin_level=8` etiket+merkez (13.812 ilişki); İstanbul (964) ve Ordu (773) `admin_level=8` tam geometri | `.json.gz` | `scripts/osm_fetch.py` |

## Dosya yapısı

`*.jsonl.gz` dosyalarında her satır bir HTTP yanıtıdır:

```json
{"source_url": "...", "retrieved_at": "2026-10-16T10:35:02+00:00", "http_status": 200,
 "sha256": "<gövdenin SHA-256'sı>", "kind": "sandik|baslik|ilce_list|il_agg|mahalle_list|...",
 "params": {"il": 69, "ilce": 660, "belde": 0, "cevre": 542563}, "body": "<ham JSON metni>"}
```

`body` alanı sunucudan gelen baytların UTF-8 çözümüdür; `sha256` orijinal baytlar üzerinden hesaplanmıştır.
Tekil dosyalar (`ysk_api/`, `tkgm/*.geojson`, `osm/`) için provenance satırları `MANIFEST.jsonl` içindedir.

## Lisans / kullanım notları

- **YSK:** Portal herkese açık ve kimlik doğrulamasız; açık bir yeniden kullanım lisansı metni bulunamadı. Toplu yeniden dağıtım öncesi YSK ile teyit önerilir.
- **TKGM:** `parselsorgu.tkgm.gov.tr` uygulamasının kullandığı, belgelenmemiş uç noktalar. Lisans/kullanım koşulu metni bulunamadı. 14 Ekim 2026 tarihli Coğrafi Veri İzinleri Yönetmeliği (RG 33400) ticari kullanım için izin rejimi getiriyor → **yeniden dağıtmadan önce hukuki teyit gerekli.**
- **OSM:** ODbL 1.0, © OpenStreetMap katkıcıları. Türetilmiş veritabanı paylaşılırsa aynı lisans (share-alike) ve atıf zorunlu.

Bu klasör yeniden üretilebilir: betikleri sırayla çalıştırmak aynı uç noktalardan veriyi tekrar indirir
(kaynak veri bu arada değişmişse SHA-256 farkı bunu gösterir).

## kanun/ — il düzeni kanunları (TBMM arşivi, taranmış PDF)

Tarihsel il sınırları (`data/reference/il_tarihce_1923.json`, `scripts/build_il_tarih.py`) için okunan kanun metinleri:

| Dosya | Kanun | Adres |
|---|---|---|
| 877_1926.pdf | 877 Teşkilatı Mülkiye (Resmî Ceride 26.6.1926) | https://www5.tbmm.gov.tr/tutanaklar/KANUNLAR_KARARLAR/kanuntbmmc004/kanuntbmmc004/kanuntbmmc00400877.pdf |
| 2197_1933.pdf | 2197 Bazı vilayetlerin ilgası (RG 27.5.1933) | https://www5.tbmm.gov.tr/tutanaklar/KANUNLAR_KARARLAR/kanuntbmmc012/kanuntbmmc012/kanuntbmmc01202197.pdf |
| 2885_1935.pdf | 2885 Dokuz kaza ve beş vilayet (RG 4.1.1936) | https://www5.tbmm.gov.tr/tutanaklar/KANUNLAR_KARARLAR/kanuntbmmc016/kanuntbmmc016/kanuntbmmc01602885.pdf |
