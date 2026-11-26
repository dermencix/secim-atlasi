# Genel oylamalar — YSK Açık Veri kapsamı (keşif, 17.10.2026)

Milletvekili (tür 8), cumhurbaşkanı (tür 9) ve halkoylaması (tür 7) için YSK Açık Veri API'si yoklandı
(`scripts/probe_genel.py`; ham yanıtlar `data/raw/ysk_api/genel/`, özet `logs/probe_genel.json`).

## Kapsam

| Oylama | secim_ID | Tür | İl satırı | Çok çevreli iller | Özellik |
|---|---:|---:|---:|---|---|
| 14 Mayıs 2023 milletvekili | 20230 | 8 | 87 | İstanbul 3, Ankara 3, İzmir 2, Bursa 2 | ittifak sütunları |
| 14 Mayıs 2023 cumhurbaşkanı, 1. tur | 20230 | 9 | 81 | – | 4 aday (İnce çekildi ama oy pusulasında) |
| 28 Mayıs 2023 cumhurbaşkanı, 2. tur | 20240 | 9 | 81 | – | 2 aday |
| 24 Haziran 2018 milletvekili | 16300 | 8 | 87 | aynı | ittifak sütunları (Cumhur, Millet) |
| 24 Haziran 2018 cumhurbaşkanı | 16300 | 9 | 81 | – | 6 aday |
| 1 Kasım 2015 milletvekili | 14868 | 8 | 85 | İstanbul 3, Ankara 2, İzmir 2 | – |
| 7 Haziran 2015 milletvekili | 13884 | 8 | 85 | aynı | – |
| 10 Ağustos 2014 cumhurbaşkanı | 13340 | 9 | 81 | – | 3 aday |
| 12 Haziran 2011 milletvekili | 7468 | 8 | 85 | aynı | – |
| 16 Nisan 2017 halkoylaması | 15575 | 7 | 81 | – | Evet / Hayır |
| 12 Eylül 2010 halkoylaması | 6522 | 7 | 81 | – | Evet / Hayır |

API'de 2011 öncesi genel oylama yok (1923–2007 için başka kaynak gerekir; bkz. "Sonraki adımlar").

## Bulgular

- **Sandık düzeyi, muhtarlık kimliğiyle.** Bütün oylamalarda her sandık satırında `muhtarlik_ID` ve adı var (örnek Bayburt/Aydıntepe: 29–34 sandığın tamamı). Yerel seçimlerdeki hat (muhtarlık kimliğiyle 2024 sınırına bağlama) doğrudan kullanılabilir.
  - 2011 ve 2010 oylamaları 2012 büyükşehir yasasından öncedir; 2009'daki gibi kimlik kırılması (%76,5 ortak) beklenir.
  - 2014 ve sonrası için kimliklerin 2024 ile büyük ölçüde ortak olması beklenir.
- **Çevre:**
  - Milletvekili seçiminde İstanbul, Ankara, İzmir ve (2018'den beri) Bursa birden çok seçim çevresine bölünüyor. İlçe listesi yalnız çevre kimliğiyle dönüyor.
  - Cumhurbaşkanı ve halkoylamasında bütün ülke tek çevre; ilçe listesi yine çevre kimliğiyle dönüyor.
  - Tarayıcı (`crawl_2024.py`) bu türlerde çevre başına iş yapacak şekilde uyarlandı; dosya adı `il{NN}_c{çevre}.jsonl.gz`.
- **İttifaklar (2018, 2023 milletvekili):**
  - Başlıkta `ittifakN_ALDIGI_OY` sütunları var: yalnız ittifak işaretlenmiş oylar.
  - Parti oyları ile ittifak oylarının toplamı geçerli oya eşit (örnek: 210 + 1 = 211).
  - YSK sandalye hesabında bu oyları ittifak partilerine dağıtır; API'de `getIttifakDagitilmamisList` de var.
  - **Karar önerisi:** haritada dağıtılmamış ham değerler. "İttifak oyu (yalnız ittifak işaretli)" ayrı satır olarak gösterilir; dağıtım yapılmaz.
- **Cumhurbaşkanı ve halkoylaması:**
  - Adaylar ve Evet/Hayır, `bagimsizN_ALDIGI_OY` sütunlarında, başlıkta adlarıyla geliyor.
  - Bazı başlıklarda `sira_NO=0` olan ek satırlar var (aynı adın ikinci kaydı, çekilen adaylar). Ayrıştırmada bunlar ayrıca denetlenecek.
- **Yurt dışı ve gümrük kapıları** sandık/muhtarlık düzeyinde haritaya konamaz; API yalnız toplam veriyor.
  - `yurtIciDisi=2` (il boş): "ÜLKELER" ve "GÜMRÜK KAPILARI" toplamları.
  - `yurtIciDisi=3`: "YURT İÇİ" ve "YURT DIŞI" toplamları.
  - Yurt içi il toplamları: `yurtIciDisi=1`, il boş.
  - Doğrulama, 2023 CB 1. tur Erdoğan: yurt içi 26.086.102 + yurt dışı 1.047.747 = 27.133.849, resmî sonuçla aynı. Yurt dışı = ülkeler 1.676.268 + gümrük 146.847 (geçerli oy).
  - Temsilcilik ve gümrük listeleri de var (`getTemsilcilikList`, `getGumrukList`). Ülke bazında sonuç `ulkeId` ile alınabilir; şimdilik gerekmiyor.
  - **Karar önerisi:** Türkiye kartında yurt içi + yurt dışı ayrı ayrı ve toplam; harita yalnız yurt içi.

## 2023 milletvekili seçimi haritada (17.10.2026)

- **Tarama:** `crawl_2024.py --secim 20230 --types 8,9`. Toplam 168 iş (87 çevre + 81 il), 0 hata, 29 MB. Cumhurbaşkanı 1. tur da indirildi, henüz haritada değil.
- **Üretim:** `parse_2024.py` → `build_genel_results.py --anahtar mv2023 --tur 8` → `secim-data/sonuc/mv2023/`.
- **Denetimler:**
  - 973 ilçenin tamamı YSK ilçe toplamlarıyla birebir.
  - 192.214 sandığın her birinde oy toplamı geçerli oya eşit.
  - Yurt içi toplam, YSK'nın yurt içi satırıyla aynı; ülkeler + gümrük = yurt dışı.
- **Kapsama:** haritada çizilebilen seçmen %90,8. Muhtarlık kimliği 2024'te olmayan 61 birim, aynı ilçede tekil adla bağlandı.
- **Türkiye (yurt içi + yurt dışı, ittifak oyu dağıtılmamış):** AK PARTİ %35,24, CHP %25,12, MHP %9,96, İYİ %9,60, YSP %8,82. Ayrıca yalnız ittifak işaretli oylar: Cumhur %0,53, Millet %0,33.
  - YSK'nın ilan ettiği oranlar (%35,62 / %25,35 / %10,07 / %9,69 / %8,82) bu oyların ittifak partilerine dağıtılmış hâlidir.
  - Kayıtlı ittifakı olmayan YSP'de iki oran aynıdır; fark tam olarak dağıtılmayan ittifak oylarından gelir.
- **İl düzeyi:** birinci parti AK PARTİ 58 il, YEŞİL SOL PARTİ 13, CHP 10. Çok çevreli illerde il kartında çevre ayrıntısı var.
- **Arayüz:**
  - Yeni "Oylama" seçimi (Yerel seçim / Milletvekili). Yıl düğmeleri ve karşılaştırma listesi seçilen türe göre değişir.
  - Değişim, tek yıl olduğu için şimdilik kapalı.
  - Ekranda görünen yıl ile veri anahtarı ayrıldı (`mv2023` → "2023"). Türkçe ekler genelleştirildi (2018'de, 2010'da, 2017'ye, Kas. 2015'te).
  - YEŞİL SOL PARTİ mor görsel geleneğe eklendi; cumhurbaşkanı adayları için aday gösteren parti rengi ve Evet/Hayır renkleri hazır.

## Bütün genel oylamalar haritada (17.10.2026)

`scripts/genel_hepsi.py` her oylamayı sırayla tarar, ayrıştırır ve üretir (var olan adımları atlar; günlükler `logs/genel_*.log`).
Her oylamada bütün ilçeler YSK ilçe toplamlarıyla birebir ve her sandıkta oy toplamı = geçerli oy.
Türkiye toplamı = yurt içi + yurt dışı (ülkeler + gümrük).

| Anahtar | Oylama | İlçe | Çizilebilen seçmen | Türkiye toplamı (ilk sıralar) | Resmî sonuçla |
|---|---|---:|---:|---|---|
| `mv2023` | Milletvekili 2023 | 973 | %90,8 | AK P. 35,24 · CHP 25,12 · MHP 9,96 · İYİ 9,60 · YSP 8,82 | ittifak oyu dağıtılmadan* |
| `cb2023a` | Cumhurbaşkanı 2023, 1. tur | 973 | %90,8 | Erdoğan 49,52 · Kılıçdaroğlu 44,88 · Oğan 5,17 · İnce 0,43 | aynı |
| `cb2023b` | Cumhurbaşkanı 2023, 2. tur | 973 | %90,8 | Erdoğan 52,18 · Kılıçdaroğlu 47,82 | aynı |
| `mv2018` | Milletvekili 2018 | 972 | %90,2 | AK P. 41,85 · CHP 22,49 · HDP 11,70 · MHP 10,90 · İYİ 9,89 | ittifak oyu dağıtılmadan* |
| `cb2018` | Cumhurbaşkanı 2018 | 972 | %90,2 | Erdoğan 52,59 · İnce 30,64 · Demirtaş 8,40 · Akşener 7,29 | aynı |
| `mv2015k` | Milletvekili Kasım 2015 | 970 | %90,4 | AK P. 49,50 · CHP 25,32 · MHP 11,90 · HDP 10,76 | aynı |
| `mv2015h` | Milletvekili Haziran 2015 | 970 | %90,4 | AK P. 40,87 · CHP 24,95 · MHP 16,29 · HDP 13,12 | aynı |
| `cb2014` | Cumhurbaşkanı 2014 | 970 | %90,4 | Erdoğan 51,79 · İhsanoğlu 38,44 · Demirtaş 9,76 | aynı |
| `ref2017` | Halkoylaması 2017 | 970 | %90,2 | Evet 51,41 · Hayır 48,59 | aynı |
| `mv2011` | Milletvekili 2011 | 957 | %79,3 | AK P. 49,83 · CHP 25,98 · MHP 13,01 | aynı |
| `ref2010` | Halkoylaması 2010 | 957 | %79,2 | Evet 57,88 · Hayır 42,12 | aynı |

\* Kayıtlı ittifakı olmayan partilerde (2018 HDP, 2023 YSP) oran resmî sonuçla aynıdır. İttifak partilerinde fark, yalnız ittifak işaretli oyların (2023: Cumhur %0,53, Millet %0,33) dağıtılmamasından gelir.

- **2010 ve 2011:** 2012 büyükşehir yasasından önce olduğu için muhtarlık kimliklerinin bir kısmı 2024'te yok; haritaya bağlanabilen seçmen %79 (2009 yerel seçimiyle aynı durum). Bağlanamayanlar tablolarda ve listelerde yer alır.
- **2011:** BDP destekli "Emek, Demokrasi ve Özgürlük Bloku" adayları bağımsız girdi; aday adlarıyla, gri görünürler. Parti olarak birleştirilmedi.
- **Ayrıştırma düzeltmesi:** cumhurbaşkanı ve halkoylamasında başlık her il için yeniden geldiğinden oylar ilk denemede katlandı. Denetim bunu yakaladı; başlık artık (tür, çevre, sütun) başına teke indiriliyor. Aynı sütuna birden çok ad düşen tek durum (`bagimsiz_ALDIGI_OY`, sıra 0) adsız bırakılıyor; bu sütunda oy yok.
- **Renkler:**
  - Cumhurbaşkanı adayı → aday gösteren partinin rengi.
  - İhsanoğlu (2014, CHP-MHP ortak adayı) → ayrı camgöbeği #0f9fb5.
  - Evet #1c5cab / Hayır #e17c2b (parti rengi değil; çift ve 2014 üçlüsü validate_palette.js'yi geçer).
  - HDP ile YEŞİL SOL PARTİ ayrı parti olarak tutulur (değişim hesaplanmaz); ikisi de mor görsel gelenekte.
- **Arayüz:**
  - Oylama grupları: Yerel / Milletvekili / Cumhurbaşkanı / Halkoylaması. Değişim aynı grup içinde iki oylama arasında (ör. Haz. → Kas. 2015, 1. → 2. tur 2023).
  - Değişim modunda seçili yıl, karşılaştırmanın yeni yılına eşitlenir; önceden son yılı içermeyen çiftlerde harita boş kalıyordu.

## Milletvekili 1950–2007: TÜİK yayını, il düzeyi (18.10.2026)

**Kaynak.** TÜİK, *Milletvekili Genel Seçimleri 1923–2011* (278 sayfa; YSK sunucusunda: `https://www.ysk.gov.tr/doc/dosyalar/1923-2011-MVSecimleri-Tuik.pdf`; `data/raw/ysk_arsiv/mv/`).
- **Tablo 23:** 1950–1977, il başına bir sayfa.
- **Tablo 24:** 1983–2011, il başına iki sayfa.
- Her il-yıl için: kayıtlı seçmen, oy kullanan, geçerli oy (1983+: gümrük ve toplam geçerli), milletvekili sayısı ve parti başına alınan oy, oy oranı, milletvekili.

| Dönem | Yayında ne var | Haritada |
|---|---|---|
| 1923–1943 (tek parti) | Yalnız illerin milletvekili sayısı | yok (oy sonucu yok) |
| 1946 | İl bazında oy verisi yok ("veri kaynağına ulaşılamadı"); partilere göre milletvekili sayısı var | yok |
| 1950, 1954, 1957 | Oy = aday başına **ortalama** oy; oranlar yayının yüzdeleri | il; oran yayından |
| 1961–2007 | Alınan oy, oran, milletvekili | il |
| 2011 | Aynı | API'den sandık düzeyinde (yayın çapraz denetim için) |

**Ayrıştırma (`scripts/parse_tuik_mv.py`).**
- Sayılar sağa hizalı, binlik ayırıcı boşluk. Her parça, sağ kenarı en yakın yıl sütununa atanır.
- Yazı tipi kodları (`(cid:248)` = İ, `(cid:247)` = ğ, `(cid:250)` = ş …) çevrilir.
- Dipnot, sayfa altlığı ve sayfa numarası satırları ayıklanır.
- Sonuç: 84 il adı (eski adlar dahil) ve 1.155 il-yıl satırı.

**Doğrulama.**
- **2011 çapraz denetimi (bağımsız kaynak):** il geçerli oyları, API'deki sandık toplamlarıyla 81 ilin 80'inde birebir aynı.
  - Parti oylarındaki küçük farkın nedeni, yayının il satırlarına gümrük kapısı oylarını katması.
- **Türkiye toplamları** bilinen resmî sonuçlarla örtüşüyor: 1961 CHP %36,74; 1965 AP %52,87; 1983 ANAP %45,14; 1995 RP %21,38 (sandalye 158/135/132/76/49); 1999 DSP %22,19; 2002 AK P. %34,28; 2007 AK P. %46,58.
- **Kaynaktaki iç tutarsızlıklar** (`staging/tuik_mv/mv_il.denetim.json`) düzeltilmedi:
  - Parti oyları toplamı ≠ geçerli oy: 116 il-yıl (1961'de 41 il; 1999'dakiler ±1–3 oy).
  - Parti milletvekilleri ≠ il milletvekili: 1 (Bingöl 1983).
  - İller ≠ Türkiye satırı: 1987'den sonra Türkiye satırında il satırlarında olmayan seçmenler var (gümrük/yurt dışı; 2011'de 2,5 milyon kayıtlı seçmen).
- **1950–1957:** yayının oranları yaygın bilinen ulusal oranlardan farklı olabilir (ör. 1950 DP: yayında %55,2; birçok kaynakta %52,7). Yöntem çoğunluk sistemi ve ortalama oydur; yayının değeri değiştirilmedi, kartta not var.

**Adlandırma (`scripts/build_tuik_mv.py`).**
- Yayın dipnotu: 1954 TİP satırı = İşçi Partisi, 1957 YTP satırı = Vatan Partisi, 1969 CGP satırı = Güven Partisi, 1969 TBP satırı = Birlik Partisi. Gerçek parti adıyla yazıldı ("YTP(VP)" etiketi de YTP satırıdır).
- Aynı kısaltmalı farklı partiler ayrıldı: "DEMOKRAT PARTİ (1946)" ≠ sonraki DP; "MİLLET PARTİSİ (1948)" / "(1962)" / 1992 MİLLET; YTP (1961) ≠ "YTP (2002)".
- CHP 1950–1977 ile 1995 sonrası aynı ad olarak tutuldu (1981'de kapatıldı, 1992'de yeniden açıldı; değişim modunda karşılaştırılır).

**Harita.**
- Yalnız il düzeyi (`sadece_il`); ilçe dolgusu ve mahalle kapalı.
- İller o yılın il düzeniyle çizilir (bkz. "Tarihsel il sınırları"). 2002 ve sonrası bugünkü 81 il.
- 1983+ il oylarına gümrük oyları dahil.
- İl kartında ilin çıkardığı milletvekilleri parti parti gösterilir.
- **Renkler** siyasi çizgi geleneğidir; her yılın kümesi doğrulanmış 7'li paletin alt kümesidir ve aynı seçimde iki parti aynı rengi almaz:
  - DP (1946) → AP → DYP bordo
  - HP/SHP kırmızı
  - MSP → RP koyu yeşil
  - CKMP → MÇP → MHP yeşil

## Meclis dağılımı (sandalyeler) 1923–2023 (18.10.2026)

Türkiye kartının başında meclis yarım dairesi var: her milletvekili bir nokta, partiler sandalye sayısına göre soldan sağa, bağımsızlar sonda. Kaynaklar yıllara göre değişiyor:

| Yıllar | Kaynak | Denetim |
|---|---|---|
| 1923–1943 | TÜİK, yalnız toplam | Yayın partiye dağılım vermez; yarım daire tek renk, açıkça yazılı |
| 1946–2002 | TÜİK il tabloları (sandalye sütunu) | İl toplamı = Türkiye satırı |
| 2007 | TÜİK il tablosu | AK PARTİ 341, CHP 112, MHP 71, bağımsız 26 |
| 2011 | TÜİK il tablosu + yeniden hesap | Hesap, TÜİK'in il il dağılımıyla 81/81 aynı |
| Haz. 2015, Kas. 2015, 2018, 2023 | Yeniden hesap (`scripts/build_sandalye.py`) | Resmî Türkiye dağılımıyla birebir aynı (TESAV 1950–2018 grafikleri; 2023: YSK kesin sonuç ilanı) |

**Yeniden hesabın kuralları.** Girdiler, çevre sonuçları (`iller.json` il/çevre birimleri, YSK sandık toplamları) ve çevre sandalye sayısıdır (YSK `getIlList` → `secilecek_ADAY_SAYISI`).
- **Ülke barajı:** 2023'te %7, öncesinde %10. Türkiye geçerli oyu (yurt içi + yurt dışı + gümrük) üzerinden hesaplanır. İttifaktaki partiler için baraj ittifak toplamına uygulanır.
- **İttifak üyelikleri:** betikte tanımlıdır; resmî dağılımın birebir çıkması bunları doğrular.
- **Yurt dışı oyları:**
  - 2015 ve sonrası: her partinin yurt dışı oyu, çevrenin yurt içi geçerli oyunun Türkiye yurt içi geçerli oyuna oranında çevrelere dağıtılır.
  - 2011 (yalnız gümrük oyu): partinin çevredeki oyu oranında.
  - Her iki dağıtım biçimi de bütün yıllarda denendi; yalnız bu eşleşme resmî sonucu birebir veriyor.
- **D'Hondt:** her çevrede uygulanır; bağımsızlar en çok bir sandalye alır.
  - 2018: ittifak tek liste sayılır, ittifakın sandalyeleri üyeler arasında yine d'Hondt ile bölünür.
  - 2023 (2022 yasa değişikliği): ittifak yalnız barajı belirler; sandalyeler her partinin kendi oyuyla dağıtılır. "Yalnız ittifak" oyu üyelere parti oyları oranında eklenir.
- **Seçim sonrası karar:** 2011 Diyarbakır'da Hatip Dicle'nin milletvekilliği YSK kararıyla (21.6.2011) düştü, sandalye AK PARTİ'ye geçti. Oy hesabı 6 bağımsız / 5 AK PARTİ verir; resmî ve TÜİK dağılımı 5 / 6'dır. Düzeltme betikte açıkça yazılı ve il notunda gösterilir.
- **Tutmazsa ne olur:** betik hiçbir şey yazmaz ve durur.

**Sonuç:** 2007–2023'te il birimlerinde de `sandalye` ve `mv` var. Böylece bu yıllarda da il kartında "Çıkardığı milletvekilleri" görünür ve "Milletvekili" harita görünümü açılır.

## İl kartında yıllara göre oy payı; adaş partilerin rengi (18.10.2026)

**Grafik.** İl kartında, seçili oylama grubunun bütün yıllarında ilin oy payı çizgi grafiği olarak gösterilir. Gerekli `iller.json` dosyaları kart açılınca yüklenir.
- **Hangi yıllar:** yalnız oy olan yıllar (1923–1946 yok) ve aynı yarış türündeki yıllar (yerelde BB başkanlığı ile il genel meclisi karışmaz). Grafik için en az 3 yıl gerekir; bu yüzden halkoylamasında (2 yıl) çıkmaz.
- **Hangi adlar:** en az bir yılda %5'i aşan en çok 10 ad.
- **Çizgiler:** partiler birleştirilmez; renk siyasi çizgi geleneğidir. Renksiz partiler gri ve farklı kesik desenlidir. Aynı yıl aynı rengi alan iki çizgiden küçüğü kesik çizilir.
- **Etkileşim:** yıl sütununun üzerine gelince o yılın değerleri görünür, tıklayınca harita o yıla geçer.
- **Not:** il sınırları değişen yıllarda oran o yılın il alanınındır; kartta yazılır.

**Adaş partiler (haritayı da etkileyen düzeltme).** Renk, parti kısa adına göre veriliyordu. Bu yüzden aynı kısa adı taşıyan sonraki partiler eski partinin rengini alıyordu. En belirgin örnek 2004: yeni SHP, CHP ile aynı haritada kırmızıydı. Artık renk yalnız asıl partinin yıllarında veriliyor:

| Ad | Renkli yıllar | Dışında kalan adaş |
|---|---|---|
| SHP | 1983–1999 | 2004 |
| AP | 1961–1980 | 2023, 2024 |
| DYP | 1983–2007 | 2011–2015 |
| ANAP | 1983–2009 | 2023, 2024 |
| DTP | 2005–2009 | 1999 (Demokrat Türkiye Partisi) |

Adaşlar haritada "Diğer" grubuna düşer, grafikte "(adaş parti)" diye ayrı çizgidir.

## Tarihsel il sınırları (18.10.2026)

**Sorun.** 1946–1999'un il düzeyi haritaları 2024 il sınırlarıyla çiziliyordu. O yıl il olmayan yerler (ör. 1987'de Karaman, Batman) boş kalıyor, sonucu taşıyan il (Konya, Siirt) olduğundan küçük görünüyordu.

**Çözüm.** `data/reference/il_tarihce.json`: 1950 sonrası kurulan 18 ilin kuruluş tarihi, kanunu ve 2024 ilçelerinin kuruluştan önce bağlı olduğu il (ör. Şırnak: Cizre, İdil, Silopi → Mardin; Beytüşşebap, Uludere → Hakkari; kalan → Siirt). Kaynak adresi yalnız araştırmada görülenler; kaynağı doğrulanmayan olaylarda `kaynak_notu`. Kaynakta açıkça geçmeyen, sonradan ilçe olmuş yerler `dogrulanmadi` olarak işaretli (ör. Aksaray'ın Eskil, Gülağaç, Sultanhanı ilçeleri) ve kartta uyarıyla gösterilir.

`scripts/build_il_tarih.py` her seçim için, seçim tarihinden sonra kurulan illerin alanını önceki iline katar:
- Geometri 2024 il poligonlarından kurulur (bugün haritada çizilen sınırlar). Bölünen bir il (ör. Uşak: Eşme Manisa'ya, kalanı Kütahya'ya) ilçe poligonlarıyla kesilir.
  - TKGM il ve ilçe poligonları birbirini tam örtmediği için kesimden kalan küçük kırıntılar (~30 km² altı) komşu parçaya verilir.
  - Birleşen illerin arasında kalan iç boşluklar doldurulur.
- **Denetim:** her yılın il listesi TÜİK tablosundaki il listesiyle birebir aynı olmalı (assert). 1946–1999'un hepsi geçiyor.

| Sürüm | İl | Seçimler |
|---|---:|---|
| 1946 | 63 | 1946, 1950 |
| 1954 | 64 | 1954 (Uşak) |
| 1957 | 67 | 1957 – 1987 (Sakarya, Nevşehir, Adıyaman) |
| 1991 | 74 | 1991 (Aksaray, Bayburt, Karaman, Kırıkkale, Batman, Şırnak, Bartın; Ardahan ve Iğdır 1992'de) |
| 1995 | 79 | 1995 (Ardahan, Iğdır, Yalova, Karabük, Kilis) |
| 1999 | 80 | 1999 (Osmaniye; Düzce Kasım 1999'da) |

2002 ve 2007 bugünkü il düzenindedir; 2024 sınırları kullanılır.

**Çıktılar:**
- `secim-data/sinir_tarih/il_{sürüm}.json` (GeoJSON, gz ~0,18 MB).
- İlgili `iller.json`'larda `il_surum`, il başına `ek_alan` (o yıl bu ilde olan bugünkü il/ilçeler), `ek_dogrulanmadi` ve birleşik sınırdan `bbox`.
- "İller 2024 sınırlarıyla çizilir" notu bu yıllarda yeni notla değiştirilir.

**Arayüz.** `il_surum` olan yıllarda il katmanı "iltarih" GeoJSON kaynağından çizilir. İl kartında "Sınır: 1987'de bugünkü KARAMAN bu ilin sınırları içindeydi" notu çıkar.

**Sınırlamalar:**
- İlçelerin kendi sınır değişiklikleri ve iller arası tekil köy aktarımları kapsanmaz; il alanları yaklaşıktır.
- Kırşehir 1954–1957 arasında kaldırılıp yeniden kuruldu; bu arada seçim olmadığı için etkisi yok.
- Değişim görünümünde iki yılın il alanı farklı olabilir (ör. 1987 → 1991 Konya, Karaman ayrıldığı için). Karşılaştırma plakayla yapılır; seçmen sayısı çok değişen illerde uyarı çıkar.

## Tarihsel il sınırları 1923–1943 (18.10.2026)

**Kaynaklar (birincil).** TBMM arşivindeki kanun metinleri okundu ve `data/raw/kanun/` altında saklandı (taranmış PDF):

| Kanun | Tarih | İçerik |
|---|---|---|
| 877 Teşkilatı Mülkiye | 1926 | Üsküdar, Beyoğlu, Çatalca, Gelibolu, Genç, Ergani, Ardahan, Siverek, Kozan, Muş, Dersim kazaya çevrildi |
| 2197 | 1933 | Aksaray, Hakkari, Cebelibereket, Şebinkarahisar kaldırıldı; Artvin + Rize = Çoruh; İçel + Mersin birleşti; kaza aktarımları |
| 2885 | 1936 | Artvin, Rize, Hakkari, Bitlis, Bingöl yeniden ya da yeni il; Tunceli'nin kazaları |
| 3711 | 1939 | Hatay vilayeti; Dörtyol Seyhan'dan, Hassa İslahiye'den |

877'nin cetvelleri, 1926'da kazası kaldırılan yerlerin hangi vilayette olduğunu da verir (ör. Keşan Gelibolu'da, Kulp Genç'te, Kığı ve Yusufeli Erzurum'da). İkincil kaynaklar: Bingöl'ün kuruluşu (DergiPark), Kozan'ın kazaları, Ergani'nin kazaları, Bitlis 1929 (TDV İslâm Ansiklopedisi). Hepsi `data/reference/il_tarihce_1923.json` içinde olay başına listelenir.

**Model.** Her olay, 2024 ilçelerinin olaydan hemen önceki ilini verir:
- `onceki: null` o yıl Türkiye dışında demektir (1939 öncesi Hatay'ın büyük kısmı).
- Bir seçim için, seçimden sonraki olaylar yeniden eskiye uygulanır. Böylece 1950 sonrası olaylarla (Osmaniye 1996, Aksaray 1989 …) tek zincir oluşur.
- **Eski iller** kendi kimlikleriyle ayrı alan olarak çizilir:
  - Cebelibereket bugünkü Osmaniye plakasıyla, 80.
  - Çatalca 101, Ergani 102, Gelibolu 103, Kozan 104, Siverek 105, Şebinkarahisar 106.
  - Kartlarında milletvekili sayısı ve hangi bugünkü ilçeleri kapsadıkları yazar.

**Denetim:** her yılın il listesi (eski iller dahil) TÜİK Tablo 5 ile birebir aynı; bütün yıllar geçiyor.

| Sürüm | Alan | Seçimler |
|---|---:|---|
| 1923 | 71 | 1923 (TÜİK'teki Mersin ve İçel tek alanda) |
| 1927 | 62 | 1927 |
| 1931 | 62 | 1931 (Yalova İstanbul'da) |
| 1935 | 57 | 1935 |
| 1939 | 63 | 1939, 1943, 1946, 1950 |

**Doğrulanmayanlar.** Kanunda geçen kazanın bugün ayrı ilçe olmuş parçaları (ör. Osmaniye'nin Düziçi'si, Bingöl'ün Karlıova'sı) "doğrulanmadı" diye işaretlidir ve il kartında listelenir. Kaynakla bağdaşmayan ya da bulunamayan noktalar:
- **Bitlis–Muş:** TÜİK 1927–1935'te Bitlis'i değil Muş'u gösteriyor. 877 sayılı Kanun ise Muş'u kaldırıyor; Bitlis 1929'da Muş'a bağlanıyor. Harita TÜİK il listesine uyar.
- **Yalova:** İstanbul'a bağlanma tarihi doğrulanmadı (1930 varsayıldı).
- **Kapsanmayanlar:** dosyadaki `kapsanmayanlar` listesi.
  - 1926 öncesi ili kanunda yazmayan kazalar (İnegöl, Bayburt, Safranbolu …).
  - Pazarcık'ın Gaziantep dönemi (1933–?).
  - Kemaliye'nin Malatya dönemi.
  - Iğdır'ın 1934 öncesi bağlılığı.

## İl merkezlerinin bağlantısı genişletildi (18.10.2026)

**Sorun.** `build_national_results.ad_eslestir`, 2024'te bulunmayan muhtarlık kimliklerini yalnız AYNI İLÇE içinde adla arıyordu. 2012'de adı değişen ya da bölünen il merkezlerinde (ör. Ordu Merkez → Altınordu, Manisa Merkez → Şehzadeler + Yunusemre) ilçe kimliği de değiştiği için bu muhtarlıklar hiç aday bulamıyor, haritada boş kalıyordu.

**Çözüm (2. aşama).** İlçe içi eşleşmeden sonra kalan, ilçesi 2024'te olmayan birimler AYNI İLDE, o yılın verisinde olmayan (sonradan kurulan) 2024 ilçelerinde aranır. Kurallar aynı: ad iki tarafta da bu havuzlarda tekil olmalı, belirsizse bağlanmaz. Bu eşleşmeler `eslesme: "ad_il"` olarak işaretlenir ve kartta ayrıca açıklanır. Kapatılan beldelerin mahalleleri (ör. Saraycık-…) yine bağlanmaz; resmî bir birleşme kaydı olmadan tahmin yapılmaz.

| Oylama | Haritada çizilebilen seçmen, önce → sonra |
|---|---|
| Yerel 2009 (ana yarış) | %79,8 → %84,3 (+1.547 muhtarlık) |
| Halkoylaması 2010 | %79,2 → %83,3 |
| Milletvekili 2011 | %79,3 → %83,4 |
| Milletvekili 2007 | %69,3 → %72,7 |

2014 ve sonrası etkilenmez (kimlikler zaten 2024 ile ortak). Bütün YSK/TÜİK denetimleri değişmeden geçiyor.

## 2007 milletvekili: sandık tutanaklarından mahalle düzeyi (18.10.2026)

**Araştırma (1995–2007 ilçe düzeyi).**
- 1995, 1999 ve 2002 için YSK arşivinde yalnız il/çevre tabloları var; sayfadan bağlantısız ilçe dosyası bulunamadı (63 ad denendi). Bu yıllar il düzeyinde kalır.
- 2007 için YSK sunucusunda sayfalardan bağlantısız, **sandık satırlı ilçe birleştirme tutanakları** var: `docs/SandikSonuclari/{İl}/{ilçe}[n]-P.pdf` (partiler), `-B.pdf` ya da `-B1`, `-B2` … (bağımsızlar, sütun parçalı), tek dosya `{ilçe}[n].pdf`. Arama motorunda dizinli iki örnekten kalıp çıkarıldı.

**İndirme.** `scripts/crawl_mv2007_tutanak.py`:
- İlçe listesi 2009 YSK verisinden alındı; 2008'de kaldırılan Eminönü ve Akköy ile 2008'de bölünen il merkezlerinin 2007 "Merkez" ilçeleri eklendi.
- Ad farkları: Doğubeyazıt, Kale (Demre), Samandağı, Yayladağ, Eyüp…
- Sonuç: 81 il, 1.734 dosya, 287 MB → `%USERPROFILE%/secim-data/raw/ysk_2007_tutanak/` (OneDrive dışında; MANIFEST'te).
- **Sunucuda bulunamayan:** Erzurum/Horasan ve Kahramanmaraş/Çağlayancerit (geçerli oyları 17.090 ve 12.842; il ve Türkiye toplamında eksik).

**Ayrıştırma.** `scripts/parse_mv2007_tutanak.py`:
- Aday/parti başlıkları dikey ve harfleri ters yazılı; yalnız dikey metin (`upright=False`) alınır, sütun konumundan çözülür (gözlemci listesi ve bölüm başlıkları dışarıda kalır).
- İki satıra taşan köy/mahalle adlarında her metin satırı en yakın sandık satırına atanır.
- "TOPLAMALAR KÖYÜ" gibi adlar ara toplam sanılmaz.
- Yazı tipinde İ/Ğ/Ş olmayan dosyalarda (Bayburt) parti başlığı okunamaz. 14 sütunun tamamı dolu olduğundan tutanakların sabit ülke sırası kullanılır (diğer dosyalardan doğrulanan sıra).
- Sonuç: 158.834 sandık, P/B meta çelişkisi 0, sandık oy toplamı ≠ geçerli 14 sandıkta (Adalar, 1–6 oy).
- Yenipazar bağımsız dosyasının "GENEL TOPLAM" satırı kaynakta bozuk; satırları parti dosyasıyla aynı.

**Bağlama.** `scripts/build_mv2007.py`:
- Tutanakta muhtarlık kimliği yok. Köy/mahalle adı, aynı ilçedeki **2009 YSK muhtarlığına** adla bağlanır, oradan 2009'un 2024 eşlemesiyle 2024 sınırına.
- Eşleme sırası:
  1. normalize ad (parantez içi, "B.M.", tür eki, boşluk ve noktalama atılmış)
  2. ad içindeki "köy" eki
  3. sözcük sırası
  4. yakın ad (benzerlik ≥ 88, ikinciyle en az 6 puan fark)
  5. 2009'da tek mahalleye dönüşmüş belde ("ÇATALAN-CEVHERLİ MAH." → "ÇATALAN MAH.")
- 4 ve 5 kartta işaretlenir; 5'te sonuç o mahallenin bugünkü alanının yalnız bir parçasına aittir.
- Eşleşme (sandık): ad 136.156 · yakın ad 3.177 · belde birleşmesi 1.444.
- 2024 muhtarlığına bağlanan seçmen %74,9; sınırı çizilebilen %69,3.
- Bağlanamayan sandıklar il toplamında ve "haritada gösterilemeyenler" listesindedir. İlçe toplamına yalnız dosya ilçesi bugün tek ilçeye karşılık geliyorsa eklenir.

**Dış denetim.**
- **İl geçerli oyları ↔ TÜİK:** 81 ilin 77'si birebir. Erzurum −17.090 ve Kahramanmaraş −12.842 eksik dosyalardan; Manisa −58 ve Nevşehir +5 açıklanamadı.
- **Türkiye parti toplamları ↔ YSK "gümrük kapıları hariç" tablosu:** bütün farklar negatif ve toplamı eksik iki ilçenin geçerli oyuna eşit (ör. AK P. −20.594, bağımsızlar −373).
  - YSK tablosunda Emek Partisi "25,77" basılmış; parti toplamı ile geçerli oy farkından 25.770 olduğu anlaşılıyor.
  - Bazı il dosyalarında DP başlığı "DEMOKRAT PARTİ ( DYP )" yazılı (2007 DP'si DYP'nin yeni adı); DP'ye eşlendi.

**Bilinen sınırlamalar.**
- Kapatılan beldelerin mahalleleri ve 2012'de bölünen merkezlerde adı birden çok yeni ilçede geçen mahalleler bağlanamaz (bkz. "İl merkezlerinin bağlantısı genişletildi").
- Bağımsız adaylar adlarıyla ve gri gösterilir. Tutanakta parti bağı yok (ör. 2007 "Bin Umut" adayları).

## 1923–1946: milletvekili dağılımı (18.10.2026)

**Kaynak:** aynı TÜİK yayını, Tablo 5 (tek parti döneminde illerin çıkardığı milletvekili sayısı) ve Tablo 6 (1946, partilere göre). `scripts/build_tuik_sandalye.py` → `sonuc/mv1923 … mv1946`.

- **Denetim:** il sayıları toplamı = yayının Toplam satırı. 1923: 287, 1927: 316, 1931: 317, 1935: 399, 1939: 429, 1943: 455, 1946: 465. 1946 dağılımı CHP 397 · DP 61 · bağımsız 7; her ilde CHP + DP + bağımsız = il toplamı.
- **Oy yok:** il bazında oy sonucu yayımlanmamış. Bu yıllarda "Oy oranı", "Katılım" ve "Değişim" kapalı.
- **1923–1943:** yayın sandalyelerin partiye dağılımını vermiyor (1931 ve 1935'te CHF bağımsız adaylara da yer açmıştı). Sandalyeler partiye yazılmadı; harita yalnız **milletvekili sayısı**nı gösterir.
- **1946:** "Kazanan" görünümü **milletvekili çoğunluğuna** göredir (oy değil). Etiket, ipucu ve lejantta böyle yazılı.
- **Yeni "Milletvekili" görünümü (1923–2007):** ilin çıkardığı milletvekili sayısı. Sabit eşikler 1/3/5/7/9/11/14/17; alan içi ölçek de seçilebilir. Tabloda "Milletvekili" sütunu var.
- **İl adları** kaynaktaki gibi gösterilir (ör. "Adana (Seyhan)", "Ağrı (Beyazıd)"); eşleme ilk ada göre yapılır.
- **Bugün il olmayan eski iller** haritada ayrı alan olarak çizilemez; Türkiye kartında ve bugün bulundukları ilin kartında listelenir. Bulundukları yerler: Çatalca (İstanbul), Ergani (Diyarbakır), Gelibolu (Çanakkale), Kozan (Adana), Siverek (Şanlıurfa), Şebinkarahisar (Giresun), Cebelibereket (Osmaniye yöresi).
- **1923–1931'de ayrı olan Mersin ve İçel** bugünkü Mersin alanında toplanır (sandalye sayıları toplanabilir); kartta açıkça yazılır.
- **Açık nokta:** yayında 1935 için "Artvin" boş, "Rize (Çoruh)" satırı 8. O yılki Çoruh ilinin sınırları bugünkü Artvin/Rize ile örtüşmüyor; değer kaynaktaki gibi Rize alanında gösterilir, etiket kartta görünür.

## İlk plan (tamamlandı)

1. **2023 milletvekili** (çalışıyor): tarama → `parse_2024.py` → milletvekili için sonuç üretimi.
   - İl düzeyi = il toplamı (çok çevreli illerde çevreler toplanır, çevre ayrıca listelenir).
   - İlçe ve mahalle düzeyi: sandık toplamı.
2. **Arayüz:** "seçim türü" üst seçimi (yerel / milletvekili / cumhurbaşkanı / halkoylaması); yıl listesi türe göre değişir.
   - Değişim modu aynı tür içinde (ör. 2018 → 2023 milletvekili; Haziran → Kasım 2015) ve parti için.
3. **Renkler:**
   - Partiler mevcut paletle.
   - Cumhurbaşkanı adayları ve Evet/Hayır için ayrı karar (aday ↔ parti rengi eşlemesi açıkça belirtilerek).
4. Sırayla 2018, 2015 (iki seçim), 2011; sonra cumhurbaşkanı ve halkoylamaları.

## Sonraki adımlar (API dışı)
- 1923–2007 milletvekili seçimleri için YSK sunucusunda "TÜİK Milletvekili Genel Seçimleri 1923–2011" yayını var (`https://www.ysk.gov.tr/doc/dosyalar/1923-2011-MVSecimleri-Tuik.pdf`); düzeyi (il/ilçe) henüz incelenmedi.
