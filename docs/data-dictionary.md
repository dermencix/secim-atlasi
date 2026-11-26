# Veri Sözlüğü — 2024 Mahalli İdareler Genel Seçimi

*Kaynak: YSK Açık Veri Portalı API (`secim_ID=20260`), TKGM CBS API, OpenStreetMap. İndirme: 16.10.2026. Ayrıntılı bulgular için bkz. [data-feasibility.md](data-feasibility.md).*

Gösterimler: **PK** = birincil anahtar · ⚠️ = dikkat gerektiren alan · *italik* = bu projede eklenmiş alan (kaynakta yok).

---

## 1. Kod listeleri

### 1.1 `secim_TURU` (seçim türü)

| Kod | Ad (YSK) | Projedeki ad | 2024'te il sayısı |
|---|---|---|---|
| 2 | Belediye Başkanlığı Seçimleri | `belediye_baskanligi` | 81 |
| 3 | Belediye Meclisi Üyeliği Seçimleri | `belediye_meclisi` | 81 |
| 4 | İl Genel Meclis Üyeliği Seçimleri | `il_genel_meclisi` | 51 |
| 6 | Büyükşehir Belediye Başkanlığı Seçimleri | `buyuksehir_baskanligi` | 30 |
| 7 / 8 / 9 | Halkoylaması / Milletvekili / Cumhurbaşkanı | — | (yerel seçimde yok) |

### 1.2 `secim_ID` (yerel seçimler)

| ID | Seçim | Tarih |
|---|---|---|
| 4290 | 29 Mart 2009 Mahalli İdareler Genel Seçimi | 2009-03-29 |
| 11979 | 30 Mart 2014 Mahalli İdareler Genel Seçimi | 2014-03-30 |
| 16400 | 31 Mart 2019 Mahalli İdareler Genel Seçimi | 2019-03-31 |
| 16643 | İstanbul BB Başkanlığı Yenileme Seçimi | 2019-06-23 |
| **20260** | **31 Mart 2024 Mahalli İdareler Genel Seçimi** | **2024-03-31** |
| 20273 | 2 Haziran 2024 Yenileme Seçimi | 2024-06-02 |
| 21272 | 7 Haziran 2026 Mahalli İdareler Ara Seçimi | 2026-06-07 |

### 1.3 Parti slotları (`partiN_ALDIGI_OY`) — 2024, ülke genelinde sabit

Doğrulama: 34.954 başlık kaydının hiçbirinde aynı slot farklı bir ada karşılık gelmiyor. Bir slotun **o seçim çevresinde** kullanılıp kullanılmadığı başlık tablosundan öğrenilir.

| Slot | Parti | Slot | Parti | Slot | Parti |
|---|---|---|---|---|---|
| parti1 | AK PARTİ | parti13 | HKP | parti25 | GBP |
| parti2 | İYİ PARTİ | parti14 | TKH | parti26 | MİLLET |
| parti3 | SOL PARTİ | parti15 | BTP | parti27 | MİLLİ YOL |
| parti4 | BÜYÜK BİRLİK | parti16 | GELECEK PARTİSİ | parti28 | AP |
| parti5 | MEMLEKET | parti17 | YTP | parti29 | ADP |
| parti6 | ANAP | parti18 | CHP | parti30 | MHP |
| parti7 | DSP | parti19 | EMEP | parti31 | TİP |
| parti8 | YENİDEN REFAH | parti20 | HÜDA PAR | parti32 | DEVA PARTİSİ |
| parti9 | DEM Parti | parti21 | HAK-PAR | parti33 | SAADET |
| parti10 | TKP | parti22 | OCAK | parti34 | VATAN PARTİSİ |
| parti11 | ABP | parti23 | AB PARTİ | parti35–40 | (2024'te kullanılmadı) |
| parti12 | ZAFER PARTİSİ | parti24 | DP | | |

`bagimsizN_ALDIGI_OY` (N = 1–50) **seçim çevresine özgüdür**: aynı N farklı belediyelerde farklı adaylardır. Adı yalnızca başlık tablosundan alınabilir.

---

## 2. Ham API yanıtları (`data/raw/ysk_2024/t{tür}/il{il}.jsonl.gz`)

Satır biçimi için bkz. [`data/raw/README.md`](../data/raw/README.md). `kind` değerleri:

| `kind` | Uç nokta | `params` |
|---|---|---|
| `ilce_list` | `getIlceListWithSecim` | `il` |
| `il_agg` | `getSecimSandikSonucList` (yalnız il) — belediye/ilçe toplamları | `il` |
| `baslik` | `getSandikSecimSonucBaslikList` | `il`, `ilce`, `belde`, `cevre` |
| `sandik` | `getSecimSandikSonucList` (ilçe + çevre) — sandık satırları | `il`, `ilce`, `belde`, `cevre` |

### 2.1 `ilce_list` gövdesi

| Alan | Tip | Açıklama |
|---|---|---|
| `ilce_ID` | int | YSK ilçe kimliği (iç kod; plaka/TÜİK kodu değil) |
| `belde_ID` | int | 0 = ilçe belediyesi; > 0 = belde belediyesi |
| `secim_CEVRESI_ID` | int | Seçim çevresi (belediye/ilçe/il). Tür 2 ve 3'te her belediye ayrı çevredir; tür 6'da il tek çevredir. |
| `ilce_ADI` | str | Beldelerde "İLÇE BELDE" (ör. "BAYBURT MERKEZ ARPALI") |
| `secim_CEVRESI_ADI`, `yerlesim_YERI_ID` | null | Kullanılmıyor |

### 2.2 `baslik` gövdesi

| Alan | Tip | Açıklama |
|---|---|---|
| `sira_NO` | int | Pusuladaki sıra (parti slot numarasıyla aynı). Bağımsızlarda çevreye özgü. |
| `ad` | str | Parti kısa adı ya da bağımsız adayın adı soyadı |
| `column_NAME` | str | Sandık satırındaki sütun adı (ör. `parti18_ALDIGI_OY`, `bagimsiz1_ALDIGI_OY`) |

---

## 3. Sandık satırı — `getSecimSandikSonucList` / `data/staging/ysk_2024/sandik.parquet`

Satır = bir sandığın bir seçim türündeki sonucu. **PK: (`secim_TURU`, `sandik_ID`)** — 576.350 satırda tekrar yok.

### 3.1 Kimlik ve coğrafya

| Alan | Tip | Boş | Açıklama |
|---|---|---|---|
| `secim_ID` | int | 0 | Hep 20260 |
| `secim_TURU` | int | 0 | Bkz. 1.1 |
| `il_ID` | int | 0 | **Plaka kodu** (1–81) |
| `il_ADI` | str | 0 | Büyük harf, Türkçe karakterli (UTF-8) |
| `ilce_ID` | int | 0 | YSK ilçe kodu; 973 tekil değer |
| `ilce_ADI` | str | 0 | ⚠️ Belde sandıklarında "İLÇE - BELDE" (ör. "BESNİ - KESMETEPE"); 1.338 tekil değer |
| `belde_ID` | int | 0 | 0 = belde değil |
| `muhtarlik_ID` | int | 0 | **YSK muhtarlık kodu** (mahalle ya da köy); 50.326 tekil. UAVT/TKGM/TÜİK koduyla aynı değil. |
| `muhtarlik_ADI` | str | 0 | ⚠️ "… MAH." / "… KÖYÜ" ekli; belde mahallelerinde "BELDE-AD MAH."; cezaevi sandıklarında cezaevi adı |
| `cezaevi_ID` | int | 0 | 0 = normal sandık; ≠ 0 = cezaevi sandığı (846 satır) ⚠️ ev sahibi mahallenin `muhtarlik_ID`'sini taşır |
| `birim_ID` | int | 0 | Seçim kurulu / birim kodu (1.094 tekil). Adı API'de yok. |
| `sandik_ID` | int | 0 | **Tekil sandık kimliği** (206.834); türler arası ortak |
| `sandik_NO` | str | 0 | İlçe içindeki sandık numarası (ör. "1001"); cezaevlerinde 99xx |
| `sandik_SONUC_ID` | int | 0 | ⚠️ Türler arasında paylaşılabilir. Anahtar olarak kullanmayın. |
| `ulke_ID`, `dis_TEMSILCILIK_ID`, `gumruk_ID` | int | 0 | Yurt içinde hep 0 |
| `sandik_RUMUZ`, `gumruk_SANDIK_TARIHI` | null | %100 | Yurt içinde kullanılmıyor |

### 3.2 Sayımlar

| Alan | Tip | Açıklama | Tutarlılık kuralı (doğrulandı) |
|---|---|---|---|
| `secmen_SAYISI` | int | Sandık listesindeki kayıtlı seçmen | Türler arasında aynı sandıkta birebir eşit |
| `oy_KULLANAN_SECMEN_SAYISI` | int | Oy kullanan | = geçerli + geçersiz (0 istisna). ⚠️ 4.591 satırda > `secmen_SAYISI` |
| `gecerli_OY_TOPLAMI` | int | Geçerli oy | = Σ başlıktaki aday/parti sütunları (0 istisna) |
| `gecersiz_OY_TOPLAMI` | int | Geçersiz oy | |
| `itirazsiz_GECERLI_OY_SAYISI` | int | İtirazsız geçerli oy | itirazsız + itirazlı = geçerli (0 istisna) |
| `itirazli_GECERLI_OY_SAYISI` | int | İtirazlı geçerli oy | |
| `parti1_ALDIGI_OY` … `parti40_ALDIGI_OY` | int | Parti oyları | Bkz. 1.3; kullanılmayan slot = 0 |
| `bagimsiz1_ALDIGI_OY` … `bagimsiz50_ALDIGI_OY` | int | Bağımsız aday oyları | Çevreye özgü; 2024'te en yüksek kullanılan slot 27 |
| `bagimsiz_TOPLAM_OY` | int | Bağımsızların toplamı | = Σ bagimsizN (birebir) |
| `ittifak1_ALDIGI_OY` … `ittifak5_ALDIGI_OY` | int | İttifak oyları | 2024 yerelde hep 0 |

### 3.3 Süreç alanları

| Alan | Tip | Değerler | Açıklama |
|---|---|---|---|
| `sandik_SONUC_TUTANAGI` | int | hep 1 | Sonuç tutanağı var |
| `sandik_DOKUM_CETVELI` | int | hep 1 | Döküm cetveli var |
| `denetim_TUTANAGI` | int | 0 / 1 (2.693) | Denetim tutanağı var |
| `birlestirme_TUTANAGI_*` (11 alan) | int | hep 0 | Birleştirme tutanağı bayrakları (sandık düzeyinde kullanılmıyor) |
| `degisiklik_NEDENI` | int | 0 / 1 (3.654) / 2 (1.952) | ⚠️ Anlamı belgelenmemiş |
| `versiyon` | int | hep 0 | |
| `son_ISLEM_TARIHI` | str (ISO 8601, UTC) | 2024-03-31T14:00 → 2024-04-22 | Son güncelleme zamanı |

### 3.4 Projede eklenen alanlar

| Alan | Açıklama |
|---|---|
| *`_cevre_id`* | İsteğin `secimCevresiId` parametresi (başlık eşlemesi için gerekli) |
| *`_retrieved_at`* | İndirme zamanı (UTC) |
| *`secim_turu_adi`* | 1.1'deki proje adı |

---

## 4. Türetilmiş tablolar

### 4.1 `data/staging/ysk_2024/sandik_oy.parquet` — uzun format (11,9 M satır)

| Alan | Açıklama |
|---|---|
| `secim_TURU`, `il_ID`, `ilce_ID`, `belde_ID`, `_cevre_id`, `muhtarlik_ID`, `sandik_ID`, `sandik_NO` | Sandık satırından |
| `column_NAME` | Kaynak sütun (ör. `parti18_ALDIGI_OY`) |
| `ad` | Başlıktan gelen parti/aday adı |
| `sira_NO` | Pusula sırası |
| `oy` | Oy sayısı |
| *`baslikta_var`* | False ise slot o çevrenin başlığında yok (2024'te sıfır olmayan böyle bir kayıt yok) |

### 4.2 `data/staging/ysk_2024/baslik.parquet`
`secim_turu`, `il_id`, `cevre_id`, `sira_NO`, `ad`, `column_NAME` — 34.954 satır.

### 4.3 `data/staging/ysk_2024/belediye_agg.parquet`
YSK'nın il sorgusuyla döndürdüğü belediye (tür 2/3) veya ilçe (tür 4/6) toplamları. Sandık satırıyla aynı alanlar, ancak `muhtarlik_*` ve `sandik_*` boş. ⚠️ `secim_TURU` hep 0; doğru tür *`secim_turu`* alanındadır. QA'da sandık toplamlarıyla birebir eşleşti (3.697 birim).

### 4.4 `data/processed/2024_muhtarlik_ozet.parquet` — muhtarlık × seçim türü

| Alan | Açıklama |
|---|---|
| `secim_TURU`, `secim_turu_adi`, `il_ID`, `il_ADI`, `ilce_ID`, `belde_ID`, `muhtarlik_ID`, `muhtarlik_ADI` | Kimlik |
| `sandik_sayisi`, `secmen`, `oy_kullanan`, `gecerli`, `gecersiz` | Sandıkların toplamı (gözlenmiş) |
| `cezaevi` | Grupta cezaevi sandığı var mı? (Cezaevi kayıtları ayrı satırdır, çünkü `muhtarlik_ADI` farklıdır.) |
| `tkgm_mahalle_id`, `tkgm_eslesme`, `tkgm_geometri_var` | TKGM eşleşmesi (bkz. 4.6) |
| `osm_id` | OSM relation id (ad eşleşmesi) |
| `kaynak` | `tkgm` / `osm` / `tkgm+osm` / `yok`: hangi kaynakta poligon bulundu |

### 4.5 `data/processed/2024_muhtarlik_oy.parquet` — muhtarlık × tür × aday/parti
`secim_TURU`, `il_ID`, `ilce_ID`, `belde_ID`, `secim_cevresi_id`, `muhtarlik_ID`, `column_NAME`, `aday_parti`, `oy`.

### 4.6 `data/staging/match/muhtarlik_tkgm.parquet` ve `muhtarlik_birlesik.parquet`

| Alan | Açıklama |
|---|---|
| `il_ID`, `il_ADI`, `ilce_ID`, `ilce_ADI`, `ilce_ADI_saf`, `belde_ID`, `muhtarlik_ID`, `muhtarlik_ADI` | YSK tarafı (`ilce_ADI_saf` = " - BELDE" eki atılmış hali) |
| `sandik_sayisi`, `secmen` | Bağlam / önceliklendirme için |
| `key`, `kind` | Normalize ad anahtarı ve tür (`mah`/`koy`/'') |
| `tkgm_il_id`, `tkgm_ilce_id`, `ilce_method` | İl/ilçe eşleştirmesi (`exact`/`fuzzy`/`unmatched`) |
| `tkgm_mahalle_id`, `tkgm_mahalle_adi` | Eşleşen TKGM birimi |
| `method` | `exact` · `exact_type` (ad aynı, tür eki farklı) · `fuzzy` (≥ 92, tek aday) · `ambiguous` (birden çok aday, seçim yapılmadı) · `unmatched` |
| `score`, `n_candidates` | Benzerlik puanı, aday sayısı |
| `tkgm_geometri_var` | TKGM kaydının geometrisi boş değil mi? |
| `osm_id`, `osm_method`, `kaynak` | Yalnız `muhtarlik_birlesik.parquet`'te |

### 4.7 `data/staging/match/tkgm_mahalle_attrs.parquet` / `tkgm_mahalle_geom.parquet`

| Alan | Açıklama |
|---|---|
| `tkgm_il_id`, `tkgm_il_adi`, `tkgm_ilce_id`, `tkgm_ilce_adi` | TKGM hiyerarşisi (ad yazımında ı/i hataları olabilir) |
| `tkgm_mahalle_id` | TKGM idari birim kimliği (PK) |
| `tkgm_mahalle_adi` | Ör. "Ahmet Yesevi", "Akbulut Köyü", "Kilinçaslan/Cumhuriyet" |
| `key`, `keys`, `kind` | Normalize anahtarlar |
| `ysk_eslesme_sayisi` | Kaç YSK muhtarlığının bu poligona eşlendiği (> 1 ise kontrol gerekli) |
| `geometry_geojson` | GeoJSON metni (WGS84). ⚠️ 2.768 kayıtta `null`, 282 geçersiz. ⚠️ **Kentlerde kadastro mahallesidir, idari mahalle değil.** |

---

## 5. Eşleştirme anahtarı (normalizasyon)

```
ham ad → NFC → Türkçe büyük harf (i→İ, ı→I) → ASCII katlama (İ/I→I, Ş→S, Ğ→G, Ü→U, Ö→O, Ç→C, Â→A)
       → [^A-Z0-9 ] → boşluk → MAHALLESİ|MAHALLE|MAH|KÖYÜ|KÖY|MEZRASI eklerini sil → boşlukları sil
"AŞAĞI BAŞKÖY KÖYÜ" → "ASAGIBASKOY"     "Hacı Ali Efendi" → "HACIALIEFENDI"
```

Kural: ham ad **her zaman saklanır**. Anahtar yalnızca karşılaştırma için kullanılır, gösterimde kullanılmaz.

---

## 5b. Aday listeleri (`get…AdayListesi?secimId&ilId`)

| Alan | Açıklama |
|---|---|
| `il_KODU`, `il_ADI` | Plaka kodu ve il adı |
| `ilce_KODU` | ⚠️ Sonuç verisindeki `ilce_ID` ile aynı kod sistemi değil (Ordu/Akkuş: 1119 ↔ 19); ilçe **adıyla** eşleyin |
| `ilce_ADI`, `belde_ADI` | Büyükşehir listesinde `ilce_ADI` boş |
| `adi_SOYADI` | Aday adı (büyük harf) |
| `parti_KISA_ADI`, `parti_ADI` | Bağımsızlarda "BAĞIMSIZ". ⚠️ Meclis listesinde `DEM PARTİ`, sonuçlarda `DEM Parti` |
| `adaylik_TURU` | Meclis: `ASIL` / `YEDEK` / `KONTENJAN`; başkanlıkta boş |
| `aday_SIRA_NO` | Meclis liste sırası (1 = liste başı) |
| `secilme_SIRASI`, `secilme_TURU`, `parti_RENK`, `secim_CEVRESI_ADI` | 2024'te boş |

## 6. Bilinen tuzaklar (özet)

1. `sandik_SONUC_ID` anahtar değildir; `(secim_TURU, sandik_ID)` kullanın.
2. `bagimsizN` slot numarası çevreye özgüdür; adı başlık tablosundan alın.
3. Cezaevi sandıkları ev sahibi mahallenin `muhtarlik_ID`'sini taşır. Mahalle haritasında ayırın.
4. Belediye başkanlığı/meclisi yalnızca belediye sınırları içini kapsar. Tüm ülke için tür 4 ∪ tür 6 (+ Bozcaada/Gökçeada için tür 2) kullanın.
5. İl toplamı yanıtında `secim_TURU = 0` döner.
6. Oy kullanan > kayıtlı seçmen (4.591 satır) düzeltilmeden işaretlenmeli.
7. 2 Haziran 2024 yenileme seçimi (20273) bu veride yok.
8. TKGM poligonu kentte idari mahalleyi temsil etmeyebilir; OSM ya da belediye kaynağı tercih edilmeli.
9. Aday listeleri sonuçlara ilçe adı + parti kısa adı (Türkçe büyük harf duyarsız) ile bağlanır; kod alanları uyuşmaz.
