# Seçim Atlası — geliştirici rehberi (Türkçe)

Giriş ve ekran görüntüleri için depo kökündeki [README](../README.md).

1923'ten bugüne Türkiye seçim sonuçları; il, ilçe, belde ve mahalle/köy düzeyinde, gözlenmiş veriyle (tahmin ya da
dağıtım yok). Yayın: **https://secim-atlasi.enes-dermenci3.workers.dev** (Cloudflare Workers statik varlıkları; sınır
karoları R2'de).

## Kapsam

| Seçim | Yıllar | En ayrıntılı düzey | Kaynak |
|---|---|---|---|
| Yerel | 2009, 2014, 2019, 2024 | mahalle/köy (sandık toplamı) | YSK Açık Veri |
| Yerel | 1994, 1999, 2004 | ilçe ve belde | YSK seçim arşivi PDF tabloları |
| Yerel | 1984, 1989 | il | YSK arşivi il tabloları |
| Yerel | 1963, 1968, 1973, 1977 | yalnız Türkiye toplamı (harita boyanmaz) | YSK arşivi Kesin Seçim Sonuçları |
| Milletvekili | 2011–2023 | mahalle/köy | YSK Açık Veri |
| Milletvekili | 2007 | mahalle/köy | YSK ilçe birleştirme tutanakları (PDF) |
| Milletvekili | 1950–2002 | il | TÜİK "Milletvekili Genel Seçimleri 1923–2011" |
| Milletvekili | 1923–1946 | il (yalnız milletvekili sayısı) | aynı yayın |
| Cumhurbaşkanı | 2014, 2018, 2023 (iki tur) | mahalle/köy | YSK Açık Veri |
| Halkoylaması | 2010, 2017 | mahalle/köy | YSK Açık Veri |

Sonuçlar 2024 sınırlarına bağlanır (aynı YSK kimliği; kimliği değişenler tekil adla — eşleştirme sicilinde). 1923–1999
il düzeyi yıllarında harita o yılın il düzeniyle çizilir. Mahalle sınırları OSM, yoksa TKGM; seçmenlerin %91'inin
mahallesi çizilebiliyor, kalanın sonucu tabloda.

## Arayüz

- Yakınlaştırdıkça il → ilçe → mahalle; arama (il, ilçe, belde, mahalle, başkan adayı); il/ilçe/belde/mahalle kartları.
- Gösterimler: kazanan, oy oranı, katılım, milletvekili sayısı, iki seçim arası **değişim**; sabit ya da alan içi ölçek.
- **Bağlam satırı** (haritanın sol üstü): seçim ve yarış yerin adıyla, rengin anlamı, düzey, seçili yer, varsa tek uyarı.
- **Sürgü**: iki seçim aynı haritada, aynı kamera ve renk ölçeğiyle.
- **Zaman çizgisi ve oynatma** (hız, önceki/sonraki, yıl özeti) ve tam ekran **"Zaman içinde izle"**.
- **İki yeri karşılaştırma**, il kartında yıllara göre oy payı grafiği, tablo ve CSV.
- **Dayanak**: her kartta Oy / Eşleştirme / Sınır satırları; Notlar'da sonucu veren YSK sorguları (ya da 2007
  tutanakları), indirme zamanı ve SHA-256; il kartında eşleştirme sicili (CSV).
- **Veri indir**: her seçimin bütün düzeyleri, Parquet ve CSV (manifest + SHA-256). Sınır geometrisi verilmez.
- **Çevrimdışı**: bir il kaydedilir (bütün seçimler + sınırlar), bağlantı yokken açılır; ana ekrana uygulama olarak eklenir.
- Telefonda kısa sonuç kartı ("Tüm sonuçlar" ile kalanı), ilk ziyarette üç başlangıç önerisi, koyu tema, paylaşılabilir
  adresler (yıl, yarış, gösterim, yer, kamera, sürgü, izle).

## Belgeler

- [national-results.md](national-results.md) — sonuç haritası: gösterim kuralları, seçmen tanımı, yenilenen seçimler, toplam denetimi, yeniden üretme
- [genel-secimler.md](genel-secimler.md) — milletvekili / cumhurbaşkanı / halkoylaması: kapsam, tarihsel il sınırları, doğrulama
- [national-boundaries.md](national-boundaries.md) — sınır katmanı: yöntem, kapsama, kalite (`web/sinir.html`)
- [eslesme-sicili.md](eslesme-sicili.md) — kaynak dizini, eşleştirme sicili, Oy / Eşleştirme / Sınır göstergeleri
- [arsiv-indirme-cevrimdisi.md](arsiv-indirme-cevrimdisi.md) — yerel 1963–1977, analist indirmeleri, çevrimdışı kullanım
- [data-feasibility.md](data-feasibility.md) — ilk veri keşfi: YSK API, erişim sorunları, mahalle düzeyi kararı
- [data-dictionary.md](data-dictionary.md) — alanlar, kodlar, türetilmiş tablolar, bilinen tuzaklar
- [data/raw/README.md](../data/raw/README.md) — ham veri: kaynak adresleri, indirme tarihleri, SHA-256, lisans notları

## Dizinler

```
web/               turkiye.html + turkiye.css (uygulama), sw.js + manifest.webmanifest (çevrimdışı), sinir.html
                   (sınır kalitesi)
web/js/            uygulama kodu, 14 klasik betik; turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır:
                   01-temel (sabitler, durum, veri, adres) · 02-hesap · 03-harita (+ sürgü) · 04-arama · 05-gezinme ·
                   06-kartlar · 07-dayanak · 08-cevrimdisi-indir · 09-panel · 10-lejant-baglam · 11-tablo ·
                   12-zaman (kontroller, oynatma) · 13-baslangic-izle · 14-baslat (hepsi() ve açılış)
scripts/           indirme (fetch_*, crawl_*), ayrıştırma (parse_*), sonuç üretimi (build_*), yayın (build_yayin.py),
                   yerel sunucu (serve.py)
scripts/wsl/       WSL (Ubuntu) betikleri: sınır seçimi, tippecanoe karo üretimi
tests/             veri denetimi, arayüz senaryoları, çevrimdışı test, toplam farkı kaydı
data/raw/          ham yanıtlar (değiştirilmez) + MANIFEST.jsonl (adres, zaman, SHA-256)
data/reference/    tarihsel il düzenleri (il_tarihce*.json)
data/staging/, data/processed/, data/samples/   ara tablolar ve örnekler
logs/              çalıştırma çıktıları
```

Büyük dosyalar proje (OneDrive) dışında: `%USERPROFILE%/secim-data/` (`sonuc/` sonuç dosyaları, `indir/` analist
dosyaları, `sinir_tarih/`, `turkiye.pmtiles`, `staging/`, büyük ham veri), WSL `~/secim-build/` (OSM ve karo ara
dosyaları), `%USERPROFILE%/secim-yayin/` (yayın paketi). `SECIM_DATA` ortam değişkeniyle değiştirilebilir.

## Çalıştırma

Ortam (Windows): `py -m venv .venv` → `.venv/Scripts/python -m pip install duckdb pandas pyarrow requests shapely
rapidfuzz mapbox-vector-tile pmtiles pdfplumber pypdf xlrd pypdfium2 openpyxl playwright`. Python'u `-X utf8` ile
çalıştırın (Türkçe karakterler). Sınır/karo hattı WSL'de (tippecanoe, pyosmium; bkz. `docs/national-boundaries.md`).

```
.venv/Scripts/python -X utf8 scripts/serve.py 8765 web     # → http://localhost:8765/turkiye.html
```

`serve.py` `/data/national/` yolunu `secim-data`ya eşler, HTTP Range ve hazır `.gz` kopyaları destekler.

Veriyi yeniden üretme sırası ve komutları: `docs/national-results.md` (yerel, arşiv yılları), `docs/genel-secimler.md`
(genel oylamalar), `docs/eslesme-sicili.md` (kaynak dizini, sicil), `docs/arsiv-indirme-cevrimdisi.md` (1963–1977,
indirme dosyaları).

## Yayın

Tek komut; bir adım düşerse durur:

```
.venv/Scripts/python -X utf8 scripts/yayinla.py
```

Sırası: çalışma ağacı temiz mi (veri sürümü commit'ten gelir) → üç test takımı → paket (`build_yayin.py`) →
`npx cf deploy` → canlı denetim: sayfadaki veri sürümü paketle aynı mı, uygulama dosyaları + bütün `iller.json`'lar +
commit'e bağlı rastgele 40 dosyanın SHA-256'sı paketle aynı mı, R2 karo arşivi okunuyor mu, canlı sitede çevrimdışı uçtan
uca test. Sonuç `logs/yayin.log`'a yazılır (git dışında). `--yalniz-denetim` yalnız canlı denetimi çalıştırır.

`build_yayin.py` paketi hazırlar (sayfa, sonuç JSON'ları, eşleştirme sicili, analist dosyaları, çevrimdışı dosyaları;
`.gz` kopyalar ve ham veri girmez), veri sürümünü (tarih · commit) sayfaya yazar; Workers sınırları (dosya başına
25 MiB, sürüm başına 20.000 dosya) aşılırsa hata verir. Karo arşivi (101 MB) bu sınırı aştığı için R2 deposunda
(`secim-karolar`).

## Testler

Her veri ya da arayüz değişikliğinden sonra (hata varsa 1 koduyla çıkar):

```
.venv/Scripts/python -X utf8 tests/veri_denetim.py      # üretilmiş veri: iç tutarlılık, resmî sonuçlar, kaynak dizini, sicil
.venv/Scripts/python -X utf8 tests/ui_senaryolar.py     # arayüz: 85 senaryo, gerçek tarayıcıda (kurulu Edge), 4 süreç
.venv/Scripts/python -X utf8 tests/cevrimdisi.py        # çevrimdışı: il kaydet, ağı kes, yeniden aç
```

- `veri_denetim.py` (243 denetim): bütün birimlerde parti toplamı = geçerli oy (bilinen kaynak farkları
  `tests/toplam_istisna.json`'da kayıtlı; yeni ya da kaybolan fark hata), oy kullanan ≤ seçmen, tarihsel il sınırları ↔
  il listesi; Türkiye toplamları YSK kesin sonuçlarıyla, yerel İGM payları TÜİK ile; her muhtarlık sonucunun YSK sorgusu
  kaynak dizininde; 1963–1977 değerleri PDF ile.
- `ui_senaryolar.py`: sunucuyu kendisi başlatır; her oylama türü, tarihsel il düzenleri, arama, kartlar, değişim, sürgü,
  oynatma ve izleme, bağlam satırı, indirme, telefon genişliğinde kısa kart. Sayfa ya da konsol hatası olmamalı.
  `--goruntu klasör/` ekran görüntüsü kaydeder, `--yalniz ad1,ad2` yalnız seçilenleri çalıştırır; senaryolar
  varsayılan olarak 4 tarayıcı sürecine bölünür (`--paralel N`, sırayla: `--paralel 1`), sunucu ortaktır.
- `cevrimdisi.py`: `--adres=https://…` ile canlı sitede de çalışır.

## Bulunamayan ya da eksik veriler

- **Yerel 1930–1960:** çevrim içi kaynak bulunamadı. **1963–1977:** yalnız Türkiye toplamı; il tabloları DİE'nin basılı
  ciltlerinde, dijital kopyası bulunamadı. **1984, 1989:** yalnız il tabloları.
- **Milletvekili 1946:** il bazında oy yok; **1923–1943:** parti dağılımı yok (yalnız milletvekili sayısı).
  **1995–2002:** ilçe verisi bulunamadı.
- **2009 yerel, 7 Haziran yenilemeleri:** 26 belediyenin yenileme sonucu açık veride yok; kartta işaretli.
- **2026 ara seçimleri:** YSK açık verisinde parti başlıkları yayımlanmadığı için eklenmedi (sütunlar partiye bağlanamıyor).
- **Sınırlar:** resmî değil; mahallelerin bir kısmının sınırı yok (sonuç tabloda). TKGM kaynaklı sınırların yeniden
  dağıtımı için hukuki teyit yok, bu yüzden geometri indirilebilir olarak sunulmuyor.
- **Islak imzalı tutanak görüntüleri** (sonuc.ysk.gov.tr) doğrulama sorusu istediği için indirilmedi; sayılar açık veriden.
