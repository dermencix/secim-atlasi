// Seçim Atlası · 07-dayanak.js — dayanak satırları (Oy / Eşleştirme / Sınır), kaynak belgeler, eşleştirme sicili özeti.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- dayanak: oy kaynağı, 2024 sınırına bağlantı ve sınır, ayrı ayrı ----------
// Sonuç sekmesinde üç kısa satır (tek bir "gözlenmiş" etiketi bu üç ayrı konuyu birlikte anlatamıyordu); ayrıntı ve
// kaynak belgeler Notlar sekmesinde. İşaret metinle birlikte: ✓ doğrudan, ! dikkat, – bilgi (renk tek başına anlam taşımaz).
const DAYANAK_IK = { ok: "✓", warn: "!", bilgi: "–" };
const acikVeri = (y = S.yil) => !!OZ(y) && !OZ(y).arsiv && !OZ(y).sadece_il && !OZ(y).tutanak && !OZ(y).oy_yok;
function oyDayanak(u) {
  const O = OZ(), n = u?.sandik ? ` · ${fmt.format(u.sandik)} sandığın toplamı` : "nın toplamı";
  let c = "ok", t;
  if (O.oy_yok) return ["bilgi", "Oy sonucu yayımlanmamış; yalnız milletvekili sayısı (TÜİK yayını)"];
  if (!u) return ["bilgi", "Bu yarışta bu birimin sonucu yok"];
  if (O.yalniz_turkiye) { c = "bilgi"; t = "YSK arşiv tablosu (PDF) · yalnız Türkiye toplamı, kaynakta olduğu gibi"; }
  else if (O.sadece_il) { c = "bilgi"; t = `${O.kaynak} · il tablosu, kaynakta olduğu gibi`; }
  else if (O.arsiv) { c = "bilgi"; t = `YSK arşiv tablosu (PDF) · ilçe/belediye toplamı, sandık ayrıntısı yok`; }
  else if (O.tutanak) t = `YSK ilçe birleştirme tutanakları (PDF'ten okundu)${u?.sandik ? n : ""}`;
  else t = `YSK Açık Veri sandık sonuçları${n}`;
  if (toplamFark(u)) { c = "warn"; t += " · parti toplamları kaynakta tutarsız"; }
  if (u?.fazla_oy_sandik) t += ` · ${fmt.format(u.fazla_oy_sandik)} sandıkta oy kullanan kayıtlı seçmenden fazla (YSK verisinde böyle)`;
  return [c, t];
}
function eslDayanak(tip, il, key) {
  const ilk = S.yil === SINIR_YILI && grupOf(S.yil) === "yerel";
  if (tip === "il") {
    const ek = OZ().iller[il]?.ek_alan;
    if (SURUM) return [ek?.length ? "bilgi" : "ok", `${YA(S.yil)} il düzeni (${Object.keys(OZ().iller).length} il)${ek?.length ? ` · bugünkü ${ek.map(baslik).join(", ")} o yıl bu ile dahil` : ""}`];
    return ["ok", "İl kodu (plaka), 2024 iliyle aynı"];
  }
  if (tip === "ilce") {
    const c = ILC()?.[key];
    if (c?.ad_2024) return ["warn", `Adla: ${yerde(S.yil)} ${baslik(c.ad)} → 2024 ${baslik(c.ad_2024)} (${ESLESME_AD[c.eslesme] || "ad eşleşmesi"})`];
    if (arsiv()) return ["ok", "İlçe adıyla, birebir (arşiv tablosunda kimlik yok)"];
    return ["ok", ilk ? "YSK ilçe kimliği" : "Aynı YSK ilçe kimliği (o yıl → 2024)"];
  }
  if (tip === "belde") return ["ok", "YSK belde kimliği"];
  const m = ILD(il)?.muhtarlik[key];
  if (!m) return ["bilgi", "Bu yılın verisinde bu muhtarlık yok"];
  if (m.yalniz_bu_yil) return ["warn", "2024'te yok: 2024 sınırına bağlanamadı (sonuç tabloda)"];
  const AD = { ad: "Adla (tekil ad, aynı ilçe)", ad_il: "Adla (tekil ad, aynı il)", tutanak_ad: "Tutanaktaki adla (2007 tutanağında kimlik yok)",
    yakin_ad: "Yakın adla (yazım farkı)", belde_birlesik: "Belde adıyla; sonuç bugünkü alanın bir parçasına ait" };
  if (AD[m.eslesme]) return [m.eslesme === "tutanak_ad" ? "bilgi" : "warn", AD[m.eslesme] + (m.kaynak_id ? ` · yılın kimliği ${m.kaynak_id} 2024'te yok` : "")];
  return ["ok", ilk ? "YSK muhtarlık kimliği (2024)" : "Aynı YSK muhtarlık kimliği (o yıl → 2024)"];
}
function sinirDayanak(tip, il, key) {
  if (tip === "il") return SURUM ? ["bilgi", `${YA(S.yil)} il düzeni, 2024 ilçe sınırlarından birleştirildi`] : ["ok", "TKGM il sınırı (2024)"];
  if (tip === "ilce") return S.yil === SINIR_YILI ? ["ok", "TKGM ilçe sınırı (2024)"] : ["bilgi", "TKGM 2024 ilçe sınırı; o yılki alan farklı olabilir"];
  if (tip === "belde") return ["bilgi", "Belde sınırı çizilmiyor; mahalleleri haritada"];
  const f = ILD(il), m = f?.muhtarlik[key];
  if (!m || m.kalite === "yok" || !m.kalite) return ["warn", `Sınır yok: ${NEDEN_AD[(f?.sinirsiz || []).find(x => x.id === key)?.neden] || "eşleşen sınır bulunamadı"}`];
  const risk = m.kalite === "tkgm_riskli" || (m.iou != null && m.iou < 0.5) || m.cakisma;
  return [risk ? "warn" : m.kalite === "osm_dogrulandi" ? "ok" : "bilgi",
    `${KALITE_AD[m.kalite]}${m.iou != null ? ` · OSM↔TKGM örtüşmesi ${m.iou.toLocaleString("tr-TR")}` : ""}${m.cakisma ? " · sınır çakışması" : ""} · resmî sınır değil`];
}
function dayanakSeridi(tip, il, key, u) {
  const satir = [["Oy", oyDayanak(u)]];
  if (tip !== "turkiye") satir.push(["Eşleştirme", eslDayanak(tip, il, key)], ["Sınır", sinirDayanak(tip, il, key)]);
  return `<div class="dayanak" role="group" aria-label="Verinin dayanağı">${satir.map(([ad, [c, t]]) =>
    `<div class="ds ${c}"><span class="ds-ik" aria-hidden="true">${DAYANAK_IK[c]}</span><span class="ds-ad">${ad}</span><span class="ds-de">${esc(t)}</span></div>`).join("")}
    <button type="button" class="ds-git" data-sekme-git="notlar">Kaynak belgeler ve ayrıntı →</button></div>`;
}
// Kaynak belgeler (Notlar): YSK Açık Veri'de birimin sonucunu veren sorgular (scripts/build_kaynak_dizini.py),
// indirme zamanı ve yanıtın SHA-256 özeti; diğer yıllarda yılın kaynak sayfası. Dizin il başına, gerektiğinde yüklenir.
const KAYNAK = {};
const kaynakYukle = (y, il) => KAYNAK[`${y}/${il}`] ||= getJSON(`sonuc/${y}/kaynak${il2(il)}.json`).catch(() => null);
const VERI_SURUMU = document.querySelector('meta[name="veri-surumu"]')?.content || "yerel geliştirme kopyası";
const zamanTr = s => new Date(s).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Istanbul" });
function yanitSatiri(Y, i) {
  const [url, ts, sha, b, et] = Y[i];
  if (url.endsWith(".pdf"))  // 2007: ilçe birleştirme tutanağı (P: partiler, B: bağımsız adaylar)
    return `<li><a href="${esc(url)}" target="_blank" rel="noopener">${esc(decodeURIComponent(url.split("/").pop()))}</a> · ${et === "B" ? "bağımsız aday tutanağı" : "parti tutanağı"} (PDF)`
      + `<span class="m"> · indirildi ${zamanTr(ts)} · SHA-256 <code title="${esc(sha)}">${esc(sha.slice(0, 12))}…</code></span></li>`;
  const tur = url.includes("getSecimSandikSonucList") ? (/[?&]ilceId=\d/.test(url) ? "Sandık sonuçları" : "İl toplamı") : "Sütun başlıkları";
  return `<li>${et === "yenileme" ? "<b>Yenileme seçimi</b> · " : ""}<a href="${esc(url)}" target="_blank" rel="noopener">${tur} sorgusu</a>`
    + (b != null ? ` + <a href="${esc(Y[b][0])}" target="_blank" rel="noopener">parti/aday başlıkları</a>` : "")
    + `<span class="m"> · indirildi ${zamanTr(ts)} · SHA-256 <code title="${esc(sha)}">${esc(sha.slice(0, 12))}…</code></span></li>`;
}
async function kaynakDoldur(tip, il, key) {
  const el = document.getElementById("kaynakBelge");
  if (!el) return;
  const y = S.yil, O = OZ(y), alt = `<p class="m">Veri sürümü: ${esc(VERI_SURUMU)}. Ham yanıtlar indirildiği gibi, adres/zaman/SHA-256 kaydıyla projenin ham veri arşivinde saklanır (sitede yayımlanmaz); SHA-256, kaynağın sonradan değişip değişmediğini sınamaya yarar.</p>`;
  if (!acikVeri(y) && !O.tutanak) {
    el.innerHTML = rozet("", `<b>Kaynak belge:</b> ${esc(O.kaynak || "YSK")}${O.kaynak_url ? ` · <a href="${esc(O.kaynak_url)}" target="_blank" rel="noopener">kaynak sayfası</a>` : ""}. Bu yıl için birim başına sorgu yok (PDF tablolarından okundu).${alt}`);
    return;
  }
  const portal = `<p class="m">Islak imzalı sandık tutanaklarının görüntüleri <a href="https://sonuc.ysk.gov.tr/" target="_blank" rel="noopener">sonuc.ysk.gov.tr</a> adresinde (YSK doğrulama sorusu ister; bu sitede kullanılmadı, sayılar açık veriden).</p>`;
  if (tip === "turkiye") { el.innerHTML = rozet("", `<b>Kaynak belgeler:</b> YSK Açık Veri Portalı (<a href="https://acikveri.ysk.gov.tr/" target="_blank" rel="noopener">acikveri.ysk.gov.tr</a>); il ve ilçe kartlarında sonucu veren sorgular tek tek listelenir.${portal}${alt}`); return; }
  const d = await kaynakYukle(y, il);
  if (!document.body.contains(el) || S.yil !== y) return;
  if (!d) { el.innerHTML = rozet("warn", `<b>Kaynak belgeler:</b> bu ilin kaynak dizini yüklenemedi.${alt}`); return; }
  const t = genel() ? Object.values(d.t)[0] : d.t[S.secim === "ana" ? String(OZ().iller[il]?.ana || 4) : S.secim];
  let sira = [];
  if (t?.ilad) {  // 2007 tutanakları: birimin 2007 ilçesinin PDF'leri (ilçe kartında: bu ilçeye bağlanan muhtarlıkların ilçeleri)
    const f = ILD(il), adlar = tip === "mahalle" ? [f?.muhtarlik[key]?.ilce]
      : tip === "ilce" ? [...new Set(Object.values(f?.muhtarlik || {}).filter(m => String(m.ilce_id) === String(key)).map(m => m.ilce))] : null;
    sira = adlar ? adlar.flatMap(a => t.ilad[a] || []) : t.il;
  } else if (t) {
    if (tip === "il") sira = t.il;
    else if (tip === "mahalle") sira = t.m[key] || [];
    else if (tip === "belde") sira = t.ic[`${S.sec.ilce}|${key}`] || [];
    else sira = Object.entries(t.ic).filter(([k]) => k.startsWith(`${key}|`) && (ilDuzeyi() || k === `${key}|0`)).flatMap(([, v]) => v);
  }
  const ilk = sira.slice(0, 4), kalan = sira.slice(4);
  el.innerHTML = rozet("", `<b>Kaynak belgeler</b> ${O.tutanak ? "(YSK ilçe birleştirme tutanakları; PDF, YSK sunucusunda)" : "(YSK Açık Veri API; JSON, YSK sunucusunda açılır)"}:`
    + (sira.length ? `<ul class="kaynak-liste">${ilk.map(i => yanitSatiri(d.y, i)).join("")}</ul>`
      + (kalan.length ? `<details><summary>${kalan.length} sorgu daha</summary><ul class="kaynak-liste">${kalan.map(i => yanitSatiri(d.y, i)).join("")}</ul></details>` : "")
      : `<p class="m">Bu birim ve yarış için dizinde sorgu bulunamadı.</p>`) + (O.tutanak ? "" : portal) + alt);
}
// Eşleştirme sicili (il kartı, Notlar): bu ilde o yılın sonuçlarının 2024 sınırlarına nasıl bağlandığı; tam liste CSV
function sicilOzeti(il) {
  const f = ILD(il);
  const csv = `<a href="${DATA}sonuc/${S.yil}/eslesme.csv" download="eslesme-sicili_${esc(String(S.yil))}.csv">${YA(S.yil)} eşleştirme sicili (CSV, bütün iller)</a>`;
  if (!f || f.sadece_il || f.mahalle_yok) return rozet("", `<b>Eşleştirme sicili:</b> ${csv} — 2024 sınırına kimlik dışında bir yolla bağlanan ya da bağlanamayan birimler. Resmî bölünme/birleşme kaydı değildir.`);
  const say = {}, ad = { "": "aynı kimlik", ad: "adla", ad_il: "adla (il içinde)", tutanak_ad: "tutanak adıyla", yakin_ad: "yakın adla", belde_birlesik: "belde adıyla", yok: "bağlanamadı" };
  for (const [k, m] of Object.entries(f.muhtarlik)) if (!k.endsWith("_cezaevi")) { const e = m.yalniz_bu_yil ? "yok" : m.eslesme || ""; say[e] = (say[e] || 0) + 1; }
  const satir = Object.entries(say).sort((a, b) => b[1] - a[1]).map(([e, n]) => `${fmt.format(n)} ${ad[e] || e}`).join(" · ");
  return rozet(say.yok || say.ad || say.ad_il || say.yakin_ad || say.belde_birlesik ? "warn" : "", `<b>Eşleştirme (${YA(S.yil)} → 2024 sınırları):</b> ${satir} muhtarlık. ${csv}. Adla bağlantılar tekil ad kuralıyla kurulmuş tahmini eşleşmelerdir; resmî bölünme/birleşme kaydı değildir.`);
}
function dayanak() {
  if (S.mod === "degisim") return "";
  const { il, ilce, m, belde } = S.sec;
  const [tip, key, uu] = m ? ["mahalle", m, mahUnit(il, m)] : belde ? ["belde", belde, (b => b?.[S.secim] || b?.["2"])(beldeBul(il, ilce, belde))]
    : ilce ? ["ilce", ilce, ilceUnit(ilce)] : il ? ["il", il, ilUnit(il)] : ["turkiye", null, null];
  if (tip !== "turkiye" && !uu && tip !== "mahalle") return "";
  return dayanakSeridi(tip, il, key, tip === "turkiye" ? {} : uu) + `<div class="badges kaynakbelge" id="kaynakBelge" data-tip="${tip}">${rozet("", "Kaynak belgeler yükleniyor…")}</div>`
    + (tip === "il" ? `<div class="badges">${sicilOzeti(il)}</div>` : "");
}
