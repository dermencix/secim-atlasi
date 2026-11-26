# 2024 Yerel Seçimleri — Veri Keşfi ve Uygulanabilirlik Raporu

*Hazırlanma: 16 Ekim 2026 · Kapsam: 31 Mart 2024 Mahalli İdareler Genel Seçimi · Tüm sayılar bu çalışmada indirilen gerçek veriden hesaplanmıştır.*

## Kısa sonuç

1. **YSK 2024 sonuçlarının tamamı sandık düzeyinde, makine-okunur olarak erişilebilir.** YSK Açık Veri Portalı'nın arka planda kullandığı JSON API kimlik doğrulaması ya da CAPTCHA istemiyor. Dört seçim türünün tamamı indirildi: **576.350 sandık-seçim satırı, 206.834 tekil yurt içi sandık, 61.474.792 kayıtlı seçmen**.
2. **Her sandık satırı bir muhtarlığa (mahalle veya köy) bağlı** (`muhtarlik_ID`, `muhtarlik_ADI`). Bu nedenle mahalle düzeyindeki sonuçlar tahmin değil, **gözlenmiş veri**: sandıkların toplanmasıyla doğrudan elde ediliyor. Muhtarlık seçimi yapılan seçimlerde sandık bölgesi muhtarlık sınırını aşamıyor (298 s. Kanun md. 14/16'daki birleştirme yetkisinden muhtarlık seçimleri hariç tutulmuş).
3. **Veri iç tutarlılığı çok yüksek.** 576.350 satırın hiçbirinde aday oyları toplamı ≠ geçerli oy ya da geçerli + geçersiz ≠ oy kullanan durumu yok. Sandık toplamları YSK'nın kendi 3.697 belediye/ilçe toplamıyla birebir tutuyor.
4. **Asıl darboğaz coğrafya.** YSK koordinat, poligon ya da resmî mahalle kodu (UAVT/MAKS) vermiyor. Eşleştirme ad üzerinden yapılmak zorunda.
   - **TKGM** (Tapu Kadastro) 49.825 mahalle/köy poligonu sağlıyor. **Köylerde çok iyi** (%90 tam ad eşleşmesi), ancak **kentlerde bunlar idari mahalle değil, kadastro mahallesi**. İstanbul'da adı eşleşen poligonların seçmen ağırlıklı %41'inin OSM idari sınırıyla örtüşmesi (IoU) 0,5'in altında.
   - **OpenStreetMap** idari mahalleleri seçmenlerin %69,8'ini kapsıyor (İstanbul %98,8, Ankara %97,1, İzmir %98,2). Kentlerdeki boşluğu kapatıyor.
   - İkisi birlikte, seçmenlerin **%91,2'sinin** muhtarlığı için ad eşleşmeli bir poligon buluyor. Kalan %8,8 için ek kaynak ya da manuel çalışma gerekiyor.
5. **Karar: Mahalle düzeyi 2024 harita uygulaması mümkün.** Sonuç verisi hazır. Geometri, "kentte OSM / belediye, kırsalda TKGM" hibrit katmanıyla ve açık bir kalite sınıfıyla çözülebilir. Hukuki statü (TKGM ve yeni Coğrafi Veri İzinleri Yönetmeliği) yayından önce netleştirilmeli.

---

## 1. Kaynaklar ve erişim yöntemleri

### 1.1 YSK Açık Veri Portalı (`acikveri.ysk.gov.tr`)

- Portal bir Angular tek sayfa uygulaması. Görünen "Excel / JSON indir" düğmeleri dosyayı **tarayıcıda, API yanıtından üretiyor**; sunucuda statik bir veri dosyası yok.
- Uygulama paketinden (`main-es2015.*.js`) **88 API uç noktası** çıkarıldı. Taban adres: `https://acikveri.ysk.gov.tr/api/`. İstekler `GET` ile yapılıyor, yanıtlar JSON (UTF-8). Oturum, anahtar ya da CAPTCHA gerekmiyor. Yalnızca `simple-captcha-endpoint` görüş formu için kullanılıyor.
- Bu çalışmada kullanılan uç noktalar:

| Uç nokta | İşlev |
|---|---|
| `getSecimDetayList` | Seçim türlerine göre seçimler ve ID'leri |
| `getIlList?secimId&secimTuru&sandikTuru&yurtIciDisi=1` | Seçim türünde yer alan iller (BB için il seçim çevresi ID'si de gelir) |
| `getIlceListWithSecim?secimId&secimTuru&ilId&secimCevresiId&sandikTuru=0&yurtIciDisi=1` | İlçe / belde → `secim_CEVRESI_ID` listesi |
| `getSecimSandikSonucList?...` (20 parametre) | **Sandık sonuçları.** İlçe + çevre verilirse sandık satırları, yalnız il verilirse belediye/ilçe toplamları |
| `getSandikSecimSonucBaslikList?secimId&secimCevresiId&ilId&bagimsiz=1&secimTuru&yurtIciDisi=1` | `partiN_ALDIGI_OY` / `bagimsizN_ALDIGI_OY` sütunlarının hangi parti veya adaya ait olduğu |
| `getSecmenSandikSayisiYurticiIlceGroupMuhtarlik?secimId&secimTuru&ilceId` | Muhtarlık başına sandık ve seçmen sayısı (doğrulama için) |

- **Seçim kimlikleri** (`secim_ID`): 2024 genel yerel = **20260**, 2 Haziran 2024 yenileme = 20273, 7 Haziran 2026 ara seçim = 21272, 2019 = 16400 (İstanbul yenileme 16643), 2014 = 11979, 2009 = 4290.
- **Seçim türü kodları** (`secimTuru`): 2 belediye başkanlığı, 3 belediye meclisi, 4 il genel meclisi, 6 büyükşehir belediye başkanlığı (7 halkoylaması, 8 milletvekili, 9 cumhurbaşkanı). Muhtarlık seçimi için portalda sonuç yok (`secimTuru=1` ve `5` boş liste dönüyor).
- Tam tarama ≈ 8.450 istek, 3 eşzamanlı bağlantı ve istek başına 0,25 sn bekleme ile **yaklaşık 17 dakika** sürdü. Hata ya da hız sınırlaması görülmedi.

### 1.2 Diğer YSK hizmetleri

| Hizmet | Durum |
|---|---|
| `sonuc.ysk.gov.tr` (Sandık Sonuçları ve Tutanaklar) | Sayfa tarayıcıda açılıyor, ancak tutanak görüntüleri **BotDetect CAPTCHA** arkasında. CAPTCHA atlatılmadı, bu yüzden **tutanak görüntüleri indirilmedi.** Sayısal sonuçlar zaten açık API'de mevcut. |
| `www.ysk.gov.tr` seçim sayfaları | Komut satırından (`curl`) bağlantı sıfırlandı (TLS/WAF engeli). İçerik bu çalışmada incelenemedi. |
| `getTarananTutanakSayisi` | HTTP 500 dönüyor. |

### 1.3 Coğrafi kaynaklar

| Kaynak | Erişim | Sonuç |
|---|---|---|
| **TKGM CBS API** (`cbsapi.tkgm.gov.tr/megsiswebapi.v3.1/api/idariYapi/{ilListe, ilceListe/{il}, mahalleListe/{ilçe}}`) | Açık, kimlik doğrulamasız, belgelenmemiş | 81 il, **973 ilçe** (resmî ilçe sayısıyla aynı), **49.825 mahalle/köy kaydı**, GeoJSON (WGS84, 5 ondalık hane) |
| **OpenStreetMap / Overpass** | Açık (ODbL) | Türkiye'de 13.812 `admin_level=8` ilişkisi; İstanbul için 964 tam geometri |
| İBB Açık Veri (CKAN) | Açık | İdari mahalle poligonu bulunamadı. Yalnızca muhtarlık konum noktaları var (`muhtarlik_lokasyon.geojson`). |
| TUCBS / MAKS (NVİ) | Bu çalışmada test edilmedi | Resmî idari mahalle + UAVT kodu için en güçlü aday; erişim kurumsal izin gerektirebilir |
| Geolocet (ticari) | Ücretli | Değerlendirilmedi |

---

## 2. Seçim türlerine göre değerlendirme

| | Belediye başkanlığı (2) | Belediye meclisi (3) | İl genel meclisi (4) | Büyükşehir başkanlığı (6) |
|---|---|---|---|---|
| İl sayısı | 81 | 81 | 51 (büyükşehir olmayan) | 30 |
| Seçim çevresi | 1.363 belediye | 1.363 belediye | 452 ilçe | 30 il |
| Sandık satırı | 184.772 | 184.772 | 53.907 | 152.899 |
| Kayıtlı seçmen | 57.801.470 | 57.801.470 | 13.566.763 | 47.899.347 |
| Oy kullanan | 45.123.628 | 45.120.274 | 10.863.679 | 37.393.632 |
| Geçerli oy | 43.082.663 | 42.886.573 | 10.274.330 | 35.773.821 |
| Coğrafi kapsam | Yalnız belediye sınırı içi (**mahalleler**). Büyükşehir dışı illerin köyleri yok. | Başkanlıkla aynı sandıklar | İlçenin tamamı (**mahalle + köy**) | İlin tamamı (2012 sonrası köyler mahalleye dönüştü) |
| Aday sütunları | Parti slotları + bağımsız adaylar | Parti listeleri + bağımsızlar | Parti listeleri + bağımsızlar | Parti slotları + bağımsızlar |

Notlar:
- **Yurt içi seçmen evreni ≈ tür 6 ∪ tür 4** (47,90 M + 13,57 M = 61,466 M). Tek istisna: **Çanakkale/Bozcaada ve Gökçeada** sandıkları (28 sandık, 8.682 seçmen) İGM verisinde yok, yalnızca belediye seçimlerinde var (nedeni doğrulanmadı). Dört türün birleşimi: 206.834 sandık, 61.474.792 seçmen. Belediye başkanlığı ise yalnızca belediye sınırları içindeki sandıkları kapsıyor.
- Aynı sandığın kayıtlı seçmen sayısı türler arasında birebir aynı (0 fark). Oy kullanan ve geçerli oy türler arasında doğal olarak farklı (ayrı oy pusulaları).
- **Meclis sonuçları oy sayısıdır, sandalye dağılımı değildir.** Seçilen üyeler (`getSecilenAdaylar*`) ayrı uç noktadan gelir; bu çalışmada indirilmedi.
- **Belde belediyeleri** ayrı seçim çevresidir (`belde_ID ≠ 0`). Belde sandıklarında `ilce_ADI` "BESNİ - KESMETEPE", mahalle adı da "BELDE-MAHALLE MAH." biçimindedir.

---

## 3. Coğrafi düzey kapsamı (doğrulandı)

| Düzey | Durum | Kimlik alanı | Not |
|---|---|---|---|
| İl | ✅ | `il_ID` (= plaka kodu) | 81 il |
| İlçe | ✅ | `ilce_ID` (YSK iç kodu) | 973 ilçenin 972'si TKGM ile adla eşleşti. Tek eşleşmeyen: Artvin/Kemalpaşa. |
| Belediye / belde | ✅ | `secim_CEVRESI_ID`, `belde_ID` | 1.363 belediye |
| Mahalle / köy (muhtarlık) | ✅ **gözlenmiş** | `muhtarlik_ID` (YSK iç kodu), `muhtarlik_ADI` | 50.326 tekil muhtarlık kimliği |
| Sandık | ✅ | `sandik_ID` (benzersiz), `sandik_NO` | 206.834 yurt içi sandık |
| Sandık binası / okul / koordinat | ❌ | — | API'de yok (`birim_ID` var, adı/adresi yok) |

Sandık dağılımı: muhtarlık başına medyan 1, ortalama 4,1, en çok 285 sandık. 29.817 muhtarlığın tek sandığı var. Sandık başına seçmen medyanı 334, en çok 379.

---

## 4. Veri kalitesi (otomatik kontroller — `scripts/qa_2024.py`)

| Kontrol | Sonuç |
|---|---|
| Aynı (tür, sandık) tekrarı | **0** |
| Σ aday/parti oyu ≠ geçerli oy | **0** |
| Geçerli + geçersiz ≠ oy kullanan | **0** |
| İtirazsız + itirazlı ≠ geçerli | **0** |
| Başlıkta tanımsız slotta oy / negatif oy | **0 / 0** |
| Sandık toplamı ≠ YSK belediye/ilçe toplamı | **0 / 3.697** |
| Parti slotunun anlamı çevreden çevreye değişiyor mu? | Hayır. `parti1`…`parti34` ülke genelinde sabit (ör. `parti1`=AK PARTİ, `parti18`=CHP, `parti9`=DEM Parti, `parti8`=YENİDEN REFAH). `bagimsizN` ise çevreye özgü. |
| **Oy kullanan > kayıtlı seçmen** | ⚠️ **4.591 satır.** Medyan fazla 2, %75'i ≤ 4. En büyük vakalar: Konya/Ereğli cezaevi sandığı (+351); Diyarbakır/Eğil'de birkaç mahalle (+166, +131). Neden doğrulanmadı; YSK'ya sorulmalı. Veri düzeltilmeden işaretlenmeli. |
| Sonuç girilmemiş (oy kullanan 0 / boş) | ⚠️ 19 satır |
| `degisiklik_NEDENI ≠ 0` | 5.606 satır (kod 1: 3.654, kod 2: 1.952). **Kodların anlamı belgelenmemiş.** |
| `son_ISLEM_TARIHI` | 31.03.2024 14:00 → 22.04.2024. İtiraz ve düzeltmeler sonrası son hâl olduğu düşünülüyor. |
| Cezaevi sandıkları | 846 satır (204 kayıt). Cezaevinin bulunduğu mahallenin `muhtarlik_ID`'sini taşıyor ama `muhtarlik_ADI` cezaevi adı. **Mahalle toplamına karışmaması için ayrı işaretlenmeli.** |
| İl-toplamı yanıtındaki `secim_TURU` | Her zaman 0 (API tuhaflığı). Tür, istek parametresinden alınmalı. |

Diğer gözlemler:
- Geniş format: her satırda 34 parti + 50 bağımsız + 5 ittifak slotu var. Kullanılmayan slotlar `0`. Ad bilgisi ayrı başlık çağrısından geliyor; slot numarası tek başına anlam taşımıyor.
- `sandik_NO` string (ör. `"1001"`); cezaevi sandıkları `99xx` aralığında görünüyor. `sandik_NO` yalnızca ilçe içinde anlamlı; birincil anahtar olarak `sandik_ID` kullanılmalı.
- `sandik_SONUC_ID` satır başına tekil **değil**: aynı sandığın belediye başkanlığı ve meclis sonuçları (bazen BB de) aynı kimliği paylaşıyor (333.811 tekil değer, 576.350 satır). Anahtar olarak kullanılmamalı.
- İttifak slotları (`ittifak1–5_ALDIGI_OY`) 2024 yerel seçiminde her satırda 0. Bağımsız slotların en yükseği `bagimsiz27`. `bagimsiz_TOPLAM_OY` bütün bağımsız slotların toplamına birebir eşit.
- Tutanak bayrakları: `sandik_SONUC_TUTANAGI` ve `sandik_DOKUM_CETVELI` tüm satırlarda 1, `denetim_TUTANAGI` 2.693 satırda 1. Yurt dışı/gümrük ve birleştirme alanları yurt içi sorguda hep 0 ya da boş.
- Türkçe karakterler kaynakta doğru UTF-8. Windows konsolundaki bozulmalar yalnızca görüntüleme sorunu (`py -X utf8` ile çözülüyor).
- **2 Haziran 2024 yenileme seçimi** (`secim_ID=20273`) bu veri setinde **yok**. Yenilenen yerlerde nihai sonuç o seçimdir; ayrıca indirilmeli.

---

## 5. Mahalle adı ve coğrafi kod eşleştirmesi

### 5.1 Kimlik alanları

- YSK `muhtarlik_ID` ↔ TKGM mahalle `id` **farklı kod sistemleri** (Aydıntepe/Ahmet Yesevi: YSK 115747, TKGM 206419). YSK verisinde UAVT/MAKS/TÜİK kodu **yok**.
- YSK `il_ID` = plaka; TKGM il `id` ≠ plaka (Adana: 23, Bayburt: 91). Ortak anahtar yok.
- **Sonuç: eşleştirme hiyerarşik ve ad tabanlı yapılmak zorunda** (il adı → ilçe adı → muhtarlık adı). Resmî bir kod köprüsü (UAVT) ileride MAKS üzerinden araştırılmalı.

### 5.2 Normalizasyon kuralları (`scripts/match_mahalle.py`)

Türkçe büyük harf (`i→İ`, `ı→I`) → ASCII katlama (`Ş→S` …) → noktalama temizliği → "MAH./MAHALLESİ/KÖYÜ" eklerinin anahtardan çıkarılması → **boşlukların kaldırılması** ("AŞAĞIBAŞKÖY" = "Aşağı Başköy"). Belde mahalleleri için önek atılmış ikinci anahtar ("AYDINLAR-İSMET PAŞA" → "İSMET PAŞA"); TKGM'deki "Kilinçaslan/Cumhuriyet" biçimi için "/" sonrası anahtar. Aynı ilçede birden çok aday varsa **otomatik seçim yapılmaz** (`ambiguous`). Bulanık eşleşme yalnızca benzerlik ≥ 92 ve tek en iyi aday varsa kabul edilir (`fuzzy`, insan kontrolü önerilir).

Kaynak tarafındaki tutarsızlıklar: TKGM'de `Aydintepe`, `Karaisali`, `Sariçam`, `Haci Bayram` gibi ı/i hataları ve birleşik/ayrık yazım farkları var. YSK'da bazı adlarda çift boşluk var ("KULAKSIZ  MAH.").

### 5.3 Sonuçlar (50.533 muhtarlık kaydı; cezaevi kayıtları dahil)

**TKGM ile ad eşleşmesi:** exact 37.553 · exact_type 4.419 · fuzzy 548 · ambiguous 284 · unmatched 7.729.

| Birim türü | Kayıt | TKGM poligonu | OSM poligonu (TKGM yok) | Poligon yok |
|---|---|---|---|---|
| Köy | 16.806 | %89,7 (seçmen %88,2) | %0,4 | %9,9 |
| Mahalle | 32.174 | %76,8 (seçmen %58,3)¹ | %10,1 (seçmen %33,3) | %13,1 (seçmen %8,4) |
| Diğer (tür eki yok) | 1.342 | %54,1 | %2,8 | %43,1 |
| Cezaevi | 204 | — | — | %100 (beklenen) |
| **Toplam (seçmen ağırlıklı)** | | **%59,9** | **%31,4** | **%8,8** |

¹ Kentsel mahallelerde TKGM eşleşmesinin geometrik doğruluğu düşük (bkz. 5.4).

### 5.4 Kritik bulgu: TKGM "mahalle" = kadastro mahallesi

- Bakırköy için TKGM yalnızca 10 birim veriyor: Köyiçi, Şevketiye, Ümraniye, Osmaniye… Bunlar tarihsel **kadastro** birimleri. YSK'da Bakırköy'ün idari mahalleleri (Ataköy 1. Kısım, Yeşilköy, Basınköy…) farklı.
- İstanbul'da adı hem TKGM hem OSM ile eşleşen 483 mahallede poligon örtüşmesi (IoU): medyan 0,83. **Seçmen ağırlıklı yalnızca %59'unda IoU ≥ 0,5**, %31'inde ≥ 0,9. Bazı büyük mahallelerde IoU 0 (Esenyurt/Üçevler 18 bin seçmen, Maltepe/Altayçeşme 25 bin seçmen).
- **Sonuç:** Kentlerde TKGM poligonu ad eşleşse bile idari mahalleyi temsil etmeyebilir. Köylerde kadastro birimi ile idari köy genellikle örtüşüyor (yüksek eşleşme oranı bunu destekliyor; geometrik doğrulama yapılmadı).

### 5.5 TKGM geometri kalitesi

| Ölçüt | Değer |
|---|---|
| Kayıt | 49.825 (tekil id) |
| Geometrisi boş (`null`) | **2.768 (%5,6)**. Çoğunlukla yeni kurulan mahalleler ("15 Temmuz", "5000 Evler …"). Bunların 2.013'ü YSK ile ad olarak eşleşiyor, ama poligon yok. |
| Geçersiz geometri | 282 (`buffer(0)` ile onarılabilir) |
| Polygon / MultiPolygon | 46.841 / 216 |
| Köşe sayısı | medyan 120, p95 285. Basitleştirilmiş görünüyor; web haritası için yeterli. |
| Toplam alan | ≈ 735.000 km² (Türkiye ≈ 783.562 km²; boş geometriler ve göller fark yaratıyor) |
| Tamamen başka poligonun içinde kalan | **1.183 (%2,5)**. Yeni ayrılan mahalle var, üst birimin geometrisi güncellenmemiş (ör. Elbeyli Köyü içinde yeni mahalleler). Birkaç köy birebir aynı geometriyi paylaşıyor. |
| Komşu sınır şeritleri | Yaygın ama küçük (basitleştirme kaynaklı). Topolojik olarak temiz bir kaplama değil. |

### 5.6 OSM

- 13.812 `admin_level=8` ilişkisi. 13.223 YSK muhtarlığı ilçe içinde adla eşleşti (seçmenlerin %69,8'i).
- Kapsam büyükşehirlerde çok iyi, kırsalda zayıf. En düşük OSM kapsamı: Kırşehir %6,9, Yozgat %17, Muğla %18 (seçmen ağırlıklı).
- OSM resmî kaynak değil. Doğruluk ve güncellik mahalle bazında değişir. ODbL share-alike yükümlülüğü var.

---

## 6. İndirilemeyen / erişilemeyen veriler

| Veri | Neden |
|---|---|
| Sandık sonuç tutanağı görüntüleri | `sonuc.ysk.gov.tr` CAPTCHA korumalı. Atlatılmadı. |
| `www.ysk.gov.tr` sayfaları ve olası Excel/PDF dosyaları | Komut satırı erişimi bağlantı sıfırlamasıyla engellendi. Tarayıcıyla manuel inceleme gerekli. |
| Muhtarlık seçimi sonuçları | Açık Veri Portalı'nda yok. |
| Sandık binası / okul adı, adresi, koordinatı | API'de yok. |
| Resmî idari mahalle sınırları ve UAVT/MAKS kodları | TUCBS/MAKS bu çalışmada denenmedi; kurumsal erişim gerektirebilir. |
| Seçilen meclis üyeleri, sandalye dağılımı | Uç nokta mevcut (`getSecilenAdaylar*`), indirilmedi. |
| 2 Haziran 2024 yenileme seçimi | Kapsam dışında bırakıldı (`secim_ID=20273` ile aynı yöntemle indirilebilir). |
| `degisiklik_NEDENI` kod anlamları | Belgelenmemiş. |
| YSK ve TKGM için açık lisans metni | Bulunamadı. |

**Hiçbir seçim sonucu üretilmedi, tahmin edilmedi ya da düzeltilmedi.** Tüm türetilmiş tablolar indirilen sandık satırlarının toplamıdır.

---

## 7. Mahalle düzeyi mümkün mü?

**Evet, 2024 için.** Ayrım şöyle:

| Katman | Durum | Güven sınıfı (araştırma raporundaki A–E) |
|---|---|---|
| Mahalle/köy **oy sonuçları** | Sandık → muhtarlık toplamı | **A — doğrudan gözlenmiş** |
| Mahalle/köy **poligonu**: köyler | TKGM, ad eşleşmesi | A/B (geometri kadastro tabanlı) |
| Mahalle **poligonu**: kentler | OSM (+ belediye kaynakları) | C (resmî olmayan geometri) |
| Poligonu bulunamayan ≈ %8,8 seçmen | Nokta / ilçe düzeyinde gösterim ya da manuel digitizasyon | E (çözümsüz) → sonuç var, sınır yok |

Önemli ayrım: **oy verisi kesin, poligon belirsiz.** Arayüz bunu "sonuç resmî, sınır yaklaşık" şeklinde göstermeli.

---

## 8. Sonraki aşama için öneriler

1. **Hibrit sınır katmanı kur ve tek tek doğrula.** Kentsel ilçelerde (TKGM birim sayısı < YSK muhtarlık sayısı ise ya da OSM–TKGM IoU < 0,8 ise) OSM'yi, diğer yerlerde TKGM'yi tercih et. Kaynağı ve IoU'yu her poligona öznitelik olarak yaz. Türkiye geneli OSM geometrisini indir (`scripts/osm_fetch.py`, il bazında).
2. **Resmî kaynağı paralel takip et.** TUCBS / MAKS (NVİ) için kurumsal veri talebi yap. UAVT mahalle kodu elde edilirse ad eşleştirmesi kod eşleştirmesine dönüşür. Büyükşehir belediyelerinin CBS birimlerine idari mahalle katmanı talebi gönder.
3. **Hukuk:** TKGM uç noktalarının kullanım koşulları ve 14.10.2026 Coğrafi Veri İzinleri Yönetmeliği kapsamında yeniden dağıtım statüsü için yazılı görüş al. OSM için ODbL atıf ve share-alike planı yap. YSK'dan toplu kullanım teyidi iste.
4. **Eşleştirme kuyruğu:** 7.729 eşleşmeyen ve 284 belirsiz kaydı (seçmen sayısına göre sıralı) insan kontrolüne açan basit bir inceleme aracı hazırla. Çıktı `geo_crosswalk` tablosu olsun.
5. **Kapsamı genişletmek ucuz.** Aynı API 2009, 2014 ve 2019 yerel seçimlerini (ve 2019 İstanbul yenilemesini, 2024 yenilemesini) listeliyor. `crawl_2024.py` `secim_ID` parametreli hale getirilerek denenmeli (sandık düzeyi bu yıllar için **henüz doğrulanmadı**). Yıllar arası karşılaştırmada `muhtarlik_ID` kararlılığı ayrıca test edilmeli.
6. **YSK'ya sorulacaklar:** `degisiklik_NEDENI` kodları, oy kullanan > seçmen vakalarının açıklaması, cezaevi sandıklarının mahalle ataması.
7. **Prototip için önerilen ilk adım:** Bir il (ör. Ordu: tüm türler, 2.229 sandık, TKGM kapsamı yüksek) + bir metropol ilçesi (ör. Kadıköy, OSM) üzerinde muhtarlık choropleth + kaynak/kalite paneli. Mimari kararlar bu prototipten sonra verilmeli.

---

## 9. Yeniden üretme

```bash
py -m venv .venv && .venv/Scripts/python -m pip install duckdb pandas pyarrow requests shapely rapidfuzz
.venv/Scripts/python -X utf8 scripts/crawl_2024.py          # YSK, ~17 dk
.venv/Scripts/python -X utf8 scripts/crawl_tkgm.py          # TKGM, ~15 dk
.venv/Scripts/python -X utf8 scripts/osm_fetch.py '<overpass sorgusu>' <dosya>.json.gz
.venv/Scripts/python -X utf8 scripts/parse_2024.py          # → data/staging/ysk_2024/*.parquet
.venv/Scripts/python -X utf8 scripts/qa_2024.py             # kalite raporu
.venv/Scripts/python -X utf8 scripts/match_mahalle.py       # YSK ↔ TKGM
.venv/Scripts/python -X utf8 scripts/match_osm.py           # + OSM, birleşik kapsam
.venv/Scripts/python -X utf8 scripts/compare_tkgm_osm.py    # İstanbul IoU
.venv/Scripts/python -X utf8 scripts/geom_qa.py             # TKGM geometri kalitesi
.venv/Scripts/python -X utf8 scripts/build_outputs.py       # → data/processed, data/samples
```

Çalıştırma çıktıları `logs/` altında: `qa_2024.txt`, `geom_qa.txt`, `geom_qa_overlap.txt`, `match_osm.txt`, `compare_tkgm_osm.txt`.

### Kaynaklar

- YSK Açık Veri Portalı: https://acikveri.ysk.gov.tr/
- TKGM Parsel Sorgu: https://parselsorgu.tkgm.gov.tr/
- OpenStreetMap / Overpass API: https://overpass-api.de/
- İBB Açık Veri Portalı: https://data.ibb.gov.tr/
- Coğrafi Veri İzinleri Yönetmeliği (RG 14.10.2026/33400), haber ve hukuk notu: https://www.alomaliye.com/2026/10/14/cografi-veri-izinleri-yonetmeligi-2/ · https://www.erdem-erdem.av.tr/bilgi-bankasi/cografi-veri-izinleri-yonetmeligi-yayimlandi
- 298 s. Kanun sandık bölgesi / adres hükümleri (AYM 2018/47 dilekçesi): https://normkararlarbilgibankasi.anayasa.gov.tr/Dosyalar/Kararlar/KararPDF/2018-47-nrm.pdf
