// Seçim Atlası · 04-arama.js — arama (il, ilçe, belde, mahalle, aday).
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- arama: il, ilçe ve (seçili ildeki) mahalle; büyük/küçük harf ve Türkçe karakterden bağımsız ----------
const sade = s => String(s || "").toLocaleLowerCase("tr-TR").replace(/[çğıöşüâîû]/g, c => "cgiosuaiu"["çğıöşüâîû".indexOf(c)])
  .replace(/[^a-z0-9]+/g, " ").split(" ").filter(w => w && !["mah", "mahallesi", "koyu"].includes(w)).join(" ");
// Aday dizini (yerel 2009–2024, başkan adayları): ilk aramada yüklenir
const ADAY = {};
// ADAY[y]: yüklenirken Promise, sonra { a: adaylar, b: beldeler } (yüklenemezse boş)
const adayYukle = y => ADAY[y] || (ADAY[y] = getJSON(`sonuc/${y}/adaylar.json`)
  .then(d => (ADAY[y] = { a: d.adaylar.map(x => ({ x, s: sade(x[0]) })), b: d.beldeler || [] }))
  .catch(() => (ADAY[y] = { a: [], b: [] })));
const dizinYukleniyor = y => ADAY[y] instanceof Promise;
function aramaAdaylari() {
  // Gösterilen yılın coğrafyası (1999'da Düzce yoktu: 2024 ili önerilip kart yüklenemiyordu); o yıl başka ilin
  // sınırları içindeki bugünkü iller (ek_alan) o ile yönlendirilir
  const y = S.mod === "degisim" ? YENI : S.yil, out = [], oz = OZ(y) || OZ();
  const ilAdlari = new Set(Object.values(oz?.iller || {}).map(i => sade(i.ad)));
  for (const [id, i] of Object.entries(oz?.iller || {})) {
    out.push({ tip: "il", id, ad: baslik(i.ad), ust: "", tur: "İl" });
    for (const n of i.ek_alan || []) if (!ilAdlari.has(sade(n)))
      out.push({ tip: "il", id, ad: baslik(n), ust: `${yerde(y)} ${baslik(i.ad)} iline bağlıydı → ${baslik(i.ad)}`, tur: "İl" });
  }
  for (const [id, c] of Object.entries(ILC(y) || {}))
    out.push({ tip: "ilce", id, ad: baslik(c.ad), ust: baslik(oz.iller[c.il]?.ad), tur: "İlçe" });
  const il = S.sec.il, f = il && !mahYok() && (ILD(il) || ILD(il, y));
  // beldeler: ülke çapında dizinden ("Büyükkarıştıran · Lüleburgaz / Kırklareli"); dizin yoksa yalnız seçili ilin dosyasından
  const dz = ADAY[y] && !dizinYukleniyor(y) ? ADAY[y] : null;
  const beldeListe = dz?.b?.length ? dz.b : Object.entries((il && (ILD(il) || ILD(il, y)))?.beldeler || {}).flatMap(([ic, bl]) => bl.map(b => [b.ad, il, Number(ic), b.belde_id]));
  for (const [bad, bil, bilce, bid] of beldeListe)
    out.push({ tip: "belde", id: bid, il: bil, ilce: bilce, ad: baslik(bad), ust: `${baslik((ILC(y)?.[bilce])?.ad || "")} / ${baslik(oz.iller[bil]?.ad || "")}`, tur: "Belde" });
  if (f) for (const [mid, m] of Object.entries(f.muhtarlik))
    if (!mid.endsWith("_cezaevi")) out.push({ tip: "m", id: mid, il, ad: baslik(m.ad), ust: baslik(m.ilce), tur: "Mahalle" });
  for (const x of out) x.s = sade(x.ad);
  // başkan adayları (dizin yüklüyse): "Mansur Yavaş · Ankara Büyükşehir · CHP"
  const ad_ = dz?.a || [];
  for (const { x: [ad, parti, t, il, ilce, belde, oran, kaz, beldeAd], s } of ad_) {
    const ilAd = baslik(oz.iller[il]?.ad || ""), ilceAd = baslik((ILC(y)?.[ilce])?.ad || "");
    const yer = t === 6 ? `${ilAd} Büyükşehir` : belde ? `${baslik(beldeAd || "belde")} beldesi (${ilceAd} / ${ilAd})` : `${ilceAd} (${ilAd})`;
    out.push({ tip: "aday", ad: baslik(ad), ust: `${yer} · ${etiket(parti)}${oran != null ? " " + pct(oran) : ""}${kaz ? " · kazandı" : ""}`, tur: "Aday",
      s: `${s} ${sade(yer)}`, t, il, ilce, belde });
  }
  return out;
}
function aramaBul(q, adaylar) {
  q = sade(q); if (!q) return [];
  const sira = { il: 0, ilce: 1, belde: 2, m: 3, aday: 4 };
  return adaylar.filter(x => x.tip !== "aday" || q.length >= 3).map(x => {
    const p = x.s === q ? 0 : x.s.startsWith(q) ? 1 : (" " + x.s).includes(" " + q) ? 2 : x.s.includes(q) ? 3 : -1;
    return [p, x];
  }).filter(([p]) => p >= 0).sort((a, b) => Math.max(a[0], 1) - Math.max(b[0], 1) || sira[a[1].tip] - sira[b[1].tip] || a[0] - b[0] || a[1].ad.localeCompare(b[1].ad, "tr"))
    .slice(0, 8).map(([, x]) => x);
}
function aramaKur() {
  const inp = document.getElementById("ara-il"), ul = document.getElementById("araListe");
  let adaylar = [], sonuc = [], aktif = -1;
  const kapat = () => { ul.hidden = true; inp.setAttribute("aria-expanded", "false"); inp.removeAttribute("aria-activedescendant"); aktif = -1; };
  const isaretle = i => {
    aktif = i;
    [...ul.children].forEach((li, k) => li.setAttribute("aria-selected", k === i ? "true" : "false"));
    if (i >= 0 && ul.children[i]) { inp.setAttribute("aria-activedescendant", ul.children[i].id); ul.children[i].scrollIntoView({ block: "nearest" }); }
  };
  const ciz = () => {
    sonuc = aramaBul(inp.value, adaylar);
    if (!inp.value.trim()) return kapat();
    ul.innerHTML = sonuc.length ? sonuc.map((x, k) => `<li role="option" id="ara-${k}" aria-selected="false" data-k="${k}"><b>${esc(x.ad)}</b>`
      + (x.ust ? `<span class="ust">${esc(x.ust)}</span>` : "") + `<span class="tur">${x.tur}</span></li>`).join("")
      : `<li class="bos" role="option" aria-disabled="true">${dizinYukleniyor(S.mod === "degisim" ? YENI : S.yil) ? "Aranıyor… (belde ve aday listesi yükleniyor)"
          : `Eşleşen yer ya da aday yok${S.sec.il || mahYok() ? "" : " · mahalleler yalnız seçili ilde aranır, önce il seç"}`}</li>`;
    ul.hidden = false; inp.setAttribute("aria-expanded", "true");
    isaretle(sonuc.length ? 0 : -1);
  };
  const git = x => {
    if (!x) return;
    inp.value = ""; kapat(); inp.blur();
    if (x.tip === "il") secIl(x.id, true);
    else if (x.tip === "ilce") secIlce(x.id, true);
    else if (x.tip === "belde") secBelde(x.il, x.ilce, x.id, true);
    else if (x.tip === "aday") {  // adayın yarışına geç, sonra yerine
      const yaris = x.t === 6 ? "ana" : "2";
      const git = () => x.t === 6 ? secIl(x.il, true) : x.belde ? secBelde(x.il, x.ilce, x.belde, true) : secIlce(x.ilce, true);
      if (S.secim !== yaris || S.mod === "degisim") { durdur(); S.secim = yaris; if (S.mod === "degisim") S.mod = "kazanan"; document.getElementById("secimSec").value = yaris; hepsi().then(git); } else git();
    }
    else { const m = (ILD(x.il) || ILD(x.il, YENI))?.muhtarlik[x.id]; secMah(x.il, x.id); if (m?.bbox) map.fitBounds(m.bbox, { padding: 80, maxZoom: 14 }); }
  };
  const yukle = async () => {
    adaylar = aramaAdaylari();
    const y = S.mod === "degisim" ? YENI : S.yil;
    await ozYukle(y).catch(() => {}); await ilcYukle(y).catch(() => {});
    if (grupOf(y) === "yerel" && !sadeceIl(y)) { const p = adayYukle(y); if (inp.value) ciz(); await p; }
    adaylar = aramaAdaylari(); if (document.activeElement === inp && inp.value) ciz();
  };
  inp.addEventListener("focus", yukle);
  inp.addEventListener("input", ciz);
  inp.addEventListener("keydown", e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      if (ul.hidden) ciz();
      if (sonuc.length) isaretle((aktif + (e.key === "ArrowDown" ? 1 : sonuc.length - 1)) % sonuc.length);
      e.preventDefault();
    } else if (e.key === "Enter") { if (!sonuc.length) sonuc = aramaBul(inp.value, adaylar); git(sonuc[Math.max(aktif, 0)]); e.preventDefault(); }
    else if (e.key === "Escape") { if (!ul.hidden) { kapat(); e.preventDefault(); } else inp.value = ""; }
  });
  ul.addEventListener("mousedown", e => { const li = e.target.closest("li[data-k]"); if (li) { e.preventDefault(); git(sonuc[+li.dataset.k]); } });
  inp.addEventListener("blur", () => setTimeout(kapat, 120));
}

function haritaKur(v) {
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol("pmtiles", protocol.tile);
  const opts = { container: "map", style: TEMA_RENK[tema()].altlik, attributionControl: { compact: true }, minZoom: 3 };
  if (v) { const [z, lat, lng] = v.split("/").map(Number); Object.assign(opts, { zoom: z, center: [lng, lat] }); }
  else opts.bounds = [[25.6, 35.8], [44.8, 42.1]];
  map = new maplibregl.Map(opts);
  altlikURL = opts.style;
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
  // atıf kutusu kapalı başlar (ⓘ ile açılır); açık hali dar ekranda lejant ve zaman çizgisiyle çakışır
  map.once("load", () => document.querySelector(".maplibregl-ctrl-attrib")?.classList.remove("maplibregl-compact-show"));
  // sürgü: ikinci harita ana haritanın kamerasını izler
  map.on("move", () => HARITA2.m?.jumpTo({ center: map.getCenter(), zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch() }));
  map.on("resize", () => HARITA2.m?.resize());
  // seçim ve üzerine gelme çizgileri ikinci haritada da (iki yılın il sınırı sürümleri farklıysa il çizgisi yalnız sağda)
  const sfs = map.setFeatureState.bind(map);
  map.setFeatureState = (f, st) => {
    sfs(f, st);
    if (HARITA2.hazir && ("sel" in st || "hover" in st) && (f.source === "iltarih" ? HARITA2.surum === SURUM : f.sourceLayer !== "il" || !HARITA2.surum))
      HARITA2.m.setFeatureState(f, st);
  };
  return new Promise(res => map.on("load", () => {
    katmanlariEkle();
    olaylar();
    res();
  }));
}
// Bizim kaynak ve katmanlar (genel "map" üzerinde; sürgünün ikinci haritası için de)
function katmanlariEkle() {
  const ilk = map.getStyle().layers[yaziBasi(map.getStyle().layers)]?.id;
  turkceAdlar();
  map.addSource("t", { type: "vector", url: "pmtiles://" + KAROLAR });
  const fill = ["coalesce", ["feature-state", "renk"], VERI_YOK];
  const op = ["case", ["boolean", ["feature-state", "hover"], false], 1, 0.88];
  const add = (id, type, layer, paint, extra = {}) => map.addLayer({ id, type, source: "t", "source-layer": layer, paint, ...extra }, ilk);
  add("il-hit", "fill", "il", { "fill-opacity": 0 });
  // Mahalle zoomunda sınır poligonu olmayan muhtarlıkların alanı boş kalır (seçmenin ~%9'u): oraya tıklanınca ilçe seçilir
  add("ilce-hit", "fill", "ilce", { "fill-opacity": 0 }, { minzoom: Z_MAH });
  add("il-fill", "fill", "il", { "fill-color": fill, "fill-opacity": op });
  map.addSource("iltarih", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  const addT = (id, type, paint) => map.addLayer({ id, type, source: "iltarih", paint, layout: { visibility: "none" } }, ilk);
  addT("it-fill", "fill", { "fill-color": fill, "fill-opacity": op });
  add("ilce-fill", "fill", "ilce", { "fill-color": fill, "fill-opacity": op });
  add("m-fill", "fill", "mahalle", { "fill-color": fill, "fill-opacity": op }, { minzoom: Z_MAH });
  // Birim sınırları beyaz ve ince (dolguları ayırır, renkle yarışmaz); il sınırı yarı saydam koyu
  add("m-edge", "line", "mahalle", { "line-color": "#ffffff", "line-opacity": 0.85, "line-width": ["interpolate", ["linear"], ["zoom"], 9, 0.35, 13, 1.5] }, { minzoom: Z_MAH });
  add("ilce-line", "line", "ilce", { "line-color": "#ffffff", "line-opacity": ["interpolate", ["linear"], ["zoom"], 5, 0.45, 9, 0.8], "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.25, 9, 0.9, 13, 1.8] });
  const ilCizgi = { "line-color": "#2b2830", "line-opacity": 0.62, "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.6, 8, 1.3, 12, 2.4] };
  add("il-line", "line", "il", ilCizgi);
  addT("it-line", "line", ilCizgi);
  const selW = (w1, w2) => ["case", ["boolean", ["feature-state", "sel"], false], w1, ["boolean", ["feature-state", "hover"], false], w2, 0];
  // değişen birim vurgusu (adım 4): genişlik feature-state ile, solma katman saydamlığıyla
  const vurguW = w => ["case", ["boolean", ["feature-state", "degisti"], false], w, 0];
  const vurgu = w => ({ "line-color": "#16151a", "line-width": vurguW(w), "line-opacity": 0, "line-opacity-transition": { duration: 0, delay: 0 } });
  add("m-vurgu", "line", "mahalle", vurgu(2), { minzoom: Z_MAH });
  add("ilce-vurgu", "line", "ilce", vurgu(2));
  add("il-vurgu", "line", "il", vurgu(2.2));
  addT("it-vurgu", "line", vurgu(2.2));
  add("m-sel", "line", "mahalle", { "line-color": "#0b0b0b", "line-width": selW(2.6, 1.4) }, { minzoom: Z_MAH });
  add("ilce-sel", "line", "ilce", { "line-color": "#0b0b0b", "line-width": selW(2.6, 1.4) });
  add("il-sel", "line", "il", { "line-color": "#16151a", "line-width": selW(2.4, 1.4) });
  addT("it-sel", "line", { "line-color": "#16151a", "line-width": selW(2.4, 1.4) });
  // Türkiye dışı soluk (yalnız görsel; scripts/build_maske.py) — en üstte, harita yazılarını da örter
  map.addSource("maske", { type: "geojson", data: DATA + "maske.json" });
  map.addLayer({ id: "maske", type: "fill", source: "maske", paint: { "fill-color": "#eef0f2", "fill-opacity": 0.7 } });
  map.addLayer({ id: "maske-kenar", type: "line", source: "maske", paint: { "line-color": "#2b2830", "line-opacity": 0.28, "line-width": 1 } });
  katmanRenkleri();
}

function ipucuSatiri(tip, key, ik, il) {
  const d = degerOf(tip, key);
  if (!d && bbDisi(tip, key, il, S.mod === "degisim" ? YENI : S.yil)) return `<span class="m">${BB_DISI(S.mod === "degisim" ? YENI : S.yil)}</span>`;
  if (!d) {
    const yok = S.secim === "ana" ? "Sonuç yok" : S.secim === "4" ? "Bu birimde/yılda il genel meclisi seçimi yok" : "Bu birimde bu seçim yapılmadı (ör. belediye sınırı dışındaki köy)";
    return `<span class="m">${yok}${S.mod === "degisim" ? ` (${YA(YENI)})` : ""}</span>`;
  }
  if (S.mod === "degisim") {
    if (d.turFarkli) return `<span class="m">Ana yarış türü farklı (${esc(d.turFarkli)}); karşılaştırılamaz</span>`;
    if (d.adayYok) return `<span class="m">${esc(S.parti)} bu yarışta ${yerde(d.adayYok)} aday/liste göstermedi; karşılaştırılamaz</span>`;
    if (d.degisim == null) return `<span class="m">${esc(S.parti)}: ${yerde(ESKI)} karşılaştırılabilir sonuç yok</span>`;
    const uy = secmenUyari(UNIT[tip](key, YENI), UNIT[tip](key, ESKI)) ? `<br><span class="m">⚠ seçmen sayısı çok değişti; sınır değişmiş olabilir</span>` : "";
    return `${esc(S.parti)}: <b>${puan(farkPuan(d.partiOran, d.partiOran - d.degisim))} puan</b> <span class="m">(${YA(ESKI)} → ${YA(YENI)}: ${pct(d.partiOran - d.degisim)} → ${pct(d.partiOran)})</span>${uy}`;
  }
  if (S.mod === "mvsay") return `<b>${d.mv ?? "–"}</b> milletvekili`;
  const uu = UNIT[tip](key, S.yil);
  if (uu?.sandalye_verisi) return d.kazanan ? `${esc(etiket(d.kazanan))} · ${uu.sandalye[d.kazanan]}/${uu.mv} milletvekili <span class="m">(oy verisi yok)</span>`
    : `<span class="m">${d.mv} milletvekili · parti dağılımı yayımlanmamış ("Milletvekili" görünümü)</span>`;
  const a = adayInfo(S.mod === "oran" ? S.parti : d.kazanan, ik, il), alt = adayAlt(a) || (tip !== "mahalle" ? "" : "");
  const s = S.mod === "kazanan" ? `${esc(etiket(d.kazanan, a))} · ${pct(d.kazOran)} <span class="m">(fark ${pct(d.fark)} puan)</span>`
    : S.mod === "oran" ? `${esc(S.parti)}: ${pct(d.partiOran)}` : `Katılım ${pct(d.katilim)}`;
  return s + (alt && S.mod !== "katilim" ? `<br><span class="m">${esc(alt)}</span>` : "");
}
function olaylar() {
  const tip = document.getElementById("tip");
  const setHover = (layer, id) => {
    if (hover && (hover.layer !== layer || hover.id !== id)) map.setFeatureState(FS(hover.layer, hover.id), { hover: false });
    hover = id == null ? null : { layer, id };
    if (hover) map.setFeatureState(FS(layer, id), { hover: true });
  };
  const goster = (e, html) => {
    tip.innerHTML = html; tip.hidden = false;
    const r = map.getContainer().getBoundingClientRect();
    tip.style.left = Math.min(e.point.x + 14, r.width - tip.offsetWidth - 8) + "px"; tip.style.top = (e.point.y + 14) + "px";
    map.getCanvas().style.cursor = "pointer";
  };
  const yilEk = () => S.mod === "degisim" ? `${YA(ESKI)}→${YA(YENI)}` : YA(S.yil);
  for (const L of ["il-fill", "it-fill"]) map.on("mousemove", L, e => solYil(e, () => {
    const f = e.features[0], i = OZ()?.iller[f.id]; setHover("il", f.id);
    if (yalnizTr()) return goster(e, `<b>${esc(f.properties.ad || OZ(SINIR_YILI)?.iller[f.id]?.ad || "")}</b><span class="m">${YA(S.yil)}</span><br><span class="m">Bu yıl için il sonuçları yayımlanmamış; yalnız Türkiye toplamı var (sağdaki kart).</span>`);
    if (!i && OZ()) return goster(e, `<b>${esc(OZ(SINIR_YILI)?.iller[f.id]?.ad || "")}</b><span class="m">${YA(S.yil)}</span><br><span class="m">${yerde(S.yil)} ayrı il değildi; sonucu o zamanki ilinin toplamında</span>`);
    goster(e, `<b>${esc(i?.ad)}</b><span class="m">${esc(turAdi(f.id))} · ${yilEk()}</span><br>${ipucuSatiri("il", f.id, "*", f.id)}`);
  }));
  map.on("mousemove", "ilce-fill", e => solYil(e, () => {
    const f = e.features[0], c = ILC(S.mod === "degisim" ? YENI : S.yil)?.[f.id]; setHover("ilce", f.id);
    const sub = ilDuzeyi() ? turAdi(c?.il) : `${OZ().tur_ad[S.secim]} · ilçe (merkez) belediyesi`;
    const u = ilceUnit(f.id);
    let ek = "";
    if (S.mod === "kazanan" && u?.kaz_aday) ek = `<br><span class="m">${esc(baslik(u.kaz_aday))}</span>`;
    const yokMetin = ILC(S.mod === "degisim" ? YENI : S.yil) ? `<span class="m">${esc(ilceYok(f.id, f.properties.il))}</span>` : '<span class="m">Yükleniyor…</span>';
    const bugun = c?.ad_2024 ? ` (bugün ${baslik(c.ad_2024)})` : "";
    goster(e, `<b>${esc((c?.ad || f.properties.ad) + bugun)}</b><span class="m">${esc(OZ().iller[c?.il || f.properties.il]?.ad || "")} · ${esc(sub)} · ${yilEk()}</span><br>${c ? ipucuSatiri("ilce", f.id, null, c.il).replace(/<br><span class="m"><\/span>$/, "") + ek : yokMetin}`);
  }));
  map.on("mousemove", "m-fill", e => solYil(e, () => {
    const f = e.features[0], il = f.properties.il, d = ILD(il, S.mod === "degisim" ? YENI : S.yil) || ILD(il, ESKI); setHover("mahalle", f.id);
    const m = d?.muhtarlik[String(f.id)], u = mahUnit(il, String(f.id));
    goster(e, `<b>${esc(m?.ad || f.properties.ad)}</b><span class="m">${esc(m?.ilce || "")} · ${yilEk()}</span><br>${d ? ipucuSatiri("mahalle", [il, String(f.id)], u?.ik, il) : '<span class="m">Yükleniyor…</span>'}`);
  }));
  map.on("mousemove", "ilce-hit", e => {
    if (map.queryRenderedFeatures(e.point, { layers: ["m-fill", "ilce-fill", "il-fill", "it-fill"] }).length) return;
    const f = e.features[0], c = ILC(S.mod === "degisim" ? YENI : S.yil)?.[f.id]; setHover("ilce", f.id);
    goster(e, `<b>${esc(c?.ad || f.properties.ad)}</b><br><span class="m">Bu alanın mahalle sınırı yok (sınır verisinde eşleşmedi).<br>Tıklayın: ilçe kartında bu ilçenin sonuçları ve haritada gösterilemeyen mahalleleri.</span>`);
  });
  for (const l of ["il-fill", "it-fill", "ilce-fill", "m-fill", "ilce-hit"]) map.on("mouseleave", l, () => { setHover(null, null); tip.hidden = true; map.getCanvas().style.cursor = ""; });
  map.on("click", e => {
    const f = map.queryRenderedFeatures(e.point, { layers: ["m-fill", "ilce-fill", "il-fill", "it-fill", "ilce-hit"] })[0];
    if (!f || yalnizTr()) return;
    if (f.layer.id === "il-fill" || f.layer.id === "it-fill") secIl(f.id, true);
    else if (f.layer.id === "ilce-fill") secIlce(f.id, true);
    else if (f.layer.id === "ilce-hit") secIlce(f.id, false);  // mahalle sınırı olmayan alan: ilçe, zoom değişmeden
    else secMah(f.properties.il, String(f.id));
  });
  let onceki = null;
  map.on("zoomend", async () => {
    const d = duzey();
    if (d !== onceki) { onceki = d; await gerekeniYukle().catch(() => {}); boya(); lejant(); duzeyNot(); tablo(); }
  });
  map.on("moveend", () => { gorunenIlleriYukle(); hashYaz(); });
}

// Bu yılın verisinde 2024 ilçesinin karşılığı yoksa neden (arşiv yıllarında il kaydındaki "sonra" listesinden)
function ilceYok(id, il) {
  const y = S.mod === "degisim" ? YENI : S.yil, ilk = Object.values(OZ(y)?.iller || {}).flatMap(i => i.sonra || []).find(x => x.id === Number(id));
  if (ilk?.belde_ust) return `${yerde(y)} ilçe değildi; aynı adlı belde ${baslik(ilk.belde_ust)} ilçesine bağlıydı (belde sonucu o ilçenin kartında).`;
  if (ilk || arsiv(y)) return `${yerde(y)} bu adla ilçe yok: sonradan kurulmuş, bölünmüş ya da adı değişmiş olabilir.`;
  return `${yerde(y)} bu ilçenin sonucu 2024 ilçesine bağlanamadı (YSK kimliği değişmiş).`;
}
const kaynakRozet = (u, y = S.yil) => OZ(y)?.arsiv
  ? rozet("", OZ(y).sadece_il ? `<b>Kaynak:</b> ${esc(OZ(y).kaynak)} (il tablosu). İlçe ve sandık ayrıntısı yok; değerler kaynakta olduğu gibi. <a href="${esc(OZ(y).kaynak_url)}" target="_blank" rel="noopener">Yayın (PDF)</a>`
    : `<b>Kaynak:</b> YSK seçim arşivi tablosu (${fmt.format(u.sandik)} sandık; il/ilçe/belediye toplamı). Sandık ve mahalle ayrıntısı yayımlanmamış; değerler kaynakta olduğu gibi. <a href="${esc(OZ(y).kaynak_url)}" target="_blank" rel="noopener">YSK arşiv sayfası</a>`)
  : OZ(y)?.tutanak
    ? rozet("ok", `<b>Sonuç: gözlenmiş</b> · ${fmt.format(u.sandik)} sandığın toplamı; YSK ilçe birleştirme tutanaklarından (2007). İl geçerli oyları TÜİK ile karşılaştırıldı; farklar notlarda. <a href="${esc(OZ(y).kaynak_url)}" target="_blank" rel="noopener">YSK seçim sayfası</a>`)
    : rozet("ok", `<b>Sonuç: gözlenmiş</b> · ${fmt.format(u.sandik)} sandığın toplamı; YSK toplamlarıyla birebir.`);
// 2007 tutanak verisinde mahalle bağlantısı adla kurulur (tutanakta muhtarlık kimliği yok)
const TUTANAK_ESLESME = { tutanak_ad: "adla", yakin_ad: "yakın adla (yazım farkı)", belde_birlesik: "belde adıyla (2009'da tek mahalleye dönüşen beldenin mahallesi)" };
const ESLESME_AD = { parantez: "kaynaktaki parantez içi adla", ad_degisikligi: "sonradan adı değişen ilçe olarak", il_merkezi: "bugünkü il merkezi ilçesi olarak" };
