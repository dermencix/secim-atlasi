// Seçim Atlası · 09-panel.js — telefonda kısa kart, paneller(), il kartında yıllara göre grafik.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- telefonda kısa sonuç kartı ----------
// Sonuç sekmesinde önce: yenileme kutusu, "Birinci" özeti (Türkiye kartında oy şeridi), ilk üç parti, kaynak tutarsızlığı
// ve dayanağın yalnız dikkat (!) satırları. Kalanı (bütün partiler, seçmen/katılım, il/ilçe sayımları, kazanılan koltuklar)
// "Tüm sonuçlar" ile açılır; tercih saklanır. Yalnız dar ekranda (CSS); masaüstü ve değişim kartı olduğu gibi.
const KART_TAM = "secim-kart-tam";
function kisaKart(el) {
  el.classList.remove("kisa-kart");
  el.querySelectorAll(".kk-gizle, .kk-ilk3, .kk-dayanak").forEach(n => n.classList.remove("kk-gizle", "kk-ilk3", "kk-dayanak"));
  el.querySelector(".tum-sonuc")?.remove();
  const pan = el.querySelector("#pan-sonuc") || el;
  if (S.mod === "degisim" || !pan.querySelector(":scope > :is(.ozet, .serit-kutu)")) return;
  const tut = new Set(pan.querySelectorAll(":scope > :is(.yenileme, .ozet, .serit-kutu, .badges.sonucta, .sekmeler)"));
  // şeritli kartta (Türkiye) çubuklar başlıksız kalınca hangi yarışa ait belli olmuyor: şerit yeter, çubuklar "Tüm sonuçlar"da
  const bars = pan.querySelector(":scope > .ozet") ? pan.querySelector(":scope > .bars") : null;
  if (bars) { tut.add(bars); bars.classList.add("kk-ilk3"); }
  const dy = pan.querySelector(":scope > .dayanak");
  if (dy?.querySelector(".ds.warn")) { tut.add(dy); dy.classList.add("kk-dayanak"); }
  let gizli = 0;
  for (const n of pan.children) if (!tut.has(n) && !n.classList.contains("sekmeler")) { n.classList.add("kk-gizle"); gizli++; }
  const fazla = bars ? bars.querySelectorAll(".bar").length - 3 : 0;
  if (!gizli && fazla <= 0) return;
  el.classList.add("kisa-kart");
  let tam = false;
  try { tam = localStorage.getItem(KART_TAM) === "1"; } catch {}
  el.classList.toggle("tam", tam);
  const b = document.createElement("button");
  b.type = "button"; b.className = "tum-sonuc";
  const yaz = () => {
    const t = el.classList.contains("tam");
    b.setAttribute("aria-expanded", t);
    b.innerHTML = t ? `Kısalt <span aria-hidden="true">↑</span>`
      : `${fazla > 0 ? `Tüm sonuçlar (${fazla} parti/aday daha)` : "Tüm sonuçlar ve ayrıntılar"} <span aria-hidden="true">↓</span>`;
  };
  yaz();
  b.onclick = () => {
    const t = el.classList.toggle("tam");
    try { localStorage.setItem(KART_TAM, t ? "1" : "0"); } catch {}
    yaz();
    if (!t) kaydir(el, "start");
  };
  pan.appendChild(b);
}

function paneller() {
  const { il, ilce, m } = S.sec;
  const el = document.getElementById("kart");
  let body;
  try { body = yalnizTr() ? kartTurkiye() : m ? kartMah(il, m) : S.sec.belde ? kartBelde(il, ilce, S.sec.belde) : ilce ? kartIlce(ilce) : il ? kartIl(il) : kartTurkiye(); }
  catch { body = `<p class="muted">Yükleniyor…</p>`; }  // veri henüz gelmediyse
  let dy = "";
  try { dy = dayanak(); } catch { dy = ""; }
  el.innerHTML = crumbs() + body + dy;
  listeBag(el);
  if (il && S.mod !== "degisim" && !ayniYer(KARS, S.sec)) {
    const kb = document.createElement("button");
    kb.type = "button"; kb.className = "liste-git kars-git";
    kb.innerHTML = KARS ? `<span aria-hidden="true">⇄</span> Sabitlenenle karşılaştır ↓` : `<span aria-hidden="true">⇄</span> Karşılaştırmak için sabitle`;
    kb.onclick = () => KARS ? kaydir(document.getElementById("karsKart"), "nearest") : karsSabitle();
    (el.querySelector(".liste-git") || el.querySelector("h2 + .muted"))?.after(kb);
  }
  karsKart();
  const rozetteItt = [...el.querySelectorAll(".badge")].some(b => /İttifak oyu/.test(b.textContent));
  el.querySelectorAll(".ittifak-not").forEach((n, i) => { if (rozetteItt || i > 0) n.remove(); });
  sekmeler(el);
  kisaKart(el);
  meclisBagla(el);
  el.querySelectorAll("[data-sekme-git]").forEach(b => b.onclick = () => document.getElementById(`sekme-${b.dataset.sekmeGit}`)?.click());
  const kb = document.getElementById("kaynakBelge");
  if (kb) { const { il: i, ilce: c, m: mm, belde: bd } = S.sec; kaynakDoldur(kb.dataset.tip, i, mm || bd || c || i); }
  altSonucCiz();
  el.querySelectorAll("[data-up]").forEach(b => b.onclick = () => yukari(b.dataset.up));
  el.querySelectorAll("[data-yaris]").forEach(b => b.onclick = () => { durdur(); S.secim = b.dataset.yaris; document.getElementById("secimSec").value = S.secim; hepsi(); });
  el.querySelectorAll("[data-belde]").forEach(b => b.onclick = () => secBelde(il, ilce, b.dataset.belde, true));
  el.querySelectorAll(".satir-git[data-m]").forEach(b => b.onclick = () => {
    const mm = (ILD(il) || ILD(il, YENI))?.muhtarlik[b.dataset.m];
    secMah(il, b.dataset.m); if (mm?.bbox) map.fitBounds(mm.bbox, { padding: 80, maxZoom: 14 });
  });
  if (il && !ilce && !m) seriCiz(il);
  disarida(); tablo(); hashYaz(); duzeyNot();
}

// ---------- il kartı: yıllara göre oy payı ----------
// Seçili oylama grubunun bütün yıllarında ilin oy payı (iller.json'lar gerektiğinde yüklenir). Partiler birleştirilmez:
// aynı siyasi çizgideki farklı partiler (ör. AP → DYP) ayrı çizgidir, yalnız renk geleneği ortaktır. Renksiz partiler
// gri kesik çizgi desenleriyle ayrılır; adlar lejantta metinle verilir.
const renkY = (ad, y) => partiRenk(ad, y) || PARTI_RENK[ADAY_PARTI[y]?.[ad]] || OZEL_RENK[ad] || null;
const DESEN = ["5 3", "1.5 2.5", "8 3 1.5 3"];
async function seriCiz(il) {
  const el = document.getElementById("seri");
  if (!el) return;
  if (OZ()?.iller[il]?.eski_il) return (el.innerHTML = "");  // eski il (ör. Cebelibereket, plaka 80): sonraki yıllarda başka il
  const ys = GRUPLAR[S.grup].anahtarlar;
  await Promise.all(ys.map(y => ozYukle(y).catch(() => null)));
  if (document.getElementById("seri") !== el || S.sec.il !== il) return;
  const tur = turAdi(il);
  const N = ys.map(y => ({ y, u: ilUnit(il, y) }))
    .filter(({ y, u }) => u?.oylar?.length && !u.sandalye_verisi && turAdi(il, y) === tur)
    .sort((a, b) => seriX(a.y) - seriX(b.y));
  if (N.length < 3) return (el.innerHTML = "");
  const kanonik = a => Object.keys(TAKMA).find(k => TAKMA[k].includes(a)) || a;
  const seri = {}, adi = {};
  for (const { y, u } of N) for (const [a] of u.oylar) {
    if (!(PARTILER.has(a) || adaySecimi(y))) continue;
    const k = adas(a, y) ? `${a} (adaş parti)` : kanonik(a);
    if (seri[k]?.[y] != null) continue;
    const v = oranOf(u, kanonik(a));
    if (v > 0) { (seri[k] ||= {})[y] = v; adi[k] = adas(a, y) ? k : a; }
  }
  const enCok = k => Math.max(...Object.values(seri[k]));
  let adlar = Object.keys(seri).filter(k => enCok(k) >= 5).sort((a, b) => enCok(b) - enCok(a));
  let renksiz = 0;
  const sonYil = k => N.filter(n => seri[k][n.y] != null).at(-1).y;
  const ham = k => k.replace(/ \(adaş parti\)$/, "");
  adlar = adlar.filter(k => renkY(ham(k), sonYil(k)) || renksiz++ < DESEN.length).slice(0, 10);
  // Renk: son göründüğü yıldaki parti rengi. Aynı rengi alan iki çizgi aynı yılda varsa küçüğü kesik çizilir
  const stil = {};
  let d = 0;
  for (const k of adlar) {
    const r = renkY(ham(k), sonYil(k));
    const cakisan = r && adlar.some(o => stil[o]?.r === r && !stil[o].desen && N.some(n => seri[k][n.y] != null && seri[o][n.y] != null));
    stil[k] = !r ? { r: DIGER, desen: DESEN[d++ % DESEN.length] } : cakisan ? { r, desen: "4 2" } : { r };
  }
  const W = 340, H = 170, L = 30, R = 10, T = 8, B = 22;
  const x0 = seriX(N[0].y), x1 = seriX(N.at(-1).y);
  const ust = Math.min(100, Math.ceil(Math.max(...adlar.map(enCok)) / 10) * 10);
  const X = k => L + (W - L - R) * (seriX(k) - x0) / (x1 - x0), Y = v => T + (H - T - B) * (1 - v / ust);
  const adim = ust > 60 ? 20 : 10;
  let g = "";
  for (let v = 0; v <= ust; v += adim) g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${L - 4}" y="${Y(v) + 3}" text-anchor="end">${v}</text>`;
  const ticks = x1 - x0 > 30 ? Array.from({ length: 20 }, (_, i) => Math.ceil(x0 / 10) * 10 + 10 * i).filter(v => v <= x1).map(v => [L + (W - L - R) * (v - x0) / (x1 - x0), v])
    : [...new Map(N.map(n => [Math.floor(seriX(n.y)), X(n.y)])).entries()].map(([v, x]) => [x, v]);
  g += ticks.map(([x, v]) => `<text x="${x}" y="${H - 6}" text-anchor="middle">${v}</text>`).join("");
  if (N.some(n => n.y === S.yil)) g += `<line x1="${X(S.yil)}" x2="${X(S.yil)}" y1="${T}" y2="${H - B}" stroke="var(--text-muted)" stroke-dasharray="2 2"/>`;
  for (const k of adlar.slice().reverse()) {
    const s = stil[k];
    let yol = "", onceki = false;
    for (const n of N) {
      const v = seri[k][n.y];
      if (v == null) { onceki = false; continue; }
      yol += `${onceki ? "L" : "M"}${X(n.y).toFixed(1)} ${Y(v).toFixed(1)}`;
      onceki = true;
    }
    g += `<path d="${yol}" fill="none" stroke="${s.r}" stroke-width="2"${s.desen ? ` stroke-dasharray="${s.desen}"` : ""} stroke-linejoin="round"/>`;
    g += N.filter(n => seri[k][n.y] != null).map(n => `<circle cx="${X(n.y).toFixed(1)}" cy="${Y(seri[k][n.y]).toFixed(1)}" r="${n.y === S.yil ? 3.2 : 2}" fill="${s.r}"/>`).join("");
  }
  // yıl sütunları: üzerine gelince o yılın değerleri, tıklayınca o yıla geç
  g += N.map((n, i) => {
    const a = i ? (X(N[i - 1].y) + X(n.y)) / 2 : L, b = i < N.length - 1 ? (X(n.y) + X(N[i + 1].y)) / 2 : W - R;
    const ipucu = `${YA(n.y)}: ` + adlar.filter(k => seri[k][n.y] != null).map(k => `${adi[k]} ${pct(seri[k][n.y])}`).join(" · ");
    // klavye: tek sekme durağı (seçili yıl), oklarla yıllar arasında gezinilir, Enter/Boşluk o yıla geçer
    const sec = n.y === S.yil || (!N.some(m => m.y === S.yil) && i === N.length - 1);
    return `<rect class="yilkol" data-y="${n.y}" x="${a}" y="${T}" width="${Math.max(b - a, 1)}" height="${H - T - B}" fill="transparent"
      role="button" tabindex="${sec ? 0 : -1}" aria-label="${esc(ipucu)} · bu yıla geç"${n.y === S.yil ? ' aria-current="true"' : ""}><title>${esc(ipucu)}</title></rect>`;
  }).join("");
  const isaret = k => { const s = stil[k]; return `<svg width="18" height="8" aria-hidden="true"><line x1="0" x2="18" y1="4" y2="4" stroke="${s.r}" stroke-width="2.5"${s.desen ? ` stroke-dasharray="${s.desen}"` : ""}/></svg>`; };
  const sinir = N.some(n => OZ(n.y)?.iller[il]?.ek_alan) ? " Bazı yıllarda il, bugün başka illere ait alanları da kapsıyordu (o yılın kartındaki “Sınır” notu); oran o yılın il alanınındır." : "";
  const ortalama = N.some(n => n.u.oran) ? " 1950–1957 oranları yayındaki yüzdelerdir." : "";
  const eksik = ys.filter(y => !N.some(n => n.y === y));
  const eksikNot = eksik.length ? ` ${eksik.length === ys.length - N.length && S.grup === "mv" && eksik.every(y => oyYok(y)) ? "1923–1946'da il bazında oy yayımlanmamış." : `Grafikte olmayan yıllar: ${eksik.map(YA).join(", ")} (oy yok ya da yarış türü farklı).`}` : "";
  el.innerHTML = `<h3 style="margin-top:14px">Yıllara göre oy payı · ${esc(tur)}</h3>
    <svg class="seri" viewBox="0 0 ${W} ${H}" role="group" aria-label="${esc(OZ().iller[il]?.ad)} il oy payları, ${YA(N[0].y)}–${YA(N.at(-1).y)}">${g}</svg>
    <ul class="list seri-lej">${adlar.map(k => `<li><span>${isaret(k)} ${esc(adi[k])}</span><span>${seri[k][S.yil] != null ? pct(seri[k][S.yil]) : "–"}</span></li>`).join("")}</ul>
    <p class="muted" style="margin:6px 0 0;font-size:11px">%; sağdaki değer ${YA(S.yil)}. Yıla tıklayınca (ya da oklarla gelip Enter'a basınca) harita o yıla geçer. Partiler birleştirilmez; renk siyasi çizgi geleneğidir. “Adaş parti”: aynı kısa adı taşıyan başka bir parti. En az bir yılda %5'i aşan en çok 10 ad gösterilir.${ortalama}${sinir}${eksikNot}</p>`;
  const kol = [...el.querySelectorAll(".yilkol")];
  kol.forEach((r, i) => {
    r.onclick = () => { S.yil = anahtarOku(r.dataset.y); hepsi(); };
    r.onkeydown = e => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); r.onclick(); return; }
      const j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: kol.length - 1 }[e.key];
      if (j == null || !kol[j]) return;
      e.preventDefault(); r.tabIndex = -1; kol[j].tabIndex = 0; kol[j].focus();
    };
  });
}
