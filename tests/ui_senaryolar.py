"""Arayüz senaryoları: web/turkiye.html'i gerçek tarayıcıda (kurulu Microsoft Edge, Playwright) açar ve denetler.

Sunucuyu kendisi başlatır (scripts/serve.py, boş bir port; veri SECIM_DATA'dan). Her senaryo için:
  · sayfa hatası ve konsol hatası olmamalı
  · kart / düzey notu / lejant beklenen metinleri içermeli
  · isteğe bağlı JavaScript koşulları doğru olmalı (harita durumu)
Çıkış kodu: herhangi bir senaryo başarısızsa 1. --goruntu <klasör> verilirse her senaryonun ekran görüntüsü kaydedilir.

Kullanım: python -X utf8 tests/ui_senaryolar.py [--goruntu out/] [--yalniz ad1,ad2]
Gerekenler: pip install playwright (tarayıcı indirmeye gerek yok; kurulu Edge kullanılır)
"""
import argparse
import re
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

# (ad, adres karması, eylemler (JS ya da {"tikla": JS → [x, y]}), beklenenler {kart|duzey|legend: [metin], js: [ifade]})
SENARYOLAR = [
    ("yerel2024_turkiye", "yil=2024&secim=ana&mod=kazanan", [], {"kart": ["Türkiye · 2024"], "legend": ["CHP"]}),
    ("yerel2024_mahalle", "yil=2024&secim=ana&mod=kazanan", ["map.jumpTo({center: [29.03, 40.985], zoom: 13})"],
     {"duzey": ["mahalle/köy bazında"]}),
    ("mv2023_ankara", "g=mv&yil=mv2023&secim=ana&mod=kazanan&il=6", [], {"kart": ["ANKARA", "Milletvekili"]}),
    ("cb2023b_turkiye", "g=cb&yil=cb2023b&secim=ana&mod=kazanan", [], {"kart": ["RECEP TAYYİP ERDOĞAN", "52,2%"]}),
    ("ref2017_turkiye", "g=ref&yil=ref2017&secim=ana&mod=kazanan", [], {"kart": ["EVET", "51,4%"]}),
    ("mv2007_izmir", "g=mv&yil=mv2007&secim=ana&mod=kazanan&il=35", [], {"kart": ["İZMİR"]}),
    ("mv1987_konya_karaman", "g=mv&yil=mv1987&secim=ana&mod=kazanan&il=42", [],
     {"kart": ["KONYA", "KARAMAN"], "duzey": ["1987 düzenine göre (67 il)"]}),
    ("mv1923_ergani", "g=mv&yil=mv1923&secim=ana&mod=mvsay&il=102", [], {"kart": ["ERGANİ", "DİYARBAKIR"], "duzey": ["71 il"]}),
    ("mv1931_cebelibereket", "g=mv&yil=mv1931&secim=ana&mod=mvsay&il=80", [], {"kart": ["CEBELİBEREKET", "OSMANİYE"],
     "js": ["!document.querySelector('#seri svg')"]}),
    ("yerel1994_zonguldak", "yil=1994&secim=ana&mod=kazanan&il=67", [], {"kart": ["ZONGULDAK", "KARABÜK"], "duzey": ["ilçe bazında"]}),
    ("yerel1994_kayseri_onarim", "yil=1994&secim=4&mod=kazanan&il=38", ["document.getElementById('sekme-notlar').click()"], {"kart": ["Felahiye"]}),
    ("yerel1984_belediye_il", "yil=1984&secim=2&mod=kazanan&il=1", [], {"kart": ["ildeki bütün belediyelerin oy toplamı"]}),
    ("yerel1984_tutarsiz_satir", "yil=1984&secim=4&mod=kazanan&il=63", [], {"kart": ["gösterilebilir il sonucu yok"]}),
    ("degisim_mv", "g=mv&yil=mv2023&secim=ana&mod=degisim&k=mv2018~mv2023&parti=AK%20PART%C4%B0", [], {"kart": ["Değişim"]}),
    ("zaman_grafigi", "g=mv&yil=mv2023&secim=ana&mod=kazanan&il=42", ["document.getElementById('sekme-seri').click()"], {"kart": ["YILLARA GÖRE OY PAYI"],
     "js": ["!!document.querySelector('#seri svg path')"]}),
    ("grafikten_yila_gec", "g=mv&yil=mv2023&secim=ana&mod=kazanan&il=21",
     ["document.querySelector('.yilkol[data-y=mv1995]').dispatchEvent(new MouseEvent('click', {bubbles: true}))"],
     {"js": ["String(S.yil) === 'mv1995'", "SURUM === '1995'"]}),
    # mahalle sınırı olmayan alan (Yalova/Altınova beldeleri): gerçek fare tıklamasıyla ilçe seçilir, mahalle seçilmez
    ("siniri_olmayan_alan", "yil=2024&secim=ana&mod=kazanan&v=12.5/40.655/29.53",
     [{"tikla": """(() => { const c = map.getCanvas(), r = c.getBoundingClientRect(), W = c.clientWidth, H = c.clientHeight;
        // kenarlardan ve harita üstü kutulardan (lejant, düzey notu) uzak; noktanın ±8 px çevresinde de mahalle olmamalı
        const bos = (x, y) => { const f = map.queryRenderedFeatures([x, y], {layers: ['m-fill', 'ilce-hit']});
          return f.length === 1 && f[0].layer.id === 'ilce-hit' ? f[0] : null; };
        for (let x = Math.round(W * .35); x < W * .9; x += 8) for (let y = Math.round(H * .2); y < H * .8; y += 8) {
          const f = bos(x, y);
          if (f && [[8, 0], [-8, 0], [0, 8], [0, -8]].every(([dx, dy]) => bos(x + dx, y + dy))) {
            const ust = document.elementFromPoint(r.left + x, r.top + y);
            if (ust !== c) continue;
            window.__bos = f.id; return [r.left + x, r.top + y]; } }
        return null; })()"""}],
     {"js": ["window.__bos != null", "S.sec.ilce === window.__bos", "S.sec.m === null"], "kart": ["ALTINOVA"]}),
    # 2009 Bursa/Orhangazi büyükşehir sınırı dışındaydı: ana yarışta "yapılmadı" açıklaması (seçmen 0 tablosu değil)
    ("bb_siniri_disi_2009", "yil=2009&secim=ana&mod=kazanan&il=16&ilce=447", [],
     {"kart": ["büyükşehir sınırı dışındaydı"]}),
    # zaman çizgisi: noktaya tıklayınca yıl değişir; ▶ son yıla kadar oynatır ve durur
    # yüzölçümü büyük ilçe (Sivas Merkez): bütünüyle sığdırınca zoom mahalle eşiğinin altında kalıyordu
    ("buyuk_ilce_mahalle", "yil=2024&secim=ana&mod=kazanan&il=58&ilce=521", [],
     {"kart": ["SİVAS MERKEZ"], "duzey": ["mahalle/köy bazında"], "js": ["duzey() === 'mahalle'"]}),
    # arama: büyük/küçük harf ve Türkçe karakterden bağımsız, Enter en iyi eşleşmeyi açar; seçili ilde mahalle de aranır
    ("arama_il", "yil=2024&secim=ana&mod=kazanan", ["document.getElementById('ara-il').focus()", "(() => { const i = document.getElementById('ara-il'); i.value = 'bursa'; i.dispatchEvent(new Event('input')); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"], {"kart": ["BURSA"], "js": ["S.sec.il === 16"]}),
    ("arama_ilce_aksansiz", "yil=2024&secim=ana&mod=kazanan", ["document.getElementById('ara-il').focus()", "(() => { const i = document.getElementById('ara-il'); i.value = 'NILUFER'; i.dispatchEvent(new Event('input')); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"], {"kart": ["NİLÜFER"]}),
    ("arama_mahalle", "yil=2024&secim=ana&mod=kazanan&il=16", ["document.getElementById('ara-il').focus()", "(() => { const i = document.getElementById('ara-il'); i.value = 'gorukle'; i.dispatchEvent(new Event('input')); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"], {"kart": ["GÖRÜKLE"]}),
    # yarış şeridi: ana yarışta ilçe kartı büyükşehir oylarını gösterdiğini söyler; tek tıkla ilçe belediyesi sonucuna geçilir
    ("yaris_seridi_nilufer", "yil=2024&secim=ana&mod=kazanan&il=16&ilce=722", ["document.querySelector('.yaris button').click()"],
     {"kart": ["Nilüfer Belediye Başkanlığı seçimi", "Şadi Özdemir", "Bursa Büyükşehir başkanlık sonucuna geç"], "js": ["S.secim === '2'"]}),
    # sonuç özeti: birinci, oranı ve ikinciyle fark (gösterilen oranlardan: 35,4 − 28,3)
    ("sonuc_ozeti", "g=mv&yil=mv2023&secim=ana&mod=kazanan&il=34", [], {"kart": ["İkinci CHP 28,3%", "fark 7,1 puan"]}),
    # lejant seçili yerle sınırlı (cezaevi sandığı sayılmaz); kart listeye bağlantı verir (liste cezaevi satırını da içerir)
    ("lejant_kapsam_nilufer", "yil=2024&secim=ana&mod=kazanan&il=16&ilce=722", [],
     {"legend": ["Nilüfer'deki 64 mahalle/köy"], "kart": ["65 mahalle/köy · listede gör"]}),
    # doğrudan mahalle yakınlığında açılan bağlantı (il seçili değil): harita boyanır (il katmanı bu zoom karolarında yok)
    ("dogrudan_mahalle_zoom", "yil=2024&secim=ana&mod=kazanan&v=11/41.02/29.0", [],
     {"legend": ["İstanbul'daki"], "js": ["Object.keys(D(S.yil).il).includes('34')"]}),
    # paylaşım düğmesi: bildirim görünür (pano izni yoksa adres çubuğunu önerir)
    ("baglanti_kopyala", "yil=2024&secim=ana&mod=kazanan&il=16", ["document.getElementById('paylas').click()"],
     {"js": ["/kopyala/i.test(document.getElementById('bildirim').dataset.son)"]}),
    # tablo araması üst aramayla aynı kural ("gorukle" = "Görükle"); özet ve tablo aynı farkı gösterir (62,6 − 19,9 = 42,7)
    ("tablo_arama_ve_fark", "yil=2024&secim=2&mod=kazanan&il=16&ilce=722",
     ["(() => { const i = document.getElementById('ara'); i.value = 'gorukle'; i.dispatchEvent(new Event('input')); })()",
      "document.querySelector('#tablo tbody td.sel').click()"],
     {"kart": ["GÖRÜKLE"], "js": ["document.querySelectorAll('#tablo tbody tr').length === 1",
      "document.querySelector('.ozet-alt').innerText.includes(document.querySelector('#tablo tbody tr').lastElementChild.innerText + ' puan')"]}),
    # 2 Haziran 2024 yenilemesi: kesin sonuç yenileme, iptal edilen 31 Mart sonucu etiketli arşiv
    ("yenileme_pinarbasi", "yil=2024&secim=2&mod=kazanan&il=38&ilce=469", [],
     {"kart": ["Yenilenen seçim", "2 Haziran 2024", "İptal edilen 31 Mart 2024 sonucu", "Deniz Yağan", "49,8%"]}),
    # tarihsel coğrafya: 1999'da Düzce yoktu → Bolu'ya yönlendirilir (önceden kart "Yükleniyor…"da kalıyordu)
    ("arama_tarihsel_duzce", "yil=1999&secim=ana&mod=kazanan", ["document.getElementById('ara-il').focus()", "(() => { const i = document.getElementById('ara-il'); i.value = 'duzce'; i.dispatchEvent(new Event('input')); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"], {"kart": ["BOLU"], "js": ["S.sec.il === 14"]}),
    # tarayıcı Geri: Bursa → Nilüfer → Geri = Bursa (önceden siteden çıkıyordu)
    ("geri_gezinme", "yil=2024&secim=ana&mod=kazanan&il=16", ["secIlce(722, true)", "history.back()"],
     {"kart": ["BURSA"], "js": ["S.sec.il === 16 && !S.sec.ilce"]}),
    # geçersiz il kodu: yok sayılır, Türkiye kartı (önceden "Yükleniyor…"da kalıyordu)
    ("gecersiz_il", "yil=2024&secim=ana&mod=kazanan&il=999", [], {"kart": ["Türkiye · 2024"], "js": ["!S.sec.il"]}),
    # boş tablo: korunan arama için "Aramayı temizle"
    ("tablo_bos_temizle", "yil=2024&secim=ana&mod=kazanan&il=16",
     ["(() => { const i = document.getElementById('ara'); i.value = 'zzzz'; i.dispatchEvent(new Event('input')); })()",
      "document.querySelector('#tabloBos button').click()"],
     {"js": ["document.getElementById('tabloBos').hidden", "document.querySelectorAll('#tablo tbody tr').length === 17"]}),
    # açık veri ≠ ilan: Türkiye kartında görünür kaynak farkı (2010 halkoylaması)
    ("resmi_fark_2010", "g=ref&yil=ref2010&secim=ana&mod=kazanan", [], {"kart": ["YSK ilanıyla fark", "37.644.037"]}),
    # belde kartı: ilçe kartındaki listeden açılır; yenileme kutusu, sonuç, mahalleleri; adres ve Geri
    ("belde_karti", "yil=2024&secim=2&mod=kazanan&il=39&ilce=398", ["document.querySelector(\"[data-belde='4226']\").click()"],
     {"kart": ["Büyükkarıştıran Belde Belediye Başkanlığı seçimi", "Yenilenen seçim", "Ertuğrul Çamlıca", "Büyükkarıştıran-Fatih Mah."],
      "legend": ["Büyükkarıştıran'daki 4"], "js": ["location.hash.includes('belde=4226')", "S.sec.beldeMah.length === 4"]}),
    ("belde_geri", "yil=2024&secim=2&mod=kazanan&il=39&ilce=398", ["secBelde(39, 398, 4226, true)", "history.back()"],
     {"kart": ["LÜLEBURGAZ", "Büyükkarıştıran"], "js": ["S.sec.ilce === 398 && !S.sec.belde"]}),
    # grafikte klavye: seçili yıl sekme durağı, sol ok bir önceki yıl, Enter o yıla geçer
    ("grafik_klavye", "g=mv&yil=mv2023&secim=ana&mod=kazanan&il=42",
     ["document.getElementById('sekme-seri').click()", "(() => { const k = document.querySelector('.yilkol[tabindex=\"0\"]'); k.focus(); k.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft', bubbles: true}));"
      " document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"],
     {"js": ["String(S.yil) === 'mv2018'"]}),
    # 2009: 7 Haziran 2009 yenilemesi açık veride yok — "sonuç yok" nedeniyle söylenir
    ("yenileme_2009_akyazi", "yil=2009&secim=2&mod=kazanan&il=54&ilce=23", [], {"kart": ["Sonuç yok:", "7 Haziran 2009", "YSK Açık Veri'de yayımlanmamış"]}),
    # aday araması: adayın yarışına ve yerine gider (Şadi Özdemir → Nilüfer belediye başkanlığı)
    ("aday_arama", "yil=2024&secim=ana&mod=kazanan", ["document.getElementById('ara-il').focus()", "(() => { const i = document.getElementById('ara-il'); i.value = 'sadi ozdemir nilufer'; i.dispatchEvent(new Event('input')); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"],
     {"kart": ["NİLÜFER", "Şadi Özdemir"], "js": ["S.secim === '2'", "S.sec.ilce === 722"]}),
    # karşılaştırma: Ankara sabitlenir, İstanbul seçilince yan yana tablo; adreste k2
    ("karsilastirma", "yil=2024&secim=ana&mod=kazanan&il=6", ["document.querySelector('.kars-git').click()", "secIl(34, true)"],
     {"js": ["!document.getElementById('karsKart').hidden", "/Ankara/.test(document.getElementById('karsKart').innerText) && /İstanbul/.test(document.getElementById('karsKart').innerText)",
             "location.hash.includes('k2=6')"]}),
    # CSV: görünen tablo bütün sütunlarıyla (indirme olayı tetiklenir)
    ("csv_indir", "yil=2024&secim=ana&mod=kazanan&il=16", ["window.__dl = []; const o = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.__dl.push(this.download); else o.call(this); }; document.getElementById('csvIndir').click()"],
     {"js": ["window.__dl.length === 1 && window.__dl[0].endsWith('.csv')", "SON_TABLO.R.length === 17"]}),
    # oynatma seçili partiyi korur: CHP ile 2024'ten oynat → 1984 karesi CHP kalır (önceden ANAP'a geçiyordu), harita nötr ve açıklama
    ("oynatma_parti_korunur", "yil=2024&secim=ana&mod=oran&parti=CHP",
     ["oynat(); new Promise(r => { const t = setInterval(() => { if (String(S.yil) === '1984') { durdur(); clearInterval(t); r(); } }, 50); setTimeout(r, 20000); })"],
     {"legend": ["bu seçimde yer almıyor"], "js": ["S.parti === 'CHP'", "String(S.yil) === '1984'", "location.hash.includes('parti=CHP')"]}),
    # kaynakta tutarsız toplam (2009 Çaybaşı: ham YSK yanıtında sandık 1011'de parti oyları 321, geçerli 300): kartta uyarı
    ("tutarsiz_toplam_uyarisi", "yil=2009&secim=2&mod=kazanan&il=20&ilce=113&m=88841", [],
     {"kart": ["Kaynak toplamları tutarsız", "21 fazla"]}),
    # belde ülke çapında aranır (seçili il başka olsa da): Bursa seçiliyken "buyukkaristiran" → Büyükkarıştıran belde kartı
    ("belde_arama_ulke", "yil=2024&secim=2&mod=kazanan&il=16", ["document.getElementById('ara-il').focus()", "(() => { const i = document.getElementById('ara-il'); i.value = 'buyukkaristiran'; i.dispatchEvent(new Event('input')); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()"],
     {"kart": ["Büyükkarıştıran Belde Belediye Başkanlığı seçimi"], "js": ["S.sec.belde === 4226 && S.sec.il === 39"]}),
    # CSV bağlamı: her satırda seçim, yarış (il adıyla), düzey, kaynak; boş tabloda düğme kapalı
    ("csv_baglam", "yil=2024&secim=ana&mod=kazanan&il=16&ilce=722",
     ["window.__csv = null; const B = window.Blob; window.Blob = function (p, o) { window.__csv = p.join(''); return new B(p, o); }; HTMLAnchorElement.prototype.click = function () {}; document.getElementById('csvIndir').click()",
      "(() => { const i = document.getElementById('ara'); i.value = 'zzzz'; i.dispatchEvent(new Event('input')); })()"],
     {"js": ["window.__csv.includes('Seçim;Yarış;Düzey;Ad')", "window.__csv.includes('Bursa Büyükşehir Belediye Başkanlığı;mahalle/köy')",
             "window.__csv.includes('YSK Açık Veri Portalı')", "document.getElementById('csvIndir').disabled"]}),
    # oynatma kontrolleri: "önceki yıl" adımı ve hesaplanmış yıl özeti (il düzeyi, önceki gösterilen yıla göre)
    ("yil_adim_ozet", "yil=2019&secim=ana&mod=oran&parti=CHP", ["document.querySelector('[data-adim=\"1\"]').click()"],
     {"js": ["String(S.yil) === '2024'", r"/CHP oy oranı \d+ ilde arttı, \d+ ilde azaldı \(2019'a göre\)/.test(OYNAT.sonOzet)"]}),
    # oturum: durdur → hemen oynat → durdur; eski döngü yeni oturuma karışmaz, yıl sabit kalır
    ("oynatma_oturum", "g=mv&yil=mv1999&secim=ana&mod=kazanan",
     ["durdur(); oynat(); setTimeout(() => { durdur(); oynat(); setTimeout(durdur, 400); }, 400)", "window.__y = String(S.yil)", "new Promise(r => setTimeout(r, 5000))"],
     {"js": ["!OYNAT.aktif", "String(S.yil) === window.__y"]}),
    ("zaman_tikla", "g=mv&yil=mv2023&secim=ana&mod=kazanan",
     [{"tikla": """(() => { const b = document.querySelector('#zaman .nokta[data-y=mv1965]').getBoundingClientRect();
        return [b.left + b.width / 2, b.top + b.height / 2]; })()"""}],
     {"js": ["String(S.yil) === 'mv1965'", "document.querySelector('#zaman .nokta.secili').dataset.y === 'mv1965'"]}),
    ("zaman_oynat", "g=mv&yil=mv2015k&secim=ana&mod=oran&parti=CHP",
     ["document.querySelector('#zaman .oynat').click()",
      "new Promise(r => { const t = setInterval(() => { if (!OYNAT.aktif) { clearInterval(t); r(); } }, 300); })"],
     {"js": ["String(S.yil) === 'mv2023'", "OYNAT.aktif === false", "S.mod === 'oran'", "S.parti === 'CHP'"]}),
    # meclis yarım dairesi: her milletvekili bir nokta, resmî dağılım
    ("meclis_2023", "g=mv&yil=mv2023&secim=ana&mod=kazanan", [],
     {"kart": ["MECLİS · 600 MİLLETVEKİLİ", "AK PARTİ", "268", "169"], "js": ["document.querySelectorAll('svg.meclis circle').length === 600"]}),
    ("meclis_1923_dagilimsiz", "g=mv&yil=mv1923&secim=ana&mod=mvsay", [],
     {"kart": ["MECLİS · 287 MİLLETVEKİLİ", "dağılımını vermiyor"], "js": ["document.querySelectorAll('svg.meclis circle').length === 287"]}),
    # oy payı özet şeridi: dilimlerin toplamı %100; CB'de %50 çizgisi
    ("serit_cb2023b", "g=cb&yil=cb2023b&secim=ana&mod=kazanan", [],
     {"kart": ["52,2%", "47,8%"], "js": ["!!document.querySelector('.serit .elli')",
      "Math.abs([...document.querySelectorAll('.serit .seg-d')].reduce((s, e) => s + parseFloat(e.style.width), 0) - 100) < 0.1"]}),
    # tema düğmesi: koyu altlık + bizim katmanlar korunur, seçim durur; tercih kaydedilir (sonra açığa geri)
    ("tema_gecis", "g=mv&yil=mv1987&secim=ana&mod=kazanan&il=42",
     ["document.getElementById('temaSec').click()", "new Promise(r => { if (map.isStyleLoaded() && map.areTilesLoaded()) r(); else map.once('idle', r); setTimeout(r, 20000); })"],
     {"js": ["tema() === 'dark'", "BIZIM_KATMAN.every(l => !!map.getLayer(l))", "map.getPaintProperty('maske', 'fill-color') === '#0d0e11'",
             "map.getFeatureState(FS('il', 42)).sel === true", "localStorage.getItem('secim-tema') === 'dark'",
             "(localStorage.removeItem('secim-tema'), true)"]}),
    # sürgü: solda 2019, sağda 2024; ikinci harita aynı kodla soldaki yılı boyar (Balıkesir 2019 AK Parti, 2024 CHP)
    ("surgu_yerel", "yil=2024&secim=ana&mod=kazanan&sg=2019", ["new Promise(r => { const t = setInterval(() => { if (HARITA2.hazir) { clearInterval(t); r(); } }, 200); setTimeout(r, 20000); })"],
     {"duzey": ["solda 2019, sağda 2024", "Sürgü: aynı yarış ve renk ölçeği"], "js": ["HARITA2.hazir", "!document.getElementById('surgu').hidden",
             "HARITA2.boyali.il.size === 81", "HARITA2.m.getFeatureState(FS('il', 10)).renk === renkOf('AK PARTİ')",
             "map.getFeatureState(FS('il', 10)).renk === renkOf('CHP')", "location.hash.includes('sg=2019')",
             "document.getElementById('surguAc').getAttribute('aria-pressed') === 'true'", "!document.getElementById('yilBuyuk').classList.contains('gorunur')"]}),
    # tarihsel il sınırları solda (1987: 67 il), sağda bugünkü iller; iki taraf il düzeyinde
    ("surgu_tarihsel", "g=mv&yil=mv2023&secim=ana&mod=kazanan&sg=mv1987", ["new Promise(r => { const t = setInterval(() => { if (HARITA2.hazir) { clearInterval(t); r(); } }, 200); setTimeout(r, 20000); })"],
     {"js": ["HARITA2.surum != null && HARITA2.surum === OZ('mv1987').il_surum", "SURUM === null", "duzey() === 'il'",
             "HARITA2.m.getLayoutProperty('it-fill', 'visibility') === 'visible'", "map.getLayoutProperty('it-fill', 'visibility') === 'none'"]}),
    # klavye: ← iki kez → sürgü %40; etikete dokununca o yıl bütün haritada
    ("surgu_klavye", "yil=2024&secim=ana&mod=kazanan&sg=2019", ["new Promise(r => { const t = setInterval(() => { if (HARITA2.hazir) { clearInterval(t); r(); } }, 200); setTimeout(r, 20000); })",
      "(() => { const t = document.getElementById('surguTut'); t.focus(); for (let i = 0; i < 2; i++) t.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft', bubbles: true})); })()"],
     {"js": ["Math.abs(SURGU.x - 0.4) < 1e-9", "document.getElementById('surguTut').getAttribute('aria-valuenow') === '40'",
             "(document.getElementById('surguSol').click(), SURGU.x === 1)", "(document.getElementById('surguSol').click(), SURGU.x === 0.5)"]}),
    # seçili ilçenin çizgisi sürgünün solunda da (ikinci haritada)
    ("surgu_secim_cizgisi", "yil=2024&secim=ana&mod=kazanan&sg=2019&il=16&ilce=722", ["new Promise(r => { const t = setInterval(() => { if (HARITA2.hazir) { clearInterval(t); r(); } }, 200); setTimeout(r, 20000); })"],
     {"js": ["HARITA2.m.getFeatureState(FS('ilce', 722)).sel === true", "map.getFeatureState(FS('ilce', 722)).sel === true"]}),
    # değişim görünümünde sürgü yok (adresle gelse de)
    ("surgu_degisimde_yok", "yil=2024&secim=ana&mod=degisim&k=2019~2024&parti=CHP&sg=2014", [],
     {"js": ["SURGU.aktif === false", "document.getElementById('surguAc').disabled", "document.getElementById('surgu').hidden", "!HARITA2.m"]}),
    # oy oranı: parti soldaki yılda yoksa o taraf nötr (DEM Parti 2019'da yok)
    ("surgu_parti_yok", "yil=2024&secim=ana&mod=oran&parti=DEM%20PART%C4%B0&sg=2019", ["new Promise(r => { const t = setInterval(() => { if (HARITA2.hazir) { clearInterval(t); r(); } }, 200); setTimeout(r, 20000); })"],
     {"duzey": ["DEM PARTİ 2019'da yok"], "js": ["SURGU.partiYok === true", "HARITA2.m.getFeatureState(FS('il', 21)).renk == null"]}),
    # dayanak: Oy / Eşleştirme / Sınır ayrı; kaynak belgeler (YSK sorgusu, indirme zamanı, SHA-256)
    ("dayanak_2009_adla", "yil=2009&secim=ana&mod=kazanan&il=6&ilce=56&m=140622", ["document.getElementById('sekme-notlar').click()", "new Promise(r => { const t = setInterval(() => { if (!/yükleniyor/.test(document.getElementById('kaynakBelge').innerText)) { clearInterval(t); r(); } }, 200); setTimeout(r, 15000); })"],
     {"js": ["/Adla .tekil ad/.test(document.querySelector('.dayanak').innerText)", "document.querySelectorAll('.dayanak .ds').length === 3",
             "document.querySelector('.dayanak .ds.warn .ds-ad').textContent === 'Eşleştirme'",
             "[...document.querySelectorAll('#kaynakBelge a')].some(a => a.href.startsWith('https://acikveri.ysk.gov.tr/api/getSecimSandikSonucList') && a.href.includes('secimId=4290'))",
             "/SHA-256 [0-9a-f]{12}/.test(document.getElementById('kaynakBelge').innerText)"]}),
    ("dayanak_2007_tutanak", "g=mv&yil=mv2007&secim=ana&mod=kazanan&il=16&ilce=722", ["document.getElementById('sekme-notlar').click()", "new Promise(r => { const t = setInterval(() => { if (!/yükleniyor/.test(document.getElementById('kaynakBelge').innerText)) { clearInterval(t); r(); } }, 200); setTimeout(r, 15000); })"],
     {"js": ["[...document.querySelectorAll('#kaynakBelge a')].some(a => a.href.endsWith('/SandikSonuclari/Bursa/nilufer-P.pdf'))"]}),
    ("dayanak_sicil_2009", "yil=2009&secim=ana&mod=kazanan&il=6", ["document.getElementById('sekme-notlar').click()", "new Promise(r => { const t = setInterval(() => { if (!/yükleniyor/.test(document.getElementById('kaynakBelge').innerText)) { clearInterval(t); r(); } }, 200); setTimeout(r, 15000); })",
      "fetch(document.querySelector('a[href$=\"eslesme.csv\"]').href).then(r => r.text()).then(t => { window.__sicil = t.split(';adla;').length - 1; })"],
     {"kart": ["Eşleştirme (2009 → 2024 sınırları)", "bağlanamadı"], "js": ["window.__sicil > 10000"]}),
    ("dayanak_1999_ilce_adla", "yil=1999&secim=ana&mod=kazanan&il=2&ilce=5", [],
     {"js": ["/Adla: 1999'da Merkez → 2024 Adıyaman Merkez/.test(document.querySelector('.dayanak').innerText)"]}),
    # yerel 1963–1977: yalnız Türkiye toplamı; harita boyanmaz, değişim ve sürgüde yok
    ("yerel1973_turkiye", "yil=1973&secim=ana&mod=kazanan", [],
     {"kart": ["Türkiye · 1973", "KAZANILAN ÜYELİK · 1.915", "3.726.041"], "legend": ["harita boyanmaz"], "duzey": ["yalnız Türkiye toplamı"],
      "js": ["document.querySelector('#modSec [data-mod=degisim]').disabled", "document.getElementById('surguAc').disabled",
             "![...document.getElementById('cmpA').options].some(o => o.value === '1973')"]}),
    ("yerel1968_belediye", "yil=1968&secim=2&mod=kazanan", [], {"kart": ["Belediye Başkanlığı · yalnız Türkiye toplamı", "KAZANILAN BAŞKANLIK"]}),
    # veri indir: pencere manifest'ten; seçili seçimin dosyaları önce; dosya gerçekten iner (gzip imzası)
    ("veri_indir", "yil=2024&secim=ana&mod=kazanan",
     ["document.getElementById('veriIndir').click()",
      "new Promise(r => { const t = setInterval(() => { if (document.querySelector('#indirIcerik .indir-liste')) { clearInterval(t); r(); } }, 200); setTimeout(r, 15000); })",
      "fetch(document.querySelector('#indirIcerik a[href$=\"2024_mahalle.csv.gz\"]').href).then(r => r.arrayBuffer()).then(b => { const u = new Uint8Array(b); window.__gz = u[0] === 0x1f && u[1] === 0x8b && b.byteLength > 1e6; })"],
     {"js": ["document.getElementById('indirDlg').open", "[...document.querySelectorAll('#indirIcerik h3')].some(h => h.textContent.includes('2024'))", "!!document.querySelector('#cdIl option[value=\"69\"]')",
             "!!document.querySelector('#indirIcerik a[href$=\"2024/2024.parquet\"]')", "window.__gz === true",
             "document.querySelectorAll('#indirIcerik .indir-liste li').length > 100"]}),
    # bağlam satırı ("Neye bakıyorum?"): yarış yerin adıyla, seçili yer, rengin anlamı; sekme başlığı aynı metinden
    ("baglam_nilufer_ana", "yil=2024&secim=ana&mod=kazanan&il=16&ilce=722", [],
     {"duzey": ["2024 Yerel Seçim · Bursa Büyükşehir Belediye Başkanlığı", "Birinci parti", "seçili: Nilüfer'deki oylar"],
      "js": ["document.title === 'Nilüfer · 2024 Bursa Büyükşehir Belediye Başkanlığı · Seçim Atlası'", "!document.getElementById('gorOzet')"]}),
    ("baglam_nilufer_belediye", "yil=2024&secim=2&mod=kazanan&il=16&ilce=722", [],
     {"duzey": ["Nilüfer Belediye Başkanlığı"], "js": ["!/seçili:/.test(document.getElementById('bgNasil').textContent)"]}),
    ("baglam_degisim", "yil=2024&secim=ana&mod=degisim&k=2019~2024&parti=CHP", [],
     {"duzey": ["2019 → 2024 Yerel Seçim", "CHP oy oranındaki değişim (puan)"]}),
    ("baglam_halkoylamasi", "g=ref&yil=ref2017&secim=ana&mod=kazanan", [], {"duzey": ["2017 · Halkoylaması", "Önde çıkan seçenek"]}),
    ("baglam_uyari", "yil=2009&secim=ana&mod=kazanan&il=6&ilce=56&m=140622", [],
     {"duzey": ["Bayat · Eşleştirme: Adla"], "js": ["document.getElementById('bgNot').classList.contains('uyari')"]}),
    # telefonda kısa kart: özet + ilk üç + uyarılar; "Tüm sonuçlar" açar, tercih saklanır; masaüstünde değişmez
    ("kisa_kart_mobil", "yil=2024&secim=2&mod=kazanan&il=16&ilce=722", ["try { localStorage.removeItem('secim-kart-tam'); } catch (e) {}; paneller()"],
     {"boyut": (390, 844), "js": ["document.getElementById('kart').classList.contains('kisa-kart')",
      "[...document.querySelectorAll('#pan-sonuc .bars .bar')].filter(b => b.offsetParent).length === 3",
      "!document.querySelector('#pan-sonuc > .kv').offsetParent", "!!document.querySelector('#pan-sonuc > .ozet').offsetParent",
      "(document.querySelector('.tum-sonuc').click(), !!document.querySelector('#pan-sonuc > .kv').offsetParent && localStorage.getItem('secim-kart-tam') === '1')",
      "(document.querySelector('.tum-sonuc').click(), localStorage.getItem('secim-kart-tam') === '0')"]}),
    ("kisa_kart_uyari", "yil=2009&secim=ana&mod=kazanan&il=6&ilce=56&m=140622", ["try { localStorage.removeItem('secim-kart-tam'); } catch (e) {}; paneller()"],
     {"boyut": (390, 844), "js": ["[...document.querySelectorAll('#pan-sonuc .dayanak .ds')].filter(d => d.offsetParent).every(d => d.classList.contains('warn'))",
      "[...document.querySelectorAll('#pan-sonuc .dayanak .ds')].some(d => d.offsetParent)"]}),
    ("kisa_kart_masaustu", "yil=2024&secim=2&mod=kazanan&il=16&ilce=722", [],
     {"js": ["!!document.querySelector('#pan-sonuc > .kv').offsetParent", "!document.querySelector('.tum-sonuc')?.offsetParent"]}),
    # zaman içinde izle: tam ekran görünüm, oynatma başlar, büyük yıl görünür; Esc kapatır; adresle (izle=1) açılır
    ("izle_tam_ekran", "g=mv&yil=mv1950&secim=ana&mod=kazanan",
     ["document.querySelector('#zaman .izle-ac').click()", "new Promise(r => setTimeout(r, 1500))"],
     {"js": ["document.body.classList.contains('izle')", "OYNAT.aktif", "Math.abs(document.querySelector('.mapwrap').getBoundingClientRect().width - innerWidth) < 2",
             "getComputedStyle(document.getElementById('panel')).display === 'none'", "document.getElementById('yilBuyuk').classList.contains('gorunur')",
             "location.hash.includes('izle=1')",
             "(document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})), !document.body.classList.contains('izle') && !OYNAT.aktif && !location.hash.includes('izle=1'))"]}),
    ("izle_adresle", "g=mv&yil=mv2023&secim=ana&mod=kazanan&izle=1", [],
     {"duzey": ["2023 · Milletvekili Genel Seçimi"], "js": ["document.body.classList.contains('izle')", "!OYNAT.aktif", "getComputedStyle(document.getElementById('izleKapat')).display !== 'none'"]}),
    # başlangıç: bağlantısız ilk gelişte görünür; "İki yılı karşılaştır" sürgüyü açar ve bir daha gösterilmez; bağlantıyla gelince yok
    ("baslangic_surgu", "", ["try { localStorage.removeItem('secim-baslangic'); } catch (e) {}; baslangicGoster()",
                             "document.querySelector('#baslangic [data-bs=surgu]').click()"],
     {"js": ["SURGU.aktif && SURGU.yil === 2019", "localStorage.getItem('secim-baslangic') === '1'", "!document.getElementById('baslangic').hidden"]}),
    ("baslangic_baglantiyla", "yil=2024&secim=ana&mod=kazanan", ["try { localStorage.removeItem('secim-baslangic'); } catch (e) {}"],
     {"js": ["document.getElementById('baslangic').hidden"]}),
    ("baslangic_1973_surgu", "yil=1973&secim=ana&mod=kazanan", ["baslangicGoster()", "document.querySelector('#baslangic [data-bs=surgu]').click()"],
     {"js": ["S.yil === 2024 && SURGU.aktif"]}),
    # seçili ilçeyle 1973'e geçiş, aramaya odaklanma ve ilçeli adres: 1963–77'de ilçe/il dosyası istenmez (404 perdesi yoktu)
    ("yerel1973_secimle", "yil=2024&secim=ana&mod=kazanan&il=16&ilce=722",
     ["S.yil = 1973; hepsi()", "document.getElementById('ara-il').focus()", "new Promise(r => setTimeout(r, 1500))"],
     {"kart": ["Türkiye · 1973", "Bursa seçili"], "js": ["document.getElementById('loading').hidden", "S.sec.ilce === 722",
      "!/yüklenemedi/.test(document.getElementById('loading').textContent)"]}),
    ("yerel1973_ilceli_adres", "yil=1973&secim=2&mod=kazanan&il=16&ilce=722", [],
     {"kart": ["Türkiye · 1973"], "js": ["!/yüklenemedi/.test(document.getElementById('loading').textContent)"]}),
    # tek parti yıllarında gösterim zorla "Milletvekili"; sonraki yılda seçilen gösterime (kazanan) dönülür; bilerek seçilen korunur
    ("tek_parti_sonrasi_kazanan", "g=mv&yil=mv1935&secim=ana&mod=kazanan", ["S.yil = 'mv1950'; hepsi()"],
     {"js": ["S.mod === 'kazanan'", "location.hash.includes('mod=kazanan')"]}),
    ("bilerek_milletvekili", "g=mv&yil=mv1950&secim=ana&mod=kazanan", ["document.querySelector('#modSec [data-mod=mvsay]').click()", "S.yil = 'mv1965'; hepsi()"],
     {"js": ["S.mod === 'mvsay'"]}),
    ("oynat_tek_partiden", "g=mv&yil=mv1939&secim=ana&mod=kazanan",
     ["OYNAT.hiz = 2; document.querySelector('#zaman .oynat').click()",
      "new Promise(r => { const t = setInterval(() => { if (!OYNAT.aktif) { clearInterval(t); r(); } }, 300); setTimeout(r, 180000); })"],
     {"js": ["String(S.yil) === 'mv2023'", "S.mod === 'kazanan'"]}),
    # yıl değişince mahalle yakınlığında yeni yılda sonucu olmayan mahalle önceki yılın rengini taşımaz (nötr olur)
    ("mahalle_eski_yil_rengi", "yil=2024&secim=ana&mod=kazanan&v=10.5/39.93/32.85",
     ["""(async () => { const ids = [...new Set(map.queryRenderedFeatures({layers: ['m-fill']}).map(f => String(f.id)))];
        S.yil = 2009; await hepsi(); await new Promise(r => setTimeout(r, 5000));
        const u = ILD(6, 2009)?.birimler[birimKey(6, 2009)] || {}, yok = ids.filter(i => !u[i]);
        window.__yok = yok.length; window.__gorunen = ids.length;
        window.__eski = yok.filter(i => map.getFeatureState({source: 't', sourceLayer: 'mahalle', id: Number(i)}).renk).length; })()"""],
     {"js": ["window.__gorunen > 100", "window.__yok > 5", "window.__eski === 0"]}),
    # tek kare: oynatmada büyük yıl her değiştiğinde ekrandaki mahallelerin rengi o yılın verisinden; verisi olan gri kalmaz
    ("tek_kare_oynatma", "yil=2009&secim=ana&mod=kazanan&v=10.8/41.02/28.98",
     ["""(() => { window.__kare = [];
        const b = document.getElementById('yilBuyuk');
        new MutationObserver(() => {
          // ekranda yazan yıl (iç durum yeni yıla veri gelmeden geçer; ekranda ilan edilen yıl ölçülür)
          const yazi = b.querySelector('b')?.textContent, y = YILLAR.find(k => YA(k) === yazi);
          if (y === undefined || (window.__kare.length && window.__kare.at(-1).y === y)) return;
          const fs = map.queryRenderedFeatures({layers: ['m-fill']}); let eksik = 0, yanlis = 0;
          const yuklenmemis = new Set(fs.map(f => f.properties.il).filter(il => !ILD(il, y))).size;  // il dosyası gelmeden ilan
          const y0 = S.yil; S.yil = y;
          for (const f of fs) { const k = [f.properties.il, String(f.id)], d = degerOf('mahalle', k), beklenen = d ? renkEsikli(d) : null;
            const r = map.getFeatureState({source: 't', sourceLayer: 'mahalle', id: f.id}).renk ?? null;
            if (beklenen && !r) eksik++; else if (r !== beklenen) yanlis++; }
          S.yil = y0;
          window.__kare.push({y, n: fs.length, eksik, yanlis, yuklenmemis});
        }).observe(b, {childList: true, subtree: true, characterData: true});
        OYNAT.hiz = 2; document.querySelector('#zaman .oynat').click(); })()""",
      "new Promise(r => { const t = setInterval(() => { if (!OYNAT.aktif) { clearInterval(t); r(); } }, 300); setTimeout(r, 120000); })"],
     {"js": ["window.__kare.length >= 3", "window.__kare.every(k => k.n > 50 && k.eksik === 0 && k.yanlis === 0 && k.yuklenmemis === 0)",
             "String(S.yil) === '2024'"]}),
    # hızlı ardışık yıl değişimi: son istenen kazanır (eski istek yenisinin üstüne çizmez)
    ("hizli_yil_degisimi", "yil=2024&secim=ana&mod=kazanan&il=16",
     ["(async () => { S.yil = 2009; const a = hepsi(); S.yil = 2019; const b = hepsi(); await Promise.all([a, b]); })()"],
     {"kart": ["2019"], "js": ["S.yil === 2019", "document.getElementById('bgNe').textContent.startsWith('2019')",
                              "document.querySelector('#zaman .nokta.secili').dataset.y === '2019'"]}),
    # yıl değişiminde tam ekran perde açılmaz (eski kare görünür kalır; uzun sürerse küçük gösterge)
    ("yil_degisimi_perdesiz", "yil=2024&secim=ana&mod=kazanan&v=10.5/39.93/32.85",
     ["""(async () => { window.__perde = false;
        new MutationObserver(() => { if (!document.getElementById('loading').hidden) window.__perde = true; })
          .observe(document.getElementById('loading'), {attributes: true});
        S.yil = 2014; await hepsi(); })()"""],
     {"js": ["window.__perde === false", "document.getElementById('yuklemeIpucu').hidden", "S.yil === 2014"]}),
    # oynatma aralığı: adresle 1994–2014; aralık dışındaki yıldan (2024) oynatınca 1994'ten başlar, 2014'te durur
    ("aralik_oynatma", "yil=2024&secim=ana&mod=kazanan&aralik=1994~2014",
     ["""(() => { window.__gorulen = []; new MutationObserver(() => { const t = document.querySelector('#yilBuyuk b')?.textContent;
        if (t && window.__gorulen.at(-1) !== t) window.__gorulen.push(t); }).observe(document.getElementById('yilBuyuk'), {childList: true, subtree: true});
        OYNAT.hiz = 2; document.querySelector('#zaman .oynat').click(); })()""",
      "new Promise(r => { const t = setInterval(() => { if (!OYNAT.aktif) { clearInterval(t); r(); } }, 300); setTimeout(r, 120000); })"],
     {"js": ["S.yil === 2014", "window.__gorulen.filter(t => t !== '2024').join(',') === '1994,1999,2004,2009,2014'", "new URLSearchParams(location.hash.slice(1)).get('aralik') === '1994~2014'",
             "document.querySelector('#zaman .aralik-ac .ar-yazi').textContent.trim() === '1994–2014'",
             "!!document.querySelector('#zaman .aralik.oynatma-araligi')", "document.querySelector('#zaman .nokta[data-y=\"2024\"]').classList.contains('disi') || S.yil !== 2024"]}),
    # aralık penceresi: ters seçim düzelir, Esc kapatır, "Tümü" sıfırlar
    ("aralik_pencere", "yil=2024&secim=ana&mod=kazanan",
     ["document.querySelector('#zaman .aralik-ac').click()",
      "(() => { const b = document.getElementById('aralikBas'), s = document.getElementById('aralikSon'); b.value = '2009'; s.value = '1999'; b.dispatchEvent(new Event('change')); })()"],
     {"js": ["ARALIK.bas === 1999 && ARALIK.son === 2009", "!document.getElementById('aralikPop').hidden",
             "(document.getElementById('aralikPop').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})), document.getElementById('aralikPop').hidden)",
             "(document.querySelector('#zaman .aralik-ac').click(), document.getElementById('aralikTum').click(), ARALIK.bas === null && !location.hash.includes('aralik='))"]}),
    ("aralik_grup_degisimi", "yil=2024&secim=ana&mod=kazanan&aralik=1994~2014",
     ["(() => { const g = document.getElementById('grupSec'); g.value = 'mv'; g.dispatchEvent(new Event('change')); })()"],
     {"js": ["ARALIK.bas === null", "!location.hash.includes('aralik=')"]}),
    # renk geçişi: yıl değişince görünen katmanda kısa geçiş (kazanan: nötr üzerinden), bitince düz renk; hareket azaltmada yok
    ("gecis_kazanan", "yil=2024&secim=ana&mod=kazanan",
     ["(async () => { window.__s0 = GECIS.sayac; S.yil = 2019; await hepsi(); window.__ara = JSON.stringify(map.getPaintProperty('il-fill', 'fill-color')); await new Promise(r => setTimeout(r, 900)); })()"],
     {"js": ["GECIS.sayac === window.__s0 + 1", "window.__ara.startsWith('[\"interpolate-lab\"')", "window.__ara.includes(',0.5,')",
             "JSON.stringify(map.getPaintProperty('il-fill', 'fill-color')).startsWith('[\"coalesce\"')", "GECIS.son.katman === 'il-fill' && GECIS.son.birim === 81"]}),
    ("gecis_oran_dogrudan", "yil=2024&secim=ana&mod=oran&parti=CHP",
     ["(async () => { S.yil = 2019; await hepsi(); window.__ara = JSON.stringify(map.getPaintProperty('il-fill', 'fill-color')); await new Promise(r => setTimeout(r, 900)); })()"],
     {"js": ["window.__ara.startsWith('[\"interpolate-lab\"')", "!window.__ara.includes(',0.5,')"]}),
    ("gecis_hareket_azalt", "yil=2024&secim=ana&mod=kazanan",
     ["(async () => { window.__s0 = GECIS.sayac; S.yil = 2019; await hepsi(); window.__ara = JSON.stringify(map.getPaintProperty('il-fill', 'fill-color')); await new Promise(r => setTimeout(r, 900)); })()"],
     {"azalt": True, "js": ["AZ_HAREKET.matches", "GECIS.sayac === window.__s0", "window.__ara.startsWith('[\"coalesce\"')"]}),
    # değişen birim vurgusu: il düzeyinde sayı yıl özetiyle aynı; görünür, sonra solar; ilçe/mahalle düzeyinde o katman;
    # oy oranında yok; hareket azaltmada solmaz
    ("vurgu_il", "yil=2019&secim=ana&mod=kazanan",
     ["(async () => { await yilAdim(1); window.__op0 = map.getPaintProperty('il-vurgu', 'line-opacity'); window.__ozet = OYNAT.ozet;"
      " window.__n = VURGU.sayi; await new Promise(r => setTimeout(r, 2500)); })()"],
     {"js": ["S.yil === 2024", "window.__n > 0", "window.__ozet.includes(`Birinci parti ${window.__n} ilde değişti`)", "window.__op0 > 0.9",
             "map.getPaintProperty('il-vurgu', 'line-opacity') === 0", "VURGU.ids.every(id => map.getFeatureState(FS('il', id)).degisti === true)"]}),
    ("vurgu_ilce_mahalle", "yil=2019&secim=ana&mod=kazanan&v=7.6/39.9/32.8",
     ["(async () => { await yilAdim(1); window.__ilce = [VURGU.tur, VURGU.sayi]; map.jumpTo({center: [32.85, 39.93], zoom: 10.5});"
      " await new Promise(r => setTimeout(r, 3000)); await yilAdim(-1); window.__mah = [VURGU.tur, VURGU.sayi]; })()"],
     {"js": ["window.__ilce[0] === 'ilce' && window.__ilce[1] > 0", "window.__mah[0] === 'mahalle' && window.__mah[1] > 0"]}),
    ("vurgu_oranda_yok", "yil=2019&secim=ana&mod=oran&parti=CHP", ["(async () => { await yilAdim(1); })()"],
     {"js": ["VURGU.sayi === 0", "map.getPaintProperty('il-vurgu', 'line-opacity') === 0"]}),
    ("vurgu_hareket_azalt", "yil=2019&secim=ana&mod=kazanan",
     ["(async () => { await yilAdim(1); await new Promise(r => setTimeout(r, 2500)); })()"],
     {"azalt": True, "js": ["VURGU.sayi > 0", "map.getPaintProperty('il-vurgu', 'line-opacity') > 0.9"]}),
    # meclis: fareyle üstüne gelince o parti öne çıkar (boşluğa gelince solma yok), lejanttan dokunarak seçilir/bırakılır
    ("meclis_etkilesim", "g=mv&yil=mv2023&secim=ana&mod=kazanan",
     ["(() => { const g = document.querySelector('svg.meclis g.mp'); g.dispatchEvent(new PointerEvent('pointerenter', {pointerType: 'mouse'}));"
      " window.__ust = [document.querySelector('svg.meclis').classList.contains('odak'), g.classList.contains('aktif'), document.querySelector('svg.meclis text').textContent];"
      " g.dispatchEvent(new PointerEvent('pointerleave', {pointerType: 'mouse'})); window.__cik = document.querySelector('svg.meclis').classList.contains('odak'); })()",
      "document.querySelector('.meclis-lej button[data-p=\"1\"]').click()"],
     {"js": ["window.__ust[0] && window.__ust[1] && window.__ust[2] === '268'", "window.__cik === false",
             "MECLIS.sec === 'CHP' && document.querySelector('svg.meclis text').textContent === '169'",
             "document.querySelector('.meclis-lej button[data-p=\"1\"]').getAttribute('aria-pressed') === 'true'",
             "(document.querySelector('.meclis-lej button[data-p=\"1\"]').click(), MECLIS.sec === null && !document.querySelector('svg.meclis').classList.contains('odak'))",
             "!!document.querySelector('svg.meclis .m-cog')"]}),
    ("tarihselden_bugune", "g=mv&yil=mv1987&secim=ana&mod=kazanan", ["S.yil = 'mv2011'; hepsi()"],
     {"js": ["SURUM === null", "map.getLayoutProperty('il-fill', 'visibility') === 'visible'",
             "map.getLayoutProperty('it-fill', 'visibility') === 'none'"]}),
]


def bos_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--goruntu")
    ap.add_argument("--yalniz")
    ap.add_argument("--paralel", type=int, default=4, help="eşzamanlı tarayıcı süreci (1: sırayla)")
    ap.add_argument("--port", type=int, help="(iç) paralel çalıştırmada ortak sunucunun portu")
    a = ap.parse_args()
    secili = [s for s in SENARYOLAR if not a.yalniz or s[0] in a.yalniz.split(",")]
    port = a.port or bos_port()
    srv = None if a.port else subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "scripts/serve.py"), str(port), str(ROOT / "web")],
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    basarisiz = []
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        if a.paralel > 1 and len(secili) > 1:
            return paralel(a, secili, port)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="msedge", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            pg = b.new_page(viewport={"width": 1500, "height": 1000})
            hatalar, istek_hata = [], []
            pg.on("requestfailed", lambda r: istek_hata.append(f"{r.url[:70]} {r.failure}"))
            DURUM = """(() => ({ loaded: map.loaded(), stil: map.isStyleLoaded(), hareket: map.isMoving(), perde: !document.getElementById('loading').hidden,
              yuklenmeyen: Object.keys(map.getStyle().sources).filter(k => { try { return !map.isSourceLoaded(k); } catch (e) { return false; } }) }))()"""

            # "Hazır": stil + bizim kaynaklarımız (sınır karoları, tarihsel il sınırları, maske) yüklü, perde kapalı.
            # map.loaded() altlığın dış sunucudaki karolarını da bekler; o sunucu ara ara bağlantıyı reddedince test
            # 60 sn bekleyip düşüyordu (uzun çalıştırmalarda tek tük zaman aşımı). Bizim verimiz yalnız bu koşula bağlı.
            HAZIR = ("typeof map !== 'undefined' && map.isStyleLoaded() && ['t', 'iltarih', 'maske'].every(k => !map.getSource(k) || map.isSourceLoaded(k))"
                     " && document.getElementById('loading').hidden")

            def bekle(js):  # zaman aşımında haritanın durumunu ve başarısız istekleri de bildir (takılmanın nedeni görünsün)
                try:
                    pg.wait_for_function(js, timeout=60000)
                except Exception:
                    try:
                        d = pg.evaluate(DURUM)
                    except Exception as e2:
                        d = f"durum okunamadı: {e2}"
                    raise RuntimeError(f"bekleme aşıldı · {d} · başarısız istekler: {istek_hata[-4:]}")
            pg.on("pageerror", lambda e: hatalar.append(f"pageerror: {e}"))
            pg.on("console", lambda m: hatalar.append(f"console: {m.text}") if m.type == "error" else None)
            for ad, karma, eylemler, bek in secili:
                hatalar.clear(); istek_hata.clear()
                sorun = []
                try:
                    pg.goto("about:blank")
                    pg.set_viewport_size(dict(zip(("width", "height"), bek.get("boyut", (1500, 1000)))))  # "boyut": telefon senaryoları
                    pg.emulate_media(reduced_motion="reduce" if bek.get("azalt") else "no-preference")  # "azalt": hareket azaltma tercihi
                    pg.goto(f"http://127.0.0.1:{port}/turkiye.html#{karma}")
                    bekle(HAZIR)
                    for e in eylemler:
                        # harita parçaları ve görünen illerin verisi yerleşsin (yoksa boş sanılan noktaya sonra mahalle çizilir)
                        pg.wait_for_timeout(2500)
                        bekle(HAZIR + " && !map.isMoving()")
                        if isinstance(e, dict):  # {"tikla": JS → [x, y] sayfa koordinatı}: gerçek fare tıklaması
                            xy = pg.evaluate(e["tikla"])
                            if not xy:
                                raise RuntimeError("tıklanacak nokta bulunamadı")
                            pg.mouse.click(*xy)
                        else:
                            pg.evaluate(e)
                        pg.wait_for_timeout(1500)
                        bekle(HAZIR)
                    pg.wait_for_timeout(2500)
                    metin = pg.evaluate("""() => ({kart: document.getElementById('kart').innerText,
                        duzey: document.getElementById('duzey').innerText, legend: document.getElementById('legend').innerText})""")
                    for alan in ("kart", "duzey", "legend"):
                        for m in bek.get(alan, []):
                            if m not in metin[alan]:
                                sorun.append(f"{alan} içinde yok: {m!r}")
                    for ifade in bek.get("js", []):
                        if not pg.evaluate(f"() => {{ try {{ return !!({ifade}); }} catch (e) {{ return false; }} }}"):
                            sorun.append(f"koşul yanlış: {ifade}")
                    if a.goruntu:
                        Path(a.goruntu).mkdir(parents=True, exist_ok=True)
                        pg.screenshot(path=str(Path(a.goruntu) / f"{ad}.png"))
                except Exception as e:  # zaman aşımı vb.
                    sorun.append(f"çalışmadı: {type(e).__name__}: {str(e)[:200]}")
                sorun += hatalar
                print(("BAŞARILI " if not sorun else "HATA     ") + ad + ("" if not sorun else "\n           " + "\n           ".join(sorun)))
                if sorun:
                    basarisiz.append(ad)
            b.close()
    finally:
        if srv:
            srv.terminate()
    print(f"\n{len(secili) - len(basarisiz)}/{len(secili)} senaryo başarılı")
    sys.exit(1 if basarisiz else 0)


def paralel(a, secili, port):
    """Senaryoları N alt sürece böler (her biri kendi tarayıcısında, ortak sunucuya); sonuçları özgün sırayla yazar.
    Senaryolar birbirinden bağımsızdır (her biri adresle açılır, kullandığı yerel depoyu kendisi temizler)."""
    n = min(a.paralel, len(secili))
    gruplar = [[s[0] for s in secili[i::n]] for i in range(n)]
    surec = [subprocess.Popen([sys.executable, "-X", "utf8", __file__, "--paralel", "1", "--port", str(port), "--yalniz", ",".join(g)]
                              + (["--goruntu", a.goruntu] if a.goruntu else []),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace") for g in gruplar]
    cikti = [p.communicate()[0] for p in surec]
    sonuc = {}  # senaryo → satırlar
    for c in cikti:
        ad = None
        for l in c.splitlines():
            m = re.match(r"(BAŞARILI|HATA) +(\S+)", l)
            if m:
                ad = m.group(2)
                sonuc[ad] = [l]
            elif ad and l.startswith("   "):
                sonuc[ad].append(l)
    eksik = [s[0] for s in secili if s[0] not in sonuc]
    for s in secili:
        print("\n".join(sonuc.get(s[0], [f"HATA     {s[0]}", "           çalışmadı: alt süreç sonuç yazmadı"])))
    basarisiz = [ad for ad, l in sonuc.items() if l[0].startswith("HATA")] + eksik
    if eksik:
        print("\nalt süreç çıktıları (sonuç eksik):\n" + "\n".join(c[-1500:] for c in cikti))
    print(f"\n{len(secili) - len(basarisiz)}/{len(secili)} senaryo başarılı · {n} paralel süreç")
    sys.exit(1 if basarisiz else 0)


if __name__ == "__main__":
    main()
