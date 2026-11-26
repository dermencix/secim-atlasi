// Sınır kalitesi kontrol sayfası — data/national/turkiye.pmtiles (il / ilce / mahalle katmanları).
const KALITE = [
  ["osm_dogrulandi", "OSM, TKGM ile uyumlu (IoU ≥ 0,8)", "#184f95"],
  ["osm", "OSM", "#2a78d6"],
  ["tkgm_koy", "TKGM · köy", "#6da7ec"],
  ["tkgm", "TKGM · mahalle", "#9ec5f4"],
  ["tkgm_riskli", "TKGM · kadastro riski", "#eb6834"],
];
const KALITE_AD = Object.fromEntries(KALITE.map(([k, a]) => [k, a]));
const CAKISMA_AD = { kapsayan: "başka bir mahalleyi tamamen kapsıyor (eski üst poligon olabilir)", kapsanan: "başka bir poligonun içinde", kismi: "komşusuyla kısmen örtüşüyor" };
const RAMPA = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#1c5cab", "#184f95", "#0d366b"];
const KAPSAMA_ESIK = [0, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.98];
const fmt = new Intl.NumberFormat("tr-TR");
const pct = (x, d = 1) => x == null ? "–" : (100 * x).toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d }) + "%";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const URL_PM = "pmtiles://" + new URL("data/national/turkiye.pmtiles", location.href).href;

(async function () {
  const meta = await fetch("data/sinir_meta.json").then(r => r.json());
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol("pmtiles", protocol.tile);
  const map = new maplibregl.Map({ container: "map", style: "https://tiles.openfreemap.org/styles/positron",
    bounds: [[25.6, 35.8], [44.8, 42.1]], attributionControl: { compact: true } });
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
  await new Promise(r => map.on("load", r));
  const ilk = map.getStyle().layers.find(l => l.type === "symbol")?.id;
  map.addSource("t", { type: "vector", url: URL_PM });
  const kap = Object.fromEntries(meta.iller.map(i => [i.il_ID, i.secmen_kapsama]));
  // İl kapsama rengi: il katmanındaki "il" (plaka) özniteliğine göre
  const ilRenk = ["match", ["get", "il"]];
  for (const [il, v] of Object.entries(kap)) { let i = 0; KAPSAMA_ESIK.forEach((e, k) => { if (v >= e) i = k; }); ilRenk.push(Number(il), RAMPA[i]); }
  ilRenk.push("#e9e7e2");
  map.addLayer({ id: "il-fill", type: "fill", source: "t", "source-layer": "il", maxzoom: 8, paint: { "fill-color": ilRenk, "fill-opacity": 0.75 } }, ilk);
  const kRenk = ["match", ["get", "k"], ...KALITE.flatMap(([k, , c]) => [k, c]), "#b4b2ab"];
  map.addLayer({ id: "m-fill", type: "fill", source: "t", "source-layer": "mahalle", minzoom: 8, paint: { "fill-color": kRenk, "fill-opacity": 0.75 } }, ilk);
  map.addLayer({ id: "m-edge", type: "line", source: "t", "source-layer": "mahalle", minzoom: 8, paint: { "line-color": "#fcfcfb", "line-width": ["interpolate", ["linear"], ["zoom"], 8, 0.2, 13, 1.2] } }, ilk);
  // Çakışmalar: koyu kesikli dış çizgi
  map.addLayer({ id: "m-cak", type: "line", source: "t", "source-layer": "mahalle", minzoom: 9, filter: ["has", "c"],
    paint: { "line-color": "#0b0b0b", "line-width": 1.6, "line-dasharray": [2, 1.5] } }, ilk);
  map.addLayer({ id: "ilce-line", type: "line", source: "t", "source-layer": "ilce", minzoom: 6, paint: { "line-color": "#52514e", "line-width": ["interpolate", ["linear"], ["zoom"], 6, 0.4, 12, 1.8], "line-opacity": 0.8 } }, ilk);
  map.addLayer({ id: "il-line", type: "line", source: "t", "source-layer": "il", paint: { "line-color": "#0b0b0b", "line-width": ["interpolate", ["linear"], ["zoom"], 4, 0.6, 12, 2.5] } }, ilk);

  const tip = document.getElementById("tip");
  const ilAd = Object.fromEntries(meta.iller.map(i => [i.il_ID, i]));
  const hover = (layer, html) => {
    map.on("mousemove", layer, e => {
      tip.innerHTML = html(e.features[0].properties); tip.hidden = false;
      const r = map.getContainer().getBoundingClientRect();
      tip.style.left = Math.min(e.point.x + 14, r.width - tip.offsetWidth - 8) + "px"; tip.style.top = (e.point.y + 14) + "px";
      map.getCanvas().style.cursor = "pointer";
    });
    map.on("mouseleave", layer, () => { tip.hidden = true; map.getCanvas().style.cursor = ""; });
  };
  hover("il-fill", p => { const i = ilAd[p.il]; return `<b>${esc(p.ad)}</b>Sınır kapsaması: ${pct(i?.secmen_kapsama)} seçmen<br><span class="m">${i?.poligonlu} / ${i?.muhtarlik} muhtarlık · kadastro riskli ${pct(i?.riskli_pay)}</span>`; });
  hover("m-fill", p => `<b>${esc(p.ad)}</b><span class="m">${esc(ilAd[p.il]?.il_ADI || "")}</span><br>${esc(KALITE_AD[p.k] || p.k)}${p.c ? `<br><span class="m">Çakışma: ${esc(CAKISMA_AD[p.c])}</span>` : ""}`);
  // Lejant: z<8 il kapsama ölçeği, z≥8 mahalle sınır kaynağı
  const o = meta.ozet;
  const ilLejant = `<div class="ttl">İl: seçmen ağırlıklı sınır kapsaması</div><div class="ramp">${RAMPA.map(c => `<span style="background:${c}"></span>`).join("")}</div>
    <div class="rampLbl">${KAPSAMA_ESIK.map((v, i) => `<span>${i === 0 ? "<60" : Math.round(v * 100)}</span>`).join("")}<span>%</span></div>`;
  const mahLejant = `<div class="ttl">Mahalle sınır kaynağı</div>` +
    KALITE.map(([k, a, c]) => `<div class="row"><span class="sw" style="background:${c}"></span>${a}<span class="cnt">${fmt.format(o.kalite_sayi[k] || 0)}</span></div>`).join("") +
    `<div class="row"><span class="sw" style="background:#f3f2ef"></span>Sınır yok (çizilmez)<span class="cnt">${fmt.format(o.kalite_sayi.yok || 0)}</span></div>` +
    `<div class="row"><span class="sw" style="border:1.6px dashed #0b0b0b;background:transparent"></span>Çakışma işareti (z9+)</div>`;
  const lejant = () => {
    const yakin = map.getZoom() >= 8;
    document.getElementById("zoomnote").hidden = yakin;
    document.getElementById("legend").innerHTML = yakin ? mahLejant : ilLejant;
  };
  map.on("zoomend", lejant); lejant();

  // Özet
  const pay = o.kalite_secmen_pay;
  document.getElementById("ozet").innerHTML = `<h3>Türkiye geneli</h3>
    <div class="stat"><div><div class="k">Seçmen kapsaması</div><div class="v">${pct(o.secmen_kapsama)}</div></div>
      <div><div class="k">Poligonlu muhtarlık</div><div class="v">${fmt.format(o.poligonlu)} / ${fmt.format(o.muhtarlik)}</div></div>
      <div><div class="k">OSM–TKGM medyan IoU</div><div class="v">${o.iou_medyan.toLocaleString("tr-TR")} <span class="muted">(n=${fmt.format(o.iou_n)})</span></div></div>
      <div><div class="k">Riskli ilçe</div><div class="v">${o.riskli_ilce}</div></div></div>
    <div class="bars">${KALITE.concat([["yok", "Sınır yok", "#d9d7d0"]]).map(([k, a, c]) => `<div class="bar"><span><span class="sw" style="background:${c}"></span>${a}</span><span class="v">${pct(pay[k])} seçmen</span>
      <div class="track"><div class="fill" style="width:${100 * (pay[k] || 0)}%;background:${c}"></div></div></div>`).join("")}</div>
    <p class="muted" style="margin:10px 0 0">Sınırsız kalma nedenleri: ${Object.entries(o.neden_sayi).map(([k, v]) => `${esc(k.replace(/_/g, " "))} ${fmt.format(v)}`).join(" · ")}.
    Çakışma: ${Object.entries(o.cakisma_turu).map(([k, v]) => `${k} ${fmt.format(v)}`).join(" · ")}.</p>
    <p class="muted" style="margin:6px 0 0">Karo arşivi: ${Object.values(meta.karo).reduce((s, z) => s + z.toplam_MB, 0).toFixed(0)} MB · en büyük karo ${Math.max(...Object.values(meta.karo).map(z => z.maks_KB)).toFixed(0)} KB (gzip).</p>`;

  // İl tablosu
  let sirala = { k: "secmen_kapsama", y: 1 };
  const kol = [["il_ADI", "İl"], ["muhtarlik", "Muhtarlık"], ["poligonlu", "Poligonlu"], ["secmen_kapsama", "Kapsama"], ["osm_pay", "OSM payı"], ["riskli_pay", "Riskli"]];
  const ciz = () => {
    const rows = [...meta.iller].sort((a, b) => (typeof a[sirala.k] === "string" ? a[sirala.k].localeCompare(b[sirala.k], "tr") : a[sirala.k] - b[sirala.k]) * sirala.y);
    document.getElementById("iltablo").innerHTML = `<thead><tr>${kol.map(([k, t]) => `<th data-k="${k}"${k === "il_ADI" ? ' style="text-align:left"' : ""}>${t}${k === sirala.k ? (sirala.y > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(r => `<tr><td class="sel" data-il="${r.il_ID}">${esc(r.il_ADI)}</td><td>${fmt.format(r.muhtarlik)}</td><td>${fmt.format(r.poligonlu)}</td>
      <td>${pct(r.secmen_kapsama)}</td><td>${pct(r.osm_pay)}</td><td>${pct(r.riskli_pay)}</td></tr>`).join("")}</tbody>`;
  };
  ciz();
  document.getElementById("iltablo").addEventListener("click", e => {
    const th = e.target.closest("th"), td = e.target.closest("td.sel");
    if (th) { sirala = { k: th.dataset.k, y: sirala.k === th.dataset.k ? -sirala.y : 1 }; ciz(); }
    if (td) { const i = ilAd[td.dataset.il]; if (i?.bbox) map.fitBounds(i.bbox, { padding: 30 }); window.scrollTo({ top: 0, behavior: "smooth" }); }
  });
})();
