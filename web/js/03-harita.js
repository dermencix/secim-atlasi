// Seçim Atlası · 03-harita.js — harita, katmanlar, boyama, sürgünün ikinci haritası, harita olayları.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- harita ----------
// Tarihsel il sınırları (scripts/build_il_tarih.py → sinir_tarih/il_{sürüm}.json): yalnız il düzeyi yıllarda, o yılın
// il düzeni bugünkünden farklıysa (1946–1999). 2024 ilçeleri o yılın illerine göre birleştirilmiştir; ilçe sınırlarının
// kendi değişiklikleri kapsanmaz. Etkinken il boyama/seçim durumları "iltarih" kaynağındadır.
let SURUM = null;
const ilSurum = () => OZ()?.il_surum || null;
const FS = (layer, id) => layer === "il" && SURUM ? { source: "iltarih", id: Number(id) } : { source: "t", sourceLayer: layer, id: Number(id) };
function ilSinirlari() {
  const s = ilSurum();
  if (s === SURUM) return;
  if (hover?.layer === "il") hover = null;
  map.removeFeatureState(SURUM ? { source: "iltarih" } : { source: "t", sourceLayer: "il" });
  BOYALI.il = new Set();
  SURUM = s;
  if (s) map.getSource("iltarih").setData(DATA + `sinir_tarih/il_${s}.json`);
  for (const l of ["it-fill", "it-line", "it-vurgu", "it-sel"]) map.setLayoutProperty(l, "visibility", s ? "visible" : "none");
  for (const l of ["il-fill", "il-line", "il-vurgu", "il-sel"]) map.setLayoutProperty(l, "visibility", s ? "none" : "visible");
  if (S.sec.il) map.setFeatureState(FS("il", S.sec.il), { sel: true });
}
function katmanZoom() {
  const ana = ilDuzeyi(), yok = mahYok(), il = ilYok();
  map.setLayerZoomRange("il-fill", 0, il ? 24 : ana ? Z_ILCE : 0);
  map.setLayerZoomRange("it-fill", 0, il ? 24 : ana ? Z_ILCE : 0);
  map.setLayerZoomRange("ilce-fill", ana ? Z_ILCE : 0, yok ? 24 : Z_MAH);
  map.setLayoutProperty("ilce-fill", "visibility", il ? "none" : "visible");  // yalnız il yılları: ilçe dolgusu yok
  map.setLayoutProperty("ilce-hit", "visibility", il || yok ? "none" : "visible");
  for (const l of ["m-fill", "m-edge", "m-vurgu", "m-sel"]) map.setLayoutProperty(l, "visibility", yok ? "none" : "visible");
}
// Boyanan birimler hatırlanır: yıl değişince yeni yılda olmayanların (ör. 1961'de il olmayan Kırıkkale) eski rengi silinir.
// Mahallede de: yeni yılın dosyasında olmayan ya da yeni yılın il dosyası henüz yüklenmemiş mahalle nötre döner
// (önceden önceki yılın rengini taşıyordu: Ankara'da 2024 → 2009 geçişinde görünen 363 mahalleden 22'si 2024 renginde kalıyordu)
const yeniBoyali = () => ({ il: new Set(), ilce: new Set(), mahalle: new Set() });
const BOYALI = yeniBoyali();
function boyaKatman(layer, ids, fn) {
  const yeni = new Set(ids.map(String));
  for (const id of BOYALI[layer]) if (!yeni.has(id)) map.setFeatureState(FS(layer, id), { renk: null, renk0: null });
  for (const id of yeni) map.setFeatureState(FS(layer, id), { renk: fn(id) });
  BOYALI[layer] = yeni;
}
function boyaIl() { boyaKatman("il", Object.keys(OZ()?.iller || {}), il => renkEsikli(degerOf("il", il))); }
function boyaIlce() {
  const ilc = ILC(S.mod === "degisim" ? YENI : S.yil);
  boyaKatman("ilce", Object.keys(ilc || {}), id => renkEsikli(degerOf("ilce", id)));
}
function boyaMahIl(il) {
  const f = ILD(il, S.mod === "degisim" ? YENI : S.yil) || ILD(il, YENI) || ILD(il, ESKI);
  if (!f) return;
  for (const mid of Object.keys(f.muhtarlik)) {
    if (mid.endsWith("_cezaevi")) continue;
    BOYALI.mahalle.add(mid);
    map.setFeatureState(FS("mahalle", mid), { renk: renkEsikli(degerOf("mahalle", [il, mid])) });
  }
}
function boya() {
  esikHesapla();
  boyaHepsi();
  boya2();
}
function boyaHepsi() {
  boyaIl(); boyaIlce();
  const iller = new Set(karsiYillar().flatMap(y => Object.keys(D(y).il)));
  const eski = BOYALI.mahalle;
  BOYALI.mahalle = new Set();
  iller.forEach(boyaMahIl);
  for (const id of eski) if (!BOYALI.mahalle.has(id)) map.setFeatureState(FS("mahalle", id), { renk: null, renk0: null });
}
// ---------- değişen birim vurgusu ----------
// Kazanan görünümünde yıl değişince, ekrandaki katmanda birinci partisi önceki gösterilen yıla göre değişen birimlerin
// sınırı ince ve koyu çizilir; ~1,1 sn sonra 0,8 sn'de soluklaşır (hareket azaltmada solmaz, sonraki yıla kadar kalır).
// İl düzeyinde sayı yıl özetiyle aynı hesaptan (kazananDegisen); ana yarışta türü değişen iller (BB ↔ İGM) sayılmaz.
const VURGU = { katman: null, ids: [], tur: null, z: null, sayi: 0 };
const VURGU_KATMAN = { il: ["il-vurgu", "it-vurgu"], ilce: ["ilce-vurgu"], mahalle: ["m-vurgu"] };
const anaAyni = (il, a, b) => S.secim !== "ana" || genel(b) || !OZ(a)?.iller[il] || !OZ(b)?.iller[il] || OZ(a).iller[il].ana === OZ(b).iller[il].ana;
function kazananDegisen(onceki, simdi, tur) {
  const ayri = (ua, ub) => { const a = deger(ua)?.kazanan, b = deger(ub)?.kazanan; return a && b && a !== b; };
  if (tur === "il") return Object.keys(OZ(simdi)?.iller || {}).filter(il => OZ(onceki)?.iller[il] && anaAyni(il, onceki, simdi) && ayri(ilUnit(il, onceki), ilUnit(il, simdi)));
  if (tur === "ilce") return Object.keys(ILC(simdi) || {}).filter(id => anaAyni(ILC(simdi)[id].il, onceki, simdi) && ayri(ilceUnit(id, onceki), ilceUnit(id, simdi)));
  const out = [];
  for (const [il, f] of Object.entries(D(simdi).il)) {
    if (!f || !ILD(il, onceki) || !anaAyni(il, onceki, simdi)) continue;
    for (const mid of Object.keys(f.muhtarlik)) if (!mid.endsWith("_cezaevi") && ayri(mahUnit(il, mid, onceki), mahUnit(il, mid, simdi))) out.push(mid);
  }
  return out;
}
function vurguTemizle() {
  clearTimeout(VURGU.z);
  for (const id of VURGU.ids) map.setFeatureState(FS(VURGU.tur, id), { degisti: false });
  for (const l of VURGU.katman || []) map.setPaintProperty(l, "line-opacity", 0);
  Object.assign(VURGU, { katman: null, ids: [], tur: null, sayi: 0 });
}
function vurgula(onceki) {
  vurguTemizle();
  if (onceki == null || onceki === S.yil || S.mod !== "kazanan" || yalnizTr() || yalnizTr(onceki)) return;
  const tur = { il: "il", ilce: "ilce", mahalle: "mahalle" }[duzey()];
  const ids = kazananDegisen(onceki, S.yil, tur);
  Object.assign(VURGU, { tur, ids, katman: VURGU_KATMAN[tur], sayi: ids.length });
  if (!ids.length) return;
  for (const id of ids) map.setFeatureState(FS(tur, id), { degisti: true });
  for (const l of VURGU.katman) { map.setPaintProperty(l, "line-opacity-transition", { duration: 0, delay: 0 }); map.setPaintProperty(l, "line-opacity", 0.95); }
  if (AZ_HAREKET.matches) return;  // hareket azaltma: solma yok
  VURGU.z = setTimeout(() => {
    for (const l of VURGU.katman || []) { map.setPaintProperty(l, "line-opacity-transition", { duration: 800, delay: 0 }); map.setPaintProperty(l, "line-opacity", 0); }
  }, 1100);
}
// ---------- yıl değişiminde renk geçişi ----------
// Yıl değişirken görünen katmanın her biriminin rengi "renk0"a kopyalanır, yeni renkler yazılır ve katmanın rengi
// renk0 → renk arasında Lab uzayında karıştırılır; karışım oranı (t) kare kare güncellenir (birim başına güncelleme yok).
// Oy oranı ve katılım: doğrudan (aynı ton ailesi). Kazanan: nötr gri üzerinden — ara renk başka bir parti kazanmış
// izlenimi vermesin. Hareket azaltma tercihinde, değişim görünümünde, ilk çizimde ve çok birimde (bütçe) geçiş yok.
const GECIS = { sure: 320, sinir: 6000, iz: null, sayac: 0, son: null };
const gecisKatmanlari = () => { const d = duzey(); return d === "il" ? (SURUM ? ["it-fill"] : ["il-fill"]) : d === "ilce" ? ["ilce-fill"] : ["m-fill"]; };
const duzFill = () => ["coalesce", ["feature-state", "renk"], VERI_YOK];
function gecisBitir() {
  if (!GECIS.iz) return;
  cancelAnimationFrame(GECIS.iz.raf);
  for (const l of GECIS.iz.katman) map.setPaintProperty(l, "fill-color", duzFill());
  GECIS.iz = null;
}
// boya()'dan hemen önce çağrılır; geçiş yapılacaksa önceki renkleri saklar ve geçişi başlatacak işlevi döndürür
function gecisHazirla(yilDegisti) {
  gecisBitir();
  if (!yilDegisti || AZ_HAREKET.matches || S.mod === "degisim" || !HEPSI.ilkKare) return null;
  const katman = gecisKatmanlari(), tur = katman[0] === "m-fill" ? "mahalle" : katman[0] === "ilce-fill" ? "ilce" : "il";
  const ids = [...BOYALI[tur]];
  if (!ids.length || ids.length > GECIS.sinir) return null;
  const t0 = performance.now();
  for (const id of ids) { const f = FS(tur, id); map.setFeatureState(f, { renk0: map.getFeatureState(f).renk ?? null }); }
  const notr = S.mod === "kazanan";
  return () => {
    const eski = ["coalesce", ["feature-state", "renk0"], VERI_YOK], yeni = duzFill();
    const ifade = t => notr ? ["interpolate-lab", ["linear"], t, 0, eski, 0.5, VERI_YOK, 1, yeni] : ["interpolate-lab", ["linear"], t, 0, eski, 1, yeni];
    const bas = performance.now(), iz = GECIS.iz = { katman, raf: 0, kare: 0, enUzun: 0, onceki: bas };
    const adim = an => {
      if (GECIS.iz !== iz) return;
      iz.kare++; iz.enUzun = Math.max(iz.enUzun, an - iz.onceki); iz.onceki = an;
      const x = Math.min(1, (an - bas) / GECIS.sure), t = x < 0.5 ? 2 * x * x : 1 - (-2 * x + 2) ** 2 / 2;  // yumuşak başla/bitir
      if (x >= 1) {
        GECIS.son = { ms: Math.round(an - bas), kare: iz.kare, enUzunKare: Math.round(iz.enUzun), birim: ids.length, katman: katman.join(","), hazirlikMs: Math.round(bas - t0) };
        GECIS.sayac++; gecisBitir(); return;
      }
      for (const l of katman) map.setPaintProperty(l, "fill-color", ifade(t));
      iz.raf = requestAnimationFrame(adim);
    };
    for (const l of katman) map.setPaintProperty(l, "fill-color", ifade(0));
    iz.raf = requestAnimationFrame(adim);
  };
}
// ---------- sürgü: ikinci harita ----------
// Haritanın üstünde, sürgünün soluna kırpılmış ikinci bir MapLibre haritası; kamera ana haritayı izler, fare ve dokunma
// ana haritaya gider. Boyama ana haritanın koduyla yapılır: genel değişkenler (map, S.yil, il sınırı sürümü, boyanan
// birimler, parti yokluğu) bir anlığına ikinci haritanınkilerle değiştirilir. Eşikler (S.esik) ana haritadan gelir:
// iki taraf aynı renk ölçeğinde. Soldaki yılda sonucu olmayan ya da sınırı eşleşmeyen birim boyanmaz (gri).
const HARITA2 = { m: null, hazir: false, surum: null, boyali: yeniBoyali(), yil: null };
function ikinciyle(fn) {
  const k = { map, yil: S.yil, surum: SURUM, py: PARTI_YOK, boyali: { ...BOYALI }, hover, ana: ANA_YIL };
  ANA_YIL = S.yil; map = HARITA2.m; S.yil = SURGU.yil; SURUM = HARITA2.surum; PARTI_YOK = SURGU.partiYok;
  Object.assign(BOYALI, HARITA2.boyali); hover = null;
  try { return fn(); } finally {
    HARITA2.surum = SURUM; HARITA2.boyali = { ...BOYALI };
    map = k.map; S.yil = k.yil; SURUM = k.surum; PARTI_YOK = k.py; Object.assign(BOYALI, k.boyali); hover = k.hover; ANA_YIL = k.ana;
  }
}
// İpucu: fare sürgünün solundaysa metin soldaki yılın verisinden (harita aynı, yalnız yıl ve parti yokluğu değişir)
function solYil(e, fn) {
  if (!SURGU.aktif || !HARITA2.hazir || e.point.x >= SURGU.x * map.getContainer().clientWidth) return fn();
  const k = [S.yil, PARTI_YOK, ANA_YIL];
  ANA_YIL = S.yil; S.yil = SURGU.yil; PARTI_YOK = SURGU.partiYok;
  try { return fn(); } finally { [S.yil, PARTI_YOK, ANA_YIL] = k; }
}
function boya2() {
  if (!SURGU.aktif || !HARITA2.hazir) return;
  if (HARITA2.yil !== SURGU.yil) {  // soldaki yıl değişti: önceki yılın boyaları silinir
    for (const sl of ["il", "ilce", "mahalle"]) HARITA2.m.removeFeatureState({ source: "t", sourceLayer: sl });
    HARITA2.m.removeFeatureState({ source: "iltarih" });
    HARITA2.boyali = yeniBoyali(); HARITA2.yil = SURGU.yil;
  }
  ikinciyle(() => { katmanZoom(); ilSinirlari(); boyaHepsi(); });
}
function harita2Ac() {
  if (HARITA2.m) return;
  const el = document.getElementById("map2");
  el.hidden = false;
  const m2 = HARITA2.m = new maplibregl.Map({ container: el, style: TEMA_RENK[tema()].altlik, interactive: false, attributionControl: false,
    center: map.getCenter(), zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch(), minZoom: 3 });
  m2.once("style.load", () => {  // "load" ilk tam çizimi bekler; katmanlar stil gelince eklenebilir
    if (HARITA2.m !== m2) return;
    ikinciyle(() => { katmanlariEkle(); katmanRenkleri(); });
    HARITA2.hazir = true;
    boya2();
    for (const [l, id] of [["il", S.sec.il], ["ilce", S.sec.ilce], ["mahalle", S.sec.m], ...(S.sec.beldeMah || []).map(k => ["mahalle", k])])
      if (id) map.setFeatureState(FS(l, id), { sel: true });
  });
}
function harita2Kapat() {
  HARITA2.m?.remove();
  Object.assign(HARITA2, { m: null, hazir: false, surum: null, boyali: yeniBoyali(), yil: null });
  document.getElementById("map2").hidden = true;
}
// Soldaki yıl: geçerli değilse (grup değişti, sağdaki yılla aynı) sağdaki yılın bir öncekisi (yoksa sonrakisi)
function surguDuzelt() {
  if (!SURGU.aktif) return;
  if (S.mod === "degisim" || YILLAR.length < 2 || trYili(S.yil)) { SURGU.aktif = false; return; }
  if (!YILLAR.includes(SURGU.yil) || SURGU.yil === S.yil || trYili(SURGU.yil)) {
    const ys = sirali().filter(k => !trYili(k)), i = ys.indexOf(S.yil);
    SURGU.yil = ys[i - 1] ?? ys[i + 1];
  }
}
function surguYer(x) {
  SURGU.x = Math.min(1, Math.max(0, x));
  const p = `${(SURGU.x * 100).toFixed(2)}%`;
  document.querySelector(".mapwrap").style.setProperty("--sx", p);
  const t = document.getElementById("surguTut");
  t.setAttribute("aria-valuenow", Math.round(SURGU.x * 100));
  t.setAttribute("aria-valuetext", `Solda ${YA(SURGU.yil)}, sağda ${YA(S.yil)}; sürgü %${Math.round(SURGU.x * 100)}`);
  const sol = document.getElementById("surguSol"), sag = document.getElementById("surguSag");
  sol.classList.toggle("dar", SURGU.x < 0.12); sag.classList.toggle("dar", SURGU.x > 0.88);
}
function surguArayuz() {
  const ac = document.getElementById("surguAc"), sel = document.getElementById("surguYil");
  const olur = S.mod !== "degisim" && YILLAR.length > 1 && !trYili(S.yil);
  ac.disabled = !olur; ac.setAttribute("aria-pressed", SURGU.aktif);
  ac.title = olur ? "İki seçimi aynı haritada, sürgüyle karşılaştır (aynı yarış ve renk ölçeği)"
    : S.mod === "degisim" ? "Değişim görünümünde iki seçim zaten karşılaştırılıyor; sürgü için başka bir gösterim seç"
    : trYili(S.yil) ? "Bu yıl için yalnız Türkiye toplamı var; haritada karşılaştırılacak il sonucu yok" : "Bu seçim türünde tek seçim var";
  sel.hidden = !SURGU.aktif;
  document.getElementById("surgu").hidden = !SURGU.aktif;
  if (!SURGU.aktif) { harita2Kapat(); return; }
  sel.innerHTML = sirali().reverse().filter(k => k !== S.yil && !trYili(k))
    .map(k => `<option value="${k}"${k === SURGU.yil ? " selected" : ""}>Solda ${YA(k)}</option>`).join("");
  const sol = document.getElementById("surguSol"), sag = document.getElementById("surguSag");
  sol.innerHTML = `<span aria-hidden="true">‹</span> ${YA(SURGU.yil)}`; sol.title = `Haritanın tamamında ${YA(SURGU.yil)} (yeniden dokununca ortaya)`;
  sag.innerHTML = `${YA(S.yil)} <span aria-hidden="true">›</span>`; sag.title = `Haritanın tamamında ${YA(S.yil)} (yeniden dokununca ortaya)`;
  harita2Ac();
  surguYer(SURGU.x);
}
function surguKur() {
  const tut = document.getElementById("surguTut"), cz = document.getElementById("surguCizgi");
  const konum = cx => { const r = map.getContainer().getBoundingClientRect(); surguYer((cx - r.left) / r.width); };
  for (const el of [tut, cz]) el.addEventListener("pointerdown", e => {
    e.preventDefault(); el.setPointerCapture(e.pointerId); tut.focus({ preventScroll: true });
    const mv = ev => konum(ev.clientX);
    const bit = () => { el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", bit); el.removeEventListener("pointercancel", bit); };
    el.addEventListener("pointermove", mv); el.addEventListener("pointerup", bit); el.addEventListener("pointercancel", bit);
  });
  tut.addEventListener("keydown", e => {
    const d = { ArrowLeft: -0.05, ArrowRight: 0.05, ArrowDown: -0.05, ArrowUp: 0.05, PageDown: -0.25, PageUp: 0.25, Home: -1, End: 1 }[e.key];
    if (d == null) return;
    e.preventDefault(); surguYer(SURGU.x + d);
  });
  // telefonda büyük dokunma alanlı geçiş: yıl etiketine dokununca o yıl bütün haritada, yeniden dokununca ortada
  document.getElementById("surguSol").onclick = () => surguYer(SURGU.x > 0.97 ? 0.5 : 1);
  document.getElementById("surguSag").onclick = () => surguYer(SURGU.x < 0.03 ? 0.5 : 0);
  document.getElementById("surguAc").onclick = () => {
    SURGU.aktif = !SURGU.aktif;
    if (SURGU.aktif) SURGU.x = 0.5;
    hepsi().then(hashYaz);
  };
  document.getElementById("surguYil").onchange = e => { SURGU.yil = anahtarOku(e.target.value); hepsi().then(hashYaz); };
}
// Mahalle zoom'unda ekrandaki illerin sonuçlarını yükle
// Mahalle yakınlığında ekrandaki iller (en çok 8); mahalle verisi olmayan yıllarda (arşiv) boş
function gorunenIller() {
  if (map.getZoom() < Z_MAH - 0.5 || mahYok()) return [];
  // il katmanı yüksek zoom karolarında yok (doğrudan z11 bağlantısında il bulunamıyordu): mahalle özelliklerindeki il de sayılır
  return [...new Set([...map.queryRenderedFeatures({ layers: ["il-hit"] }).map(f => f.id),
    ...map.queryRenderedFeatures({ layers: ["m-fill"] }).map(f => f.properties.il)].filter(Boolean))].slice(0, 8);
}
// Yıl değişiminde boyamadan önce: görünen illerin bu yıl(lar)daki dosyaları (yoksa yeni yıl ilan edilir ama mahalleler
// veri gelene kadar gri kalırdı)
async function gorunenIlleriHazir() {
  const ys = karsiYillar().filter(y => !yalnizTr(y));
  await Promise.all(gorunenIller().flatMap(il => ys.filter(y => !ILD(il, y)).map(y => ilYukle(il, y))));
}
async function gorunenIlleriYukle(tekrar) {
  if (map.getZoom() < Z_MAH - 0.5 || mahYok()) return;
  const ids = gorunenIller();
  // Bağlantı doğrudan mahalle yakınlığında açılınca karolar henüz çizilmemiş olur (il bulunamaz, harita boş kalıyordu):
  // harita oturunca bir kez daha dene
  if (!ids.length && !tekrar) return map.once("idle", () => gorunenIlleriYukle(true));
  const ys = karsiYillar();
  const yeni = ids.filter(il => ys.some(y => !ILD(il, y)));
  if (!yeni.length) return;
  yuklemeBasla("Mahalleler");  // harita kaydırılınca: perde değil, küçük gösterge (eski kare görünür kalır)
  await Promise.all(yeni.flatMap(il => ys.map(y => ilYukle(il, y)))).catch(() => {});
  yuklemeBitti();
  if (HEPSI.bekliyor) return;  // yıl değişimi sürüyor: boyamayı o yapar (yarım yeni yıl boyanmasın)
  if (S.olcek === "goreli") boya(); else { yeni.forEach(boyaMahIl); if (SURGU.aktif && HARITA2.hazir) ikinciyle(() => yeni.forEach(boyaMahIl)); }
  lejant(); tablo();
}

// Bizim katmanlar altlığın bütün dolgu/çizgi katmanlarının üstüne, yalnız sondaki yazı katmanlarının altına girer
// (koyu altlıkta bazı yazı katmanları yollardan önce gelir; ilk yazı katmanına göre yerleşince yollar dolguyu örter)
function yaziBasi(layers) {
  let i = layers.length;
  while (i > 0 && layers[i - 1].type === "symbol") i--;
  return i;
}
// Altlık: yer adları Türkçe (yoksa Latin); "Latin + yerel yazı" çift satırları kaldırılır
function turkceAdlar() {
  const koyu = tema() === "dark";
  for (const l of map.getStyle().layers) {
    const tf = l.type === "symbol" && map.getLayoutProperty(l.id, "text-field");
    if (!tf || !JSON.stringify(tf).includes("name")) continue;
    map.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", "name:tr"], ["get", "name:latin"], ["get", "name"]]);
    if (koyu) {  // koyu altlığın gri yazıları renkli dolguların üstünde okunmuyor: açık yazı, koyu hale
      map.setPaintProperty(l.id, "text-color", "#f1f0ec");
      map.setPaintProperty(l.id, "text-halo-color", "rgba(10, 11, 14, .8)");
      map.setPaintProperty(l.id, "text-halo-width", 1.3);
    }
  }
}
const BIZIM_KATMAN = ["il-hit", "ilce-hit", "il-fill", "it-fill", "ilce-fill", "m-fill", "m-edge", "ilce-line", "il-line", "it-line", "m-vurgu", "ilce-vurgu", "il-vurgu", "it-vurgu", "m-sel", "ilce-sel", "il-sel", "it-sel", "maske", "maske-kenar"];
// Tema renklerini bizim katmanlara uygula (veri yok dolgusu, ayırıcılar, il/seçim çizgileri, maske)
function katmanRenkleri() {
  const R = TEMA_RENK[tema()];
  const fill = ["coalesce", ["feature-state", "renk"], R.veriYok];
  for (const l of ["il-fill", "it-fill", "ilce-fill", "m-fill"]) map.setPaintProperty(l, "fill-color", fill);
  map.setPaintProperty("m-edge", "line-color", R.ayirici);
  map.setPaintProperty("m-edge", "line-opacity", 0.85 * R.ayiriciOp);
  map.setPaintProperty("ilce-line", "line-color", R.ayirici);
  map.setPaintProperty("ilce-line", "line-opacity", ["interpolate", ["linear"], ["zoom"], 5, 0.45 * R.ayiriciOp, 9, 0.8 * R.ayiriciOp]);
  for (const l of ["il-line", "it-line"]) { map.setPaintProperty(l, "line-color", R.ilCizgi); map.setPaintProperty(l, "line-opacity", R.ilOp); }
  for (const l of ["m-sel", "ilce-sel", "il-sel", "it-sel", "m-vurgu", "ilce-vurgu", "il-vurgu", "it-vurgu"]) map.setPaintProperty(l, "line-color", R.sel);
  map.setPaintProperty("maske", "fill-color", R.maske);
  map.setPaintProperty("maske", "fill-opacity", R.maskeOp);
  map.setPaintProperty("maske-kenar", "line-color", R.kenar);
}
// Tema değişimi: renk kümeleri, altlık stili (bizim kaynak ve katmanlar korunur), yeniden boyama
let altlikURL = null;
function temaUygula() {
  const R = TEMA_RENK[tema()];
  VERI_YOK = R.veriYok; RAMPA = R.rampa; IRAKSAK = R.iraksak;
  if (!map) return;
  if (HARITA2.m) { harita2Kapat(); if (SURGU.aktif) harita2Ac(); }
  const bitir = () => { turkceAdlar(); katmanRenkleri(); boya(); lejant(); paneller();
    if (S.sec.il) map.setFeatureState(FS("il", S.sec.il), { sel: true });
    if (S.sec.ilce) map.setFeatureState(FS("ilce", S.sec.ilce), { sel: true });
    if (S.sec.m) map.setFeatureState(FS("mahalle", S.sec.m), { sel: true }); };
  if (altlikURL === R.altlik) return bitir();
  altlikURL = R.altlik;
  map.setStyle(R.altlik, { transformStyle: (once, yeni) => {
    if (!once) return yeni;
    const ilk = yaziBasi(yeni.layers);
    const bizim = once.layers.filter(l => BIZIM_KATMAN.includes(l.id));
    const alt = bizim.filter(l => !l.id.startsWith("maske")), ust = bizim.filter(l => l.id.startsWith("maske"));
    const layers = [...yeni.layers.slice(0, ilk), ...alt, ...yeni.layers.slice(ilk), ...ust];
    const sources = { ...yeni.sources };
    for (const k of ["t", "iltarih", "maske"]) if (once.sources[k]) sources[k] = once.sources[k];
    return { ...yeni, sources, layers };
  } });
  // fark üzerinden güncellemede "style.load" gelmez; stil oturunca uygula
  map.once("idle", bitir);
}
