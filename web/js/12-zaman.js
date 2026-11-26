// Seçim Atlası · 12-zaman.js — kontroller, zaman çizgisi, oynatma.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- kontroller ----------
function yilDugmeleri() {
  YILLAR = GRUPLAR[S.grup].anahtarlar;
  const el = document.getElementById("yilSec");
  if (YILLAR.length > 8) {
    // Uzun listelerde (milletvekili 1923–2023) açılır liste; dönemler veri düzeyine göre gruplanır
    const gruplar = [];
    for (const y of YILLAR) {
      const d = DONEM(y), g = gruplar.at(-1);
      if (g && g.ad === d) g.y.push(y); else gruplar.push({ ad: d, y: [y] });
    }
    el.className = "ctl";
    el.innerHTML = `<select id="yilSel" aria-label="Yıl">${gruplar.map(g => `<optgroup label="${esc(g.ad)}">${g.y.map(y => `<option value="${y}">${esc(YA(y))}</option>`).join("")}</optgroup>`).join("")}</select>`;
    document.getElementById("yilSel").onchange = e => { durdur(); S.yil = anahtarOku(e.target.value); hepsi(); };
  } else {
    el.className = "seg";
    el.innerHTML = YILLAR.map(y => `<button role="radio" data-y="${y}">${esc(YA(y))}</button>`).join("");
    el.querySelectorAll("button").forEach(b => b.onclick = () => { durdur(); S.yil = anahtarOku(b.dataset.y); hepsi(); });
  }
  const opt = YILLAR.filter(y => !trYili(y)).map(y => `<option value="${y}">${esc(YA(y))}</option>`).join("");
  document.getElementById("cmpA").innerHTML = opt; document.getElementById("cmpB").innerHTML = opt;
}
function kontroller() {
  document.getElementById("grupSec").value = S.grup;
  document.getElementById("secimWrap").style.display = S.grup === "yerel" ? "" : "none";
  document.querySelector('#modSec [data-mod="degisim"]').disabled = YILLAR.length < 2 || oyYok() || yalnizTr();
  document.querySelector('#modSec [data-mod="mvsay"]').hidden = !mvVar();
  for (const m of ["oran", "katilim"]) document.querySelector(`#modSec [data-mod="${m}"]`).disabled = oyYok();
  document.getElementById("secimSec").value = S.secim;
  document.querySelectorAll("#yilSec button").forEach(b => { b.setAttribute("aria-checked", anahtarOku(b.dataset.y) === S.yil && S.mod !== "degisim"); b.disabled = S.mod === "degisim"; });
  const ys = document.getElementById("yilSel");
  if (ys) { ys.value = String(S.yil); ys.disabled = S.mod === "degisim"; }
  document.getElementById("cmpWrap").style.display = S.mod === "degisim" ? "" : "none";
  document.getElementById("cmpA").value = ESKI; document.getElementById("cmpB").value = YENI;
  document.querySelectorAll("#modSec button").forEach(b => b.setAttribute("aria-checked", b.dataset.mod === S.mod));
  document.querySelectorAll("#olcekSec button").forEach(b => b.setAttribute("aria-checked", b.dataset.o === S.olcek));
  document.getElementById("olcekSec").style.display = S.mod === "kazanan" ? "none" : "";
  if (oyYok() && S.mod !== "oran") document.getElementById("partiWrap").style.display = "none";
  document.getElementById("partiWrap").style.display = S.mod === "oran" || S.mod === "degisim" ? "" : "none";
  // Parti listesi: değişimde iki yılda da oyu olan partiler; diğer modlarda seçili yıl
  const top = y => { const T = OZ(y).turkiye, kaynak = genel(y) ? [T[String(OZ(y).iller[Object.keys(OZ(y).iller)[0]].ana)]] : (S.secim === "ana" ? [T["6"], T["4"]] : [T[S.secim]]).filter(Boolean), t = {};
    kaynak.forEach(u => u.oylar.forEach(([a, o]) => { if (PARTILER.has(a) || adaySecimi(y)) t[a] = (t[a] || 0) + o; })); return t; };
  let adlar;
  if (S.mod === "degisim") { const a = top(YENI), b = top(ESKI); adlar = Object.keys(a).filter(x => [x, ...(TAKMA[x] || [])].some(k => b[k])).sort((x, z) => a[z] - a[x]); }
  else { const a = top(S.yil); adlar = Object.keys(a).sort((x, z) => a[z] - a[x]); }
  // Kullanıcının seçtiği parti korunur (yıl değişince, oynatırken): o seçimde yoksa harita nötr ve açıklama gösterilir.
  // Önceden listedeki ilk partiye sessizce geçiliyordu (CHP ile oynatınca 1984'te ANAP haritası, adres de ANAP).
  if (!S.parti) S.parti = adlar[0];
  PARTI_YOK = !adlar.includes(S.parti);
  SURGU.partiYok = SURGU.aktif && S.mod === "oran" && OZ(SURGU.yil) ? !Object.keys(top(SURGU.yil)).includes(S.parti) : false;
  document.getElementById("partiSec").innerHTML = (PARTI_YOK ? [S.parti, ...adlar] : adlar).map(a =>
    `<option value="${esc(a)}"${a === S.parti ? " selected" : ""}>${esc(a)}${PARTI_YOK && a === S.parti ? " (bu seçimde yok)" : ""}</option>`).join("");
}
function seceneklerAc(ac) {
  const n = document.querySelector(".controls");
  n.classList.toggle("acik", ac);
  document.getElementById("filtreAc").setAttribute("aria-expanded", ac);
  if (ac) n.scrollIntoView({ block: "nearest" });
}
// ---------- zaman çizgisi ve oynatma ----------
// Harita altındaki şerit: seçili oylama grubunun yılları gerçek zaman ölçeğinde; tıklayınca o yıl, ▶ ile eskiden yeniye.
// Oynatma her yılın verisi yüklenince ilerler, sonraki yılı önceden yükler; başlangıçtaki parti ve görünüm o yılda
// mümkünse korunur (hepsi() olmayanı düşürür, bir sonraki yılda geri istenir).
// Hız: bir yılın ekranda kalma süresi (en az), yavaş / normal / hızlı. Normal ≈ 2,6 sn: harita, kart ve özet okunabilsin.
const HIZLAR = [{ ad: "Yavaş", ms: 4000 }, { ad: "Normal", ms: 2600 }, { ad: "Hızlı", ms: 1500 }];
// oturum: her oynatma başlangıcında artar; eski döngü (durdur → hemen yeniden oynat) yeni oturuma karışmaz
const OYNAT = { aktif: false, mod: null, parti: null, oturum: 0, hiz: 1, ozet: "", adim: false };
const AZ_HAREKET = matchMedia("(prefers-reduced-motion: reduce)");
const kaydir = (el, block = "start") => el?.scrollIntoView({ behavior: AZ_HAREKET.matches ? "auto" : "smooth", block });
// Zaman çizgisi bantları: o yıllarda sonuçların haritada en fazla hangi ayrıntıya indiği (yayımlanan veri).
// "Gösterilen" notundaki o anki katmandan ayrı bir şeydir; adı bu yüzden "… kadar" biçiminde.
const zamanDonem = k => {
  const y = Math.floor(seriX(k)), g = grupOf(k);
  if (g === "mv") return y >= 2007 ? "Mahalleye kadar" : y >= 1950 ? "Yalnız il" : "Oy sonucu yok";
  if (g === "yerel") return y >= 2009 ? "Mahalleye kadar" : y >= 1994 ? "İlçeye kadar" : y >= 1984 ? "Yalnız il" : "Yalnız Türkiye";
  return "";
};
const DONEM_ACIKLAMA = {
  "Mahalleye kadar": "Sonuçlar mahalle/köy düzeyine kadar var: haritada yakınlaştıkça il → ilçe → mahalle.",
  "İlçeye kadar": "Sonuçlar ilçe düzeyine kadar var; mahalle/köy sonucu yayımlanmamış.",
  "Yalnız il": "Yalnız il sonuçları yayımlanmış; harita il düzeyinde kalır.",
  "Yalnız Türkiye": "Yalnız Türkiye toplamı yayımlanmış (YSK arşivi); il sonucu yok, harita boyanmaz.",
  "Oy sonucu yok": "Bu yıllarda il bazında oy sonucu yayımlanmamış; harita illerin çıkardığı milletvekili sayısını gösterir.",
};
const sirali = () => [...YILLAR].sort((a, b) => seriX(a) - seriX(b));
function zamanCizgisi() {
  const el = document.getElementById("zaman");
  if (!el) return;
  const ys = sirali();
  if (ys.length < 2) { el.hidden = true; return; }
  el.hidden = false;
  const x0 = seriX(ys[0]), x1 = seriX(ys.at(-1));
  const konum = k => 100 * (seriX(k) - x0) / (x1 - x0);
  const degisim = S.mod === "degisim";
  // dönem bantları
  const bant = [];
  for (const k of ys) { const d = zamanDonem(k); if (!bant.length || bant.at(-1).d !== d) bant.push({ d, a: k, b: k }); else bant.at(-1).b = k; }
  // etiketler: sığıyorsa her yıl, sığmıyorsa onar yıl
  const genislik = el.querySelector(".eksen")?.clientWidth || (el.clientWidth ? el.clientWidth - 80 : 600);
  const bantH = bant.length > 1 ? bant.map((b, i) => {
    const sol = i ? (konum(bant[i - 1].b) + konum(b.a)) / 2 : 0, sag = i < bant.length - 1 ? (konum(b.b) + konum(bant[i + 1].a)) / 2 : 100;
    const sigar = (sag - sol) / 100 * genislik >= b.d.length * 6.6 + 14;  // sığmayan bandın adı yazılmaz
    const ac = `${YA(b.a)}${b.a !== b.b ? "–" + YA(b.b) : ""}: ${DONEM_ACIKLAMA[b.d] || b.d}`;
    return `<div class="bant${i % 2 ? " cift" : ""}" style="left:${sol}%;width:${sag - sol}%" title="${esc(ac)}">${sigar ? `<span>${esc(b.d)}</span>` : ""}</div>`;
  }).join("") : "";
  const hepsiSigar = genislik / ys.length >= 46;
  const adim = genislik / ((x1 - x0) / 10) >= 46 ? 10 : 20;  // dar ekranda yirmişer yıl (4 rakam ≈ 30 px + boşluk; 38'de bitişiyordu)
  const etiket = hepsiSigar ? ys.map(k => [konum(k), YA(k)])
    : Array.from({ length: 20 }, (_, i) => Math.ceil(x0 / adim) * adim + adim * i).filter(v => v <= x1).map(v => [100 * (v - x0) / (x1 - x0), v]);
  const secili = degisim ? [ESKI, YENI] : [S.yil];
  // Seçili yıl etiketleri yıl satırında; birbirine yakın iki yıl (değişim) tek etikette birleşir, altında kalan yıl yazıları gizlenir
  const px = x => x / 100 * genislik;
  let balon = secili.map(k => ({ x: konum(k), t: YA(k) }));
  if (balon.length === 2 && Math.abs(px(balon[0].x) - px(balon[1].x)) < 84) balon = [{ x: (balon[0].x + balon[1].x) / 2, t: `${YA(ESKI)} → ${YA(YENI)}` }];
  const balonG = b => b.t.length * 7.4 + 16;
  const etiketG = etiket.filter(([x]) => balon.every(b => Math.abs(px(x) - px(b.x)) > balonG(b) / 2 + 16));
  const aralik = degisim ? `<div class="aralik" style="left:${Math.min(konum(ESKI), konum(YENI))}%;width:${Math.abs(konum(YENI) - konum(ESKI))}%"></div>`
    : aralikVar() ? `<div class="aralik oynatma-araligi" style="left:${konum(ARALIK.bas)}%;width:${konum(ARALIK.son) - konum(ARALIK.bas)}%" title="Oynatma aralığı: ${esc(YA(ARALIK.bas))}–${esc(YA(ARALIK.son))}"></div>` : "";
  const ayDisi = k => !degisim && aralikVar() && !aralikYillar().includes(k);
  const ilkYil = sirali()[0] === S.yil, sonYil = sirali().at(-1) === S.yil;
  el.innerHTML = `<div class="zaman-kontrol">
    <button class="adim" type="button" data-adim="-1" aria-label="Önceki yıl" title="Önceki yıl"${degisim || ilkYil ? " disabled" : ""}><svg width="12" height="12" viewBox="0 0 12 12"><path d="M7.5 2.5 4 6l3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    <button class="oynat" type="button" aria-label="${OYNAT.aktif ? "Duraklat" : "Yılları sırayla oynat"}" title="${OYNAT.aktif ? "Duraklat" : "Yılları sırayla oynat"}"${degisim ? " disabled" : ""}>
      ${OYNAT.aktif ? '<svg width="14" height="14" viewBox="0 0 14 14"><rect x="2" y="1.5" width="3.6" height="11" rx="1" fill="currentColor"/><rect x="8.4" y="1.5" width="3.6" height="11" rx="1" fill="currentColor"/></svg>'
        : '<svg width="14" height="14" viewBox="0 0 14 14"><path d="M3 1.8v10.4a.8.8 0 0 0 1.2.7l8.6-5.2a.8.8 0 0 0 0-1.4L4.2 1.1A.8.8 0 0 0 3 1.8z" fill="currentColor"/></svg>'}
    </button>
    <button class="adim" type="button" data-adim="1" aria-label="Sonraki yıl" title="Sonraki yıl"${degisim || sonYil ? " disabled" : ""}><svg width="12" height="12" viewBox="0 0 12 12"><path d="M4.5 2.5 8 6 4.5 9.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    </div>
    <div class="eksen" role="group" aria-label="Zaman çizgisi">
      ${bantH}<div class="cizgi"></div>${aralik}
      ${ys.map(k => `<button type="button" class="nokta${secili.includes(k) ? " secili" : ""}${ayDisi(k) ? " disi" : ""}" data-y="${k}" style="left:${konum(k)}%" title="${esc(GRUPLAR[S.grup].ad)} · ${esc(YA(k))}" aria-label="${esc(YA(k))}"${degisim ? " disabled" : ""}></button>`).join("")}
      <div class="etiketler">${etiketG.map(([x, v]) => `<span style="left:${x}%">${esc(String(v))}</span>`).join("")}</div>
      ${balon.map(b => { const w = balonG(b), x = Math.min(Math.max(px(b.x), w / 2 - 6), genislik - w / 2 + 6);
        return `<div class="balon" style="left:${(100 * x / genislik).toFixed(2)}%">${esc(b.t)}</div>`; }).join("")}
    </div>
    <button class="hiz" type="button" aria-label="Oynatma hızı: ${HIZLAR[OYNAT.hiz].ad}" title="Oynatma hızı (tıklayınca değişir)"${degisim ? " disabled" : ""}>${HIZLAR[OYNAT.hiz].ad}</button>
    <button class="aralik-ac" type="button" aria-haspopup="true" aria-expanded="${!document.getElementById("aralikPop")?.hidden}" aria-controls="aralikPop"
      title="Oynatma aralığı (başlangıç–bitiş)" aria-label="Oynatma aralığı: ${aralikVar() ? `${esc(YA(ARALIK.bas))}–${esc(YA(ARALIK.son))}` : "bütün yıllar"}"${degisim ? " disabled" : ""}>
      <svg class="ar-ikon" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 3v10M14 3v10M5 8h6M7 6 5 8l2 2M9 6l2 2-2 2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
      <span class="ar-yazi">${aralikVar() ? `${esc(YA(ARALIK.bas))}–${esc(YA(ARALIK.son))}` : "Aralık"}</span></button>
    <button class="izle-ac" type="button" aria-pressed="${IZLE.aktif}" aria-label="${IZLE.aktif ? "Tam ekrandan çık" : "Zaman içinde izle (tam ekran)"}" title="${IZLE.aktif ? "Tam ekrandan çık (Esc)" : "Zaman içinde izle: tam ekran, yıllar sırayla"}">
      ${IZLE.aktif ? '<svg width="16" height="16" viewBox="0 0 16 16"><path d="M6 2v4H2M10 2v4h4M6 14v-4H2M10 14v-4h4" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        : '<svg width="16" height="16" viewBox="0 0 16 16"><path d="M2 6V2h4M14 6V2h-4M2 10v4h4M14 10v4h-4" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>'}</button>`;
  el.querySelector(".oynat").onclick = () => OYNAT.aktif ? durdur() : oynat();
  el.querySelector(".aralik-ac").onclick = e => { e.stopPropagation(); aralikPencere(); };
  el.querySelector(".izle-ac").onclick = () => IZLE.aktif ? izleKapat() : izleAc(true);
  el.querySelectorAll("[data-adim]").forEach(b => b.onclick = () => yilAdim(Number(b.dataset.adim)));
  const hz = el.querySelector(".hiz");
  if (hz) hz.onclick = () => { OYNAT.hiz = (OYNAT.hiz + 1) % HIZLAR.length; hz.textContent = HIZLAR[OYNAT.hiz].ad; hz.setAttribute("aria-label", `Oynatma hızı: ${HIZLAR[OYNAT.hiz].ad}`); };
  el.querySelectorAll(".nokta").forEach(b => b.onclick = () => { durdur(); S.yil = anahtarOku(b.dataset.y); hepsi(); });
  if (!hepsiSigar && genislik === 600) requestAnimationFrame(zamanCizgisi);  // ilk çizimde genişlik bilinmiyordu
}
// Oynatırken/adımlarken yılın tek cümlelik özeti, il düzeyinde ve önceki gösterilen yıla göre (hesaplanmış, uydurma ara
// değer yok). Yalnız iki yılda da il düzeyi yarış varsa; ana yarışta türü değişen iller (BB ↔ İGM) sayılmaz.
function yilOzeti(onceki, simdi) {
  if (!onceki || onceki === simdi || !OZ(onceki) || !OZ(simdi) || !ilDuzeyi()) return "";
  const ortak = Object.keys(OZ(simdi).iller).filter(il => OZ(onceki).iller[il] &&
    (S.secim !== "ana" || genel(simdi) || OZ(onceki).iller[il].ana === OZ(simdi).iller[il].ana));
  const d = y => Object.fromEntries(ortak.map(il => [il, deger(ilUnit(il, y))]));
  const a = d(onceki), b = d(simdi), kar = `${ek(onceki, 2)} göre`;
  if (S.mod === "kazanan") {
    const n = kazananDegisen(onceki, simdi, "il").length;  // haritadaki il vurgusuyla aynı hesap
    const m = ortak.filter(il => a[il]?.kazanan && b[il]?.kazanan).length;
    return m ? `Birinci parti ${n} ilde değişti (${kar}; karşılaştırılabilir ${m} il)` : "";
  }
  if (S.mod === "oran" || S.mod === "katilim") {
    const k = S.mod === "oran" ? "partiOran" : "katilim";
    if (S.mod === "oran" && PARTI_YOK) return "";
    const ciftler = ortak.map(il => [a[il]?.[k], b[il]?.[k]]).filter(([x, y]) => x != null && y != null && (S.mod !== "oran" || x > 0 || y > 0));
    if (!ciftler.length) return "";
    const art = ciftler.filter(([x, y]) => farkPuan(y, x) > 0).length, az = ciftler.filter(([x, y]) => farkPuan(y, x) < 0).length;
    return `${S.mod === "oran" ? esc(S.parti) + " oy oranı" : "Katılım"} ${art} ilde arttı, ${az} ilde azaldı (${kar})`;
  }
  return "";
}
function yilBuyuk() {
  const el = document.getElementById("yilBuyuk");
  if (!el) return;
  el.innerHTML = `<b>${esc(YA(S.yil))}</b><span>${esc(GRUPLAR[S.grup].ad)}${zamanDonem(S.yil) ? " · ayrıntı: " + esc(zamanDonem(S.yil).toLocaleLowerCase("tr-TR")) : ""}</span>`
    + (OYNAT.ozet ? `<span class="ozet-satir">${OYNAT.ozet}</span>` : "");
  el.classList.toggle("gorunur", !!(OYNAT.aktif || OYNAT.adim || IZLE.aktif));  // undefined zorlamasız toggle olur (her çağrıda açıp kapatıyordu)
  document.getElementById("duzey").classList.toggle("oynatma", OYNAT.aktif);
}
const bekle = ms => new Promise(r => setTimeout(r, ms));
// ---------- oynatma aralığı (başlangıç–bitiş) ----------
// Oynatma ve "Zaman içinde izle" yalnız seçilen aralıkta döner (önceki/sonraki ve eksende tıklama tüm yıllarda serbest).
// Seçilebilen yıllar haritası boyanan yıllar (1963–77 yalnız Türkiye toplamı: dışarıda). Adres: aralik=1984~2024.
const ARALIK = { bas: null, son: null };
const aralikSecenek = () => sirali().filter(k => !trYili(k));
const aralikVar = () => ARALIK.bas != null && ARALIK.son != null;
const aralikYillar = () => {
  const ys = sirali();
  if (!aralikVar()) return ys;
  const a = ys.indexOf(ARALIK.bas), b = ys.indexOf(ARALIK.son);
  return a < 0 || b < 0 ? ys : ys.slice(a, b + 1);
};
function aralikAyarla(bas, son) {
  const ys = sirali();
  if (bas == null || son == null || !ys.includes(bas) || !ys.includes(son)) { ARALIK.bas = ARALIK.son = null; }
  else {
    if (ys.indexOf(bas) > ys.indexOf(son)) [bas, son] = [son, bas];  // ters seçilirse sıra düzelir
    const tum = aralikSecenek();
    // bütün aralık seçildiyse aralık yok sayılır (adres kısa kalsın)
    if (bas === tum[0] && son === tum.at(-1)) ARALIK.bas = ARALIK.son = null; else { ARALIK.bas = bas; ARALIK.son = son; }
  }
  zamanCizgisi(); hashYaz();
}
function aralikPencere(ac) {
  const el = document.getElementById("aralikPop"), d = document.querySelector("#zaman .aralik-ac");
  if (ac === undefined) ac = el.hidden;
  el.hidden = !ac;
  d?.setAttribute("aria-expanded", ac);
  if (!ac) return;
  const ys = aralikSecenek(), sec = (id, v) => `<select id="${id}">${ys.map(k => `<option value="${k}"${k === v ? " selected" : ""}>${esc(YA(k))}</option>`).join("")}</select>`;
  el.innerHTML = `<div class="ap-ust">Oynatma aralığı</div>
    <label>Başlangıç ${sec("aralikBas", ARALIK.bas ?? ys[0])}</label>
    <label>Bitiş ${sec("aralikSon", ARALIK.son ?? ys.at(-1))}</label>
    <div class="ap-alt"><button type="button" class="baglanti" id="aralikTum">Tümü</button><button type="button" class="liste-git" id="aralikTamam">Tamam</button></div>`;
  const oku = () => aralikAyarla(anahtarOku(el.querySelector("#aralikBas").value), anahtarOku(el.querySelector("#aralikSon").value));
  el.querySelector("#aralikBas").onchange = oku; el.querySelector("#aralikSon").onchange = oku;
  el.querySelector("#aralikTum").onclick = () => { aralikAyarla(null, null); aralikPencere(false); };
  el.querySelector("#aralikTamam").onclick = () => { oku(); aralikPencere(false); document.querySelector("#zaman .aralik-ac")?.focus(); };
  el.querySelector("#aralikBas").focus();
}
function aralikKur() {
  document.addEventListener("click", e => {
    const el = document.getElementById("aralikPop");
    if (!el.hidden && !el.contains(e.target) && !e.target.closest(".aralik-ac")) aralikPencere(false);
  });
  document.getElementById("aralikPop").addEventListener("keydown", e => {
    if (e.key === "Escape") { aralikPencere(false); document.querySelector("#zaman .aralik-ac")?.focus(); e.stopPropagation(); }
  });
}
// Oynatmada sonraki yıl beklenirken: o yılın iller/ilçeler ve seçili il + ekrandaki illerin dosyaları arkadan yüklenir
function yilHazirla(y) {
  ozYukle(y).then(oz => {
    if (oz.yalniz_turkiye) return;
    if (duzey() !== "il" || S.sec.il) ilcYukle(y).catch(() => {});
    if (S.sec.il) ilYukle(S.sec.il, y).catch(() => {});
    if (!oz.arsiv) gorunenIller().forEach(il => ilYukle(il, y).catch(() => {}));
  }).catch(() => {});
}
async function oynat() {
  if (S.mod === "degisim") return;
  const ys = aralikYillar();
  OYNAT.aktif = true; OYNAT.mod = MOD.istenen || S.mod; OYNAT.parti = S.parti; OYNAT.ozet = "";
  const oturum = ++OYNAT.oturum;
  const surer = () => OYNAT.aktif && OYNAT.oturum === oturum;
  let i = ys.indexOf(S.yil);
  if (i < 0 || i === ys.length - 1) i = -1;  // sondaysa baştan
  zamanCizgisi(); yilBuyuk();
  let onceki = null;
  while (surer() && ++i < ys.length) {
    const t0 = performance.now();
    S.yil = ys[i]; S.mod = OYNAT.mod; S.parti = OYNAT.parti;
    await hepsi();
    if (!surer()) break;  // beklerken durduruldu ya da yeni oturum başladı: bu kare yazılmaz
    OYNAT.ozet = yilOzeti(onceki, S.yil); onceki = S.yil; yilBuyuk();
    if (i + 1 < ys.length) yilHazirla(ys[i + 1]);  // sonraki yılın verisini (ekrandaki iller dahil) önceden yükle
    // harita çizilsin (altlık yanıt vermezse en çok 8 sn beklenir)
    await Promise.race([new Promise(r => map.loaded() ? r() : map.once("idle", r)), bekle(8000)]);
    await bekle(Math.max(0, HIZLAR[OYNAT.hiz].ms - (performance.now() - t0)));
  }
  if (OYNAT.oturum !== oturum) return;  // yeni oturum sürüyor; onun durumu bozulmasın
  OYNAT.aktif = false;
  zamanCizgisi(); yilBuyuk();
}
