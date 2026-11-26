// Seçim Atlası · 01-temel.js — sabitler (gruplar, renkler, sınır kaliteleri), durum S, veri yükleme, adres ↔ durum.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// Seçim Haritası — Türkiye geneli: yerel seçimler (2024 … 1999; 1999/2004 il → ilçe), milletvekili (2011–2023),
// cumhurbaşkanı (2014–2023), halkoylaması (2010, 2017); il → ilçe → mahalle.
// Sınırlar: data/national/turkiye.pmtiles (il / ilce / mahalle; feature id = plaka / YSK ilce_ID / muhtarlik_ID; 2024 sınırları)
// Sonuçlar: data/national/sonuc/{yil}/iller.json (açılış) · ilceler.json (gerektiğinde) · il{NN}.json (il açılınca)
// (scripts/build_national_results.py; 1999/2004: build_arsiv_results.py, YSK arşiv tabloları). Hiçbir değer tahmin edilmez.

// Parti adları veriden gelir (iller.json "partiler": YSK başlığında parti sütunu olan adlar); geri kalanı bağımsız aday
const PARTILER = new Set();
// Aynı partinin farklı kısa yazımları (YSK parti_ADI ile doğrulanmış, ör. BBP = BÜYÜK BİRLİK); farklı partiler birleştirilmez
const TAKMA = {};
// Renk partiyi izler, sırayı değil. 6 renk validate_palette.js --pairs all (açık tema) zorunlu kontrolleri geçer;
// CHP↔MHP deutan ΔE 6,9 uyarı bandında → parti adı her yerde metin olarak verilir (lejant, ipucu, panel, tablo).
// Mor: HADEP → DEHAP → DTP → BDP → HDP (2023: YEŞİL SOL PARTİ listesi) → DEM çizgisinin görsel geleneği (partiler birleştirilmez). 1999'daki DTP
// (Demokrat Türkiye Partisi) bu çizgide değildir; veride "DEMOKRAT TÜRKİYE (DTP)" adıyla ayrıdır.
const PARTI_RENK = { "AK PARTİ": "#eda100", "CHP": "#e34948", "DEM Parti": "#4a3aa7", "HDP": "#4a3aa7", "BDP": "#4a3aa7", "DTP": "#4a3aa7",
  "HADEP": "#4a3aa7", "DEHAP": "#4a3aa7", "YEŞİL SOL PARTİ": "#4a3aa7", "MHP": "#1baf7a",
  // 1999/2004'ün büyük partileri. 1999 ve 2004 kümeleri (7 renk) validate_palette.js'de normal görüş ve parlaklık
  // denetimlerini geçer; renk körlüğünde en kötü çift ΔE 6,9 (CHP↔MHP ile aynı uyarı bandı) → ad her yerde metinle.
  // FP koyu yeşil: Milli Görüş çizgisinin görsel geleneği (YRP ile aynı renk; partiler birleştirilmez). SAADET renksiz:
  // 2024'te YRP ile aynı haritada.
  "ANAP": "#5aa9e6", "ANAVATAN": "#5aa9e6", "DYP": "#8f2d56", "DSP": "#e377c2", "FP": "#008300",
  // 1950–1991 (TÜİK yayını): görsel çizgi gelenekleri, partiler birleştirilmez. Merkez sağ DP (1946) → AP → DYP bordo;
  // sosyal demokrat HP (1983) / SHP kırmızı; Milli Görüş MSP → RP koyu yeşil; ülkücü CKMP → MÇP → MHP yeşil.
  // Aynı seçimde iki parti aynı rengi almaz (her yılın kümesi 1999 doğrulanmış 7'li paletin alt kümesidir).
  "DEMOKRAT PARTİ (1946)": "#8f2d56", "AP": "#8f2d56", "HP": "#e34948", "SHP": "#e34948", "SODEP": "#e34948", "MSP": "#008300", "RP": "#008300",
  "CKMP": "#1baf7a", "MÇP": "#1baf7a",
  "YENİDEN REFAH": "#008300", "İYİ PARTİ": "#2a78d6" };
const DIGER = "#b4b2ab";
// Tema renkleri. Parti renkleri (PARTI_RENK) iki temada AYNIDIR: koyu bant (OKLCH L 0,48–0,67) içinde yeniden adımlanan
// parti renkleri birlikte görünen kümelerde normal görüşte ΔE < 15'e düştü (validate_palette.js, --pairs all), yani komşu
// iller ayırt edilemez hale geliyordu; aynı renkler ayrışmayı açık temadaki düzeyde tutar. Koyu zemine kontrastı düşük
// kalan iki renk (mor, bordo) için ikincil kodlama açık temadakiyle aynıdır: parti adı her yerde metin, birimler arası
// ayırıcı çizgi. Sıralı ve ıraksak ölçekler koyu tema için ayrı adımlanıp doğrulandı (--ordinal --mode dark).
const TEMA_RENK = {
  light: { veriYok: "#e9e7e2", digerSerit: "#e6e2da", ayirici: "#ffffff", ayiriciOp: 1, ilCizgi: "#2b2830", ilOp: 0.62, sel: "#16151a", maske: "#eef0f2", maskeOp: 0.7, kenar: "#2b2830",
    altlik: "https://tiles.openfreemap.org/styles/positron",
    rampa: ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#1c5cab", "#184f95", "#0d366b"],
    iraksak: ["#a3201f", "#e34948", "#f29b93", "#fbd5d1", "#f0efec", "#cde2fb", "#6da7ec", "#2a78d6", "#184f95"] },
  dark: { veriYok: "#3a3b42", digerSerit: "#4b4c53", ayirici: "#17181c", ayiriciOp: 0.7, ilCizgi: "#e9e7e2", ilOp: 0.5, sel: "#f5f4f0", maske: "#0d0e11", maskeOp: 0.62, kenar: "#e9e7e2",
    altlik: "https://tiles.openfreemap.org/styles/dark",
    rampa: ["#055bb5", "#236fcb", "#3983e1", "#4e98f8", "#71aeff", "#97c3fe", "#bbd8ff", "#dfecfe"],
    iraksak: ["#ffb0a9", "#ff716b", "#e64344", "#c21725", "#3a3b42", "#0966c7", "#3486e9", "#63a6fe", "#a3cafe"] },
};
const tema = () => document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
let VERI_YOK = TEMA_RENK[tema()].veriYok;
let RAMPA = TEMA_RENK[tema()].rampa;
// Iraksak (değişim): kırmızı = düşüş, gri = ±1 puan, mavi = artış; iki kolda eşit adım (dataviz: blue↔red + gri orta)
let IRAKSAK = TEMA_RENK[tema()].iraksak;
const DEGISIM_ESIK = [-15, -10, -5, -1, 1, 5, 10, 15];
const ORAN_ESIK = [0, 10, 20, 30, 40, 50, 60, 70];
const KATILIM_ESIK = [0, 60, 65, 70, 75, 80, 85, 90];
const MV_ESIK = [1, 3, 5, 7, 9, 11, 14, 17];  // ilin çıkardığı milletvekili sayısı
// Oylama grupları; anahtar = veri klasörü (sonuc/{anahtar}/). Yerel seçimlerde anahtar yıldır.
const GRUPLAR = {
  yerel: { ad: "Yerel seçim", anahtarlar: [2024, 2019, 2014, 2009, 2004, 1999, 1994, 1989, 1984, 1977, 1973, 1968, 1963] },
  mv: { ad: "Milletvekili", anahtarlar: ["mv2023", "mv2018", "mv2015k", "mv2015h", "mv2011", "mv2007", "mv2002", "mv1999", "mv1995", "mv1991", "mv1987", "mv1983", "mv1977", "mv1973", "mv1969", "mv1965", "mv1961", "mv1957", "mv1954", "mv1950", "mv1946", "mv1943", "mv1939", "mv1935", "mv1931", "mv1927", "mv1923"] },
  cb: { ad: "Cumhurbaşkanı", anahtarlar: ["cb2023b", "cb2023a", "cb2018", "cb2014"] },
  ref: { ad: "Halkoylaması", anahtarlar: ["ref2017", "ref2010"] },
};
const ETIKET = { mv2023: "2023", mv2018: "2018", mv2015k: "Kas. 2015", mv2015h: "Haz. 2015", mv2011: "2011",
  cb2023b: "2. tur 2023", cb2023a: "1. tur 2023", cb2018: "2018", cb2014: "2014", ref2017: "2017", ref2010: "2010" };
for (const y of [1946, 1943, 1939, 1935, 1931, 1927, 1923, 2007, 2002, 1999, 1995, 1991, 1987, 1983, 1977, 1973, 1969, 1965, 1961, 1957, 1954, 1950]) ETIKET["mv" + y] = String(y);  // 1950–2007: TÜİK yayını, il düzeyi
const YA = k => ETIKET[k] || String(k);
// Yıl listesinde dönem başlığı (veri düzeyine göre)
const DONEM = k => {
  const y = Number(String(k).replace(/\D/g, "").slice(0, 4));
  if (grupOf(k) === "yerel") return y >= 2009 ? "Mahalle düzeyi (2009–2024)" : y >= 1994 ? "İlçe düzeyi (1994–2004)" : y >= 1984 ? "İl düzeyi (1984–1989)" : "Yalnız Türkiye toplamı (1963–1977)";
  if (grupOf(k) !== "mv") return "";
  return y >= 2007 ? "Sandık düzeyi (2007–2023)" : y >= 1950 ? "İl düzeyi, oy (1950–2002)" : "Yalnız milletvekili sayısı (1923–1946)";
};
const grupOf = k => Object.keys(GRUPLAR).find(g => GRUPLAR[g].anahtarlar.includes(k));
const TUM = Object.values(GRUPLAR).flatMap(g => g.anahtarlar);
const anahtarOku = v => TUM.find(k => String(k) === String(v));
let YILLAR = GRUPLAR.yerel.anahtarlar;  // seçili grubun anahtarları
const genel = (y = S.yil) => !!OZ(y)?.genel;
const adaySecimi = (y = S.yil) => !!OZ(y)?.aday_secimi;
const SINIR_YILI = 2024;  // sınırlar 2024 muhtarlıklarına göre; diğer yıllar muhtarlık kimliğiyle bağlanır
// 1999/2004: YSK arşiv tabloları (il/ilçe/belediye); mahalle verisi yok → harita ilçede durur
const arsiv = y => !!OZ(y)?.arsiv;
const mahYok = () => karsiYillar().some(arsiv);
// 1950–2007 milletvekili: yalnız il düzeyi (ilçe ve mahalle yok)
const sadeceIl = y => !!OZ(y)?.sadece_il;
const ilYok = () => karsiYillar().some(sadeceIl);
// 1923–1946: il bazında oy yok, yalnız milletvekili (1923–1943 parti dağılımı da yok)
const oyYok = (y = S.yil) => !!OZ(y)?.oy_yok;
// 1963–1977 yerel: YSK arşivinde yalnız Türkiye toplamı (scripts/build_yerel_turkiye.py); harita boyanmaz. trYili veri
// yüklenmeden de bilinir (değişim ve sürgü listelerinden çıkarılır: il düzeyinde karşılaştırılacak bir şey yok)
const yalnizTr = (y = S.yil) => !!OZ(y)?.yalniz_turkiye;
const trYili = k => grupOf(k) === "yerel" && Number(k) < 1984;
const partiYok = (y = S.yil) => !!OZ(y)?.parti_yok;
const mvVar = () => karsiYillar().every(y => Object.values(OZ(y)?.iller || {})[0]?.ana_sonuc?.mv != null);
// Değişim modundaki yıl çifti (ESKI → YENI); kullanıcı seçer
let ESKI = 2019, YENI = 2024;
// Türkçe ekler, etiketin son sayısının okunuşuna göre: 2024'te, 2018'de, 2010'da, 2017'ye, Kas. 2015'ten …
const EK = { 1: ["de", "den", "e"], 2: ["de", "den", "ye"], 3: ["te", "ten", "e"], 4: ["te", "ten", "e"], 5: ["te", "ten", "e"],
  6: ["da", "dan", "ya"], 7: ["de", "den", "ye"], 8: ["de", "den", "e"], 9: ["da", "dan", "a"],
  10: ["da", "dan", "a"], 20: ["de", "den", "ye"], 0: ["de", "den", "e"] };
function ek(k, i) {
  const n = Number((YA(k).match(/(\d+)\D*$/) || [, "0"])[1]);
  const e = n % 10 ? EK[n % 10] : n % 100 === 10 ? EK[10] : n % 100 === 20 ? EK[20] : EK[0];
  return `${YA(k)}'${e[i]}`;
}
const yerde = k => ek(k, 0), yerden = k => ek(k, 1), yere = k => ek(k, 2);
const DATA = new URL("data/national/", location.href).href;
// Sınır karoları: yayında 25 MB üstü tek dosya ayrı depoda durur (scripts/build_yayin.py <meta name="karolar"> yazar)
const KAROLAR = document.querySelector('meta[name="karolar"]')?.content || DATA + "turkiye.pmtiles";
// Gösterim düzeyi zoom'a bağlı: ana yarışta il < 7 ≤ ilçe < 9 ≤ mahalle; belediye seçimlerinde ilçe < 9 ≤ mahalle
const Z_ILCE = 7, Z_MAH = 9;
const KALITE_AD = { osm_dogrulandi: "OpenStreetMap (TKGM ile uyumlu)", osm: "OpenStreetMap", tkgm_koy: "TKGM (köy)",
  tkgm: "TKGM (kadastro tabanlı)", tkgm_riskli: "TKGM — kadastro riski (kentte idari sınırdan farklı olabilir)" };
const NEDEN_AD = { eslesme_yok: "OSM/TKGM'de eşleşen sınır bulunamadı", tkgm_geometri_bos: "TKGM kaydının geometrisi boş",
  belirsiz: "aynı adla birden çok aday sınır", paylasimli: "sınır başka bir muhtarlıkla paylaşılıyor",
  "2024te_yok": "bu muhtarlık 2024'te yok (birleşmiş, kaldırılmış ya da adı değişmiş olabilir); sınırlar 2024'e göre",
  "2007_ad_eslesmedi": "2007 tutanağındaki köy/mahalle adı 2009 YSK muhtarlıklarıyla eşleşmedi (sonradan birleşmiş, bölünmüş ya da adı değişmiş olabilir)",
  cezaevi: "cezaevi sandığı" };
const CAKISMA_AD = { kapsayan: "başka bir mahalleyi tamamen kapsıyor (eski üst sınır olabilir)", kapsanan: "başka bir sınırın içinde kalıyor", kismi: "komşu sınırla kısmen örtüşüyor" };

const fmt = new Intl.NumberFormat("tr-TR");
const pct = (x, d = 1) => (x == null || isNaN(x) ? "–" : x.toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d }) + "%");
const puan = (x, d = 1) => {
  if (x == null || isNaN(x)) return "–";
  const r = Math.round(x * 10 ** d) / 10 ** d || 0;  // −0,04 → "0,0" (eksi sıfır gösterilmez)
  return (r > 0 ? "+" : "") + r.toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d });
};
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// Cumhurbaşkanı adayına, onu aday gösteren partinin rengi (oylamaya göre; ortak aday ayrı renk). Kaynak: YSK aday listesi
const ADAY_PARTI = {
  cb2023a: { "RECEP TAYYİP ERDOĞAN": "AK PARTİ", "KEMAL KILIÇDAROĞLU": "CHP" },
  cb2023b: { "RECEP TAYYİP ERDOĞAN": "AK PARTİ", "KEMAL KILIÇDAROĞLU": "CHP" },
  cb2018: { "RECEP TAYYİP ERDOĞAN": "AK PARTİ", "MUHARREM İNCE": "CHP", "MERAL AKŞENER": "İYİ PARTİ", "SELAHATTİN DEMİRTAŞ": "HDP" },
  cb2014: { "RECEP TAYYİP ERDOĞAN": "AK PARTİ", "SELAHATTİN DEMİRTAŞ": "HDP" },
};
// Halkoylaması seçenekleri ve ortak aday (2014: İhsanoğlu, CHP ve MHP'nin ortak adayı) parti rengi almaz; ayrı renk
const OZEL_RENK = { "EVET": "#1c5cab", "HAYIR": "#e17c2b", "EKMELEDDİN MEHMET İHSANOĞLU": "#0f9fb5" };
// Oylamanın zaman ekseni değeri (2015 Kasım ve 2023 2. tur aynı yılın sonrasına)
const seriX = k => { const s = String(k), y = Number(s.replace(/\D/g, "").slice(0, 4)); return y + (/k$/.test(s) ? 0.4 : /b$/.test(s) ? 0.15 : 0); };
// Kısa adı aynı olan farklı partiler (adaşlar) rengi yalnız asıl partinin yıllarında alır; dışında renksizdir ve
// grafikte ayrı çizgidir. SHP: 1983–1999 (2002'de aynı adla yeni parti; 2004'te CHP ile aynı haritada). AP: 1961–1980
// (2023–2024'teki AP başka parti). DYP: 1983–2007 (2007'de DP adını aldı; sonraki DYP yeni parti). ANAP: 1983–2009 (2009'da
// DP'ye katıldı; 2023–2024'teki ANAP yeni parti). DTP: 2005–2009 (1999'daki DTP Demokrat Türkiye Partisi'dir).
const RENK_DONEM = { SHP: [1983, 1999], AP: [1961, 1980], DYP: [1983, 2007], ANAP: [1983, 2009], DTP: [2005, 2009] };
const adas = (ad, y) => RENK_DONEM[ad] && (seriX(y) < RENK_DONEM[ad][0] || seriX(y) > RENK_DONEM[ad][1] + 0.99);
// Aynı haritada iki sosyal demokrat parti: kırmızı o yıl büyük olana; küçüğü renksiz (adı metinde)
// 1984 yerel: SODEP (%23) ve HP (%9) → HP renksiz · 1994 yerel: SHP (%14) ve CHP (%5) → CHP renksiz
const YIL_RENKSIZ = { HP: [1984], CHP: [1994] };
const partiRenk = (ad, y = S.yil) => adas(ad, y) || YIL_RENKSIZ[ad]?.includes(y) ? null : PARTI_RENK[ad];
const renkOf = ad => partiRenk(ad) || PARTI_RENK[ADAY_PARTI[S.yil]?.[ad] || ADAY_PARTI[YENI]?.[ad]] || OZEL_RENK[ad] || DIGER;
const renkli = ad => renkOf(ad) !== DIGER;
const binIdx = (v, esik) => { let i = 0; for (let k = 0; k < esik.length; k++) if (v >= esik[k]) i = k; return i; };
const baslik = s => s ? s.toLocaleLowerCase("tr-TR").replace(/(^|[\s\-'])(\p{L})/gu, (m, a, b) => a + b.toLocaleUpperCase("tr-TR")) : s;
const il2 = n => String(n).padStart(2, "0");

const S = { D: {}, grup: "yerel", yil: YENI, secim: "ana", mod: "kazanan", parti: null, olcek: "sabit", esik: ORAN_ESIK,
  sec: { il: null, ilce: null, m: null }, sirala: { k: "secmen", y: -1 } };
let map, hover = null;
// Sürgü: haritanın solunda başka bir seçim yılı (aynı grup, aynı yarış, aynı renk ölçeği). x: sürgünün yeri (0–1).
// partiYok: seçili parti soldaki yılda yer almıyor (o taraf nötr). Değişim görünümünde yok.
const SURGU = { aktif: false, yil: null, x: 0.5, partiYok: false };
let ANA_YIL = null;  // ikinci harita boyanırken S.yil geçici olarak soldaki yıldır; sağdaki (seçili) yıl burada

// ---------- veri (yıl başına: oz = iller.json, ilc = ilceler, il = {NN: il dosyası}) ----------
const D = (y = S.yil) => (S.D[y] ||= { oz: null, ilc: null, il: {}, bekle: {} });
const OZ = (y = S.yil) => D(y).oz;
const ILC = (y = S.yil) => D(y).ilc;
const ILD = (il, y = S.yil) => D(y).il[il];
// Sürgü açıkken iki yıl birden yüklenir; düzey (mahYok/ilYok) ikisinde de gösterilebilen en ayrıntılısıdır
const karsiYillar = () => S.mod === "degisim" ? [YENI, ESKI] : SURGU.aktif && SURGU.yil != null ? [ANA_YIL ?? S.yil, SURGU.yil] : [ANA_YIL ?? S.yil];
// Muhtarlığı içeren il dosyası (önce seçili yıl): yalnız bir yılda var olan birimler için
const mahDosya = (il, mid) => [S.yil, YENI, ESKI].map(y => ILD(il, y)).find(f => f?.muhtarlik[mid]);
// Geçici ağ hatası ya da sunucu hatasında (5xx) iki kez daha denenir (0,5 sn ve 1,5 sn sonra); kalıcı hata (404 vb.)
// hemen bildirilir. Önceden tek başarısız istek sayfayı "yükleniyor" perdesinde bırakıyordu.
async function getJSON(path) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(DATA + path);
      if (r.ok) return await r.json();
      if (r.status < 500 || i >= 2) throw Object.assign(new Error(`${path}: HTTP ${r.status}`), { kalici: true });
    } catch (e) {
      if (e.kalici || i >= 2) throw e;
    }
    await new Promise(r => setTimeout(r, i ? 1500 : 500));
  }
}
function hataGoster(e) {
  const el = document.getElementById("loading");
  el.hidden = false; el.textContent = `Veri yüklenemedi: ${e.message}`;
}
async function tek(y, anahtar, fn) {  // aynı dosyayı aynı anda iki kez istememek için
  const d = D(y);
  return (d.bekle[anahtar] ||= fn().catch(e => { delete d.bekle[anahtar]; hataGoster(e); throw e; }));
}
const ozYukle = y => tek(y, "oz", async () => { D(y).oz = await getJSON(`sonuc/${y}/iller.json`); D(y).oz.partiler.forEach(p => PARTILER.add(p)); Object.assign(TAKMA, D(y).oz.parti_takma || {}); return D(y).oz; });
// 1963–1977 (yalnız Türkiye toplamı): ilçe ve il dosyası yok; istenmez (seçili yer başka yıldan taşınınca, arama
// kutusu odaklanınca ya da adres ilçe içerince "sonuc/1973/ilceler.json: HTTP 404" perdesi çıkıyordu)
const ilcYukle = y => tek(y, "ilc", async () => {
  if ((await ozYukle(y)).yalniz_turkiye) return (D(y).ilc = {});
  return (D(y).ilc = (await getJSON(`sonuc/${y}/ilceler.json`)).ilceler);
});
const ilYukle = (il, y) => tek(y, "il" + il, async () => {
  if ((await ozYukle(y)).yalniz_turkiye) return (D(y).il[il] = null);
  return (D(y).il[il] = await getJSON(`sonuc/${y}/il${il2(il)}.json`));
});
// Gösterim için gerekli verinin hepsi (düzey, seçim, mod, yıllara göre)
async function gerekeniYukle() {
  const ys = karsiYillar(), d = duzey();
  const lazim = ys.map(ozYukle);
  if (d !== "il" || !ilDuzeyi() || S.sec.il) ys.forEach(y => lazim.push(ilcYukle(y)));
  if (S.sec.il) ys.forEach(y => lazim.push(ilYukle(S.sec.il, y)));
  await Promise.all(lazim);
}

// ---------- durum <-> URL ----------
function hashOku() { return Object.fromEntries(new URLSearchParams(location.hash.slice(1)).entries()); }
function hashYaz() {
  const p = new URLSearchParams({ yil: S.yil, secim: S.secim, mod: S.mod });
  if (S.grup !== "yerel") p.set("g", S.grup);
  if ((S.mod === "oran" || S.mod === "degisim") && S.parti) p.set("parti", S.parti);
  if (S.mod === "degisim") p.set("k", `${ESKI}~${YENI}`);
  if (S.olcek !== "sabit") p.set("olcek", S.olcek);
  if (SURGU.aktif && SURGU.yil != null) p.set("sg", SURGU.yil);
  if (ARALIK.bas != null && ARALIK.son != null) p.set("aralik", `${ARALIK.bas}~${ARALIK.son}`);
  if (IZLE.aktif) p.set("izle", "1");
  if (S.sec.il) p.set("il", S.sec.il);
  if (S.sec.ilce) p.set("ilce", S.sec.ilce);
  if (S.sec.m) p.set("m", S.sec.m);
  if (S.sec.belde && !S.sec.m) p.set("belde", S.sec.belde);
  if (KARS) p.set("k2", [KARS.il, KARS.ilce || "", KARS.m || "", KARS.belde || ""].join("."));
  const c = map.getCenter();
  p.set("v", `${map.getZoom().toFixed(2)}/${c.lat.toFixed(4)}/${c.lng.toFixed(4)}`);
  // Tarayıcı Geri: il/ilçe/mahalle seçimi yeni geçmiş adımıdır (Nilüfer → Geri → Bursa); harita kaydırma ve diğer
  // değişiklikler aynı adımı günceller (geçmiş şişmesin)
  const yer = [S.sec.il, S.sec.ilce, S.sec.m, S.sec.belde].join("|");
  if (GECMIS.yer !== null && yer !== GECMIS.yer && !GECMIS.geri) history.pushState(null, "", "#" + p.toString());
  else history.replaceState(null, "", "#" + p.toString());
  GECMIS.yer = yer;
}
const GECMIS = { yer: null, geri: false };
// Geri/İleri: aynı seçim görünümündeyse yalnız yer değişir; görünüm de farklıysa sayfa o adresle yeniden kurulur
window.addEventListener("popstate", async () => {
  const h = hashOku();
  const ayni = String(h.yil) === String(S.yil) && (h.g || "yerel") === S.grup && (h.secim || "ana") === S.secim && (h.mod || "kazanan") === S.mod;
  if (!ayni) return location.reload();
  GECMIS.geri = true;
  try {
    if (h.m && h.il) await secMah(h.il, h.m);
    else if (h.belde && h.il && h.ilce) await secBelde(h.il, h.ilce, h.belde, true);
    else if (h.ilce) await secIlce(h.ilce, true);
    else if (h.il) await secIl(h.il, true);
    else yukari("turkiye");
  } finally { GECMIS.geri = false; GECMIS.yer = [S.sec.il, S.sec.ilce, S.sec.m, S.sec.belde].join("|"); }
});
