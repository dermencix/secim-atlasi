// Seçim Atlası · 13-baslangic-izle.js — yeni kullanıcı için üç başlangıç, tam ekran izleme.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- yeni kullanıcı için üç başlangıç ----------
// Seçeneklerin altında küçük şerit; yalnız ilk ziyarette ve paylaşılmış bir bağlantıyla gelinmediğinde. Her düğme gerçek
// bir görünüm açar (tanıtım turu yok); ne olduğunu bağlam satırı söyler. Bir kez kullanılınca ya da kapatılınca bir daha
// gösterilmez (bu oturumda kapatılana kadar durur).
const BASLANGIC = "secim-baslangic";
function baslangicGoster() {
  const el = document.getElementById("baslangic");
  el.hidden = false; ustYukseklik();
}
function baslangicKapat() {
  document.getElementById("baslangic").hidden = true;
  try { localStorage.setItem(BASLANGIC, "1"); } catch {}
  ustYukseklik();
}
async function baslangicEylem(ne) {
  try { localStorage.setItem(BASLANGIC, "1"); } catch {}
  if (ne === "kapat") return baslangicKapat();
  if (ne === "ara") {
    const inp = document.getElementById("ara-il");
    inp.focus();
    return bildir("Bir il, ilçe, mahalle ya da aday adı yazın: ör. “Nilüfer”, “Kadıköy”, “Mansur Yavaş”");
  }
  durdur();
  if (ne === "surgu") {
    // il sonucu olan bir yıl ve değişim dışında bir görünüm gerekir; sürgü bir önceki seçimi solda açar
    if (trYili(S.yil)) S.yil = YILLAR[0];
    if (S.mod === "degisim") { S.mod = "kazanan"; S.yil = YENI; }
    SURGU.aktif = true; SURGU.x = 0.5;
    await hepsi(); hashYaz();
    return bildir(SURGU.aktif ? `Sürgüyü sürükleyin: solda ${YA(SURGU.yil)}, sağda ${YA(S.yil)}` : "Bu seçim türünde karşılaştırılacak ikinci seçim yok");
  }
  if (ne === "izle") return izleAc(true);
}
function baslangicKur(h) {
  document.getElementById("baslangic").addEventListener("click", e => { const b = e.target.closest("[data-bs]"); if (b) baslangicEylem(b.dataset.bs); });
  let gordu = false;
  try { gordu = localStorage.getItem(BASLANGIC) === "1"; } catch {}
  if (!gordu && !Object.keys(h).length) baslangicGoster();
}

// ---------- "Zaman içinde izle": tam ekran ----------
// Panel, başlık ve tablo gizlenir; harita ekranı kaplar. Altyazı bağlam satırı, büyük yıl hep görünür, zaman şeridi altta.
// Kamera sabit (oynatma kamerayı oynatmaz); hareket azaltma tercihi oynatmadaki gibi. Esc / Kapat ile çıkılır.
// Tarayıcı izin verirse gerçek tam ekran (izin yoksa ya da adresle gelindiyse sayfa içi tam ekran). Adres: izle=1.
const IZLE = { aktif: false, tamEkran: false };
async function izleAc(oynatsin) {
  if (IZLE.aktif) return;
  IZLE.aktif = true;
  document.body.classList.add("izle");
  if (S.mod === "degisim") { S.mod = OYNAT.mod && OYNAT.mod !== "degisim" ? OYNAT.mod : "kazanan"; await hepsi(); }
  if (oynatsin && document.documentElement.requestFullscreen && !document.fullscreenElement)
    IZLE.tamEkran = await document.documentElement.requestFullscreen().then(() => true, () => false);
  requestAnimationFrame(() => {
    map.resize(); HARITA2.m?.resize(); zamanCizgisi(); yilBuyuk(); duzeyNot();
    // yer seçili değilse Türkiye ekrana sığdırılır (telefonda dikey ekranda taşıyordu); seçiliyse kamera olduğu gibi
    if (!S.sec.il) map.fitBounds([[25.6, 35.8], [44.8, 42.1]], { padding: { top: 90, bottom: 120, left: 16, right: 16 }, animate: false });
  });
  hashYaz();
  document.querySelector("#zaman .oynat")?.focus({ preventScroll: true });
  if (oynatsin && !OYNAT.aktif) oynat();
}
function izleKapat() {
  if (!IZLE.aktif) return;
  IZLE.aktif = false;
  document.body.classList.remove("izle");
  durdur();
  if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {});
  IZLE.tamEkran = false;
  requestAnimationFrame(() => { map.resize(); HARITA2.m?.resize(); zamanCizgisi(); yilBuyuk(); });
  hashYaz();
  document.querySelector("#zaman .izle-ac")?.focus({ preventScroll: true });
}
function izleKur() {
  document.getElementById("izleKapat").onclick = izleKapat;
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && IZLE.aktif && IZLE.tamEkran) izleKapat(); });
  document.addEventListener("keydown", e => {
    if (!IZLE.aktif || e.target.closest?.("input, select, textarea")) return;
    if (e.key === "Escape") { izleKapat(); e.preventDefault(); }
    else if (e.key === " " && !e.target.closest?.("button")) { OYNAT.aktif ? durdur() : oynat(); e.preventDefault(); }
    else if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && !e.target.closest?.("#zaman, .surgu-tutamac")) { yilAdim(e.key === "ArrowRight" ? 1 : -1); e.preventDefault(); }
  });
}
// önceki / sonraki yıl: oynatmayı durdurur, tek adım atar; özet ve büyük yıl birkaç saniye görünür
let adimZ;
async function yilAdim(yon) {
  durdur();
  const ys = sirali(), i = ys.indexOf(S.yil), j = i + yon;
  if (i < 0 || j < 0 || j >= ys.length) return;
  const onceki = S.yil;
  S.yil = ys[j];
  await hepsi();
  OYNAT.ozet = OYNAT.sonOzet = yilOzeti(onceki, S.yil); OYNAT.adim = true; yilBuyuk();
  clearTimeout(adimZ); adimZ = setTimeout(() => { OYNAT.adim = false; OYNAT.ozet = ""; yilBuyuk(); }, 5000);
}
function durdur() {
  if (!OYNAT.aktif) return;
  OYNAT.aktif = false;
  zamanCizgisi(); yilBuyuk();
}
