# Kaynak dizini, eşleştirme sicili ve dayanak göstergeleri

*26 Ekim 2026. İnceleme raporunun 4. maddesi: her sonuca kaynak belgesi, tarihsel eşleştirme kaydı, kapsam/güven bilgisi.*

## Kartlarda: Oy / Eşleştirme / Sınır

Her kartın Sonuç sekmesinin sonunda üç ayrı satır var. Önceki tek "Sonuç: gözlenmiş" etiketi üç ayrı konuyu birlikte
anlatıyor, aritmetik doğruluğu da onaylıyormuş gibi okunuyordu.

| Satır | Ne söyler | Örnekler |
|---|---|---|
| **Oy** | Sayıların nereden geldiği | YSK Açık Veri sandık sonuçları · N sandığın toplamı; YSK ilçe birleştirme tutanakları (2007); YSK arşiv tablosu (1984–2004); TÜİK il tablosu (1950–2002) |
| **Eşleştirme** | Sonucun 2024 sınırına nasıl bağlandığı | aynı YSK muhtarlık/ilçe kimliği; adla (tekil ad); tutanaktaki adla (2007); o yılın il düzeni |
| **Sınır** | Çizilen sınırın kaynağı | TKGM il/ilçe (2024); OpenStreetMap / TKGM mahalle (resmî değil); sınır yok (neden) |

İşaretler metinle birlikte okunur: **✓** doğrudan (kimlikle, birebir), **!** dikkat (adla bağlantı, bağlanamadı, sınır
çakışması/riski, parti toplamları kaynakta tutarsız), **–** bilgi (kaynak tablo olduğu gibi, 2024 sınırı o yıla
uygulanmış). Kayıtlı seçmenden fazla oy kullanılan sandıklar yalnız yazılır, dikkat işareti almaz: birçok birimde var
ve nedeni veride yok.

## Kaynak belgeler (Notlar sekmesi)

`scripts/build_kaynak_dizini.py` → `sonuc/{yıl}/kaynak{NN}.json`. Ham veri her HTTP yanıtını adresi, indirme zamanı ve
gövdenin SHA-256 özetiyle saklıyor (`data/raw/README.md`). Dizin bu yanıtları il başına birimlere bağlar:

- **YSK Açık Veri yılları** (yerel 2009–2024, genel 2010–2023): mahalle → sandık satırlarını içeren
  `getSecimSandikSonucList` yanıtı (satırlardaki `muhtarlik_ID` ile); ilçe/belde → o ilçe/belde/çevre sorguları; il →
  il toplamı sorgusu. Her sandık sorgusunun yanında, `partiN_ALDIGI_OY` sütunlarının hangi partiye ait olduğunu veren
  `getSandikSecimSonucBaslikList` yanıtı. Yenileme seçimi yanıtları (2 Haziran 2024, 23 Haziran 2019 İstanbul) etiketli.
  Adresler doğrudan YSK sunucusunda JSON olarak açılır (26 Ekim'de denendi; ek başlık gerekmiyor).
- **2007 milletvekili:** ilçenin birleştirme tutanakları (PDF; parti ve bağımsız aday dosyaları). Dosya → ilçe eşlemesi
  `logs/mv2007_tutanak_tarama.json` (build_mv2007.py ile aynı), adres/zaman/SHA-256 `data/raw/MANIFEST.jsonl`.
- **1999/2004 ve öncesi, TÜİK yılları:** birim başına belge yok; yılın kaynak sayfası (`iller.json` → `kaynak_url`).
- Islak imzalı sandık tutanaklarının görüntüleri `sonuc.ysk.gov.tr`'de; YSK doğrulama sorusu (CAPTCHA) istediği için
  indirilmedi, yalnız bağlantı verilir.
- **Veri sürümü:** yayın paketinde `<meta name="veri-surumu">` (paket tarihi · commit), `scripts/build_yayin.py` yazar.

Denetim (`tests/veri_denetim.py`): 15 açık veri seçiminde sonucu olan her muhtarlık × yarışın sorgusu dizinde (26 Ekim:
eksik 0), her kayıtta YSK adresi, zaman ve 64 haneli SHA-256.

## Eşleştirme sicili

`scripts/build_eslesme_sicili.py` → `sonuc/{yıl}/eslesme.csv` (UTF-8 BOM, `;`). İl kartının Notlar sekmesinden indirilir.
Varsayılan bağlantı aynı YSK kimliğidir ve sicile yazılmaz; sicil **istisnaları** tutar:

| Yöntem | Anlamı |
|---|---|
| adla | Yılın YSK muhtarlık kimliği 2024'te yok; aynı ilçede tekil adla 2024 muhtarlığına bağlandı (çoğunlukla köy → mahalle) |
| adla (il içinde) | İlçesi sonradan bölünen/adı değişen il merkeziydi: aynı ilde, sonradan kurulan ilçelerde tekil adla |
| tutanak adıyla | 2007 tutanağında kimlik yok; aynı ilçedeki 2009 YSK muhtarlığına adla, oradan 2024'e |
| yakın adla | 2007: yazım farkıyla (yakın ad) |
| belde adıyla | 2007'de belde, 2009'da tek mahalle: sonuç bugünkü alanın bir parçasına ait |
| bağlanamadı | Birim 2024'te yok (birleşmiş, kaldırılmış ya da adı değişmiş); haritada çizilemez, sonucu tabloda |
| adla (ad değişikliği) / adla (parantez içi ad) / il merkezi | Arşiv yıllarında ilçe adının 2024 ilçesine bağlanması |
| o yıl yok | 2024 ilçesi o yıl yoktu (sonradan kuruldu); sonucu o yılki ilçesinin içinde |
| o yılın iline dahil | Bugünkü il o yıl başka ilin parçasıydı; harita o yılın il düzeniyle |

Sayılar (26 Ekim): 2009 23.060 istisna (15.255 adla, 6.258 bağlanamadı, 1.547 il içinde adla); 2014 674; 2019 237;
2024 0; 2007 52.408 (çoğu tutanak adıyla); arşiv yılları 129–150 ilçe kaydı.

**Sınır:** Bu, resmî bir bölünme/birleşme (soy ağacı) kaydı değildir. YSK ve TÜİK böyle bir tablo yayımlamıyor; adla
bağlantılar tekil ad kuralıyla kurulmuş tahmini eşleşmelerdir. Bir birimin alanı yıllar içinde değiştiyse (bölünme,
birleşme) aynı kimlik bile aynı alanı garanti etmez; kartta "o yılki alan farklı olabilir" diye yazılır.

## Yeniden üretme

```
python -X utf8 scripts/build_kaynak_dizini.py        # bütün açık veri yılları + mv2007 (≈ 15 dk)
python -X utf8 scripts/build_eslesme_sicili.py       # bütün yıllar (≈ 1 dk)
```
