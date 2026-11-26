// Seçim Atlası · 02-hesap.js — birimler (il/ilçe/mahalle sonucu) ve hesaplama (değer, renk, eşik).
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- birimler ----------
// "ana": BB illerinde BB başkanlığı, diğerlerinde İGM · "4": il genel meclisi (yapılan illerde) · "2"/"3": belediye
// 1984/1989 yerel (yalnız il tablosu): belediye yarışları da il düzeyinde, ildeki bütün belediyelerin oy toplamı
const ilDuzeyi = () => S.secim === "ana" || S.secim === "4" || sadeceIl(S.yil);
const belToplam = (y = S.yil) => sadeceIl(y) && (S.secim === "2" || S.secim === "3");
const belediye = () => S.secim === "2" || S.secim === "3";
// İl dosyasında o seçimin birim anahtarı: İGM, BB olmayan illerde "ana" altında, BB ilinde (2009) "4" altında
function birimKey(il, y = S.yil) {
  if (S.secim !== "4") return S.secim;
  const f = ILD(il, y);
  return f?.birimler["4"] ? "4" : f?.ana === 4 ? "ana" : null;
}
const turAdi = (il, y = S.yil) => OZ(y)?.tur_ad[S.secim === "ana" ? OZ(y)?.iller[il]?.ana : S.secim === "4" ? 4 : S.secim];
const ilUnit = (il, y = S.yil) => {
  const i = OZ(y)?.iller[il];
  if (!i) return null;
  if (S.secim === "ana") return i.ana_sonuc;
  if (S.secim === "4") return i.ana === 4 ? i.ana_sonuc : (i.igm_sonuc || null);
  if (sadeceIl(y)) return i["s" + S.secim] || null;  // 1984/1989: belediye oylarının il toplamı
  return null;
};
const ilceUnit = (id, y = S.yil) => {
  const e = ILC(y)?.[id];
  if (!e) return null;
  const dolu = u => u && (u.secmen || u.oylar?.length) ? u : null;
  if (S.secim === "ana") return dolu(e.ana_sonuc);
  if (S.secim === "4") return OZ(y)?.iller[e.il]?.ana === 4 ? dolu(e.ana_sonuc) : dolu(e["4"]);
  return dolu(e[S.secim]);
};
const mahUnit = (il, mid, y = S.yil) => { const k = birimKey(il, y); return k ? ILD(il, y)?.birimler[k]?.[mid] || null : null; };
const UNIT = { il: ilUnit, ilce: ilceUnit, mahalle: (key, y) => { const [il, mid] = key; return mahUnit(il, mid, y); } };

// Büyükşehir ilinde ana yarış (BB başkanlığı) sonucu yok ama İGM sonucu var: o yıl büyükşehir sınırı dışında
// (2012'deki 6360 sayılı yasaya kadar büyükşehir alanı ilin tamamı değildi; ör. 2009 Bursa/Orhangazi)
function bbDisi(tip, key, il, y = S.yil) {
  if (S.secim !== "ana" || OZ(y)?.iller[il]?.ana !== 6) return false;
  if (tip === "mahalle") return !!ILD(il, y)?.birimler?.["4"]?.[key[1]];
  if (tip === "ilce") return !!ILC(y)?.[key]?.["4"];
  return false;
}
const BB_DISI = y => `${yerde(y)} burada büyükşehir başkanlığı seçimi yapılmadı (o yıl büyükşehir sınırı dışındaydı). İl genel meclisi sonucu için Seçim → İl genel meclisi.`;

// ---------- hesaplama ----------
const oyOf = (u, ad) => { const adlar = [ad, ...(TAKMA[ad] || [])]; return u.oylar.filter(o => adlar.includes(o[0])).reduce((s, o) => s + o[1], 0); };
// Oy payı. 1950–1957 birimlerinde oylar aday başına ortalama olduğundan pay yayının yüzdesidir (u.oran)
const pay = (u, ad, oy) => u?.oran ? (u.oran[ad] ?? null) : (u?.gecerli ? 100 * oy / u.gecerli : null);
const oranOf = (u, ad) => u?.oran ? [ad, ...(TAKMA[ad] || [])].reduce((s, a) => s + (u.oran[a] || 0), 0) : u?.gecerli ? 100 * oyOf(u, ad) / u.gecerli : null;
// İki oran arasındaki fark, ekranda yazan (bir ondalığa yuvarlanmış) oranlardan: özet, tablo ve ipucu aynı sayıyı gösterir
const farkPuan = (a, b) => (Math.round(a * 10) - Math.round(b * 10)) / 10;
let PARTI_YOK = false;  // seçili parti bu seçimde (değişimde iki yılda birden) yer almıyor
function deger(u, uEski) {
  if (!u) return null;
  if (!u.oylar?.length) return u.mv != null ? { kazanan: null, mv: u.mv } : null;
  const kaz = u.oylar[0], ikinci = u.oylar[1];
  const d = { kazanan: kaz[0], kazOran: pay(u, kaz[0], kaz[1]), fark: ikinci ? farkPuan(pay(u, kaz[0], kaz[1]), pay(u, ikinci[0], ikinci[1])) : 100,
    katilim: u.secmen && u.oy_kullanan != null ? 100 * u.oy_kullanan / u.secmen : null, partiOran: S.parti && !PARTI_YOK ? oranOf(u, S.parti) : null, mv: u.mv ?? null };
  if (S.mod === "degisim") d.degisim = uEski?.oylar?.length && !u.sandalye_verisi && !uEski.sandalye_verisi ? d.partiOran - oranOf(uEski, S.parti) : null;
  return d;
}
// Parti o yıl bu birimin yarışında aday/liste göstermiş mi? Üst birime (il / ilçe / belde belediyesi) bakılır:
// tek bir mahallede sıfır oy "aday yoktu" sayılmaz. (ör. 2019'da ittifak nedeniyle aday çıkarılmayan yerler)
function partiVar(tip, key, y) {
  let ust;
  if (tip === "il") ust = ilUnit(key, y);
  else if (tip === "ilce") ust = ilceUnit(key, y);
  else {
    const [il, mid] = key, f = ILD(il, y), m = f?.muhtarlik[mid];
    if (!m) return false;
    const c = ILC(y)?.[m.ilce_id];
    if (ilDuzeyi()) ust = ilceUnit(m.ilce_id, y);
    else if (m.belde_id) ust = (f.beldeler?.[m.ilce_id] || []).find(b => b.belde_id === m.belde_id)?.[S.secim];
    else ust = c?.[S.secim];
  }
  return !!ust && oyOf(ust, S.parti) > 0;
}
// Değişim modunda ana birim 2024, karşılaştırma 2019; diğer modlarda seçili yıl
function degerOf(tip, key) {
  if (S.mod === "degisim") {
    const d = deger(UNIT[tip](key, YENI), UNIT[tip](key, ESKI));
    if (d && S.secim === "ana") {
      // Ana yarış: bir yılda BB başkanlığı, diğerinde il genel meclisi olan illerde karşılaştırma yapılmaz
      const il = tip === "il" ? key : tip === "ilce" ? (ILC(YENI)?.[key]?.il) : key[0];
      const a = OZ(YENI)?.iller[il]?.ana, b = OZ(ESKI)?.iller[il]?.ana;
      if (a && b && a !== b) { d.degisim = null; d.turFarkli = `${YA(ESKI)}: ${OZ().tur_ad[b]}, ${YA(YENI)}: ${OZ().tur_ad[a]}`; return d; }
    }
    if (d && d.degisim != null && !(partiVar(tip, key, YENI) && partiVar(tip, key, ESKI))) {
      d.degisim = null; d.adayYok = partiVar(tip, key, YENI) ? ESKI : YENI;
    }
    return d;
  }
  return deger(UNIT[tip](key, S.yil));
}
function renk(d) {
  if (!d) return null;
  if (S.mod === "kazanan") return d.kazanan ? renkOf(d.kazanan) : null;
  if (S.mod === "mvsay") return d.mv == null ? null : RAMPA[binIdx(d.mv, S.esik)];
  if (S.mod === "degisim") return d.degisim == null ? null : IRAKSAK[DEGISIM_ESIK.filter(t => d.degisim >= t).length];
  // değer yoksa (parti o seçimde yok, katılım bilinmiyor) boyanmaz: en düşük dilimin rengi "0" gibi okunuyordu
  const v = S.mod === "oran" ? d.partiOran : d.katilim;
  return v == null ? null : RAMPA[binIdx(v, S.esik)];
}
function adayAlt(a) {
  if (!a) return "";
  if (a.aday && !a.bagimsiz) return baslik(a.aday);
  if (a.liste_basi && !a.bagimsiz) return `Liste başı: ${baslik(a.liste_basi)} · ${a.liste_sayisi} asıl aday`;
  return "";
}
const etiket = (ad, a) => ad.startsWith("Adı YSK") || ad.startsWith("Bağımsız")  || ad.endsWith("(yalnız ittifak)") || adaySecimi() ? ad : (a?.bagimsiz || !PARTILER.has(ad)) ? `${ad} (bağımsız)` : ad;
// Aday bilgisi: il dosyası (çevre anahtarı ik ile); il düzeyi BB adayları iller.json'da
function adayInfo(ad, ik, il, y = S.yil) {
  if (ik === "*" && S.secim === "ana") return OZ(y)?.iller[il]?.ana_sonuc?.adaylar?.[ad] || null;
  return ILD(il, y)?.adaylar[birimKey(il, y)]?.[ik]?.[ad] || null;
}

function duzey() {
  const z = map.getZoom();
  if (ilYok()) return "il";
  if (z >= Z_MAH && !mahYok()) return "mahalle";
  if (ilDuzeyi() && z < Z_ILCE) return "il";
  return "ilce";
}
function gorunenAnahtarlar() {
  const d = duzey();
  if (d === "il") return Object.keys(OZ()?.iller || {}).map(k => ["il", k]);
  if (d === "ilce") return Object.keys(ILC(S.mod === "degisim" ? YENI : S.yil) || {}).map(k => ["ilce", k]);
  const y = S.mod === "degisim" ? YENI : S.yil;
  return Object.entries(D(y).il).flatMap(([il, f]) => Object.keys(f.birimler[birimKey(il, y)] || {})
    .filter(k => !k.endsWith("_cezaevi")).map(k => ["mahalle", [il, k]]));
}
function esikHesapla() {
  if (S.mod === "kazanan") return;
  const sabit = S.mod === "oran" ? ORAN_ESIK : S.mod === "katilim" ? KATILIM_ESIK : S.mod === "mvsay" ? MV_ESIK : DEGISIM_ESIK;
  if (S.olcek === "sabit") return (S.esik = sabit);
  const v = gorunenAnahtarlar().map(([t, k]) => degerOf(t, k)).filter(Boolean)
    .map(d => S.mod === "oran" ? d.partiOran : S.mod === "katilim" ? d.katilim : S.mod === "mvsay" ? d.mv : d.degisim).filter(x => x != null);
  if (!v.length) return (S.esik = sabit);
  if (S.mod === "degisim") {  // simetrik: en büyük mutlak değişime göre
    const m = Math.max(...v.map(Math.abs)) || 1;
    return (S.esik = [-0.75, -0.5, -0.25, -0.05, 0.05, 0.25, 0.5, 0.75].map(f => Math.round(f * m * 10) / 10));
  }
  const lo = Math.floor(Math.min(...v)), hi = Math.ceil(Math.max(...v)), adim = Math.max((hi - lo) / 8, 0.1);
  return (S.esik = RAMPA.map((_, i) => Math.round((lo + i * adim) * 10) / 10));
}
function renkEsikli(d) {  // değişimde alan içi eşikler S.esik'te
  if (S.mod === "degisim" && d?.degisim != null) return IRAKSAK[S.esik.filter(t => d.degisim >= t).length];
  return renk(d);
}
