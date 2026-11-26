// Seçim Atlası · 06-kartlar.js — kart yapı taşları, oy payı şeridi, meclis, kartlar, iki yeri karşılaştırma.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- paneller ----------
// Sonuç özeti: birinci (yerel yarışın tamamında "kazanan"), oy oranı, ikinciyle fark. Sıralamadan çıkarılması gerekmesin.
// Yenilenen seçim (ör. 2 Haziran 2024): gösterilen sonuç yenilemedir; iptal edilen ilk sonuç arşiv olarak açılır
// Yenilenen ama sonucu açık veride olmayan yarış (2009): neden "sonuç yok" olduğunu söyler
const yenilemeYok = (yy, tur) => yy && yy.turler.includes(Number(tur))
  ? `<div class="yenileme"><b>Sonuç yok:</b> bu belediyede ${esc(yy.iptal_tarih)} ${tur == 3 ? "belediye meclisi" : "belediye başkanlığı"} seçimi iptal edildi, ${esc(yy.tarih)} günü yenilendi. Yenileme sonucu YSK Açık Veri'de yayımlanmamış (iptal edilen sonuç da veride yok). Yenilenen yerlerin listesi: basın haberleri, YSK kaynaklı.</div>` : "";
function yenilemeKutu(u, birimAd) {
  const y = u?.yenileme;
  if (!y) return "";
  const i = y.iptal;
  const ipt = i ? `<details class="iptal"><summary>İptal edilen ${esc(y.iptal_tarih)} sonucu</summary>
    <p class="muted" style="margin:6px 0">Toplamlara girmez; arşiv. Katılım ${pct(100 * i.oy_kullanan / i.secmen)} · seçmen ${fmt.format(i.secmen)} · geçerli oy ${fmt.format(i.gecerli)}</p>
    <ul class="list">${i.oylar.map(([a, o]) => `<li><span><span class="sw-inline" style="background:${renkOf(a)}"></span>${esc(etiket(a))}</span><span>${pct(100 * o / i.gecerli)} · ${fmt.format(o)}</span></li>`).join("")}</ul></details>` : "";
  return `<div class="yenileme"><b>Yenilenen seçim:</b> ${esc(y.iptal_tarih)} seçimi YSK kararıyla iptal edildi; ${birimAd ? esc(birimAd) + " için " : ""}gösterilen sonuç <b>${esc(y.tarih)}</b> yenileme seçimidir.${ipt}</div>`;
}
function ozetSatir(u, adayFn, kazanir) {
  if (!u?.oylar?.length || u.sandalye_verisi) return "";
  const [a1, o1] = u.oylar[0], p1 = pay(u, a1, o1), ik = u.oylar[1], p2 = ik ? pay(u, ik[0], ik[1]) : null;
  const ad = adayFn ? adayFn(a1) : null, alt = adayAlt(ad);
  const fark = ik ? `İkinci ${esc(etiket(ik[0], adayFn ? adayFn(ik[0]) : null))} ${pct(p2)} · fark <b>${farkPuan(p1, p2).toLocaleString("tr-TR", { maximumFractionDigits: 1, minimumFractionDigits: 1 })} puan</b>` : "Tek aday/liste";
  return `<div class="ozet" style="--parti:${renkOf(a1)}"><div class="ozet-ust"><span class="sw" style="background:${renkOf(a1)}"></span><span class="k">${kazanir ? "Kazanan" : "Birinci"}</span></div>
    <div class="ozet-ad"><b>${esc(etiket(a1, ad))}</b>${alt ? ` <span class="aday">${esc(alt)}</span>` : ""}<span class="ozet-pct">${pct(p1)}</span></div>
    <div class="ozet-alt">${fark}</div></div>`;
}
// Parti oyları toplamı ≠ geçerli oy: kaynakta tutarsızlık (ör. 2009'da 7 sandıkta YSK açık verisinin kendisi). Değerler
// kaynaktaki gibi kalır; birimin kendisinde görünür uyarı (bilinen farklar tests/toplam_istisna.json'da kayıtlı).
const toplamFark = u => !u?.oylar?.length || u.oran || u.ortalama_oy || u.sandalye_verisi || u.gecerli == null ? 0 : u.oylar.reduce((s, o) => s + o[1], 0) - u.gecerli;
function tutarsizRozet(u) {
  const f = toplamFark(u);
  if (!f) return "";
  const kay = OZ()?.sadece_il || OZ()?.arsiv ? "kaynak tablodaki" : OZ()?.tutanak ? "tutanaklardaki" : "YSK Açık Veri'deki sandık sonuçlarındaki";
  return `<div class="badges sonucta">` + rozet("warn", `<b>Kaynak toplamları tutarsız:</b> parti oylarının toplamı (${fmt.format(u.gecerli + f)}) geçerli oydan (${fmt.format(u.gecerli)}) ${fmt.format(Math.abs(f))} ${f > 0 ? "fazla" : "eksik"}. Değerler ${kay} gibidir, düzeltilmedi; oranlar geçerli oya göre, toplamları %100 etmez.`) + "</div>";
}
function barlar(u, n, adayFn) {
  const oylar = u.oylar, ust = oylar.slice(0, n), kalan = oylar.slice(n).reduce((s, o) => s + o[1], 0);
  let h = ust.map(([ad, oy]) => {
    const p = pay(u, ad, oy) ?? 0, a = adayFn ? adayFn(ad) : null, alt = adayAlt(a);
    return `<div class="bar"><span class="ad"><span class="sw" style="background:${renkOf(ad)}"></span>${esc(etiket(ad, a))}</span><span class="yuzde">${pct(p)}</span>
      <span class="alt">${alt ? esc(alt) : ""}</span><span class="sayi">${u.ortalama_oy ? "ort. " : ""}${fmt.format(oy)}${u.sandalye_verisi ? " mv" : ""}</span>
      <div class="track"><div class="fill" style="width:${p}%;background:${renkOf(ad)}"></div></div></div>`;
  }).join("");
  if (kalan) h += `<div class="bar diger"><span class="ad">Diğer ${oylar.length - n} aday/parti</span><span class="yuzde">${pct(u.oran ? oylar.slice(n).reduce((s, o) => s + (u.oran[o[0]] || 0), 0) : 100 * kalan / u.gecerli)}</span>
      <span class="alt"></span><span class="sayi">${u.ortalama_oy ? "" : fmt.format(kalan)}</span></div>`;
  // 2018/2023 milletvekili: yalnız ittifak işaretli oylar partilere dağıtılmaz; YSK'nın ilan ettiği parti toplamları dağıtılmış hâlidir
  if (oylar.some(([ad]) => ad.endsWith("(yalnız ittifak)")))
    h += `<p class="muted ittifak-not">Doğrudan parti oyları: yalnız ittifak işaretlenen oylar ayrı satırda, partilere dağıtılmadı. YSK'nın ilan ettiği parti toplamları bu oyları ittifak partilerine dağıtır, o yüzden biraz daha yüksektir. Sandalye hesabında dağıtım yapılır.</p>`;
  return `<div class="bars">${h}</div>${tutarsizRozet(u)}`;
}
// Değişim modunda: iki yılın oranları ve farkı (partiler; bağımsız adaylar yıllar arası karşılaştırılmaz)
function karsilastirma(uYeni, uEski, il) {
  if (S.secim === "ana" && il != null) {
    const a = OZ(YENI)?.iller[il]?.ana, b = OZ(ESKI)?.iller[il]?.ana;
    if (a && b && a !== b) return `<p class="empty">Ana yarış türü farklı: ${YA(ESKI)} ${esc(OZ().tur_ad[b])}, ${YA(YENI)} ${esc(OZ().tur_ad[a])}. Karşılaştırılamaz; belediye başkanlığı ya da meclisi seçin.</p>`;
  }
  if (!uYeni && !uEski) return `<p class="empty">İki yılda da sonuç yok.</p>`;
  if (!uEski) return `<p class="empty">${yerde(ESKI)} bu birim için karşılaştırılabilir sonuç yok.</p>`;
  if (!uYeni) return `<p class="empty">${yerde(YENI)} bu birim için sonuç yok.</p>`;
  const kanonik = a => [a, ...(TAKMA[a] || [])].find(x => uYeni.oylar.some(o => o[0] === x)) || a;
  const adlar = [...new Set([...uYeni.oylar, ...uEski.oylar].map(o => o[0]).filter(a => PARTILER.has(a) || adaySecimi(YENI)).map(kanonik))];
  const rows = adlar.map(a => ({ a, y: oyOf(uYeni, a) ? oranOf(uYeni, a) : null, e: oyOf(uEski, a) ? oranOf(uEski, a) : null }))
    .map(r => ({ ...r, d: r.y != null && r.e != null ? farkPuan(r.y, r.e) : null }))
    .sort((x, z) => (z.y ?? -1) - (x.y ?? -1)).slice(0, 10);
  return `<table class="cmp"><thead><tr><th style="text-align:left">${adaySecimi(YENI) ? "Aday / seçenek" : "Parti"}</th><th>${YA(ESKI)}</th><th>${YA(YENI)}</th><th>Değişim</th></tr></thead><tbody>
    ${rows.map(r => `<tr${r.a === S.parti ? ' style="font-weight:600"' : ""}><td style="text-align:left"><span class="sw-inline" style="background:${renkOf(r.a)}"></span>${esc(r.a)}</td>
      <td>${r.e == null ? '<span class="muted">yok</span>' : pct(r.e)}</td><td>${r.y == null ? '<span class="muted">yok</span>' : pct(r.y)}</td><td>${puan(r.d)}</td></tr>`).join("")}</tbody></table>
    <p class="muted" style="margin:4px 0 0">"yok": o yıl bu birimde oyu yok (aday/liste göstermemiş olabilir); değişim hesaplanmaz.</p>
    ${uEski.secmen && uYeni.secmen ? "" : "<!--"}<p class="muted" style="margin:6px 0 0">Katılım ${pct(100 * uEski.oy_kullanan / uEski.secmen)} → ${pct(100 * uYeni.oy_kullanan / uYeni.secmen)} · seçmen ${fmt.format(uEski.secmen)} → ${fmt.format(uYeni.secmen)}</p>${uEski.secmen && uYeni.secmen ? "" : "-->"}
    ${secmenUyari(uYeni, uEski) ? rozet("warn", `<b>Dikkat:</b> kayıtlı seçmen sayısı ${yerden(ESKI)} ${yere(YENI)} ${pct(100 * (uYeni.secmen / uEski.secmen - 1), 0)} değişti; birim bölünmüş, birleşmiş ya da sınırı değişmiş olabilir. Karşılaştırmayı temkinli okuyun.`) : ""}`;
}
// Seçmen sayısı %40'tan fazla azalmış ya da %60'tan fazla artmışsa sınır değişikliği şüphesi (veriden ölçülen eşik)
function secmenUyari(uYeni, uEski) {
  if (!uYeni?.secmen || !uEski?.secmen) return false;
  const r = uYeni.secmen / uEski.secmen;
  return r < 0.6 || r > 1.6;
}
const kv = u => `<div class="kv"><div><div class="k">Seçmen</div><div class="v">${u.secmen == null ? "–" : fmt.format(u.secmen)}</div></div>
  <div><div class="k">Katılım</div><div class="v">${u.secmen && u.oy_kullanan != null ? pct(100 * u.oy_kullanan / u.secmen) : "–"}</div></div>
  ${u.mv != null ? `<div><div class="k">Milletvekili</div><div class="v">${fmt.format(u.mv)}</div></div>` : `<div><div class="k">Sandık</div><div class="v">${u.sandik == null ? "–" : fmt.format(u.sandik)}</div></div>`}</div>`;
// İlin çıkardığı milletvekilleri (TÜİK yayını, 1950–2007)
const BAGIMSIZ_TOP = "Bağımsızlar (toplam)";
const sandalyeler = u => !u?.sandalye_verisi && u?.sandalye && Object.keys(u.sandalye).length
  ? `<h3 style="margin-top:14px">Çıkardığı milletvekilleri</h3>${sayListe(Object.entries(u.sandalye).sort((a, b) => b[1] - a[1]))}` : "";
const rozet = (cls, html) => `<div class="badge ${cls}">${html}</div>`;
// ---------- oy payı özet şeridi ----------
// Tek yatay çubuk: partiler (≥ %1,5) kendi renginde, renksizler ayrı gri tonlarında, kalanlar "Diğer". Oranlar pay()
// ile (1950–57'de yayının yüzdeleri). Oy olmayan / sandalye temelli birimlerde gösterilmez.
const SERIT_GRI = ["#b4b2ab", "#857f76", "#d3cec5", "#69645d", "#a29d94"];
function serit(u, baslik, elli = false) {
  if (!u?.oylar?.length || u.sandalye_verisi || !(u.gecerli || u.oran)) return "";
  const pp = u.oylar.map(([ad, v]) => [ad, pay(u, ad, v) ?? 0]).filter(([, p]) => p > 0).sort((a, b) => b[1] - a[1]);
  const ana = pp.filter(([ad, p]) => p >= 1.5 && !ad.endsWith("(yalnız ittifak)")).slice(0, 8);
  const dig = Math.max(0, 100 - ana.reduce((s, x) => s + x[1], 0));
  let g = 0;
  const renk = ad => renkOf(ad) === DIGER ? SERIT_GRI[g++ % SERIT_GRI.length] : renkOf(ad);
  const dilim = ana.map(([ad, p]) => ({ ad, p, renk: renk(ad) }));
  if (dig >= 0.05) dilim.push({ ad: "Diğer", p: dig, renk: TEMA_RENK[tema()].digerSerit, diger: true });
  const top = dilim.reduce((s, d) => s + d.p, 0);
  const segs = dilim.map(d => `<span class="seg-d${d.diger ? " dig" : ""}" style="width:${(100 * d.p / top).toFixed(2)}%;background:${d.renk}" title="${esc(etiket(d.ad))} · ${pct(d.p)}">${d.p >= 7 ? `<i>${pct(d.p, d.p >= 10 ? 1 : 0)}</i>` : ""}</span>`).join("");
  const lej = dilim.filter(d => !d.diger).slice(0, 6).map(d => `<span><span class="sw-inline" style="background:${d.renk}"></span>${esc(etiket(d.ad))} <b>${pct(d.p)}</b></span>`).join("");
  return `<div class="serit-kutu"><div class="serit-bas">${esc(baslik)}</div>
    <div class="serit">${segs}${elli ? '<span class="elli" title="%50"></span>' : ""}</div>
    <div class="serit-lej">${lej}</div></div>`;
}

// ---------- meclis yarım dairesi ----------
// Her milletvekili bir nokta; sıralar içten dışa yarıçapla orantılı sayıda koltuk, koltuklar açıya göre soldan sağa
// sıralanıp partilere sırayla verilir (her parti bir dilim). Partiler sandalye sayısına göre, bağımsızlar sonda.
// Sandalye dağılımı yayımlanmamış yıllarda (1923–1943) bütün koltuklar tek renk, açıkça yazılı.
// Etkileşim (meclisBagla): bir partinin noktalarının üstüne gelmek ya da partiye / lejanttaki adına dokunmak o partiyi
// öne çıkarır, diğerleri soluklaşır; ortada adı, sayısı ve payı yazar. Noktalar arası boşluk da partiye aittir (saydam
// kalın kenar): önceden imleç boşluğa gelince o parti de soluyor, telefonda dokunma "üstünde" hâlinde takılı kalıyordu.
const MECLIS = { sec: null };  // dokunarak seçilen parti (yıl değişse de aynı adla korunur)
function meclis(u) {
  const N = u?.sandalye && Object.keys(u.sandalye).length ? Object.values(u.sandalye).reduce((a, b) => a + b, 0) : u?.mv;
  if (!N) return "";
  const dagilimYok = !(u.sandalye && Object.keys(u.sandalye).length);
  const parca = dagilimYok ? [["Partiye dağılım yayımlanmamış", N]]
    : Object.entries(u.sandalye).sort((a, b) => (a[0] === BAGIMSIZ_TOP) - (b[0] === BAGIMSIZ_TOP) || b[1] - a[1]);
  const W = 340, H = 184, cx = W / 2, cy = H - 6, Rd = 160, Ri = Rd * 0.5;
  const R = Math.max(3, Math.round(Math.sqrt(N / 3.2)));
  const r = Array.from({ length: R }, (_, i) => Ri + (Rd - Ri) * i / (R - 1));
  const tr = r.reduce((a, b) => a + b, 0);
  const n = r.map(x => Math.max(1, Math.round(N * x / tr)));
  n[R - 1] += N - n.reduce((a, b) => a + b, 0);
  const koltuk = [];
  r.forEach((ri, i) => { for (let k = 0; k < n[i]; k++) { const th = n[i] === 1 ? Math.PI / 2 : Math.PI * (1 - k / (n[i] - 1)); koltuk.push({ x: cx + ri * Math.cos(th), y: cy - ri * Math.sin(th), th, ri }); } });
  koltuk.sort((a, b) => b.th - a.th || a.ri - b.ri);
  const sira = (Rd - Ri) / (R - 1), yay = Math.PI * Rd / n[R - 1];
  const rr = Math.min(sira * 0.4, yay * 0.4);
  const kenar = Math.max(1, Math.min(sira, yay) - 2 * rr + 1).toFixed(2);  // saydam kenar: noktalar arası boşluk da partiye ait
  // renksiz partiler (parti paletinde olmayanlar) sırayla açık/koyu gri tonları alır; dilimler ayırt edilsin
  const GRI = ["#b4b2ab", "#857f76", "#d3cec5", "#69645d", "#a29d94"];
  let g = 0;
  const renkler = Object.fromEntries(parca.map(([ad]) => [ad, dagilimYok ? "#b8b2a7" : renkOf(ad) === DIGER ? GRI[g++ % GRI.length] : renkOf(ad)]));
  const pay = k => (100 * k / N).toLocaleString("tr-TR", { maximumFractionDigits: 1 });
  let i = 0;
  const gruplar = parca.map(([ad, k], j) => {
    const c = koltuk.slice(i, i + k).map(s => `<circle cx="${s.x.toFixed(1)}" cy="${s.y.toFixed(1)}" r="${rr.toFixed(2)}"/>`).join("");
    i += k;
    return `<g class="mp" data-p="${j}" data-ad="${esc(etiket(ad))}" data-k="${k}" data-pay="${pay(k)}" fill="${renkler[ad]}" stroke="transparent" stroke-width="${kenar}">`
      + `<title>${esc(etiket(ad))} · ${k} milletvekili (%${pay(k)})</title>${c}</g>`;
  }).join("");
  const cog = Math.floor(N / 2) + 1, ilk = parca[0];
  // çoğunluk çizgisi: yayın tepesinde (koltuklar açıya göre sıralı; çizgiyi geçen dilim yarıdan fazlasıdır)
  const cizgi = dagilimYok ? "" : `<line class="m-cog" x1="${cx}" y1="${cy - Ri + 6}" x2="${cx}" y2="${cy - Rd - 6}"/>`;
  const lej = dagilimYok ? `<p class="muted" style="margin:6px 0 0">Yayın bu seçimde sandalyelerin partilere dağılımını vermiyor; yalnız toplam.</p>`
    : `<ul class="list meclis-lej">${parca.map(([ad, k], j) => `<li><button type="button" data-p="${j}" aria-pressed="false" title="${esc(etiket(ad))}: ${k} milletvekili (%${pay(k)})">`
      + `<span class="ad"><span class="sw-inline" style="background:${renkler[ad]}"></span>${esc(etiket(ad))}</span><span class="say"><b>${k}</b> <span class="m">%${pay(k)}</span></span></button></li>`).join("")}</ul>`;
  return `<h3 style="margin-top:14px">Meclis · ${fmt.format(N)} milletvekili</h3>
    <svg class="meclis${dagilimYok ? " dagilimsiz" : ""}" viewBox="0 0 ${W} ${H}" role="img" data-n="${N}" data-cog="${cog}" aria-label="Meclis dağılımı: ${esc(parca.map(([a, k]) => `${etiket(a)} ${k}`).join(", "))}">${cizgi}${gruplar}
      <text x="${cx}" y="${cy - 26}" text-anchor="middle" class="m-say">${fmt.format(N)}</text>
      <text x="${cx}" y="${cy - 8}" text-anchor="middle" class="m-alt">${dagilimYok ? "milletvekili" : `çoğunluk ${fmt.format(cog)}`}</text>
    </svg>${dagilimYok ? "" : `<p class="muted meclis-ozet">${ilk[1] >= cog ? `<b>${esc(etiket(ilk[0]))}</b> tek başına çoğunlukta (${ilk[1]} / ${fmt.format(N)})` : `Hiçbir parti tek başına çoğunlukta değil (en büyük: ${esc(etiket(ilk[0]))}, ${ilk[1]})`}</p>`}${lej}`;
}
// Kart çizildikten sonra: üstüne gelme, dokunma ve klavye; seçim aynı adla yıllar arasında korunur
function meclisBagla(el) {
  const svg = el.querySelector("svg.meclis:not(.dagilimsiz)");
  if (!svg) return;
  const gs = [...svg.querySelectorAll("g.mp")], btn = [...el.querySelectorAll(".meclis-lej button")];
  const [say, alt] = svg.querySelectorAll("text");
  const N = Number(svg.dataset.n), cog = Number(svg.dataset.cog);
  let ustte = null;
  const ciz = () => {
    const j = ustte ?? gs.findIndex(g => g.dataset.ad === MECLIS.sec), g = j >= 0 ? gs[j] : null;
    svg.classList.toggle("odak", !!g);
    gs.forEach((x, k) => x.classList.toggle("aktif", k === j));
    btn.forEach((b, k) => b.setAttribute("aria-pressed", gs[k]?.dataset.ad === MECLIS.sec));
    say.textContent = g ? fmt.format(Number(g.dataset.k)) : fmt.format(N);
    alt.textContent = g ? `${g.dataset.ad} · %${g.dataset.pay}` : `çoğunluk ${fmt.format(cog)}`;
  };
  const sec = j => { const ad = gs[j]?.dataset.ad; MECLIS.sec = MECLIS.sec === ad ? null : ad; ustte = null; ciz(); };
  gs.forEach((g, j) => {
    g.addEventListener("pointerenter", e => { if (e.pointerType === "mouse") { ustte = j; ciz(); } });
    g.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") { ustte = null; ciz(); } });
    g.addEventListener("click", () => sec(j));
  });
  btn.forEach(b => {
    const j = Number(b.dataset.p);
    b.addEventListener("pointerenter", e => { if (e.pointerType === "mouse") { ustte = j; ciz(); } });
    b.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") { ustte = null; ciz(); } });
    b.addEventListener("click", () => sec(j));
  });
  ciz();
}
const yilNotlari = (filt = () => true) => (OZ()?.notlar || []).filter(filt).map(n => rozet("", `<b>${YA(S.yil)}:</b> ${esc(n)}`)).join("");
function crumbs() {
  const p = [`<button data-up="turkiye">Türkiye</button>`];
  if (yalnizTr()) return `<div class="crumbs">${p.join(" ")}</div>`;
  const { il, ilce, m, belde } = S.sec;
  const ilAd = OZ(YENI)?.iller[il]?.ad || OZ()?.iller[il]?.ad, c = ILC(YENI)?.[ilce] || ILC()?.[ilce] || ILC(ESKI)?.[ilce];
  if (il) p.push(`<span class="sep">›</span>`, ilce || m ? `<button data-up="il">${esc(ilAd)}</button>` : `<b>${esc(ilAd)}</b>`);
  if (ilce && c) p.push(`<span class="sep">›</span>`, m || belde ? `<button data-up="ilce">${esc(c.ad)}</button>` : `<b>${esc(c.ad)}</b>`);
  if (belde && !m) p.push(`<span class="sep">›</span>`, `<b>${esc(baslik(beldeBul(il, ilce, belde, S.mod === "degisim" ? YENI : S.yil)?.ad || "Belde"))}</b>`);
  if (m) p.push(`<span class="sep">›</span>`, `<b>${esc(mahDosya(il, m)?.muhtarlik[m]?.ad || "")}</b>`);
  return `<div class="crumbs">${p.join(" ")}</div>`;
}
function kazananSay(units) {
  const say = {};
  units.forEach(u => { const d = deger(u); if (d) say[d.kazanan] = (say[d.kazanan] || 0) + 1; });
  return Object.entries(say).sort((a, b) => b[1] - a[1]);
}
// Sayım listesi (il/ilçe sayısı, milletvekili): ad, en büyüğe göre küçük çubuk, sayı
const sayListe = say => {
  const enb = Math.max(1, ...say.map(x => x[1]));
  return `<ul class="list say">${say.map(([p, n]) => `<li><span class="ad"><span class="sw-inline" style="background:${renkOf(p)}"></span>${esc(etiket(p))}</span><span class="mini" aria-hidden="true"><i style="width:${(100 * n / enb).toFixed(1)}%;background:${renkOf(p)}"></i></span><b>${fmt.format(n)}</b></li>`).join("")}</ul>`;
};
const baslikYil = () => S.mod === "degisim" ? `${YA(ESKI)} → ${YA(YENI)}` : YA(S.yil);
const trNot = (...us) => us.filter(u => u?.kaynak_notu).map(u => rozet("", esc(u.kaynak_notu))).join("");
// YSK kesin ilanı ile açık veri sandık toplamı arasındaki fark: düzeltilmez, kaynağıyla gösterilir
function resmiFark(r) {
  if (!r) return "";
  const ad = { oy_kullanan: "Oy kullanan", gecerli: "Geçerli oy" };
  return `<div class="yenileme"><b>YSK ilanıyla fark:</b> bu toplamlar YSK Açık Veri sandık sonuçlarından. İlan edilen kesin sonuç biraz farklı (${esc(r.kaynak)}):
    <ul class="list" style="margin-top:6px">${r.alanlar.map(([k, b, y]) => `<li><span>${esc(ad[k] || etiket(k))}</span><span>açık veri ${b == null ? "–" : fmt.format(b)} · ilan ${fmt.format(y)}${b == null ? "" : ` (${y - b > 0 ? "+" : ""}${fmt.format(y - b)})`}</span></li>`).join("")}</ul></div>`;
}
function kartGenelTurkiye() {
  const O = OZ(), T = O.turkiye, tur = String(O.iller[Object.keys(O.iller)[0]].ana), yi = T[tur], yd = T[tur + "_yurtdisi"], top = T[tur + "_toplam"];
  const itt = yi.oylar.some(o => o[0].endsWith("(yalnız ittifak)"));
  const eskiIl = (O.eski_iller || []).length ? `<h3 style="margin-top:14px">Bugün il olmayan iller</h3><ul class="list">${O.eski_iller.map(e => `<li><span>${esc(e.ad)} <span class="muted">· bugün ${esc(e.bugun_il)} sınırları içinde</span></span><span>${e.mv} mv</span></li>`).join("")}</ul>` : "";
  if (O.sadece_il) return `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">${esc(O.secim)}</div>
    ${serit(yi, "Oy payı · Türkiye")}${meclis(yi)}
    ${O.parti_yok ? "" : `<h3 style="margin-top:12px">İl bazında birinci (il sayısı${O.oy_yok ? ", milletvekili çoğunluğu" : ""})</h3>${sayListe(kazananSay(Object.keys(O.iller).map(k => ilUnit(k))))}`}
    <h3 style="margin-top:14px">Türkiye toplamı · ${yi.il_sayisi} il</h3>${kv(yi)}${O.parti_yok ? '<p class="muted">Yayın milletvekillerinin partiye dağılımını vermiyor.</p>' : barlar(yi, 7)}${eskiIl}
    <div class="badges">${kaynakRozet(yi)}${yilNotlari()}</div>`;
  return `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">${esc(O.tur_ad[tur])}</div>
    ${serit(top || yi, `Oy payı · Türkiye${top ? " (yurt içi + yurt dışı)" : ""}`, tur !== "8")}
    ${tur === "8" ? meclis((top || yi).sandalye ? (top || yi) : yi) : ""}
    <h3 style="margin-top:12px">İl bazında birinci (il sayısı)</h3>${sayListe(kazananSay(Object.keys(O.iller).map(k => ilUnit(k))))}
    ${top ? `<h3 style="margin-top:14px">Toplam (yurt içi + yurt dışı)</h3><div class="kv"><div><div class="k">Oy kullanan</div><div class="v">${fmt.format(top.oy_kullanan)}</div></div>
      <div><div class="k">Geçerli</div><div class="v">${fmt.format(top.gecerli)}</div></div></div>${barlar(top, 6)}` : ""}
    ${resmiFark(T.resmi_fark)}
    <h3 style="margin-top:14px">Yurt içi · ${yi.il_sayisi} il (haritadaki)</h3>${kv(yi)}${barlar(yi, 6)}
    ${yd ? `<h3 style="margin-top:14px">Yurt dışı</h3><p class="muted" style="margin:0 0 6px">Geçerli oy ${fmt.format(yd.gecerli)} · ülkelerdeki sandıklar ${fmt.format(yd.ulkeler || 0)} + gümrük kapıları ${fmt.format(yd.gumruk || 0)}. Yalnız toplam yayımlanır; haritada yoktur.</p>${barlar(yd, 4)}` : ""}
    <div class="badges">${itt ? rozet("", "<b>İttifak oyu:</b> yalnız ittifak işaretlenmiş oylar ayrı satırdır; YSK'nın sandalye hesabındaki gibi partilere dağıtılmaz. Parti oranları bu nedenle YSK'nın dağıtılmış oranlarından biraz düşük olabilir.") : ""}
      ${adaySecimi() && O.tur_ad[tur].startsWith("Cumhur") ? rozet("", "Aday rengi, adayı gösteren partinin rengidir; renksiz adaylar gri. 2014'te İhsanoğlu CHP ve MHP'nin ortak adayıydı: ayrı renk (camgöbeği).") : ""}${yilNotlari()}</div>`;
}
// 1963–1977: yalnız Türkiye toplamı; partilerin oyu ve kazandığı üyelik/başkanlık sayısı (kaynak tablodaki gibi)
function kartTurkiyeYalniz() {
  const O = OZ(), t = S.secim === "ana" ? "4" : S.secim, u = O.turkiye[t];
  let h = `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">${esc(O.tur_ad[t])}${S.secim === "ana" ? " (ana yarış)" : ""} · yalnız Türkiye toplamı</div>`;
  if (!u) return h + `<p class="empty">${YA(S.yil)} ${esc(O.tur_ad[t].toLocaleLowerCase("tr-TR"))} tablosu YSK arşivinde bulunamadı.</p><div class="badges">${yilNotlari()}</div>`;
  const ks = Object.entries(u.sandalye || {}).sort((a, b) => b[1] - a[1]), kt = ks.reduce((s, [, n]) => s + n, 0);
  h += serit(u, t === "4" ? "İl genel meclisi · Türkiye toplamı" : "Tüm belediyelerin oy toplamı") + kv(u) + barlar(u, 12)
    + `<h3 style="margin-top:14px">Kazanılan ${esc(u.sandalye_ad)} · ${fmt.format(kt)}</h3><ul class="list">${ks.map(([a, n]) =>
      `<li><span><span class="sw-inline" style="background:${renkOf(a)}"></span>${esc(etiket(a))}</span><span>${fmt.format(n)}</span></li>`).join("")}</ul>`;
  const sec = S.sec.il ? baslik(OZ(SINIR_YILI)?.iller[S.sec.il]?.ad || "") : "";
  return h + (sec ? `<p class="muted">${esc(sec)} seçili: ${YA(S.yil)} için il sonucu yok. Başka bir yıla geçince ${esc(sec)} kartına dönülür.</p>` : "")
    + `<div class="badges">${rozet("", "Haritada il sonucu yok: YSK arşivindeki tablo yalnız Türkiye toplamını veriyor.")}${trNot(u)}${yilNotlari()}</div>`;
}
function kartTurkiye() {
  const O = OZ(), T = O.turkiye;
  if (yalnizTr() && S.mod !== "degisim") return kartTurkiyeYalniz();
  if (genel() && S.mod !== "degisim") return kartGenelTurkiye();
  if (S.mod === "degisim") {
    const kart = t => `<h3 style="margin-top:14px">${esc(O.tur_ad[parseInt(t)])} · Türkiye toplamı${t.endsWith("_toplam") ? " (yurt içi + yurt dışı)" : ""}</h3>${karsilastirma(OZ(YENI).turkiye[t], OZ(ESKI).turkiye[t])}`;
    return `<h2>Türkiye</h2><div class="muted">Değişim ${YA(ESKI)} → ${YA(YENI)} · ${esc(S.parti)}</div>` +
      (genel(YENI) ? kart(Object.keys(OZ(YENI).turkiye).find(k => k.endsWith("_toplam")) || String(OZ(YENI).iller[Object.keys(OZ(YENI).iller)[0]].ana)) : S.secim === "ana" ? kart("6") + kart("4") : kart(S.secim)) +
      `<div class="badges">${genel(YENI) ? "" : rozet("", "Toplamlar ayrı ayrı yapılan yarışların oylarının toplamıdır.")}${[YENI, ESKI].flatMap(y => (OZ(y).notlar || []).map(n => rozet("", `<b>${YA(y)}:</b> ${esc(n)}`))).join("")}</div>`;
  }
  if (S.secim === "ana") {
    const bb = Object.values(O.iller).filter(i => i.bb).length;
    return `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">Ana yarış · ${bb} ilde büyükşehir başkanlığı, ${Object.keys(O.iller).length - bb} ilde il genel meclisi</div>
      ${serit(T["6"], `Büyükşehir başkanlığı · ${T["6"]?.il_sayisi ?? ""} il`)}${serit(T["4"], `İl genel meclisi · ${T["4"]?.il_sayisi ?? ""} il`)}
      <h3 style="margin-top:12px">İl bazında birinci (il sayısı)</h3>${sayListe(kazananSay(Object.keys(O.iller).map(k => ilUnit(k))))}
      <h3 style="margin-top:14px">Büyükşehir başkanlığı · ${T["6"].il_sayisi} il toplamı</h3>${kv(T["6"])}${barlar(T["6"], 5)}
      <h3 style="margin-top:14px">İl genel meclisi · ${T["4"].il_sayisi} il toplamı</h3>${kv(T["4"])}${barlar(T["4"], 5)}
      <div class="badges">${rozet("", "İki yarış farklı olduğu için tek bir \"Türkiye parti oyu\" toplamı verilmez.")}${trNot(T["6"], T["4"])}${yilNotlari()}</div>`;
  }
  if (S.secim === "4") {
    const n = Object.keys(O.iller).filter(k => ilUnit(k)).length;
    return `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">İl genel meclisi · ${n} ilde yapıldı</div>
      ${serit(T["4"], `İl genel meclisi · ${T["4"].il_sayisi} il toplamı`)}
      <h3 style="margin-top:12px">İl bazında birinci (il sayısı)</h3>${sayListe(kazananSay(Object.keys(O.iller).map(k => ilUnit(k)).filter(Boolean)))}
      <h3 style="margin-top:14px">İl genel meclisi · ${T["4"].il_sayisi} il toplamı</h3>${kv(T["4"])}${barlar(T["4"], 6)}
      <div class="badges">${rozet("", "Büyükşehir illerinde il genel meclisi 2014'ten beri yapılmıyor; 2009 ve öncesinde bütün illerde yapıldı.")}${trNot(T["4"])}${yilNotlari()}</div>`;
  }
  const u = T[S.secim], ilc = ILC();
  if (belToplam()) return `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">${esc(O.tur_ad[S.secim])} · tüm belediyeler</div>
    ${serit(u, "Tüm belediyelerin oy toplamı")}
    <h3 style="margin-top:12px">İl bazında birinci (ildeki belediye oylarının toplamına göre)</h3>${sayListe(kazananSay(Object.keys(O.iller).map(k => ilUnit(k)).filter(Boolean)))}
    <h3 style="margin-top:14px">Tüm belediyelerin oy toplamı · ${u.il_sayisi} il</h3>${kv(u)}${barlar(u, 6)}
    <div class="badges">${rozet("", "Bu yıl için yalnız il tabloları var: il değeri, ildeki bütün belediye yarışlarının oy toplamıdır; tek bir yarış değildir.")}${trNot(u)}${yilNotlari()}</div>`;
  return `<h2>Türkiye · ${YA(S.yil)}</h2><div class="muted">${esc(O.tur_ad[S.secim])} · tüm belediyeler</div>
    ${serit(u, "Tüm belediyelerin oy toplamı")}
    <h3 style="margin-top:12px">İlçe (merkez) belediyelerinde birinci</h3>${ilc ? sayListe(kazananSay(Object.keys(ilc).map(k => ilceUnit(k))).slice(0, 10)) : '<p class="muted">Yükleniyor…</p>'}
    <h3 style="margin-top:14px">Tüm belediyelerin oy toplamı</h3>${kv(u)}${barlar(u, 6)}
    <div class="badges">${rozet("", "Toplam, ayrı ayrı yapılan yüzlerce belediye yarışının oylarının toplamıdır; tek bir yarış değildir.")}${trNot(u)}${yilNotlari()}</div>`;
}
// Arşiv yıllarında il notları ve 2024'te olup o yıl karşılığı olmayan ilçeler
function ilNotlari(il, y = S.yil) {
  const i = OZ(y)?.iller[il];
  if (!i) return "";
  let h = (OZ(y).il_notlari?.[il] || []).map(n => rozet("warn", esc(n))).join("");
  if (arsiv(y) && i.sonra?.length) h += rozet("warn", `<b>İlçe sınırları değişti:</b> 2024'teki ${i.sonra.map(x => baslik(x.ad) + (x.belde_ust ? ` (${yerde(y)} ${baslik(x.belde_ust)} ilçesinde belde)` : "")).join(", ")} ${i.sonra.length > 1 ? "ilçelerinin" : "ilçesinin"} ${yerde(y)} karşılığı yok. Komşu ilçelerin ${YA(y)} alanı 2024 sınırından büyük olabilir.`);
  return h;
}
function kartIl(il) {
  const i = OZ(YENI)?.iller[il] || OZ().iller[il];
  if (S.mod === "degisim") {
    const tur = ilDuzeyi() ? turAdi(il, YENI) : null;
    if (belediye()) return `<h2>${esc(i.ad)}</h2><div class="muted">${esc(OZ().tur_ad[S.secim])} · il düzeyinde tek bir yarış yoktur; ilçe ya da mahalle seçin.</div>`;
    return `<h2>${esc(i.ad)}</h2><div class="muted">${esc(tur)} · değişim ${YA(ESKI)} → ${YA(YENI)}</div>${karsilastirma(ilUnit(il, YENI), ilUnit(il, ESKI), il)}
      <div class="badges">${[YENI, ESKI].flatMap(y => (OZ(y).notlar || []).filter(n => il === 34 && n.includes("İstanbul")).map(n => rozet("", `<b>${YA(y)}:</b> ${esc(n)}`))).join("")}</div>`;
  }
  const iy = OZ().iller[il];
  if (ilDuzeyi()) {
    const u = ilUnit(il);
    if (!u && ilNotlari(il)) return `<h2>${esc(iy.ad)}</h2><div class="muted">${esc(turAdi(il))} · ${YA(S.yil)}</div><p class="empty">Bu yarış için gösterilebilir il sonucu yok.</p><div class="badges">${ilNotlari(il)}</div>`;
    if (!u) return `<h2>${esc(iy.ad)}</h2><div class="muted">${YA(S.yil)}</div><p class="empty">Bu ilde ${YA(S.yil)} yılında il genel meclisi seçimi yapılmadı (büyükşehir).</p>`;
    return `<h2>${esc(iy.ad)}</h2><div class="muted">${esc(turAdi(il))}${genel() ? "" : belToplam() ? " · ildeki bütün belediyelerin oy toplamı" : S.secim === "4" || !iy.bb ? " · parti oyu" : ""} · ${YA(S.yil)}${iy.ilce_sayisi ? ` · ${iy.ilce_sayisi} ilçe` : ""}</div>
      ${ozetSatir(u, ad => u.adaylar?.[ad], !genel() && S.secim === "ana" && iy.ana === 6)}${kv(u)}${barlar(u, 8, ad => u.adaylar?.[ad])}
      ${sandalyeler(u)}
      ${iy.kaynak_etiket ? `<p class="muted" style="margin:8px 0 0">Kaynaktaki ad: ${esc(iy.kaynak_etiket.join(", "))}</p>` : ""}
      ${iy.birlesik_not ? rozet("warn", esc(iy.birlesik_not)) : ""}
      ${iy.ek_alan ? rozet("", `<b>Sınır:</b> ${yerde(S.yil)} bugünkü ${esc(iy.ek_alan.join(", "))} bu ilin sınırları içindeydi; harita o yılın il düzenini bugünkü il ve ilçe sınırlarından kurarak gösterir (sınırların kendi küçük değişiklikleri hariç).`) : ""}
      ${iy.ek_dogrulanmadi ? rozet("warn", `<b>Doğrulanmadı:</b> ${esc(iy.ek_dogrulanmadi.join(", "))} kaynakta açıkça geçmiyor; o yıl bu ilin içinde olduğu varsayıldı (bağlı olduğu kazanın alanında).`) : ""}
      ${(iy.eski_iller || []).map(e => rozet("", `O yıl bu ilin bugünkü sınırları içinde ayrıca <b>${esc(e.ad)}</b> ili vardı: ${e.mv} milletvekili.`)).join("")}
      ${OZ().parti_yok ? '<p class="muted">Yayın milletvekillerinin partiye dağılımını vermiyor.</p>' : ""}
      <div id="seri"></div>
      ${iy.cevreler ? `<h3 style="margin-top:14px">Seçim çevreleri</h3><ul class="list">${iy.cevreler.map(c => { const d = deger(c.ana_sonuc);
        return `<li><span><span class="sw-inline" style="background:${d ? renkOf(d.kazanan) : VERI_YOK}"></span>${esc(c.ad)} <span class="muted">· ${c.ilce_sayisi} ilçe</span></span><span>${d ? `${esc(etiket(d.kazanan))} ${pct(d.kazOran)}` : "–"}</span></li>`; }).join("")}</ul>` : ""}
      <div class="badges">${kaynakRozet(u)}${ilNotlari(il)}
      ${u.fazla_oy_sandik ? rozet("warn", `<b>Uyarı:</b> ${u.fazla_oy_sandik} sandıkta oy kullanan sayısı kayıtlı seçmenden fazla (YSK verisi olduğu gibi).`) : ""}
      ${yilNotlari(n => il === 34 && n.includes("İstanbul"))}</div>`;
  }
  const ilc = ILC(), ids = ilc ? Object.keys(ilc).filter(k => ilc[k].il === il) : [];
  return `<h2>${esc(iy.ad)}</h2><div class="muted">${esc(OZ().tur_ad[S.secim])} · ${YA(S.yil)} · il düzeyinde tek bir yarış yoktur</div>
    <h3 style="margin-top:12px">İlçe (merkez) belediyelerinde birinci</h3>${ilc ? sayListe(kazananSay(ids.map(k => ilceUnit(k)))) : '<p class="muted">Yükleniyor…</p>'}
    <p class="muted">İlçe${arsiv(S.yil) ? "" : " ya da mahalle"} seçin; belediye sonuçları${arsiv(S.yil) ? " ve beldeler" : " ve adaylar"} orada.</p>
    <div class="badges">${ilNotlari(il)}</div>`;
}
// Yer adına bulunma eki: Nilüfer'de, Mudanya'da, Gürsu'da; sert ünsüzden sonra -te/-ta (Kestel'de, Kocasinan'da, Yakutiye'de)
function bulunma(ad) {
  const a = baslik(ad), k = a.toLocaleLowerCase("tr-TR");
  const sesli = [...k].reverse().find(c => "aeıioöuü".includes(c)) || "e";
  return `${a}'${"fsthşçkp".includes(k.at(-1)) ? "t" : "d"}${"aıou".includes(sesli) ? "a" : "e"}`;
}
// Yerel seçimde ilçe/mahalle kartı: hangi yarışın, nerede kullanılan oylarına bakıldığı + diğer yarışa geçiş.
// "Ana yarış"ta ilçe kartı büyükşehir (ya da il genel meclisi) oylarını gösterir; ilçe belediyesi sonucu ayrı yarıştır.
function yarisSeridi(il, ilceAd, yerAd) {
  if (genel() || S.mod === "degisim") return "";
  const i = OZ().iller[il], tur = OZ().tur_ad || {};
  if (!i) return "";
  const nerede = yerAd ? "bu mahallede" : esc(bulunma(ilceAd));
  if (S.secim === "ana" && tur[2])
    return `<div class="yaris"><b>${i.ana === 6 ? `${esc(baslik(i.ad))} Büyükşehir Belediye Başkanlığı` : `${esc(baslik(i.ad))} İl Genel Meclisi`} seçimi</b> · ${nerede} kullanılan oylar.<br>
      <button type="button" data-yaris="2">${yerAd ? "Bu mahallenin belediye başkanlığı oylarına" : `${esc(baslik(ilceAd))} Belediyesi başkanlık sonucuna`} geç →</button></div>`;
  if (S.secim === "2")
    return `<div class="yaris"><b>${yerAd ? "Belediye Başkanlığı" : `${esc(baslik(ilceAd))} Belediye Başkanlığı`} seçimi</b>${yerAd ? " · bu mahallede kullanılan oylar" : ""}.<br>
      <button type="button" data-yaris="ana">${i.ana === 6 ? `${esc(baslik(i.ad))} Büyükşehir başkanlık sonucuna` : `${esc(baslik(i.ad))} il genel meclisi sonucuna`} geç →</button></div>`;
  return "";
}
function kartIlce(id) {
  const c = ILC(YENI)?.[id] || ILC()[id], i = OZ().iller[c.il];
  const ad = ilDuzeyi() ? turAdi(c.il) : `${OZ().tur_ad[S.secim]} · ${baslik(c.ad)} Belediyesi`;
  let h = `<h2>${esc(c.ad)}</h2><div class="muted">${esc(i.ad)}${c.cevre ? ` (${esc(c.cevre)}. çevre)`.replace(/^ \((.*)-(\d+)\. çevre\)$/, " · $2. seçim çevresi") : ""} · ${esc(ad)} · ${baslikYil()}</div>`;
  h += yarisSeridi(c.il, c.ad);
  if (S.mod === "degisim") return h + karsilastirma(ilceUnit(id, YENI), ilceUnit(id, ESKI), c.il) +
    (belediye() ? `<div class="badges">${rozet("", "İlçe (merkez) belediyesi; beldeler dahil değil.")}</div>` : "");
  const u = ilceUnit(id), f = ILD(c.il), ik = ILC()?.[id]?.ik;
  if (!u) h += yenilemeYok(ILC()?.[id]?.yenileme_yok, S.secim) || `<p class="empty">${bbDisi("ilce", id, c.il) ? BB_DISI(S.yil) : "Bu ilçede bu seçim için sonuç yok."}</p>`;
  else {
    const af = a => S.secim === "ana" ? (i.ana === 6 ? i.ana_sonuc.adaylar?.[a] : null) : S.secim === "4" ? null : f?.adaylar[S.secim]?.[ik]?.[a];
    h += yenilemeKutu(u) + ozetSatir(u, af, !genel() && S.secim === "2") + kv(u) + barlar(u, 8, af);
  }
  const bl = f?.beldeler?.[id] || [];
  if (belediye() && bl.length) {
    h += `<h3 style="margin-top:14px">Belde belediyeleri (${bl.length})</h3><ul class="list belde">${bl.map(b => {
      const bu = b[S.secim], d = deger(bu), a = d ? bu.adaylar?.[d.kazanan] : null;
      return `<li><span><span class="sw-inline" style="background:${d ? renkOf(d.kazanan) : VERI_YOK}"></span><button type="button" class="satir-git" data-belde="${b.belde_id}">${esc(baslik(b.ad))}</button>${a?.aday ? ` <span class="muted">· ${esc(baslik(a.aday))}</span>` : ""}</span>
        <span>${d ? `${esc(etiket(d.kazanan, a))} ${pct(d.kazOran)}` : b.yenileme_yok?.turler.includes(Number(S.secim)) ? `<span class="yen-etiket" title="${esc(b.yenileme_yok.tarih)} yenilemesinin sonucu açık veride yok">yenilendi · sonuç yok</span>` : "–"}${bu?.yenileme ? ` <span class="yen-etiket" title="${esc(bu.yenileme.iptal_tarih)} sonucu iptal edildi; ${esc(bu.yenileme.tarih)} yenileme seçimi">yenilendi</span>` : ""}</span></li>`;
    }).join("")}</ul>`;
  } else if (belediye() && (ILC()?.[id]?.belde_sayisi || 0) && !f) h += `<p class="muted">Belde belediyeleri yükleniyor…</p>`;
  const cy = ILC()?.[id];
  if (arsiv(S.yil) && cy) h += `<div class="badges">${cy.ad_2024 ? rozet("warn", `<b>Ad:</b> ${yerde(S.yil)} ${esc(baslik(cy.ad))}; 2024 sınırına ${ESLESME_AD[cy.eslesme] || "adla"} (${esc(baslik(cy.ad_2024))}) bağlandı. O yılki ilçe alanı farklı olabilir.`) : ""}
    ${i.sonra?.length ? rozet("", `Bu ilde ${YA(S.yil)} sonrasında ilçe düzenlemesi var; ${yerde(S.yil)} ilçe alanı 2024 sınırından farklı olabilir (il kartında).`) : ""}
    ${i.ana === 6 && S.secim === "ana" && cy.bb_belediye_sayisi > 1 ? rozet("", `Büyükşehir oyu ${cy.bb_belediye_sayisi} belediyenin (ilçe merkezi ve alt kademe) toplamıdır.`) : ""}</div>`;
  if (u) h += `<div class="badges">${kaynakRozet(u)}
    ${belediye() ? rozet("", "İlçe rengi ilçe (merkez) belediyesinin sonucudur; belde belediyeleri ve belediye dışındaki köyler bu toplamda yoktur.") : ""}
    ${u.fazla_oy_sandik ? rozet("warn", `<b>Uyarı:</b> ${u.fazla_oy_sandik} sandıkta oy kullanan sayısı kayıtlı seçmenden fazla.`) : ""}</div>`;
  return h;
}
function kartMah(il, mid) {
  const f = mahDosya(il, mid), m = f?.muhtarlik[mid];
  if (!m) return `<p class="empty">${ILD(il) ? "Bu muhtarlık yüklü yılların verisinde yok." : "Yükleniyor…"}</p>`;
  const tur = turAdi(il);
  let h = `<h2>${esc(m.ad)}</h2><div class="muted">${esc(m.ilce)} · ${esc(OZ().iller[il].ad)} · ${esc(tur)} · ${baslikYil()}</div>`;
  h += yarisSeridi(il, m.ilce, m.ad);
  const badges = [];
  if (S.mod === "degisim") {
    h += karsilastirma(mahUnit(il, mid, YENI), mahUnit(il, mid, ESKI), il);
    badges.push(rozet("", `${YA(ESKI)}${YENI !== SINIR_YILI ? " ve " + YA(YENI) : ""} sonucu ${SINIR_YILI} sınırına aynı YSK muhtarlık kimliğiyle bağlandı. Arada bölünen ya da birleşen mahallelerde o yılki alan bu sınırla aynı olmayabilir.`));
  } else {
    const u = mahUnit(il, mid);
    if (!u) h += `<p class="empty">${S.secim === "ana" ? (bbDisi("mahalle", [il, mid], il) ? BB_DISI(S.yil) : `Bu birim için ${YA(S.yil)} sonucu yok.`) : S.secim === "4" ? `Bu ilde ${YA(S.yil)} yılında il genel meclisi seçimi yapılmadı.` : "Bu birimde bu seçim yapılmadı: belediye sınırı dışındaki köylerde yalnızca muhtar ve il genel meclisi seçimi yapılır."}</p>`;
    else {
      h += `<div class="kv"><div><div class="k">Seçmen</div><div class="v">${fmt.format(u.secmen)}</div></div>
        <div><div class="k">Katılım</div><div class="v">${pct(100 * u.oy_kullanan / u.secmen)}</div></div>
        <div><div class="k">Geçersiz</div><div class="v">${pct(100 * u.gecersiz / u.oy_kullanan)}</div></div></div>` + barlar(u, 8, a => adayInfo(a, u.ik, il));
      h = h.replace('<div class="kv">', yenilemeKutu(u, "bu mahalle") + ozetSatir(u, a => adayInfo(a, u.ik, il), false) + '<div class="kv">');
      badges.push(rozet("ok", `<b>Kaynak:</b> ${u.sandik} sandığın YSK sonuçlarının toplamı (gözlenmiş veri, tahmin yok). Geçerli oy ${fmt.format(u.gecerli)}.`));
      if (u.fazla_oy_sandik) badges.push(rozet("warn", `<b>Uyarı:</b> ${u.fazla_oy_sandik} sandıkta oy kullanan sayısı kayıtlı seçmenden fazla (YSK verisi olduğu gibi).`));
    }
    const te = ILD(il, S.yil)?.muhtarlik[mid]?.eslesme;
    if (TUTANAK_ESLESME[te]) badges.push(rozet(te === "tutanak_ad" ? "" : "warn", `<b>Bağlantı:</b> ${YA(S.yil)} tutanağında muhtarlık kimliği yok; “${esc(ILD(il, S.yil).muhtarlik[mid].ad)}” aynı ilçedeki 2009 YSK muhtarlığına ${TUTANAK_ESLESME[te]} bağlandı, oradan 2024 sınırına.${te === "belde_birlesik" ? " Bu sonuç o mahallenin bugünkü alanının yalnız bir parçasına aittir." : ""}`));
    else if (S.yil !== SINIR_YILI && !m.yalniz_bu_yil && !["ad", "ad_il"].includes(ILD(il, S.yil)?.muhtarlik[mid]?.eslesme)) badges.push(rozet("", `${YA(S.yil)} sonucu 2024 sınırına aynı YSK muhtarlık kimliğiyle bağlandı; arada değişen mahallelerde alan farklı olabilir.`));
  }
  // Kimliği 2024'te olmayan birim, aynı ilçede tekil adla 2024 birimine bağlandıysa (ör. köy → mahalle dönüşümü)
  const adEsl = [S.yil, ESKI, YENI].map(y => ILD(il, y)?.muhtarlik[mid]).find(x => x?.eslesme === "ad" || x?.eslesme === "ad_il");
  if (adEsl) badges.push(rozet("warn", `<b>Ad eşleşmesi:</b> bu birimin ${yerde(ILD(il, S.yil)?.muhtarlik[mid]?.eslesme ? S.yil : ESKI)} YSK kimliği (${adEsl.kaynak_id}) 2024'te yok; ${adEsl.eslesme === "ad_il" ? "ilçesi sonradan adı değişen ya da bölünen bir il merkeziydi (ör. Ordu Merkez → Altınordu): aynı ilde, sonradan kurulan ilçelerde" : "aynı ilçede"} tekil adla (“${esc(adEsl.ad)}”) bu sınıra bağlandı. Çoğunlukla köyden mahalleye dönüşümdür; resmî bir eşleme kaydı değildir.`));
  if (m.cezaevi) badges.push(rozet("warn", "<b>Cezaevi sandığı:</b> haritada çizilmez; ev sahibi mahalleden ayrı tutulur."));
  else if (m.kalite === "yok" || !m.kalite) badges.push(rozet("warn", `<b>Sınır yok:</b> ${esc(NEDEN_AD[(f.sinirsiz.find(x => x.id === mid) || {}).neden] || "eşleşen sınır bulunamadı")}. Sonuç tabloda yer alır.`));
  else {
    const uyari = m.kalite === "tkgm_riskli" || (m.iou != null && m.iou < 0.5);
    badges.push(rozet(uyari ? "warn" : "", `<b>Sınır:</b> ${esc(KALITE_AD[m.kalite])}${m.iou != null ? ` · OSM↔TKGM örtüşmesi ${m.iou.toLocaleString("tr-TR")}` : ""}. Resmî sınır değildir.`));
    if (m.cakisma) badges.push(rozet("warn", `<b>Sınır çakışması:</b> ${esc(CAKISMA_AD[m.cakisma])}.`));
  }
  badges.push(rozet("", `YSK muhtarlık ${esc(mid.replace("_cezaevi", ""))}${m.osm ? ` · OSM ${esc(m.osm)}` : ""}${m.tkgm ? ` · TKGM ${m.tkgm}` : ""}`));
  return h + `<div class="badges">${badges.join("")}</div>`;
}
let DIS_ACIK = false;
function disarida() {
  const el = document.getElementById("disarida"), il = S.sec.il, d = il && ILD(il, S.mod === "degisim" ? YENI : S.yil);
  if (!d) { el.hidden = true; return; }
  if (d.sadece_il) { el.hidden = true; return; }
  if (d.mahalle_yok) {
    const L = (d.haritada_yok || []).map(x => { const u = ilDuzeyi() ? (S.secim === "4" && x["4"] !== undefined ? x["4"] : x.ana_sonuc) : x[S.secim], dv = deger(u);
      return `<li><span>${esc(baslik(x.ad))}${x.beldeler?.length ? ` <span class="muted">· ${x.beldeler.length} belde</span>` : ""}</span><span class="muted">${u ? `${fmt.format(u.secmen)} seçmen${dv ? " · " + esc(etiket(dv.kazanan)) + " " + pct(dv.kazOran) : ""}` : "bu seçim yok"}</span></li>`; });
    el.hidden = !L.length && S.sec.ilce;
    // uzun liste kartı uzatmasın: kapalı bölüm (başlıkta sayı)
    el.innerHTML = `<details class="dis"${DIS_ACIK ? " open" : ""}><summary><h3>Haritada gösterilemeyenler (${L.length}) · ${esc(OZ().iller[il]?.ad || "")} · ${YA(d.yil)}</h3></summary>
      <p class="muted">${YA(d.yil)} için mahalle/köy sonucu yayımlanmamış. Aşağıdaki ilçeler 2024'te aynı adla yok (sonradan bölündü, birleşti ya da adı değişti); sonuçları il toplamındadır.</p>
      ${L.length ? `<ul class="list">${L.join("")}</ul>` : `<p class="empty">Bu ilde 2024'e bağlanamayan ilçe yok.</p>`}</details>`;
    el.querySelector("details").ontoggle = e => { DIS_ACIK = e.target.open; };
    return;
  }
  const B = d.birimler[birimKey(il, d.yil)] || {};
  const filt = x => !S.sec.ilce || d.muhtarlik[x]?.ilce_id === S.sec.ilce;
  const sinirsiz = d.sinirsiz.map(x => x.id).filter(filt);
  const cez = Object.keys(d.muhtarlik).filter(k => k.endsWith("_cezaevi")).filter(filt);
  const li = id => { const m = d.muhtarlik[id], u = B[id], dv = deger(u);
    return `<li><span><button data-m="${id}" style="font:inherit;border:0;background:none;padding:0;color:var(--accent);cursor:pointer;text-align:left">${esc(m.ad)}</button> <span class="muted">${esc(m.ilce)}${m.yalniz_bu_yil ? " · 2024'te yok" : ""}</span></span>
      <span class="muted">${u ? `${fmt.format(u.secmen)} seçmen${dv ? " · " + esc(dv.kazanan) : ""}` : "bu seçim yok"}</span></li>`; };
  el.hidden = false;
  const yer = S.sec.ilce ? (ILC(YENI)?.[S.sec.ilce] || ILC()?.[S.sec.ilce])?.ad : OZ().iller[il].ad;
  el.innerHTML = `<details class="dis"${DIS_ACIK ? " open" : ""}><summary><h3>Haritada gösterilemeyenler (${sinirsiz.length + cez.length}) · ${esc(yer)} · ${YA(d.yil)}</h3></summary>
    <p class="muted">Sonuçları toplamlara dahildir; sınırı çizilemediği için haritada görünmez.</p>
    ${sinirsiz.length ? `<b style="font-size:12px">Sınırı bulunamayan (${sinirsiz.length})</b><ul class="list">${sinirsiz.slice(0, 60).map(li).join("")}</ul>${sinirsiz.length > 60 ? `<p class="muted">…ve ${sinirsiz.length - 60} tane daha (tabloda).</p>` : ""}` : `<p class="empty">Sınırı bulunamayan mahalle yok.</p>`}
    ${cez.length ? `<b style="font-size:12px;display:block;margin-top:10px">Cezaevi sandıkları (${cez.length})</b><ul class="list">${cez.map(li).join("")}</ul>` : ""}</details>`;
  el.querySelector("details").ontoggle = e => { DIS_ACIK = e.target.open; };
  el.querySelectorAll("[data-m]").forEach(b => b.onclick = () => secMah(il, b.dataset.m));
}
// Karttan alttaki listeye görünür yol: "Bursa'nın 17 ilçesi · listede gör ↓" (liste yalnız aşağıdaki tabloda duruyordu)
function listeBag(el) {
  el.querySelector(".liste-git:not(.kars-git)")?.remove();  // tablo verisi sonradan gelince yeniden (paneller ve tablo ikisi de çağırır)
  let res; try { res = tabloSatirlari(); } catch { return; }
  const n = res.rows.length, { il, ilce } = S.sec;
  if (!n) return;
  const ne = !il ? `${n} il` : !ilce ? `${n} ilçe` : `${n} mahalle/köy`;
  const b = document.createElement("button");
  b.type = "button"; b.className = "liste-git";
  b.innerHTML = `${ne} · listede gör <span aria-hidden="true">↓</span>`;
  b.onclick = () => { const t = document.getElementById("tabloKart"); kaydir(t); document.getElementById("ara").focus({ preventScroll: true }); };
  const alt = el.querySelector("h2 + .muted");
  if (alt) alt.after(b); else el.appendChild(b);
}
// Kart sekmeleri: Sonuç / Yıllara göre / Notlar. Başlık (yol, ad, yarış, liste bağlantısı) üstte kalır; uzun kaydırmada
// karşılaştırma grafiği ve kaynak notları gömülmesin. Seçilen sekme yeniden çizimde korunur.
let SEKME = "sonuc";
function sekmeler(el) {
  const seri = el.querySelector("#seri"), notlar = [...el.querySelectorAll(":scope > .badges:not(.sonucta)")].filter(b => b.textContent.trim());  // sonuçla ilgili uyarı Sonuç sekmesinde kalır
  if (!seri && !notlar.length) return;
  const ust = new Set(["crumbs", "muted", "yaris", "liste-git"]);
  const cocuk = [...el.children];
  let i = 0;
  while (i < cocuk.length && (cocuk[i].tagName === "H2" || [...cocuk[i].classList].some(c => ust.has(c)))) i++;
  const govde = cocuk.slice(i).filter(n => n !== seri && !notlar.includes(n));
  const uyari = notlar.reduce((s, b) => s + b.querySelectorAll(".badge.warn").length, 0);
  const S_ = [["sonuc", "Sonuç", govde], seri && ["seri", "Yıllara göre", [seri]],
    notlar.length && ["notlar", `Notlar${uyari ? ` <span class="uyari-nokta" title="${uyari} uyarı">${uyari}</span>` : ""}`, notlar]].filter(Boolean);
  if (!S_.some(s => s[0] === SEKME)) SEKME = "sonuc";
  const bar = document.createElement("div");
  bar.className = "sekmeler"; bar.setAttribute("role", "tablist");
  bar.innerHTML = S_.map(([k, t]) => `<button type="button" role="tab" id="sekme-${k}" aria-controls="pan-${k}" aria-selected="${k === SEKME}" tabindex="${k === SEKME ? 0 : -1}" data-sekme="${k}">${t}</button>`).join("");
  el.insertBefore(bar, cocuk[i] || null);
  for (const [k, , dugum] of S_) {
    const p = document.createElement("div");
    p.className = "sekme-pan"; p.id = `pan-${k}`; p.setAttribute("role", "tabpanel"); p.setAttribute("aria-labelledby", `sekme-${k}`);
    p.hidden = k !== SEKME;
    dugum.forEach(n => p.appendChild(n));
    el.appendChild(p);
  }
  const sec = k => {
    SEKME = k;
    bar.querySelectorAll("[role=tab]").forEach(b => { const on = b.dataset.sekme === k; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1; });
    el.querySelectorAll(".sekme-pan").forEach(p => p.hidden = p.id !== `pan-${k}`);
  };
  bar.onclick = e => { const b = e.target.closest("[data-sekme]"); if (b) sec(b.dataset.sekme); };
  bar.onkeydown = e => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const t = [...bar.children], j = t.findIndex(b => b.dataset.sekme === SEKME), n = t[(j + (e.key === "ArrowRight" ? 1 : t.length - 1)) % t.length];
    sec(n.dataset.sekme); n.focus(); e.preventDefault();
  };
}
let bildirimZ;
function bildir(m) {
  const el = document.getElementById("bildirim");
  el.textContent = m; el.dataset.son = m; el.hidden = false;
  clearTimeout(bildirimZ); bildirimZ = setTimeout(() => { el.hidden = true; }, 2600);
}
function ustYukseklik() {
  const r = document.querySelector(".layout")?.getBoundingClientRect();
  if (r) document.documentElement.style.setProperty("--ust", `${Math.round(r.top + window.scrollY) + 10}px`);
}
function altSonucCiz() {
  ustYukseklik();
  const alt = document.getElementById("altSonuc"), k = document.getElementById("kart");
  const yer = k.querySelector("h2")?.textContent, kaz = k.querySelector(".ozet-ad b")?.textContent, p = k.querySelector(".ozet-pct")?.textContent;
  const sw = k.querySelector(".ozet-ust .sw")?.style.background;
  alt.hidden = !yer || !window.altSonucGorunur?.() || !matchMedia("(max-width: 900px)").matches;
  alt.innerHTML = `${sw ? `<span class="sw" style="background:${sw}"></span>` : ""}<span class="yer">${esc(yer || "")}</span>${kaz ? `<span class="sonuc">${esc(kaz)} ${esc(p)}</span>` : ""}<span class="git">Sonuç ↓</span>`;
}
// ---------- iki yeri karşılaştır ----------
// Kartta "Karşılaştırmak için sabitle": seçili yer sabitlenir; başka bir yer seçilince altta yan yana karşılaştırma kartı.
// Aynı yıl ve yarış; değişim görünümünde yoktur. Sabitlenen yer adreste (k2=…) taşınır.
let KARS = null;  // { il, ilce, m, belde }
function birimOf(s) {
  if (!s?.il) return null;
  const { il, ilce, m, belde } = s;
  if (m) { const md = mahDosya(il, m)?.muhtarlik[m]; return md ? { ad: baslik(md.ad), alt: `${baslik(md.ilce)} · ${baslik(OZ().iller[il]?.ad || "")}`, u: mahUnit(il, m), adayFn: a => adayInfo(a, mahUnit(il, m)?.ik, il) } : null; }
  if (belde) { const b = beldeBul(il, ilce, belde), t = S.secim === "3" ? "3" : "2"; return b ? { ad: baslik(b.ad), alt: `belde · ${baslik((ILC()?.[ilce])?.ad || "")}`, u: b[t] || null, adayFn: a => b[t]?.adaylar?.[a] } : null; }
  if (ilce) { const c = ILC()?.[ilce]; if (!c) return null; const f = ILD(c.il), ik = c.ik, i = OZ().iller[c.il];
    return { ad: baslik(c.ad), alt: baslik(i?.ad || ""), u: ilceUnit(ilce),
      adayFn: a => S.secim === "ana" ? (i?.ana === 6 ? i.ana_sonuc.adaylar?.[a] : null) : S.secim === "4" ? null : f?.adaylar[S.secim]?.[ik]?.[a] }; }
  const i = OZ().iller[il];
  return i ? { ad: baslik(i.ad), alt: "il", u: ilDuzeyi() ? ilUnit(il) : null, adayFn: a => ilUnit(il)?.adaylar?.[a] } : null;
}
const ayniYer = (a, b) => a && b && a.il === b.il && (a.ilce || null) === (b.ilce || null) && (a.m || null) === (b.m || null) && (a.belde || null) === (b.belde || null);
function karsSabitle() {
  const { il, ilce, m, belde } = S.sec;
  KARS = { il, ilce: ilce || null, m: m || null, belde: (!m && belde) || null };
  paneller(); bildir("Sabitlendi: şimdi haritada ya da aramada başka bir yer seç");
}
function karsKart() {
  const el = document.getElementById("karsKart");
  if (!KARS || S.mod === "degisim") { el.hidden = true; return; }
  el.hidden = false;
  if (!ILD(KARS.il) && (KARS.ilce || KARS.m || KARS.belde)) ilYukle(KARS.il, S.yil).then(() => karsKart()).catch(() => {});
  const A = birimOf(KARS), B = ayniYer(KARS, S.sec) ? null : birimOf(S.sec);
  const bas = `<div class="kars-bas"><h3>Karşılaştırma · ${baslikYil()}</h3><button type="button" class="kapat" data-kars-kapat aria-label="Karşılaştırmayı kapat" title="Kapat">×</button></div>`;
  if (!B) {
    el.innerHTML = bas + `<p class="muted"><b>${esc(A?.ad || "Sabitlenen yer")}</b> sabitlendi. Karşılaştırmak için haritada ya da aramada başka bir yer seç (aynı yıl ve yarış).</p>`;
  } else {
    const ua = A?.u, ub = B.u;
    const pay_ = (u, p) => { const o = (u?.oylar || []).find(x => x[0] === p); return o ? pay(u, p, o[1]) : null; };
    const partiler = [...new Set([...(ua?.oylar || []).slice(0, 6), ...(ub?.oylar || []).slice(0, 6)].map(o => o[0]))]
      .sort((x, y) => Math.max(pay_(ub, y) ?? 0, pay_(ua, y) ?? 0) - Math.max(pay_(ub, x) ?? 0, pay_(ua, x) ?? 0)).slice(0, 8);
    const kat = u => u?.secmen && u.oy_kullanan != null ? 100 * u.oy_kullanan / u.secmen : null;
    const hucre = (u, p) => { const v = pay_(u, p); return v == null ? `<td class="muted">–</td>` : `<td>${pct(v)}</td>`; };
    const fark = p => { const a = pay_(ua, p), b = pay_(ub, p); return a == null || b == null ? "–" : puan(farkPuan(b, a)); };
    const kaz = u => { const d = deger(u); return d?.kazanan ? `<span class="sw-inline" style="background:${renkOf(d.kazanan)}"></span>${esc(etiket(d.kazanan))}` : "–"; };
    el.innerHTML = bas + `<div class="tablewrap-ic"><table class="cmp kars">
      <thead><tr><th></th><th><button type="button" class="satir-git" data-kars-git="a">${esc(A?.ad || "–")}</button><span class="alt">${esc(A?.alt || "")}</span></th>
        <th>${esc(B.ad)}<span class="alt">${esc(B.alt)}</span></th><th>Fark</th></tr></thead>
      <tbody>
        <tr><td>Birinci</td><td>${kaz(ua)}</td><td>${kaz(ub)}</td><td></td></tr>
        ${partiler.map(p => `<tr><td><span class="sw-inline" style="background:${renkOf(p)}"></span>${esc(etiket(p))}</td>${hucre(ua, p)}${hucre(ub, p)}<td>${fark(p)}</td></tr>`).join("")}
        <tr class="ayir"><td>Katılım</td><td>${pct(kat(ua))}</td><td>${pct(kat(ub))}</td><td>${kat(ua) != null && kat(ub) != null ? puan(farkPuan(kat(ub), kat(ua))) : "–"}</td></tr>
        <tr><td>Seçmen</td><td>${ua?.secmen != null ? fmt.format(ua.secmen) : "–"}</td><td>${ub?.secmen != null ? fmt.format(ub.secmen) : "–"}</td><td></td></tr>
      </tbody></table></div>
      ${!ua || !ub ? `<p class="muted">Yerlerden birinde bu yarışın sonucu yok.</p>` : `<p class="muted">Oranlar geçerli oya göre; fark = sağdaki − soldaki (puan).</p>`}`;
  }
  el.querySelector("[data-kars-kapat]").onclick = () => { KARS = null; karsKart(); hashYaz(); };
  el.querySelector("[data-kars-git]")?.addEventListener("click", () => {
    const k = KARS; k.m ? secMah(k.il, k.m) : k.belde ? secBelde(k.il, k.ilce, k.belde, true) : k.ilce ? secIlce(k.ilce, true) : secIl(k.il, true); });
}
