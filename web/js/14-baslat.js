// Seçim Atlası · 14-baslat.js — hepsi() (bütün görünümü yeniden kur) ve açılış.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
const MOD = { istenen: null, zorla: null };  // istenen: kullanıcının (ya da bir eylemin) seçtiği; zorla: yıl kısıtıyla geçilen
// Tek kare: yeni yılın verisi (iller, ilçeler, seçili ilin ve ekrandaki illerin dosyaları) gelmeden hiçbir şey çizilmez;
// o sırada eski kare ekranda kalır, 0,3 sn'den uzun sürerse zaman şeridinin üstünde küçük "… yükleniyor" yazar (tam ekran
// perde yalnız ilk açılışta). Sonra harita, kart, bağlam satırı, büyük yıl ve zaman şeridi birlikte değişir.
// nesil: üst üste hızlı değişimde eski istek yenisinin üstüne çizmez.
const HEPSI = { nesil: 0, bekliyor: false, ilkKare: false, cizilenYil: null };
const YUKLEME = { sayac: 0, z: null };
function yuklemeBasla(ne) {
  YUKLEME.sayac++;
  clearTimeout(YUKLEME.z);
  YUKLEME.z = setTimeout(() => { const e = document.getElementById("yuklemeIpucu"); e.textContent = `${ne} yükleniyor…`; e.hidden = false; }, 300);
}
function yuklemeBitti() {
  if (--YUKLEME.sayac > 0) return;
  YUKLEME.sayac = 0; clearTimeout(YUKLEME.z);
  document.getElementById("yuklemeIpucu").hidden = true;
}
async function hepsi() {
  const nesil = ++HEPSI.nesil;
  // Değişimde kartlar/boyama "seçili yıl" verisine de bakar; karşılaştırmanın yeni yılı seçili yıl olur
  if (S.mod === "degisim") S.yil = YENI;
  surguDuzelt();
  HEPSI.bekliyor = true;
  if (HEPSI.ilkKare) yuklemeBasla(baslikYil()); else document.getElementById("loading").hidden = false;
  try {
    await Promise.all(karsiYillar().map(ozYukle)).catch(() => {});
    // Seçilen gösterim saklanır; bir yılın kısıtı yüzünden değişmişse kısıt kalkınca ona dönülür (1923–1946'dan sonra
    // harita "Milletvekili" görünümünde, mavi kalıyordu)
    if (S.mod !== MOD.zorla) MOD.istenen = S.mod;
    else if (MOD.istenen) S.mod = MOD.istenen;
    // Oy olmayan yıllarda (1923–1946) oy temelli görünümler yok; tek parti yıllarında kazanan da yok
    if (oyYok() && ["oran", "katilim", "degisim"].includes(S.mod)) S.mod = "kazanan";
    if (partiYok() && S.mod === "kazanan") S.mod = "mvsay";
    if (S.mod === "mvsay" && !mvVar()) S.mod = "kazanan";
    MOD.zorla = S.mod !== MOD.istenen ? S.mod : null;
    await gerekeniYukle().catch(() => {});
    await gorunenIlleriHazir().catch(() => {});
  } finally {
    if (HEPSI.ilkKare) yuklemeBitti();
    if (nesil === HEPSI.nesil) HEPSI.bekliyor = false;
  }
  if (nesil !== HEPSI.nesil) return;  // bu arada yeni bir değişim istendi: çizimi o yapar
  document.getElementById("loading").hidden = true;
  HEPSI.ilkKare = true;
  kontroller(); surguArayuz(); katmanZoom(); ilSinirlari();
  const gecis = gecisHazirla(HEPSI.cizilenYil !== null && HEPSI.cizilenYil !== S.yil);
  boya(); gecis?.();
  vurgula(HEPSI.cizilenYil);
  HEPSI.cizilenYil = S.yil;
  lejant(); duzeyNot(); paneller();
  zamanCizgisi(); yilBuyuk();
  gorunenIlleriYukle();
}

(async function init() {
  const h = hashOku();
  if (GRUPLAR[h.g]) S.grup = h.g;
  const hy = anahtarOku(h.yil);
  if (hy !== undefined && grupOf(hy) === S.grup) S.yil = hy; else if (S.grup !== "yerel") S.yil = GRUPLAR[S.grup].anahtarlar[0];
  YILLAR = GRUPLAR[S.grup].anahtarlar;
  if (S.grup !== "yerel") { [YENI, ESKI] = [YILLAR[0], YILLAR[1] ?? YILLAR[0]]; S.secim = "ana"; }
  if (h.k) {  // eski adresler 2019-2024, yeniler 2019~2024
    const [a, b] = h.k.split(/[~-]/).map(anahtarOku);
    if (a !== undefined && b !== undefined && YILLAR.includes(a) && YILLAR.includes(b) && YILLAR.indexOf(a) > YILLAR.indexOf(b)) { ESKI = a; YENI = b; }
  }
  if (YILLAR.length < 2 && h.mod === "degisim") h.mod = "kazanan";
  document.getElementById("grupSec").innerHTML = Object.entries(GRUPLAR).map(([k, g]) => `<option value="${k}">${esc(g.ad)}</option>`).join("");
  yilDugmeleri();
  for (const [k, v] of Object.entries({ secim: ["ana", "4", "2", "3"], mod: ["kazanan", "oran", "katilim", "degisim", "mvsay"], olcek: ["sabit", "goreli"] }))
    if (v.includes(h[k])) S[k] = h[k];
  if (S.grup !== "yerel") S.secim = "ana";
  if (h.parti) S.parti = h.parti;
  const sg = anahtarOku(h.sg);
  if (sg !== undefined && YILLAR.includes(sg) && S.mod !== "degisim") { SURGU.aktif = true; SURGU.yil = sg; surguDuzelt(); }
  await Promise.all(karsiYillar().map(ozYukle));
  await haritaKur(h.v);
  document.getElementById("loading").hidden = true;
  document.getElementById("secimSec").onchange = e => { durdur(); S.secim = e.target.value; hepsi(); };
  document.getElementById("grupSec").onchange = e => {
    durdur();
    S.grup = e.target.value; yilDugmeleri();
    ARALIK.bas = ARALIK.son = null;  // aralık seçim türüne özgü
    S.yil = YILLAR[0]; [YENI, ESKI] = [YILLAR[0], YILLAR[1] ?? YILLAR[0]];
    if (S.grup !== "yerel") S.secim = "ana";
    if (S.mod === "degisim" && YILLAR.length < 2) S.mod = "kazanan";
    S.parti = null; selTemizle(); S.sec = { il: S.sec.il, ilce: null, m: null };
    hepsi();
  };
  const cmp = () => {
    let a = anahtarOku(document.getElementById("cmpA").value), b = anahtarOku(document.getElementById("cmpB").value);
    if (a === b) return kontroller();
    if (YILLAR.indexOf(a) < YILLAR.indexOf(b)) [a, b] = [b, a];  // her zaman eski → yeni (liste yeniden eskiye)
    ESKI = a; YENI = b; hepsi();
  };
  document.getElementById("cmpA").onchange = cmp; document.getElementById("cmpB").onchange = cmp;
  document.querySelectorAll("#modSec button").forEach(b => b.onclick = () => {
    S.mod = b.dataset.mod; if (S.mod === "degisim") durdur(); else OYNAT.mod = S.mod; hepsi(); });
  document.querySelectorAll("#olcekSec button").forEach(b => b.onclick = () => { S.olcek = b.dataset.o; hepsi(); });
  document.getElementById("partiSec").onchange = e => { S.parti = OYNAT.parti = e.target.value; hepsi(); };
  // zaman çizgisi: ← → ile önceki/sonraki yıl
  document.getElementById("zaman").addEventListener("keydown", e => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight" || S.mod === "degisim") return;
    const ys = sirali(), i = ys.indexOf(S.yil) + (e.key === "ArrowRight" ? 1 : -1);
    if (i < 0 || i >= ys.length) return;
    e.preventDefault(); durdur(); S.yil = ys[i];
    hepsi().then(() => document.querySelector(`#zaman .nokta[data-y="${ys[i]}"]`)?.focus());
  });
  window.addEventListener("resize", () => { zamanCizgisi(); altSonucCiz(); });
  matchMedia("(max-width: 600px)").addEventListener("change", tablo);
  document.getElementById("temaSec").onclick = () => {
    const yeni = tema() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = yeni;
    try { localStorage.setItem("secim-tema", yeni); } catch (e) {}
    temaUygula();
  };
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (!document.documentElement.dataset.theme) temaUygula(); });
  document.getElementById("ara").oninput = tablo;
  document.getElementById("csvIndir").onclick = csvIndir;
  document.getElementById("veriIndir").onclick = indirAc;
  document.getElementById("indirKapat").onclick = () => document.getElementById("indirDlg").close();
  document.getElementById("indirDlg").addEventListener("click", e => { if (e.target.id === "indirDlg") e.target.close(); });  // arka plana tıklayınca
  aramaKur();
  surguKur();
  cevrimdisiKur();
  baglamKur();
  izleKur();
  aralikKur();
  if (h.aralik) { const [x, y] = h.aralik.split("~").map(anahtarOku); if (x !== undefined && y !== undefined && YILLAR.includes(x) && YILLAR.includes(y)) { ARALIK.bas = x; ARALIK.son = y; } }
  baslangicKur(h);
  document.getElementById("filtreAc").onclick = () => seceneklerAc(!document.querySelector(".controls").classList.contains("acik"));
  // Telefonda kart haritanın altında: kart görünmüyorken altta sonuç çubuğu, dokununca karta
  const kartEl = document.getElementById("kart"), alt = document.getElementById("altSonuc");
  let kartGorunur = true;
  // kartın yalnız kenarı görünüyorsa (üst 120 px ekranda değil) sonuç hâlâ görünmüyor sayılır
  new IntersectionObserver(es => { kartGorunur = es[0].isIntersecting; altSonucCiz(); }, { rootMargin: "0px 0px -120px 0px" }).observe(kartEl);
  window.altSonucGorunur = () => !kartGorunur;
  alt.onclick = () => kaydir(kartEl);
  // Görünümü paylaş: adres zaten seçim, yıl, yer ve harita konumunu taşır (hashYaz); görünür bir eylem + bildirim
  document.getElementById("paylas").onclick = async () => {
    hashYaz();
    let tamam = false;
    try { await navigator.clipboard.writeText(location.href); tamam = true; } catch (e) {}
    bildir(tamam ? "Bağlantı kopyalandı" : "Kopyalanamadı; adres çubuğundaki bağlantıyı paylaşabilirsin");
  };
  document.getElementById("tablo").addEventListener("click", e => {
    const th = e.target.closest("th"), td = e.target.closest("td.sel");
    if (th) { const k = th.dataset.k; S.sirala = { k, y: S.sirala.k === k ? -S.sirala.y : (["ad", "ust", "kazanan", "kazAday"].includes(k) ? 1 : -1) }; tablo(); }
    if (td) {
      const { tip, id } = td.dataset;
      if (tip === "il") secIl(id, true);
      else if (tip === "ilce") secIlce(id, true);
      else { const m = (ILD(S.sec.il) || ILD(S.sec.il, YENI))?.muhtarlik[id]; secMah(S.sec.il, id); if (m?.bbox) map.fitBounds(m.bbox, { padding: 80, maxZoom: 14 }); }
      window.scrollTo({ top: 0, behavior: AZ_HAREKET.matches ? "auto" : "smooth" });
    }
  });
  if (h.il && !OZ()?.iller[h.il]) { delete h.il; delete h.ilce; delete h.m; }
  if (h.k2) { const [a, b, c, d] = h.k2.split("."); if (OZ()?.iller[a]) KARS = { il: Number(a), ilce: b ? Number(b) : null, m: c || null, belde: d ? Number(d) : null }; }
  if (h.ilce && !(await ilcYukle(S.mod === "degisim" ? YENI : S.yil).then(() => ILC(S.mod === "degisim" ? YENI : S.yil)?.[h.ilce]).catch(() => null))) { delete h.ilce; delete h.m; }
  if (h.il) S.sec.il = Number(h.il);
  await hepsi();
  if (h.m && h.il) await secMah(h.il, h.m);
  else if (h.belde && h.ilce) { await secIlce(h.ilce, false); await secBelde(S.sec.il, h.ilce, h.belde, !h.v); }
  else if (h.ilce) await secIlce(h.ilce, !h.v);
  else if (h.il) await secIl(h.il, !h.v);
  if (h.izle === "1") izleAc(false);  // bağlantıyla gelince: görünüm açılır, oynatma kullanıcıyla başlar (tam ekran izin ister)
})();
