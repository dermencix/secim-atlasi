// Seçim Atlası — çevrimdışı kullanım (service worker).
// · Sayfa (HTML): önce ağ, yoksa önbellek — yeni yayın hemen gelir, bağlantı yokken son kopya açılır.
// · Uygulama dosyaları (js/*.js, turkiye.css ?v=, MapLibre/pmtiles, yazı tipi): önce önbellek (sürümlü adresler değişmez).
// · Sonuç verisi (data/national/**): önbellekten hemen, arkada güncellenir (stale-while-revalidate).
// · Sınır karoları (PMTiles, Range istekleri): önbellekte "adres#bayt aralığı" anahtarıyla 200 olarak saklanır,
//   206 olarak döner; önce önbellek. "Bu ili çevrimdışı kaydet" aynı yoldan doldurur.
// · Altlık (OpenFreeMap): gezilen karolar saklanır, toplu indirilmez; stil yoksa ve ağ yoksa düz zemin stili döner.
// Gezinirken dolan karo/altlık önbellekleri sınırlıdır (en eski kayıtlar silinir); kaydedilen iller sınırsız.
const SURUM = "v3";
const KABUK = `kabuk-${SURUM}`, VERI = "veri", KARO = "karo-gezinme", KARO_KAYIT = "karo-kayit", ALTLIK = "altlik";
const SINIR = { [KARO]: 4000, [ALTLIK]: 3000 };

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith("kabuk-") && k !== KABUK) await caches.delete(k);
  await self.clients.claim();
})()));

const DUZ_STIL = { version: 8, name: "çevrimdışı", sources: {}, layers: [{ id: "zemin", type: "background", paint: { "background-color": "#e9edf1" } }] };

async function kirp(ad) {  // gezinme önbelleği sınırı: en eski kayıtlar silinir
  const c = await caches.open(ad), k = await c.keys();
  for (let i = 0; i < k.length - SINIR[ad]; i++) await c.delete(k[i]);
}
async function onceAg(req) {
  const c = await caches.open(KABUK);
  try { const r = await fetch(req); if (r.ok) c.put(req, r.clone()); return r; }
  catch (e) { return (await c.match(req, { ignoreSearch: true })) || (await c.match("./")) || Response.error(); }
}
async function onceOnbellek(req, ad) {
  const c = await caches.open(ad), m = await c.match(req);
  if (m) return m;
  const r = await fetch(req);
  if (r.ok || r.type === "opaque") c.put(req, r.clone());
  return r;
}
async function guncelle(req, ad, olay) {
  const c = await caches.open(ad), m = await c.match(req);
  const ag = fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; });
  if (m) { olay.waitUntil(ag.catch(() => {})); return m; }
  return ag;
}
// Range istekleri: Cache API 206 saklamaz; gövde 200 olarak, aralık başlıklarıyla saklanır
async function aralik(req, olay) {
  // anahtar: aralık sorgu parametresinde (Cache API "#…" kısmını yok sayar: bütün aralıklar tek kayda düşüyordu)
  const rng = req.headers.get("range"), anahtar = `${req.url}${req.url.includes("?") ? "&" : "?"}__aralik=${encodeURIComponent(rng)}`;
  for (const ad of [KARO_KAYIT, KARO]) {
    const m = await (await caches.open(ad)).match(anahtar);
    if (m) return new Response(m.body, { status: 206, statusText: "Partial Content", headers: m.headers });
  }
  const r = await fetch(req);
  if (r.status === 206) {
    const kayit = await kayitModu(req.url);
    const c = await caches.open(kayit ? KARO_KAYIT : KARO);
    const b = await r.clone().arrayBuffer();
    await c.put(anahtar, new Response(b, { status: 200, headers: r.headers }));
    if (!kayit) olay.waitUntil(kirp(KARO));
  }
  return r;
}
// Kaydetme sırasında gelen aralık istekleri kalıcı önbelleğe gider (sayfa mesajla açar/kapatır)
let KAYIT = 0;
const kayitModu = async () => KAYIT > 0;
self.addEventListener("message", e => {
  if (e.data === "kayit-basla") KAYIT++;
  if (e.data === "kayit-bitti") KAYIT = Math.max(0, KAYIT - 1);
  if (e.data?.tip === "onbellege") e.waitUntil(onbellege(e.data.urls || []));
});
// Hangi önbellek (fetch ile aynı yönlendirme); null: saklanmaz
function hangi(url) {
  if (url.origin === location.origin) {
    if (url.pathname.includes("/data/national/")) return /\.(parquet|csv\.gz|pmtiles)$/.test(url.pathname) ? null : VERI;
    return KABUK;
  }
  if (/unpkg\.com|fonts\.(googleapis|gstatic)\.com/.test(url.host)) return KABUK;
  if (/openfreemap\.org/.test(url.host)) return ALTLIK;
  return null;
}
// İlk ziyarette sayfa, service worker devreye girmeden yüklenir: o ana kadar yüklenen kaynaklar (sayfanın bildirdiği)
// sonradan önbelleğe alınır; yoksa bağlantısız ilk yeniden açılışta sayfa, betikler ve altlık stili bulunamıyordu
async function onbellege(urls) {
  for (const u of urls) {
    let url;
    try { url = new URL(u); } catch { continue; }
    const ad = hangi(url);
    if (!ad) continue;
    const c = await caches.open(ad);
    if (await c.match(u)) continue;
    try {
      let r = await fetch(u, { mode: url.origin === location.origin ? "same-origin" : "cors", credentials: "omit" }).catch(() => null);
      if (!r || !r.ok) r = await fetch(u, { mode: "no-cors" });
      if (r.ok || r.type === "opaque") await c.put(u, r);
    } catch {}
  }
}

self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET") return;
  if (req.headers.get("range")) return e.respondWith(aralik(req, e));
  if (req.mode === "navigate") return e.respondWith(onceAg(req));
  const ad = hangi(url);
  if (ad === VERI) return e.respondWith(guncelle(req, VERI, e));
  if (ad === KABUK) return e.respondWith(onceOnbellek(req, KABUK));
  if (ad === ALTLIK) {
    const stil = /\/styles\//.test(url.pathname);
    return e.respondWith((async () => {
      try {
        const r = await guncelle(req, ALTLIK, e);
        e.waitUntil(kirp(ALTLIK));
        return r;
      } catch (err) {
        if (stil) return new Response(JSON.stringify(DUZ_STIL), { headers: { "Content-Type": "application/json" } });
        return new Response(null, { status: 204 });  // önbellekte olmayan altlık karosu: boş (harita çalışmaya devam eder)
      }
    })());
  }
});
