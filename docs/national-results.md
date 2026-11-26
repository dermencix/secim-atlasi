# Türkiye Geneli Sonuç Haritası (2024, 2019, 2014, 2009, 2004, 1999) — il → ilçe → mahalle

*17 Ekim 2026 · Adım 2 + 3. Uygulama: `web/turkiye.html`. Sınır katmanı için bkz. [national-boundaries.md](national-boundaries.md).*

## Adım 6 (18.10.2026): 1994, 1989, 1984 yerel seçimleri

### Kaynak: ne var, ne yok
YSK'nın bu yıllar için sayfası yok. Dosya adları iki yoldan bulundu:
- Wayback Machine CDX dökümü (`ysk.gov.tr/doc/dosyalar/docs/Mahalli/{yıl}/` öneki).
- 1999 özet dosyalarının ad kalıbı: `Mahalli/{yıl}/KesinSecimSonuclari/{yıl}-{Il-Genel-Meclisi-Uyeligi | Buyuksehir-Belediye-Baskanligi | Belediye-Baskanligi | Belediye-Meclis-Uyeligi}-Secimleri-Sonucu.pdf`.

| Yıl | İl tabloları (4 yarış) | İlçe/belediye ayrıntısı | Harita |
|---|---|---|---|
| 1994 | var | İGM, belediye başkanlığı, belediye meclisi "Tumu" PDF'leri var; büyükşehir toplu dosyası yok, il il 15 dosya var | ilçe düzeyi |
| 1989 | var | **bulunamadı** (sunucuda ve Wayback'te yok) | il düzeyi |
| 1984 | var | **bulunamadı** | il düzeyi |

Sandık ve mahalle düzeyi hiçbir yılda yok. İndirme: `scripts/fetch_ysk_arsiv.py` (sunucu bağlantıyı ara sıra kestiği için yeniden dener).

### Ayrıştırma
- **1994 "Tumu":** `parse_ysk_arsiv.py`, 1999/2004 ile aynı biçim. Kaynaktaki dizgi hataları için iki sınırlı geri dönüş eklendi; her ikisi denetimle doğrulanır, 1999/2004 çıktısı değişmedi:
  - **Kaymış satır:** sayılar bir sütun sağa kaymış basılmışsa sola alınır, ama yalnız parti toplamı o zaman geçerli oya eşitse (1994 Gümüşhane belediye başkanlığı sayfası, 13 satır).
  - **Kayık ya da eksik ad:**
    - Ad yüzde satırına kaymışsa 18 px'e kadar en yakın ad alınır (Adıyaman/Bölükyayla).
    - Meclis tablosunda adı hiç basılmamış belde, başkanlık tablosunda aynı il, ilçe, sandık ve seçmen sayısıyla tek eşleşme varsa adını oradan alır (Iğdır/Taşburun).
- **1994 büyükşehir:** `parse_bb_iller.py` il il 15 dosyayı birleştirir. Her ilde il toplamı = belediyelerin toplamı; tek fark İzmir'de 1 seçmen (kaynakta).
- **İl tabloları:** `parse_ysk_il_tablo.py` (1984, 1989, 1994).
  - Sütun merkezleri sayıların kendisinden kümelenir. Bir sayfada boş kalan parti sütunu başlıktaki ad konumuyla eşlenir.
  - "AFYONKARAHİSAR546" gibi ad ile bitişik basılmış sandık sayısı ayrılır.
  - **Çapraz denetim:** 1994 il tabloları "Tumu" PDF'lerinin il satırlarıyla birebir tutar. İki tabloda birkaç yüz oyluk fark var; eşleşmeyen 2 il yalnız ad yazımından.

### Haritaya bağlama
- **1994:** `build_arsiv_results.py --yil 1994` (1999/2004 ile aynı yol, genellendi).
  - O yıl il olmayan bugünkü illerin ilçeleri, o yılın il düzenine göre önceki ilde aranır (`build_il_tarih.il_duzeni`). 1994'te bunlar Yalova, Karabük, Kilis, Osmaniye ve Düzce; 1999'da Düzce.
  - **İGM onarımı:** ilçe satırı tutarsız ama kaynaktaki şehir + köy alt satırları tutarlıysa ilçe değeri onların toplamıdır. Örnek: 1994 Kayseri/Felahiye satırı 10 kat ve ANAP hücresi boş basılmış; il satırı da ilçelerin toplamıyla onarıldı. İl kartında yazılır.
  - 76 il (15 büyükşehir), 912 ilçenin 889'u haritada. Ana yarışta seçmenin %88,9'u çizilebilir (1999: %88,5).
  - **Yeni ad eşleşmeleri:** Doğubeyazıt = Doğubayazıt (yazım) ve Yenihisar → Didim (ad değişikliği, [kaynak](https://en.wikipedia.org/wiki/Didim)).
  - **Bağlanmayanlar:** Kozağacı (Burdur) ve Demircilik (K.Maraş); 2024 karşılıkları doğrulanamadı.
- **1984, 1989:** `build_yerel_il.py`, il düzeyi.
  - Ana yarış büyükşehir illerinde büyükşehir başkanlığı (1984: 3 il, 1989: 8 il), diğerlerinde İGM.
  - Belediye başkanlığı ve meclisi, ildeki bütün belediye yarışlarının oy toplamı olarak gösterilir ("s2"/"s3"; kartta "tek bir yarış değildir" yazar).
  - **Kaynak tutarsızlıkları:** parti toplamı geçerli oydan %5'ten fazla sapan il satırı gösterilmez ve Türkiye toplamına katılmaz:
    - 1984 Adana belediye meclisi +%1253
    - 1984 Afyon belediye meclisi +%21
    - 1984 Kastamonu ve K.Maraş belediye başkanlığı ±%29
    - 1984 Şanlıurfa İGM −%11
  - Oy kullanan > kayıtlı seçmen olan birimde katılım gösterilmez (1984 Çanakkale İGM: 807.475 > 217.865). Hepsi il notunda.
  - **Türkiye toplamı, TÜİK İGM tablosuyla:**

    | Yıl | Bizim geçerli oy | TÜİK | Fark | ANAP payı |
    |---|---:|---:|---:|---|
    | 1989 | 22.153.786 | 22.147.749 | +6.037 | %21,8; TÜİK %21,8 |
    | 1984 | 17.538.677 | 17.691.253 | −152.576 (Şanlıurfa hariç) | %41,7; TÜİK %41,5 |

  - **Parti adları:**
    - 1984 tablosundaki "SDP" = SODEP.
    - 1989 belediye meclisi başlığındaki "SODEP" = SHP; SODEP 1985'te SHP'ye katılmıştı, öteki üç tablo SHP yazar.
- **Renk:** aynı haritada iki sosyal demokrat parti olduğunda kırmızı o yıl büyük olana verilir: 1984'te SODEP (HP renksiz), 1994'te SHP (CHP renksiz).
- **İl sınırları:** `build_il_tarih.py` yerel yılları da işler.
  - 1984 ve 1989: 67 il, 1957 düzeni.
  - 1994: 76 il, yeni sürüm.
  - 1999: 80 il.
  - İl listeleri kaynakla birebir. İlçe düzeyi yıllarda da il çizgisi o yılın düzenidir (ör. 1994 Zonguldak, Bartın ve Karabük'ü kapsar).

## Adım 5 (17.10.2026): 2004 ve 1999

### Kaynak araştırması: ne var, ne yok
| Kaynak | 2004 | 1999 | Sonuç |
|---|---|---|---|
| YSK Açık Veri API | yok | yok | API 2009'dan başlıyor |
| YSK arşiv sayfası, bağlı PDF'ler | yalnız Türkiye toplamı | il satırları (81 satır) | yetersiz |
| YSK sunucusu, sayfadan **bağlantısız** "Tumu" PDF'leri | il + ilçe + belediye | il + ilçe + belediye | **kullanıldı** |
| TÜİK veri portalı (Mahalli İdareler Seçimi tabloları) | Türkiye toplamı | Türkiye toplamı | yalnız doğrulama için |
| TÜİK/DİE basılı yayınlar (2004: 645 sayfa) | çevrim içi yok | çevrim içi yok | erişilemedi |
| Mahalle/köy ya da sandık düzeyi | **yayımlanmamış** | **yayımlanmamış** | haritada mahalle yok |

- "Tumu" PDF'leri arama motorunda dizinli bir örnekten (`.../Mahalli/1999/BelediyeBaskanligi/Pdf/1999Mahalli-BelediyeBsk-Tumu.pdf`) yola çıkılarak, klasör/dosya adı kalıbı denenerek bulundu.
- Her yıl için dört tür var: İGM (il + ilçe, şehir/köy ayrımlı), büyükşehir başkanlığı (belediyelere göre), belediye başkanlığı ve belediye meclisi (ilçe merkez + belde belediyeleri).
- İndirme: `scripts/fetch_ysk_arsiv.py` (+ `MANIFEST.jsonl`). TÜİK tablosu: `scripts/fetch_tuik_mahalli.py`. TÜİK'in iki tablosu indirme sırasında yönlendirme sayfası döndürdü (`.bin`, HTML); yalnız İGM 1984–2009 tablosu inebildi.

### PDF'den tabloya (`scripts/parse_ysk_arsiv.py`)
- **Konumla okuma.** Sıfır oylu hücreler boş bırakıldığı için düz metin sırası partiyi belirlemez. Her sayı, sayfanın başlık konumlarına göre sütununa atanır: sayılar sağa hizalı, sütun = merkezi sayının sağ kenarından küçük olan en sağdaki başlık.
- **Satır düzeyi** adın girintisinden çıkar (il / ilçe / belde; İGM'de şehir/köy). Yüzde ve üyelik/başkanlık satırları seçmen sütunu boş olduğu için atlanır.
- **Denetimler:** parti toplamı = geçerli oy; şehir+köy = ilçe; ilçeler (+beldeler) = il; iller = Türkiye. İhlaller `secim-data/staging/arsiv/*.denetim.json`'a yazılır; **düzeltilmez**.

| Denetim ihlali (Türkiye satırları hariç) | 2004 (4 tür) | 1999 İGM | 1999 BB | 1999 bel. bşk. | 1999 bel. meclis |
|---|---:|---:|---:|---:|---:|
| satır: parti toplamı ≠ geçerli | 0 | 9 | 1 | 2 | 3 |
| il ≠ ilçe/belediye toplamı | 0 | 2 | 3 | 7 | 9 |
| ilçe ≠ şehir + köy | 0 | 36 (çoğu yalnız seçmen sayısı) | – | – | – |

- **Türkiye satırı** (kaynağa göre Resmî Gazete'den) il toplamlarının toplamından birkaç yüz oy farklıdır (ör. 1999 İGM geçerli oyda +817). Kartta Türkiye satırı kullanılır ve fark not edilir.
- 1999 ihlallerinin bir kısmı komşu iki partinin yer değiştirmesi biçimindedir (ör. Edirne belediye başkanlığı: il satırında MİLLET 34; Sultan beldesinin 34 oyu PDF'de açıkça MHP sütununda). Ayrıştırma kaynağı doğru okuyor; tutarsızlık kaynakta.
- **Bağımsız doğrulama:** ayrıştırılan Türkiye İGM satırları TÜİK İGM tablosuyla birebir aynı.
  - 1999: seçmen 37.429.120 · oy kullanan 32.503.578 · geçerli 31.468.511
  - 2004: seçmen 43.552.931 · oy kullanan 33.211.457 · geçerli 32.268.496
- **Kaynak hatası, açıkça düzeltildi:** Samsun "19 Mayıs" ilçesi İGM tablolarında "42.143" olarak basılmış (Excel'in adı tarihe çevirmesi; 42143 = 19.05.2015 seri günü). `AD_DUZELT` tablosunda belgelendi.
- **Erişilemeyen:** 1999 belediye meclisi PDF'inde **Bartın ili yok** (79 il). Haritada Bartın 1999 belediye meclisi boş görünür.

### Haritaya bağlama (`scripts/build_arsiv_results.py`)
- **Çıktı biçimi** diğer yıllarla aynıdır (`sonuc/{yil}/iller.json`, `ilceler.json`, `il{NN}.json`). İl dosyalarında mahalle birimi yoktur (`mahalle_yok`); beldeler ve "haritada gösterilemeyen" ilçeler oradadır.
- **İlçe eşlemesi** 2024 ilçesine, aynı ilde aynı adla yapılır.
  - Tablolar arası dipnot işaretleri ("Kepez(1)"), sondaki noktalama ve bilinen yazım farkları atılır: Devrakani/Devrekani, Süleoğlu/Süloğlu, Arapkir/Arapgir, Pötürge/Pütürge, Samandağı/Samandağ, M.Ereğlisi/Marmaraereğlisi.
  - "Merkez" → 2024'teki "{İL} MERKEZ".
  - Kaynağın kendi parantez içi adı kullanılır: "Merkez (Adapazarı)" → Adapazarı, "Merkez (Antakya)" → Antakya, "Merkez (İzmit)" → İzmit.
  - Ad değişiklikleri (yalnız ad; bölünme değil): Kazan → Kahramankazan, Kale → Demre, Eyüp → Eyüpsultan, Ilıca → Aziziye, Aydınlar → Tillo, Sincanlı → Sinanpaşa (2004 tablosu "Sinanpaşa (Sincanlı)" yazar).
  - 1999 Bolu: Düzce ilçeleri Bolu altında; "Düzce" ilçesi → 2024 Düzce Merkez.
- **Bağlanmayanlar** (o yılın verisinde var, 2024'te aynı adla yok): 2012'de bölünen ya da yeniden adlandırılan il merkezleri (Antalya, Aydın, Balıkesir, Denizli, Diyarbakır, Erzurum, Eskişehir, Kahramanmaraş, Malatya, Manisa, Mardin, Mersin, Muğla, Ordu, Samsun, Şanlıurfa, Tekirdağ, Trabzon, Van "Merkez"; 2004'te Sakarya "Merkez"), Eminönü (2008'de Fatih'e katıldı), Akköy (Denizli, kaldırıldı). Sonuçları il kartının "Haritada gösterilemeyenler" listesinde ve il toplamındadır. Bölünme oranı tahmin edilmedi.
- **Büyükşehir:**
  - BB başkanlığı satırları belediyeye göredir. İlçe merkez belediyesi adıyla ilçeye, alt kademe belediyesi belediye tablosundaki üst ilçesiyle ilçeye toplanır.
  - Merkez ilçenin ilk kademe/belde belediyeleri kaynakta ilçe satırlarından önce, il altında listelenir. Bunlar, İGM'de olup belediye tablosunda merkez satırı olmayan **tek** ilçeye (Merkez / İzmit) bağlanır; tek değilse betik durur.

| | 2004 | 1999 |
|---|---:|---:|
| İl (BB) | 81 (16) | 80 (15) — Düzce Bolu içinde |
| O yılın ilçe sayısı (tablolardan) | 923 | 921 |
| 2024 ilçesine bağlanan | 901 | 900 |
| Ana yarışta ilçelere düşen seçmenin çizilebilen payı | %87,6 | %88,5 |
| 2024'te olup o yıl karşılığı olmayan ilçe | 72 | 73 |
| `iller.json` / `ilceler.json` (gzip) | 13 / 150 KB | 13 / 150 KB |

### Arayüz
- **Yıllar:** 1999 ve 2004 eklendi. Bu yıllarda (ve bunlardan birini içeren değişim çiftinde) mahalle katmanı kapanır, ilçe dolgusu yakın zoom'da da kalır.
- **Kartlar:**
  - Kaynak rozeti: arşiv tablosu, sandık ve mahalle ayrıntısı yok, arşiv sayfasına bağlantı.
  - İl notları: 1999 Bolu–Düzce; 2024'te olup o yıl olmayan ilçeler; aynı adlı belde varsa hangi ilçeye bağlı olduğu.
  - İlçe kartında ad/eşleşme türü ve "ilçe alanı farklı olabilir" uyarısı.
- **İpucu:** karşılığı olmayan ilçe için neden gösterilir (önceden "Yükleniyor…" kalıyordu; 2009'daki bağlanamayan ilçeler için de düzeldi).
- **Parti adları:**
  - 1999'daki DTP (Demokrat Türkiye Partisi), 2005-2009'daki DTP ile karışmasın diye "DEMOKRAT TÜRKİYE (DTP)" adıyla tutulur.
  - "SAADET PARTİSİ" → SAADET, "MİLLET PARTİSİ" → MİLLET (2009 API yazımı).
  - Bağımsızlar kaynakta tek sütun: "Bağımsız adayların toplamı".
- **Renkler:**
  - ANAP/ANAVATAN #5aa9e6, DYP #8f2d56, DSP #e377c2, FP #008300 (Milli Görüş çizgisinin görsel geleneği; YRP ile aynı renk, partiler birleştirilmez), HADEP/DEHAP mor (DEM çizgisi geleneği).
  - SAADET renksiz, çünkü 2024'te YRP ile aynı haritada.
  - 1999 ve 2004 kümeleri (7 renk) normal görüş ve parlaklık denetimlerini geçer. Renk körlüğünde en kötü çift ΔE 6,9 (CHP↔MHP ile aynı uyarı bandı); parti adı her yerde metinle verilir.
- **Doğrulama:** kurulu Edge ile başsız (Playwright) ekran görüntüleri.
  - 1999/2004 il ve ilçe görünümü, Bolu ve Ordu kartları, 1999→2024 değişim.
  - 2024 ve 2009→2024 mahalle görünümü (geriye dönük bozulma yok).

### 2004/1999'a özgü açık sorunlar
- Mahalle, köy ve sandık düzeyi sonuç ile aday adları yok; bağımsızlar tek toplam.
- İlçe sınırları 2024'tür; 2008 ve 2012 düzenlemeleriyle bölünen ilçelerde o yılki alan daha büyüktü. Kartta uyarılır; değişim modunda seçmen sayısı uyarısı da devreye girer.
- 1999 kaynak tablolarındaki küçük iç tutarsızlıklar (yukarıdaki tablo) olduğu gibi bırakıldı.
- Daha ayrıntılı veri için TÜİK/DİE basılı yayınları ya da YSK'dan resmî talep gerekir.

## Adım 4 (17.10.2026): 2014 ve 2009

**Veri.**
- **2014** (`secim_ID=11979`, 243 il-tür) ve **2009** (`secim_ID=4290`, 259 il-tür) sandık düzeyinde aynı yöntemle indirildi. Aday listeleri 81 il × 5 uç nokta.
- Dört yılın tamamı YSK belediye/ilçe toplamlarıyla **0 uyuşmazlık**.

| | 2024 | 2019 | 2014 | 2009 |
|---|---:|---:|---:|---:|
| Büyükşehir / İGM yapılan il | 30 / 51 | 30 / 51 | 30 / 51 | 16 / **81** |
| Muhtarlık kimliği 2024 ile ortak (seçmen payı) | – | %99,4 | %98,5 | %76,5 |
| + aynı ilçede tekil adla bağlanan | – | %0,1 | %0,2 | %9,3 |
| Haritada çizilebilen seçmen (ana yarış) | %91,0 | %90,7 | %90,3 | %79,8 |
| 2024'te karşılığı olmayan muhtarlık (seçmen) | – | %0,6 | %1,3 | %13,7 |
| `iller.json` (açılış, gzip) | 32 KB | 20 KB | 23 KB | 25 KB |

**2009'a özgü düzeltmeler ve bulgular.**
- **Eksik beldeler:** YSK'nın 2009 ilçe/çevre listesi 5 beldeyi döndürmüyor (Diyarbakır/Çınar-Karacadağ; Zonguldak Merkez: Sivriler, Muslu, Gelik, Çatalağzı). Bu beldelerin sandıkları belde kimliğiyle ayrıca indirildi (`scripts/crawl_eksik_belde.py`, 116 sandık-satırı).
  - Seçim çevresi bilinmediği için aday başlığı yok. Parti sütunları, o yılın ülke genelinde sabit parti eşlemesiyle adlandırıldı (her yıl her türde doğrulandı); bağımsız sütunlar adsız kalır.
- **Alanya belediye meclisi (2009):** 3 sandık satırında belde kimliği (Mahmutlar) seçim çevresiyle (Alanya merkez) çelişiyor. YSK'nın kendi toplamı çevreye göre olduğundan, belediye yarışlarında belde kimliği çevreden alınır.
- **Başlıkta adı olmayan parti sütunları:** ülke geneli parti eşlemesiyle adlandırılır. Başlıkta adı olmayan bağımsız sütunlar "Adı YSK'da yok (bağımsız N)" etiketiyle tutulur; aday tahmin edilmez. Örnek: 2014 Kadıköy belediye başkanlığında 91 oy.
- **Kimlik kırılması:** 2012 büyükşehir yasasıyla 13 yeni büyükşehirde köyler mahalleye dönüştü ve yeni YSK kimliği aldı; birçok belde kapatıldı.
  - Kimliği 2024'te olmayan birimler, **aynı ilçede iki tarafta da tekil olan normalize adla** 2024 birimine bağlandı (2009'da 15.255 birim, çoğu "X KÖYÜ" → "X MAH."). Bu resmî bir eşleme kaydı değildir; kartta "Ad eşleşmesi" olarak gösterilir.
  - Belirsiz durumda bağlanmaz. Kapatılıp birleştirilen belde mahalleleri ve kimliği değişen 16 ilçe (ör. Aydın Merkez → Efeler) bağlanmadı; bunlar "2024'te yok" diye listelenir.
- **İl genel meclisi:** 2009'da büyükşehir illerinde de yapılmıştı (16 ilde, 27,7 milyon seçmen). Ana yarış kuralı (BB ilinde BB başkanlığı) değişmedi. Bunun yanında seçim menüsüne **"İl genel meclisi (yapılan illerde)"** eklendi: 2009'da 81 il, diğer yıllarda 51 il.
  - Ana yarışta 2009'daki 14 büyükşehirde büyükşehir sınırı il sınırından küçük olduğu için BB dışındaki birimler boş görünür; tam il kapsaması için İGM seçeneği kullanılmalı.

**Değişim modu genelleştirildi.**
- Herhangi iki yıl seçilebilir ("Karşılaştır: 2009 → 2024").
- Ana yarışta türü farklı iller (2009 → sonrası: 2012'de büyükşehir olan 14 il) "yarış türü farklı" diye karşılaştırılmaz.
- Aynı partinin farklı kısa yazımları YSK tam parti adıyla birleştirilir; farklı partiler birleştirilmez (DTP, BDP, HDP, DEM Parti ayrıdır; haritadaki ortak mor renk yalnızca görsel gelenektir).
- Örnek: 2014→2019 CHP, 70 ilde karşılaştırılabilir, 11 ilde 2019'da aday yok.

**Ek açık sorunlar.**
- 2009'da seçmenlerin %13,7'si 2024 sınırlarına bağlanamıyor. Kapatılan belde mahallelerinin sonradan hangi mahalleye katıldığına dair resmî bir değişim kaydı gerekiyor; ad benzerliğiyle tahmin yapılmadı.
- 2014'te İP, ÖDP, BDP ve 2009'da çeşitli partilerin belediye meclisi aday listeleri API'de çoğu çevre için yok (2014: 998, 2009: 206 eksik). Bu durumda yalnızca parti adı gösterilir.
- Oy kullanan > seçmen sandık sayısı: 2014'te 7.709, 2009'da 2.808 (YSK verisi olduğu gibi; uyarı rozeti var).

## Adım 3 (17.10.2026): açılış yükü ve 2019

**Açılış yükü 600 KB → 32 KB (gzip).**
- Özet ikiye bölündü:
  - `iller.json`: il ve Türkiye sonuçları; açılışta yalnızca bu yüklenir.
  - `ilceler.json`: yalnızca ilçe zoom'unda, belediye seçiminde ya da il seçilince yüklenir (2024: 255 KB, 2019: 182 KB).
- Aday listeleri ve belde ayrıntıları il dosyalarına taşındı; ilçe sonucunda yalnızca kazanan adayın adı tutuluyor (ipucu için).
- İl/ilçe arama listesi, arama kutusuna ilk tıklandığında yüklenir.

| Durum | 2024 | 2019 |
|---|---:|---:|
| `iller.json` (açılış) | 32 KB | 20 KB |
| `ilceler.json` (gerektiğinde) | 255 KB | 182 KB |
| il dosyaları (medyan / en büyük) | 60 / 261 KB | 49 / 174 KB |
| Değişim modu açılışı (iki yıl) | 52 KB | |

**2019 eklendi (31 Mart 2019 Mahalli İdareler Genel Seçimi, `secim_ID=16400`).**
- **Veri:** dört seçim türü sandık düzeyinde aynı yöntemle indirildi (243 il-tür işi, hatasız; 539.568 sandık-seçim satırı).
  - İç tutarlılık: aday toplamı ↔ geçerli oy ve geçerli + geçersiz ↔ oy kullanan, 0 hata.
  - YSK belediye/ilçe toplamlarıyla 0 uyuşmazlık.
- **İstanbul büyükşehir:** 31 Mart sonucu YSK kararıyla iptal edildi. Ana yarışta 23 Haziran 2019 yenileme seçimi kullanıldı (`secim_ID=16643`, 31.186 sandık); bu bilgi panelde not olarak gösterilir.
- **Kimlik kararlılığı (ölçüldü):**
  - 2019 seçmenlerinin %99,4'ü 2024'te de bulunan muhtarlık kimliklerinde.
  - Ortak kimliklerde ad %100, ilçe %99,99 aynı.
  - 973 ilçe kimliğinin tamamı aynı.
  - Bu yüzden 2019 sonuçları 2024 sınırlarına aynı muhtarlık kimliğiyle bağlandı.
- **Harita kapsaması (2019):** seçmenlerin %90,7'si çizilebiliyor. %0,6'sı 2024'te artık bulunmayan muhtarlıklarda; bunlar "2024'te yok" diye listelenir, çizilmez.
- **Aday adları:** 81 il × 5 uç nokta (+ İstanbul yenileme). Eşleşmeyen yalnızca 1 aday var (Pamukkale, HDP).
  - Aynı partinin farklı kısa yazımları ("BBP" / "BÜYÜK BİRLİK", "DEM Parti" / "DEM PARTİ") YSK'nın tam parti adı (`parti_ADI`) ile doğrulanıp birleştirildi.
  - Farklı tam adlı partiler birleştirilmedi; örneğin HDP ve DEM Parti ayrı partilerdir. HDP haritada mor gösterilir; bu yalnızca görsel bir alışkanlıktır.

**Değişim modu (2019 → 2024).**
- **Ölçü:** seçilen partinin oy oranındaki fark, puan cinsinden. Ölçek ıraksak: kırmızı düşüş, gri ±1 puan, mavi artış (sabit ±1/5/10/15 ya da alan içi simetrik). İl, ilçe ve mahalle düzeylerinde çalışır.
- **Kartlar ve tablo:** kartlarda iki yılın parti oranları ve farkı; tabloda "Değişim" sütunu.
- **Aday göstermeme kuralı:** parti bir yılda o yarışta aday ya da liste göstermemişse değişim hesaplanmaz, "karşılaştırılamaz" yazar.
  - Örnek: 2019'da ittifak nedeniyle AK PARTİ'nin aday göstermediği Adana, Mersin gibi büyükşehirler.
  - Karar üst birime (il / ilçe / belde belediyesi) bakılarak verilir; tek bir mahallede sıfır oy "aday yoktu" sayılmaz.
- **Seçmen değişimi uyarısı:** kayıtlı seçmeni %40'tan fazla azalan ya da %60'tan fazla artan birimlerde (1.075 + 1.339 muhtarlık) "birim bölünmüş/birleşmiş olabilir" uyarısı çıkar.

**Ek açık sorunlar:**
- **Sınır kayması:** 2019 sonuçları 2024 sınırlarına çiziliyor. Arada bölünen mahallelerde 2019'daki alan bu sınırla aynı değil. Seçmen değişimi uyarısı bunun bir kısmını yakalar ama sınır değişikliğinin doğrudan kanıtı değildir.
- **İttifaklar:** değişim yalnızca aday göstermemeyi yakalıyor. Bir partinin 2019'da ittifakla, 2024'te tek başına yarışmasının etkisi ayrıca modellenmedi.
- **2019'un diğer yenileme seçimleri:** İstanbul BB dışındakiler dahil değil. YSK portalı yalnızca İstanbul yenilemesini listeliyor.

## Ne yapıldı

- **81 ilin tüm sonuçları** üç düzeyde gezilebilir. Zoom'a göre il (z < 7), ilçe (7–9) ve mahalle/köy (z ≥ 9) gösterilir. Tıklayınca o birime gidilir. Konum yolu: Türkiye › il › ilçe › mahalle. İl/ilçe araması var.
- **Gösterim kuralı (onaylı):**
  - **Ana yarış:** 30 büyükşehir ilinde Büyükşehir Belediye Başkanlığı, 51 ilde İl Genel Meclisi ("parti oyu"). İl, ilçe ve mahalle düzeylerinde gösterilir.
  - **Belediye başkanlığı ve meclisi:** ilçe ve mahalle düzeyinde. İlçe rengi ilçe (merkez) belediyesinin sonucudur; 390 belde belediyesi ilçe kartında ayrıca listelenir.
  - **Belediye sınırı dışındaki köyler:** belediye seçimi görünümünde "bu seçim yapılmadı" diye açıklanır, "veri yok" gibi gösterilmez.
- **Prototipteki bütün özellikler korundu:** kazanan / oy oranı / katılım, sabit ve alan içi ölçek, aday adları, veri durumu rozetleri, sınır kaynağı ve kalitesi, çakışma uyarısı, oy kullanan > seçmen uyarısı, cezaevi sandıkları, "haritada gösterilemeyenler" listesi, sıralanabilir ve aranabilir tablo, paylaşılabilir bağlantı.
- **Eklenenler:**
  - Tablo her düzeyde o düzeyin alt birimlerini listeler (iller → ilçeler → mahalleler).
  - Paylaşılan bağlantı görünüm konumunu (zoom/merkez) da saklar.
  - Mahalle zoom'unda ekrandaki illerin verisi kendiliğinden yüklenir.
- Ordu/Kadıköy prototipi (`web/index.html`) değiştirilmedi ve çalışıyor.

## Veri doğruluğu

| Kontrol | Sonuç |
|---|---|
| İlçe/belde toplamları ↔ YSK'nın kendi toplamları (4 seçim türü, seçmen / oy kullanan / geçerli / geçersiz) | **0 uyuşmazlık**. Uyuşmazlık olursa üretim betiği durur (`assert`). |
| Seçim çevresi sayısı | 973 ilçe + 390 belde = 1.363 (YSK ile aynı) |
| Örnek elle kontrol: Bayburt Merkez belediye başkanlığı geçerli oy | 18.843 (ilk keşifteki YSK il-sorgusu değeriyle aynı) |
| Aday adı eşleşmesi (başkanlık + meclis listeleri, 81 il, 405 YSK isteği) | Sonuçta oyu olan **16** aday/parti listede bulunamadı (Şanlıurfa BB'de İYİ ve Gelecek dahil). Bunlarda yalnızca parti adı gösterilir; neden hakkında varsayım yapılmadı. Liste: `secim-data/sonuc/eksik_aday.csv`. |
| Geçersiz JSON koruması | Üretimde `allow_nan=False`; arayüz yükleme hatasını ekranda gösterir. |

**Kaynak tutarsızlıkları:**
- Belde meclis aday listeleri ayrı bir uç noktadan geliyor (`getBeldeBelediyeMeclisiAdayListesi`).
- Meclis listesinde "DEM PARTİ", sonuçlarda "DEM Parti" yazılıyor; eşleştirme Türkçe büyük harf duyarsız.

**Ülke görünümünde gösterilen sayılar:**
- **Ana yarışta il birincileri:** AK PARTİ 35, CHP 29, DEM Parti 12, MHP 4, Yeniden Refah 1. Bu sayılar BB başkanlığı ve İGM'nin karışımıdır; 51 ilde il belediye başkanlığı değil İGM gösterildiği için resmî "il belediye başkanlığı" sayılarıyla aynı değildir.
- **İlçe (merkez) belediye başkanlıklarında birinciler:** AK PARTİ 357, CHP 337, MHP 122, DEM Parti 65, Yeniden Refah 38, İYİ PARTİ 24, diğer 30.

## Performans (yerel sunucu)

| Durum | İndirilen |
|---|---|
| Açılış (Türkiye) | ~~`ozet.json` 600 KB~~ → `iller.json` 32 KB gzip (adım 3) + birkaç karo |
| İl açma / mahalle zoom'u | yalnızca o ilin dosyası: medyan ≈ 80 KB gzip, en büyük İstanbul 261 KB (1,7 MB açık) |
| İstanbul z10'da mahalle görünümü | 1 il dosyası + 6 karo (127 KB) |
| Sonuç dosyaları toplam | 81 il 45 MB açık / 6,4 MB gzip; `%USERPROFILE%\secim-data\sonuc` (OneDrive dışında) |
| Karo arşivi | 101 MB; en büyük karo 178 KB. İlçe katmanı belediye seçimleri ülke görünümünde çizilebilsin diye z3'ten başlatıldı. |
| Renk değişimi (seçim/mod/ölçek) | Karo yeniden indirilmez; yalnızca feature-state güncellenir (≈ 51 bin birim). |

Ölçümler yerel geliştirme sunucusunda yapıldı. Gerçek ağ gecikmesi ve CDN etkisi ölçülmedi.

## Renkler

**Koyu tema (18.10.2026).** Düğmeyle ya da işletim sistemi tercihiyle açılır. Değişenler:
- altlık (OpenFreeMap `dark`),
- arayüz renkleri (CSS değişkenleri),
- birim ayırıcıları ve il çizgileri,
- maske,
- oran/katılım rampası ve değişim ölçeği.

**Parti renkleri değişmedi; gerekçesi ölçüldü** (`validate_palette.js`, gerçek parti kümeleri, `--pairs all`):
- Parti renklerini koyu banda (OKLCH L 0,48–0,67) sıkıştırınca normal görüşte en kötü çift ΔE ≈ 10,6'ya düştü (şart ≥15). Arama yöntemiyle en iyi ton/parlaklık seçildiğinde de aynı sonuç çıktı.
- Aynı renkler ise ayrışmayı açık temadaki düzeyde tutuyor: normal görüş ≥15, renk körlüğü 6,9.
- Koyu zemine 3:1'in altında kalan iki renk var: DEM moru 2,0:1 ve DP/AP/DYP bordosu 2,2:1. Bunlar için ikincil kodlama açık temadakiyle aynı: parti adı her yerde metin olarak, birimler arasında ayırıcı çizgi var.

**Koyu temaya özel ölçekler** (`--ordinal --mode dark` ile doğrulandı; hepsi geçti):
- **Oran/katılım rampası:** `#055bb5 … #dfecfe`. Değer arttıkça açılır, tek ton, adımlar arası ΔL ≥ 0,06.
- **Değişim ölçeği:** kırmızı `#c21725 … #ffb0a9`, mavi `#0966c7 … #a3cafe`. Ortası `#3a3b42`; uçlar en parlak.

- Altı parti renkli: AK PARTİ sarı, CHP kırmızı, DEM Parti mor, MHP turkuaz, Yeniden Refah yeşil, İYİ PARTİ mavi. Diğerleri gri "Diğer"; lejantta adlarıyla listelenir.
- `validate_palette.js --pairs all` (açık tema) zorunlu kontrolleri geçiyor.
- CHP↔MHP çifti renk körlüğünde (deutan) uyarı bandında (ΔE 6,9). Bu yüzden parti adı her yerde metin olarak verilir: lejant, ipucu, panel ve tablo.
- Koyu tema yok; bu palet koyu yüzeyde doğrulanmadı.

## Çözülmemiş sorunlar ve sınırlamalar

- **Mahalle sınırı olmayan alanlar (18.10.2026):** 50.326 muhtarlığın 6.606'sının (seçmenin %8,9'u) sınır poligonu yok.
  - Nedenleri: TKGM/OSM'de eşleşme yok (4.858), TKGM geometrisi boş (1.412), belirsiz ya da paylaşımlı (336). Belde mahallelerinin 659'u bunların içinde (ör. Yalova/Altınova'da Subaşı, Tavşanlı, Kaytazdere; belde öneki atılarak da eşleşmedi).
  - Bu alanlar mahalle zoomunda boş görünür. Görünmez bir ilçe katmanı (`ilce-hit`) sayesinde üzerine gelince "mahalle sınırı yok" ipucu çıkar, tıklanınca ilçe seçilir; kartta ilçe sonuçları ve "haritada gösterilemeyenler" listesi görünür.
- **2009 ve öncesi büyükşehir sınırı:** büyükşehir alanı ilin tamamı değildi (6360 sayılı yasa 2012). Sınır dışındaki ilçe ve köylerde (ör. 2009 Bursa/Orhangazi) ana yarışta sonuç yoktur; ipucu ve kart bunu açıklar ve il genel meclisine yönlendirir. Önceden kart "seçmen 0" tablosu gösteriyordu.

1. ~~Açılış yükü~~: adım 3'te 32 KB'a indirildi.
2. **İlçe düzeyinde belediye seçimi** yalnızca merkez belediyeyi gösteriyor; ilçe poligonunun tamamı merkez belediye rengiyle boyanıyor. Beldeler kartta listeleniyor, haritada ayrı renk almıyor (belde sınırı verisi yok).
3. **Mahalle sınırı olmayan birimler** (seçmenlerin %8,9'u) haritada görünmüyor. Sonuçları tabloda ve "haritada gösterilemeyenler" listesinde yer alıyor.
4. **Alan içi ölçek** gösterilen düzeyin tüm birimlerine göre hesaplanıyor (ilçe düzeyinde Türkiye'deki tüm ilçeler; mahalle düzeyinde yüklü iller). Yalnızca ekrandaki birimlere göre hesaplanmıyor.
5. ~~2 Haziran 2024 yenileme seçimleri~~ (19.10.2026): eklendi (`--belediye-yenileme`). 7 belediye başkanlığı (Pınarbaşı, Hilvan, Güzelyurt; Sağlık, Büyükkarıştıran, Güneykaya, Akpazar beldeleri) ve 4 meclis yarışında yenileme sonucu kullanılır; iptal edilen 31 Mart sonucu birimin `yenileme.iptal` alanında arşivdir, toplamlara girmez. YSK Açık Veri 2009, 2014 ve 2019 için (İstanbul dışında) yenileme seçimi listelemiyor; 2009'da 7 Haziran 2009 belediye yenilemesi yapıldı (TÜİK yayını): açık veride yenilenen 26 belediyenin o yarışı hiç yok — 20'sinde başkanlık, 6'sında başkanlık ve meclis (meclisi/İGM'si olup başkanlığı olmayan birimler; basın listesiyle birebir). `YENILEME_SONUCSUZ` ile işaretlenir, kartta "sonuç yok" nedeni yazılır. Basın listesindeki Yapraklı, Çal–Selcen ve Bodrum–Yalı'nın sonucu veride var (muhtemelen kısmi yenileme); işaretlenmedi, Ağaçören–Camili veride bulunamadı.
6. **İl genel meclisi aday listeleri** indirilmedi; İGM'de yalnızca parti adları var.
7. **Kalıcı yayın yok:** yerel sunucu (`scripts/serve.py`) Range ve gzip destekli ama yalnızca geliştirme amaçlı. Yayın için statik barındırma (Range destekli bir CDN) ve hukuki teyit (ODbL, TKGM) gerekiyor.
8. **Ana yarış Türkiye toplamı** bilinçli olarak tek sayı olarak verilmez; BB başkanlığı ve İGM toplamları ayrı ayrı gösterilir.

## Yeniden üretme

```bash
.venv/Scripts/python -X utf8 scripts/fetch_adaylar.py            # 81 il × 5 aday listesi (var olanlar atlanır)
# 2024 + 2 Haziran 2024 yenilemesi (secim_ID 20273):
.venv/Scripts/python -X utf8 scripts/crawl_2024.py --secim 20273 --out data/raw/ysk_2024_yenileme --types 2,3
.venv/Scripts/python -I -X utf8 scripts/parse_2024.py data/raw/ysk_2024_yenileme %USERPROFILE%/secim-data/staging/ysk_2024_yenileme
.venv/Scripts/python -X utf8 scripts/fetch_adaylar.py --secim 20273 --yil 2024yen --iller 68,38,39,58,63,62
.venv/Scripts/python -X utf8 scripts/build_national_results.py --belediye-yenileme "%USERPROFILE%/secim-data/staging/ysk_2024_yenileme;2 Haziran 2024;31 Mart 2024;2024yen"   # ≈ 4 dk
# 2019: tarama → ayrıştırma (OneDrive dışı) → aday listeleri → sonuçlar
.venv/Scripts/python -X utf8 scripts/crawl_2024.py --secim 16400 --out data/raw/ysk_2019 --workers 2 --delay 0.4
.venv/Scripts/python -X utf8 scripts/crawl_2024.py --secim 16643 --out data/raw/ysk_2019_ist_yenileme --types 6 --iller 34
.venv/Scripts/python -I -X utf8 scripts/parse_2024.py data/raw/ysk_2019 %USERPROFILE%/secim-data/staging/ysk_2019
.venv/Scripts/python -I -X utf8 scripts/parse_2024.py data/raw/ysk_2019_ist_yenileme %USERPROFILE%/secim-data/staging/ysk_2019_ist_yenileme
.venv/Scripts/python -X utf8 scripts/fetch_adaylar.py --secim 16400 --yil 2019
.venv/Scripts/python -X utf8 scripts/fetch_adaylar.py --secim 16643 --yil 2019ist --iller 34
.venv/Scripts/python -X utf8 scripts/build_national_results.py --yil 2019 --staging %USERPROFILE%/secim-data/staging/ysk_2019 --yenileme-staging %USERPROFILE%/secim-data/staging/ysk_2019_ist_yenileme --yenileme-aday 2019ist
# 2014 / 2009 (2009 için eksik belde tamamlaması ayrıştırmadan sonra, yeniden ayrıştırma ile):
.venv/Scripts/python -X utf8 scripts/crawl_2024.py --secim 11979 --out data/raw/ysk_2014 --workers 2 --delay 0.4
.venv/Scripts/python -X utf8 scripts/crawl_2024.py --secim 4290 --out data/raw/ysk_2009 --workers 2 --delay 0.4
.venv/Scripts/python -I -X utf8 scripts/parse_2024.py data/raw/ysk_2009 %USERPROFILE%/secim-data/staging/ysk_2009
.venv/Scripts/python -X utf8 scripts/crawl_eksik_belde.py --secim 4290 --raw data/raw/ysk_2009 --staging %USERPROFILE%/secim-data/staging/ysk_2009
.venv/Scripts/python -I -X utf8 scripts/parse_2024.py data/raw/ysk_2009 %USERPROFILE%/secim-data/staging/ysk_2009
.venv/Scripts/python -I -X utf8 scripts/qa_yil.py %USERPROFILE%/secim-data/staging/ysk_2009 logs/qa_2009.json
.venv/Scripts/python -X utf8 scripts/fetch_adaylar.py --secim 4290 --yil 2009
.venv/Scripts/python -X utf8 scripts/build_national_results.py --yil 2009 --staging %USERPROFILE%/secim-data/staging/ysk_2009
# aday + belde dizini (arama: başkan adayları 2009–2024, beldeler ülke çapında 1994–2024; sonuç dosyalarından):
.venv/Scripts/python -X utf8 scripts/build_aday_dizini.py
# 2004 / 1999 / 1994: YSK arşiv PDF'leri → tablo → harita biçimi (1984 / 1989: yalnız il tabloları)
.venv/Scripts/python -X utf8 scripts/fetch_ysk_arsiv.py
S=%USERPROFILE%/secim-data/staging/arsiv
.venv/Scripts/python -X utf8 scripts/parse_bb_iller.py 1994 data/raw/ysk_arsiv/1994 $S/1994_t6.csv.gz
for t in "ilGenel 4" "BelediyeBsk 2"; do set -- $t; .venv/Scripts/python -I -X utf8 scripts/parse_ysk_arsiv.py data/raw/ysk_arsiv/1994/1994Mahalli-$1-Tumu.pdf $S/1994_t$2.csv.gz $2; done
.venv/Scripts/python -I -X utf8 scripts/parse_ysk_arsiv.py data/raw/ysk_arsiv/1994/1994Mahalli-BelediyeMeclis-Tumu.pdf $S/1994_t3.csv.gz 3 $S/1994_t2.csv.gz
.venv/Scripts/python -X utf8 scripts/build_arsiv_results.py --yil 1994
for y in 1984 1989 1994; do for t in "Il-Genel-Meclisi-Uyeligi 4" "Belediye-Baskanligi 2" "Belediye-Meclis-Uyeligi 3" "Buyuksehir-Belediye-Baskanligi 6"; do set -- $t; \
  .venv/Scripts/python -I -X utf8 scripts/parse_ysk_il_tablo.py data/raw/ysk_arsiv/$y/$y-$1-Secimleri-Sonucu.pdf $S/${y}_il_t$2.csv.gz; done; done
.venv/Scripts/python -X utf8 scripts/build_yerel_il.py --yil 1989
.venv/Scripts/python -X utf8 scripts/build_yerel_il.py --yil 1984
for y in 2004 1999; do for t in "ilGenel 4" "Buyuksehir 6" "BelediyeBsk 2" "BelediyeMeclis 3"; do set -- $t; \
  .venv/Scripts/python -I -X utf8 scripts/parse_ysk_arsiv.py data/raw/ysk_arsiv/$y/${y}Mahalli-$1-Tumu.pdf %USERPROFILE%/secim-data/staging/arsiv/${y}_t$2.csv.gz $2; done; done
.venv/Scripts/python -X utf8 scripts/build_arsiv_results.py --yil 2004
.venv/Scripts/python -X utf8 scripts/build_arsiv_results.py --yil 1999
# Milletvekili 2007 (sandık tutanakları; uzun sürer: tarama ~45 dk, ayrıştırma ~30 dk)
.venv/Scripts/python -X utf8 scripts/crawl_mv2007_tutanak.py && .venv/Scripts/python -X utf8 scripts/crawl_mv2007_tutanak.py --ek-bagimsiz
.venv/Scripts/python -I -X utf8 scripts/parse_mv2007_tutanak.py %USERPROFILE%/secim-data/raw/ysk_2007_tutanak %USERPROFILE%/secim-data/staging/ysk_2007_tutanak
.venv/Scripts/python -X utf8 scripts/build_mv2007.py   # build_tuik_mv.py'den SONRA çalıştırın (mv2007'yi sandık verisiyle değiştirir)
# Milletvekili 1950–2007 (TÜİK yayını, il düzeyi)
.venv/Scripts/python -I -X utf8 scripts/parse_tuik_mv.py data/raw/ysk_arsiv/mv/1923-2011-MVSecimleri-Tuik.pdf %USERPROFILE%/secim-data/staging/tuik_mv/mv_il.csv.gz
.venv/Scripts/python -X utf8 scripts/build_tuik_mv.py
.venv/Scripts/python -I -X utf8 scripts/build_tuik_sandalye.py   # 1923–1946 milletvekili dağılımı
.venv/Scripts/python -X utf8 scripts/build_il_tarih.py   # tarihsel il sınırları 1923–1999 (yukarıdaki ikisinden SONRA; WSL'deki il/ilçe geojsonl gerekir)
.venv/Scripts/python -X utf8 scripts/build_maske.py   # harita maskesi (Türkiye dışı soluk; yalnız görsel) → SECIM_DATA/maske.json
.venv/Scripts/python -X utf8 scripts/build_sandalye.py   # milletvekili sandalyeleri 2007–2023 (genel oylamalar ve TÜİK'ten SONRA; resmî dağılımla tutmazsa durur)
# Genel oylamalar (bkz. genel-secimler.md): hepsi tek komutla (tarama → ayrıştırma → üretim, var olan adımlar atlanır)
.venv/Scripts/python -X utf8 scripts/genel_hepsi.py
# ya da tek tek, ör. 2023 milletvekili:
.venv/Scripts/python -X utf8 scripts/crawl_2024.py --secim 20230 --types 8,9 --out data/raw/ysk_2023 --workers 2 --delay 0.4
.venv/Scripts/python -I -X utf8 scripts/parse_2024.py data/raw/ysk_2023 %USERPROFILE%/secim-data/staging/ysk_2023
.venv/Scripts/python -X utf8 scripts/build_genel_results.py --anahtar mv2023 --tur 8 --yil 2023 --staging %USERPROFILE%/secim-data/staging/ysk_2023 --raw data/raw/ysk_2023
.venv/Scripts/python -X utf8 scripts/serve.py 8765 web           # → http://localhost:8765/turkiye.html
```

Sınır ve karo üretimi için bkz. [national-boundaries.md](national-boundaries.md). Sonuç üretimi `data/staging/national/{sinir_tablosu.parquet, bbox.json}` dosyalarını kullanır.

## Seçmen sayısı tanımı (19.10.2026, düzeltildi)

İl, ilçe ve Türkiye seçmen sayısı **her seçimde YSK ilanındaki tanımla** verilir. YSK yöntemi 2014'te değişmiş: cezaevi (ceza infaz kurumu) sandıklarının seçmeni önce dahil, 2014 CB'den sonra hariç. Oylar her durumda dahildir. İlk sürümde dört örnekten (2017, 2019 İst., 2023, 2024) "hariç" kuralı bütün yıllara genellenmişti; 2011 ilanı ("Cezaevi Dahil") bunun yanlış olduğunu gösterdi. Şimdi her seçimin sandık toplamı (dahil / hariç) YSK yayınlarında aranır ve hangisi ilanla aynıysa o kullanılır (`CEZAEVI_SECMEN_DAHIL`):

| Seçim | Tanım | YSK'daki sayı (kaynak) |
|---|---|---|
| 2010 halkoylaması | dahil | 49.495.493 (2009–2019 kitabı s. 54) |
| 2011 milletvekili | dahil | 50.237.343 (2011/1070 kararı s. 2; kitap s. 214) |
| 2014 yerel | dahil | büyükşehir 40.727.194 (kitap s. 292); diğer türler ilanda bulunamadı, aynı seçim olduğu için aynı tanım |
| 2014 CB | hariç | 52.894.115 (kitap s. 76) |
| 2015 Haziran / Kasım | hariç | 53.741.838 / 54.049.940 (kitap s. 114, 111) |
| 2017 halkoylaması | hariç | 55.319.222 (kitap s. 37) |
| 2018 MV / CB | hariç | 56.322.632 (kitap s. 73) |
| 2019 yerel | hariç | belediye 53.203.842, İGM 12.837.077, BB 44.212.704 (kitap s. 244–252) |
| 2019 İstanbul yenilemesi | hariç | 10.560.963 (kitap s. 236) |
| 2023 MV / CB 1. tur / 2. tur | hariç | 60.721.745 / 60.721.745 / 60.771.236 (2020–2024 kitabı s. 26, 71) |
| 2024 yerel | hariç | BB 47.867.134; İGM 13.563.800 (belediye türleri ilanda bulunamadı, aynı seçim) |
| 2009 yerel | dahil | İGM 48.049.446 (TÜİK 13.3_2, Türkiye toplamı YSK ilanından; `data/raw/tuik_mahalli/igm_1984_2009.xls`). Açık veri dahil 48.049.250: 5 sandık eksik (TÜİK 177.431, açık veri 177.426; 196 seçmen, 173 geçerli oy) |

Not: 2009–2019 kitabı 2017 tablosunda "Kayıtlı Seçmen Sayısı (Cezaevi Dahil)" başlığıyla cezaevi hariç sayıyı veriyor; etiketlere değil sayılara bakıldı. Belgeler `%USERPROFILE%/secim-data/raw_ilan/` altında.

### Açık veri ≠ ilan (kaynak farkı)

Açık verinin kendi Türkiye satırı da aynı farkı verdiği için bunlar dönüştürmeden değil kaynaktan gelir. Düzeltilmez; `turkiye.resmi_fark` alanında ilan değerleri ve kaynağıyla tutulur, Türkiye kartında görünür (`RESMI` in `build_genel_results.py`):

- **2010 halkoylaması:** ilan (tutanak 22.09.2010) oy kullanan 38.369.099, geçerli 37.644.037, EVET 21.787.244, HAYIR 15.856.793; açık veri 36.271 oy kullanan / 36.040 geçerli eksik.
- **2018 CB:** ilan (416/D) geçerli 50.068.627; fark tamamen gümrük kapılarında (açık veri 164.418, ilan 165.325; 907 oy). Yurt içi ve yabancı ülkeler eşleşiyor.
- **2014 CB:** oy kullanan açık veri 41.283.623, ilan 41.283.627 (kitap s. 197).
- **2023 CB 2. tur:** oy kullanan 54.023.600 / 54.023.601 (2020–2024 kitabı s. 90).

**Milletvekili parti toplamları (2018, 2023):** yalnız ittifak işaretli oylar ayrı satırdır, dağıtılmaz; YSK'nın ilan ettiği parti toplamları bu oyları dağıtır (2023 AK Parti: sitede 19.187.214, ilanda 19.392.462). Seçim çevresi düzeyinde oransal dağıtım ilan değerine ~1.000 oy yaklaştı ama birebir tutmadı; YSK'nın tam yöntemi doğrulanmadığı için dağıtılmış toplam gösterilmez, kartta açıklama vardır.

## Parti oyları toplamı = geçerli oy (26.10.2026)

`tests/toplam_tara.py` bütün yılların bütün birimlerini (Türkiye, il, seçim çevresi, ilçe, belde, mahalle × yarış) tarar; parti oyları toplamı geçerli oydan farklı olan birimler `tests/toplam_istisna.json`'da nedeniyle kayıtlıdır ve `veri_denetim.py` listeden her sapmayı (yeni ya da kaybolan fark) hata sayar. Kartta bu birimlerde "Kaynak toplamları tutarsız" uyarısı (Sonuç sekmesinde) çıkar; değerler düzeltilmez.

- **2009 yerel:** 7 sandık, ham YSK yanıtında (`data/raw/ysk_2009`) parti sütunları toplamı geçerli oydan farklı (geçerli oy 300/100/110 gibi yuvarlak; fazlalık çoğunlukla başlıksız sütunlarda). Mahalleler: Yeni Batı (+2), Çaybaşı (+21), Güzelköy (+64), Caferağa (+2), Yavuz Selim (+35), Doğan (+42), Çukurdere (+114); ilçe, il ve Türkiye toplamlarına yansır.
- **2007 milletvekili — bizim hatamızdı, düzeltildi:** İstanbul/Adalar bağımsız aday tutanağı iki kez yayımlanmış (`adalar-B.pdf`, `adalar-B1.pdf`; baytça farklı, içerikçe aynı) ve ikisi de sayılıyordu (14 sandıkta +1…+6). `build_mv2007.py` aynı sandıkta aynı adın ikinci satırını atar (yalnız Adalar: 1.320 satır); 2007'de fark kalmadı.
- **Arşiv ve TÜİK il tabloları** (1984, 1989, 1999 yerel; 1961–1999 milletvekili): kaynak tablolarının kendi toplam tutarsızlıkları, kayıtta yıl yıl.

**Oynatma ve parti seçimi:** seçilen parti yıl değişince ve oynatırken korunur; o seçimde yoksa harita nötr, lejant "… bu seçimde yer almıyor" der (önceden listedeki ilk partiye sessizce geçiliyordu: CHP ile oynatınca 1984'te ANAP). Parti aileleri (SHP/SODEP → CHP) otomatik bağlanmaz.

**Yıl değişimi ve animasyon (27.10.2026):**
- *Tek kare:* yeni yılın iller, ilçeler, seçili il ve ekrandaki illerin dosyaları gelmeden hiçbir şey çizilmez; eski kare
  ekranda kalır, uzun sürerse küçük "… yükleniyor" göstergesi (tam ekran perde yalnız ilk açılışta). Mahalle boyaması
  boyananları hatırlar; yeni yılda karşılığı olmayan mahalle nötr (önceden önceki yılın rengini taşıyordu).
- *Aralık:* oynatma ve izleme yalnız seçilen başlangıç–bitiş yıllarında (adres `aralik=`).
- *Renk geçişi:* görünen katmanın renkleri ~320 ms'de Lab uzayında karışır (`interpolate-lab`, karışım oranı kare kare;
  birim başına güncelleme yok). Oy oranı/katılım doğrudan, kazanan nötr gri üzerinden (ara renk başka bir parti
  kazanmış gibi görünmesin). Hareket azaltmada, değişim görünümünde, 6.000'den çok birimde ve sürgünün sol haritasında
  geçiş yok. Ölçüm (başsız Edge, yazılımla çizim — gerçek cihaz değil): il 81 birim 350 ms / 4 kare, ilçe 973 birim
  375 ms / 4 kare, mahalle 960 birim 406 ms / 5 kare; en uzun kare 158–250 ms. Gerçek cihazda akıcılık ayrıca ölçülmeli.
