// Seçim Atlası · 05-gezinme.js — seçim ve gezinme (il/ilçe/mahalle/belde).
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- seçim (gezinme) ----------
function selTemizle() {
  if (S.sec.il) map.setFeatureState(FS("il", S.sec.il), { sel: false });
  if (S.sec.ilce) map.setFeatureState(FS("ilce", S.sec.ilce), { sel: false });
  if (S.sec.m) map.setFeatureState(FS("mahalle", S.sec.m), { sel: false });
  for (const k of S.sec.beldeMah || []) map.setFeatureState(FS("mahalle", k), { sel: false });
}
async function secIl(il, zoom) {
  il = Number(il); selTemizle();
  S.sec = { il, ilce: null, m: null };
  map.setFeatureState(FS("il", il), { sel: true });
  if (zoom && OZ().iller[il]?.bbox) map.fitBounds(OZ().iller[il].bbox, { padding: 30 });
  paneller();
  await gerekeniYukle().catch(() => {}); boya(); lejant(); paneller();
}
async function secIlce(id, zoom) {
  id = Number(id);
  await Promise.all(karsiYillar().map(ilcYukle)).catch(() => {});
  const c = ILC(YENI)?.[id] || ILC(S.yil)?.[id];
  if (!c) return;
  selTemizle();
  S.sec = { il: c.il, ilce: id, m: null };
  map.setFeatureState(FS("ilce", id), { sel: true });
  if (zoom && c.bbox) {
    // Yüzölçümü büyük ilçe bütünüyle sığınca zoom mahalle eşiğinin altında kalıyordu (harita ilçede durur):
    // mahalle verisi olan yıllarda ilçenin ortasına mahalle düzeyinde in
    const cam = map.cameraForBounds(c.bbox, { padding: 30 });
    if (cam && !mahYok() && cam.zoom < Z_MAH) map.easeTo({ center: cam.center, zoom: Z_MAH + 0.05 });
    else map.fitBounds(c.bbox, { padding: 30 });
  }
  paneller();
  await gerekeniYukle().catch(() => {}); boya(); lejant(); paneller();
}
async function secMah(il, mid) {
  il = Number(il);
  if (mahYok()) return secIl(il, false);
  S.sec.il = il; await gerekeniYukle().catch(() => {});
  const m = mahDosya(il, mid)?.muhtarlik[mid];
  selTemizle();
  S.sec = { il, ilce: m?.ilce_id ?? null, m: mid };
  if (!mid.endsWith("_cezaevi")) map.setFeatureState(FS("mahalle", mid), { sel: true });
  boyaMahIl(il); paneller();
}
// ---------- belde belediyesi ----------
// Belde sonuçları il dosyasındaki ilçe listesinde (beldeler[ilçe]). Kimlik 2009–2024'te YSK belde_ID (yıllar arası aynı);
// arşiv yıllarında (1994–2004) yerel sıra no → değişimde kimlik, olmazsa adla eşlenir. Beldenin sınırı yok: mahalleleri vurgulanır.
const beldeBul = (il, ilce, bid, y = S.yil) => (ILD(il, y)?.beldeler?.[ilce] || []).find(b => String(b.belde_id) === String(bid));
function beldeEsle(il, ilce, b, y) {
  const bl = ILD(il, y)?.beldeler?.[ilce] || [];
  return (!arsiv(y) && !arsiv(S.mod === "degisim" ? YENI : S.yil) && bl.find(x => x.belde_id === b.belde_id)) || bl.find(x => sade(x.ad) === sade(b.ad));
}
const beldeMahalleleri = (il, bid) => Object.entries((ILD(il) || ILD(il, YENI))?.muhtarlik || {}).filter(([k, m]) => m.belde_id === Number(bid) && !k.endsWith("_cezaevi"));
async function secBelde(il, ilce, bid, zoom) {
  il = Number(il); ilce = Number(ilce); bid = Number(bid);
  S.sec.il = il; await gerekeniYukle().catch(() => {});
  selTemizle();
  const ml = beldeMahalleleri(il, bid);
  S.sec = { il, ilce, m: null, belde: bid, beldeMah: ml.map(([k]) => k) };
  for (const k of S.sec.beldeMah) map.setFeatureState(FS("mahalle", k), { sel: true });
  const kut = ml.map(([, m]) => m.bbox).filter(Boolean);
  if (zoom && kut.length) map.fitBounds([[Math.min(...kut.map(b => b[0])), Math.min(...kut.map(b => b[1]))], [Math.max(...kut.map(b => b[2])), Math.max(...kut.map(b => b[3]))]], { padding: 60, maxZoom: 13 });
  else if (zoom) { const c = ILC(YENI)?.[ilce] || ILC()?.[ilce]; if (c?.bbox) map.fitBounds(c.bbox, { padding: 30 }); }
  boya(); lejant(); paneller();
  document.getElementById("panel").scrollTop = 0;
}
function kartBelde(il, ilce, bid) {
  const c = ILC(YENI)?.[ilce] || ILC()?.[ilce], i = OZ().iller[il];
  const y = S.mod === "degisim" ? YENI : S.yil, b = beldeBul(il, ilce, bid, y);
  if (!ILD(il, y)) return `<p class="muted">Yükleniyor…</p>`;
  if (!b) return `<h2>Belde</h2><p class="empty">Bu belde ${YA(y)} verisinde yok (o yıl belediye değildi ya da sonradan kapatıldı).</p>`;
  const tur = S.secim === "3" ? "3" : "2", turAd = tur === "2" ? "Başkanlığı" : "Meclisi";
  let h = `<h2>${esc(baslik(b.ad))}</h2><div class="muted">${esc(baslik(c?.ad || ""))} · ${esc(i?.ad || "")} · belde belediyesi · ${baslikYil()}</div>`;
  h += S.secim === "2" || S.secim === "3"
    ? `<div class="yaris"><b>${esc(baslik(b.ad))} Belde Belediye ${turAd} seçimi</b>.<br><button type="button" data-yaris="${tur === "2" ? "3" : "2"}">${tur === "2" ? "Belediye meclisi" : "Belediye başkanlığı"} sonucuna geç →</button></div>`
    : `<div class="yaris">Beldede yalnız belediye seçimleri yapılır; aşağıdaki sonuç <b>belde belediye başkanlığı</b> seçimidir.${S.secim === "ana" ? " Ana yarışın (büyükşehir ya da il genel meclisi) bu beldedeki oyları mahalle kartlarında." : ""}<br><button type="button" data-yaris="2">Yarışı "Belediye başkanlığı" yap →</button></div>`;
  if (S.mod === "degisim") {
    const e = beldeEsle(il, ilce, b, ESKI);
    return h + (e?.[tur] && b[tur] ? karsilastirma(b[tur], e[tur], null) : `<p class="empty">${YA(ESKI)} verisinde bu beldenin ${turAd.toLocaleLowerCase("tr-TR")} sonucu yok.</p>`);
  }
  const u = b[tur];
  if (!u) return h + (yenilemeYok(b.yenileme_yok, tur) || `<p class="empty">Bu seçim ${YA(S.yil)} yılında bu beldede yapılmadı.</p>`);
  const af = a => u.adaylar?.[a];
  h += yenilemeKutu(u) + ozetSatir(u, af, tur === "2") + kv(u) + barlar(u, 8, af);
  const ml = beldeMahalleleri(il, bid);
  if (ml.length) h += `<h3 style="margin-top:14px">Mahalleleri (${ml.length})</h3><ul class="list">${ml.map(([k, m]) => {
    const d = deger(mahUnit(il, k));
    return `<li><span><button type="button" class="satir-git" data-m="${esc(k)}">${esc(baslik(m.ad))}</button></span><span>${d ? `<span class="sw-inline" style="background:${renkOf(d.kazanan)}"></span>${esc(etiket(d.kazanan))} ${pct(d.kazOran)}` : "–"}</span></li>`;
  }).join("")}</ul><p class="muted">Mahalle sonuçları seçili yarışa göre.</p>`;
  h += `<div class="badges">${kaynakRozet(u)}${u.fazla_oy_sandik ? rozet("warn", `<b>Uyarı:</b> ${u.fazla_oy_sandik} sandıkta oy kullanan sayısı kayıtlı seçmenden fazla.`) : ""}</div>`;
  return h;
}
function yukari(duz) {
  selTemizle();
  if (duz === "turkiye") { S.sec = { il: null, ilce: null, m: null }; map.fitBounds([[25.6, 35.8], [44.8, 42.1]]); }
  else if (duz === "il") return secIl(S.sec.il, true);
  else if (duz === "ilce") return secIlce(S.sec.ilce, true);
  paneller();
}
