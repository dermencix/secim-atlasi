// Seçim Atlası · 08-cevrimdisi-indir.js — çevrimdışı kullanım (service worker, il kaydetme) ve analist indirmeleri.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- çevrimdışı kullanım (web/sw.js) ----------
// Gezilen sayfa, veri ve karolar kendiliğinden saklanır. "Bu ili kaydet": ilin bütün seçimlerdeki verisi (iller, ilçeler,
// il dosyası) ve sınır karoları (z5–12; daha yakında z12 karoları büyütülür) kalıcı önbelleğe alınır. Altlık (yer adları,
// yollar) toplu indirilmez: yalnız gezilen yerler saklanır; bağlantı yokken altlığı olmayan yer düz zeminde görünür.
const CEVRIMDISI = { iptal: false, calisiyor: false };
const CD_ANAHTAR = "secim-cevrimdisi";
const cdListe = () => { try { return JSON.parse(localStorage.getItem(CD_ANAHTAR) || "[]"); } catch { return []; } };
const cdYaz = l => { try { localStorage.setItem(CD_ANAHTAR, JSON.stringify(l)); } catch {} };
function karolar(bbox, z0 = 5, z1 = 12) {
  const [w, s, e, n] = bbox, out = [];
  const x = (lon, z) => Math.floor((lon + 180) / 360 * 2 ** z);
  const y = (lat, z) => { const r = lat * Math.PI / 180; return Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 2 ** z); };
  for (let z = z0; z <= z1; z++) for (let tx = x(w, z); tx <= x(e, z); tx++) for (let ty = y(n, z); ty <= y(s, z); ty++) out.push([z, tx, ty]);
  return out;
}
const swMesaj = async m => (await navigator.serviceWorker?.ready)?.active?.postMessage(m);
async function ilKaydet(il, ilerle) {
  const ad = OZ(SINIR_YILI)?.iller[il]?.ad || OZ()?.iller[il]?.ad || String(il), bbox = OZ(SINIR_YILI)?.iller[il]?.bbox || OZ()?.iller[il]?.bbox;
  if (!bbox) throw new Error("ilin sınır kutusu yok");
  CEVRIMDISI.iptal = false; CEVRIMDISI.calisiyor = true;
  await navigator.storage?.persist?.().catch(() => {});
  await swMesaj("kayit-basla");
  try {
    const yollar = TUM.flatMap(k => [`sonuc/${k}/iller.json`, `sonuc/${k}/ilceler.json`, `sonuc/${k}/il${il2(il)}.json`]);
    const ks = karolar(bbox), p = new pmtiles.PMTiles(KAROLAR);
    let i = 0, hata = 0;
    const toplam = yollar.length + ks.length;
    const is = async () => {
      while (i < toplam && !CEVRIMDISI.iptal) {
        const n = i++;
        try {
          if (n < yollar.length) { const r = await fetch(DATA + yollar[n]); if (!r.ok && r.status !== 404) hata++; }
          else await p.getZxy(...ks[n - yollar.length]);
        } catch { hata++; }
        if (n % 20 === 0) ilerle(n, toplam);
      }
    };
    await Promise.all(Array.from({ length: 6 }, is));
    if (CEVRIMDISI.iptal) return { iptal: true };
    const l = cdListe().filter(x => x.il !== il);
    l.push({ il, ad, tarih: new Date().toISOString().slice(0, 10), karo: ks.length, veri: VERI_SURUMU });
    cdYaz(l);
    return { ad, karo: ks.length, hata };
  } finally { await swMesaj("kayit-bitti"); CEVRIMDISI.calisiyor = false; }
}
async function cdTemizle() {
  for (const c of ["karo-kayit", "karo-gezinme", "veri", "altlik"]) await caches.delete(c).catch(() => {});
  cdYaz([]);
}
function cevrimdisiBolum() {
  const destek = "serviceWorker" in navigator && "caches" in window;
  if (!destek) return `<h3>Çevrimdışı kullanım</h3><p class="m">Bu tarayıcı çevrimdışı kaydı desteklemiyor.</p>`;
  const il = S.sec.il, l = cdListe();
  const iller = Object.entries(OZ(SINIR_YILI)?.iller || {}).sort((a, b) => a[1].ad.localeCompare(b[1].ad, "tr"));
  return `<h3>Çevrimdışı kullanım</h3>
    <p>Bir ili kaydedin: bütün seçimlerdeki sonuçları ve sınırları bu cihazda saklanır, bağlantı yokken de açılır. Altlık haritası (yer adları, yollar) toplu indirilmez; yalnız gezdiğiniz yerler saklanır.</p>
    <div class="cd-satir"><select id="cdIl" aria-label="Kaydedilecek il">${iller.map(([k, i]) => `<option value="${k}"${Number(k) === il ? " selected" : ""}>${esc(baslik(i.ad))}</option>`).join("")}</select>
      <button type="button" class="liste-git" id="cdKaydet">Bu ili kaydet</button><button type="button" class="liste-git" id="cdIptal" hidden>Durdur</button></div>
    <p class="m" id="cdDurum" aria-live="polite"></p>
    ${l.length ? `<p class="m">Kayıtlı: ${l.map(x => `${esc(baslik(x.ad))} (${esc(x.tarih)})`).join(", ")} · <button type="button" class="baglanti" id="cdTemizle">Hepsini sil</button></p>` : ""}`;
}
function cevrimdisiBagla() {
  const k = document.getElementById("cdKaydet");
  if (!k) return;
  const durum = document.getElementById("cdDurum"), iptal = document.getElementById("cdIptal");
  const bilgi = async () => { const e = await navigator.storage?.estimate?.().catch(() => null); return e ? ` · bu sitenin kullandığı alan ${boyut(e.usage || 0)}` : ""; };
  k.onclick = async () => {
    const il = Number(document.getElementById("cdIl").value);
    k.disabled = true; iptal.hidden = false;
    try {
      const r = await ilKaydet(il, (n, t) => { durum.textContent = `Kaydediliyor… ${Math.round(100 * n / t)}% (${fmt.format(n)} / ${fmt.format(t)})`; });
      durum.textContent = r.iptal ? "Durduruldu; o ana kadar indirilenler saklı." : `${baslik(r.ad)} kaydedildi: bütün seçimler ve ${fmt.format(r.karo)} sınır karosu${r.hata ? ` (${r.hata} istek başarısız; yeniden deneyin)` : ""}${await bilgi()}.`;
    } catch (e) { durum.textContent = `Kaydedilemedi: ${e.message}`; }
    k.disabled = false; iptal.hidden = true;
  };
  iptal.onclick = () => { CEVRIMDISI.iptal = true; };
  const t = document.getElementById("cdTemizle");
  if (t) t.onclick = async () => { await cdTemizle(); durum.textContent = "Kayıtlı iller ve önbellek silindi."; t.parentElement.remove(); };
}
function cevrimdisiKur() {
  if (!("serviceWorker" in navigator) || !(location.protocol === "https:" || ["localhost", "127.0.0.1"].includes(location.hostname))) return;
  navigator.serviceWorker.register("sw.js").catch(() => {});
  navigator.serviceWorker.ready.then(r => r.active?.postMessage({ tip: "onbellege",
    urls: [location.href.split("#")[0], ...performance.getEntriesByType("resource").map(e => e.name).filter(u => !/\.pmtiles/.test(u))] }));
  const goster = () => {
    document.body.classList.toggle("cevrimdisi", !navigator.onLine);
    if (!navigator.onLine) bildir("Çevrimdışısınız: kaydedilen iller ve daha önce gezilen yerler gösterilir");
  };
  window.addEventListener("online", goster); window.addEventListener("offline", goster);
  if (!navigator.onLine) goster();
}

// ---------- analist indirmeleri (scripts/build_indirme.py → indir/manifest.json) ----------
// Pencere: önce seçili seçimin dosyaları, sonra bütün seçimler; sütun açıklamaları ve sınırlar manifest'ten.
let INDIR = null;
const boyut = b => b < 1e6 ? `${Math.max(1, Math.round(b / 1e3))} KB` : `${(b / 1e6).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} MB`;
const DUZEY_AD = { hepsi: "bütün düzeyler", turkiye: "Türkiye", il: "il", ilce: "ilçe", belde: "belde", mahalle: "mahalle/köy" };
function indirSatiri(d) {
  return `<li><a href="${DATA}indir/${esc(d.yol)}" download>${esc(d.yol.split("/").pop())}</a>
    <span class="m">${d.bicim === "parquet" ? "Parquet" : "CSV (gzip)"} · ${DUZEY_AD[d.duzey] || esc(d.duzey)} · ${fmt.format(d.satir)} satır · ${boyut(d.bayt)}</span>
    <code class="sha" title="SHA-256: ${esc(d.sha256)}">${esc(d.sha256.slice(0, 10))}…</code></li>`;
}
async function indirAc() {
  const dlg = document.getElementById("indirDlg"), el = document.getElementById("indirIcerik");
  dlg.showModal();
  await ozYukle(SINIR_YILI).catch(() => {});  // çevrimdışı il listesi ve kutuları 2024 il listesinden (1973 gibi il sonucu olmayan yıllarda da)
  try { INDIR ||= await getJSON("indir/manifest.json"); }
  catch { el.innerHTML = cevrimdisiBolum() + `<p class="empty">İndirme listesi yüklenemedi. Bağlantıyı denetleyip yeniden deneyin.</p>`; cevrimdisiBagla(); return; }
  const M = INDIR, gruplu = {};
  for (const d of M.dosyalar) (gruplu[d.anahtar] ||= []).push(d);
  const secili = gruplu[String(S.yil)] || [];
  const digerleri = Object.entries(gruplu).filter(([k]) => k !== String(S.yil));
  el.innerHTML = cevrimdisiBolum() + `<h3>Veri dosyaları</h3><p>${esc(M.aciklama)}</p>
    ${secili.length ? `<h3>${esc(secili[0].secim || YA(S.yil))}</h3><ul class="indir-liste">${secili.map(indirSatiri).join("")}</ul>` : ""}
    <details${secili.length ? "" : " open"}><summary>Bütün seçimler (${digerleri.length + (secili.length ? 1 : 0)})</summary>
      ${digerleri.map(([k, ds]) => `<h4>${esc(ds[0].secim || k)} <span class="m">(${esc(k)})</span></h4><ul class="indir-liste">${ds.map(indirSatiri).join("")}</ul>`).join("")}</details>
    <details><summary>Sütunlar</summary><dl class="sutunlar">${Object.entries(M.sutunlar).map(([k, v]) => `<dt><code>${esc(k)}</code></dt><dd>${esc(v)}</dd>`).join("")}</dl></details>
    <h4>Bilmeniz gerekenler</h4><ul class="sinir-liste">${M.sinirlar.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <p class="m">Liste ${esc(M.olusturma)} tarihli (kod ${esc(M.kod_surumu)}). Dosyaların SHA-256 özetleri: <a href="${DATA}indir/manifest.json" target="_blank" rel="noopener">manifest.json</a>. CSV: UTF-8, virgül ayraçlı, nokta ondalıklı.</p>`;
  cevrimdisiBagla();
}
