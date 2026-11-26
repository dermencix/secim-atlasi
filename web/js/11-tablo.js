// Seçim Atlası · 11-tablo.js — tablo ve CSV.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- tablo ----------
function tabloSatirlari() {
  const { il, ilce } = S.sec, y = S.mod === "degisim" ? YENI : S.yil;
  if (!il) return { baslik: "İller", rows: Object.entries(OZ(y).iller).map(([id, i]) => ({ id, tip: "il", key: id, ad: i.ad, ust: i.bb ? "Büyükşehir" : "", u: ilUnit(id, y) })) };
  const ilc = ILC(y);
  if (sadeceIl(y) || sadeceIl(ESKI)) return { baslik: `${OZ(y).iller[il]?.ad || ""} · ${YA(sadeceIl(y) ? y : ESKI)} için ilçe sonucu yok`, rows: [] };
  if (!ilce) return { baslik: `${OZ(y).iller[il].ad} · ilçeler`, rows: ilc ? Object.entries(ilc).filter(([, c]) => c.il === il)
    .map(([id, c]) => ({ id, tip: "ilce", key: id, ad: c.ad, ust: "", u: ilceUnit(id, y), kazAday: ilceUnit(id, y)?.kaz_aday })) : [] };
  if (mahYok()) return { baslik: `${ilc?.[ilce]?.ad || ""} · ${arsiv(y) ? y : [YENI, ESKI].find(arsiv)} için mahalle/köy sonucu yayımlanmamış`, rows: [] };
  const d = ILD(il, y);
  if (!d) return { baslik: "Yükleniyor…", rows: [] };
  const bd = S.sec.belde && !S.sec.m ? S.sec.belde : null;  // belde seçiliyse yalnız beldenin mahalleleri
  return { baslik: `${bd ? baslik(beldeBul(il, ilce, bd, y)?.ad || "") + " beldesi" : ilc?.[ilce]?.ad || ""} · mahalle/köyler`, rows: Object.entries(d.muhtarlik).filter(([, m]) => m.ilce_id === ilce && (!bd || m.belde_id === bd))
    .map(([id, m]) => { const u = mahUnit(il, id, y); return { id, tip: "m", key: [il, id], ad: m.ad, ust: m.cezaevi ? "cezaevi" : (m.yalniz_bu_yil ? "2024'te yok" : m.kalite === "yok" ? "sınırsız" : ""), u, aday: a => adayInfo(a, u?.ik, il, y) }; }) };
}
// ---------- tabloyu CSV indir ----------
// Görünen tablo (sıralama ve tablo araması uygulanmış hâli), bütün sütunlarıyla. Excel'in Türkçe ayarıyla açılsın diye
// ayraç ";" ve ondalık virgül; UTF-8 BOM.
let SON_TABLO = null;
const yarisDosya = () => genel() ? "" : S.secim === "ana" ? "ana yaris" : OZ().tur_ad?.[S.secim] || "";
function csvIndir() {
  if (!SON_TABLO?.R.length) return;
  const { kol, R, baslik: b } = SON_TABLO;
  const sayi = (x, d = 1) => x == null || isNaN(x) ? "" : x.toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: false });
  const hucre = (r, c) => c === "secmen" || c === "mv" ? (r[c] == null ? "" : String(r[c]))
    : c === "kazanan" ? (r.kazanan === "–" ? "" : etiket(r.kazanan, r.a))
    : ["katilim", "kazOran", "fark", "partiOran", "degisim"].includes(c) ? sayi(r[c]) : String(r[c] ?? "");
  const q = v => /[";\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
  // bağlam: her satırda seçim, yarış ve düzey; sonda kaynak (dosya başka birine gidince de neyin sonucu olduğu belli olsun)
  const secimAd = `${GRUPLAR[S.grup].ad} ${YA(S.yil)}`, duzeyAd = { il: "il", ilce: "ilçe", m: "mahalle/köy" };
  // il düzeyinde yapılan yarışta ilin adı da (ör. "Bursa Büyükşehir Belediye Başkanlığı"): ilçe/mahalle satırı o yarışın oylarıdır
  const ilYarisi = il => il ? `${baslik(OZ().iller[il]?.ad || "")} ${turAdi(il)}` : "";
  const yarisOf = r => genel() ? (OZ().secim || secimAd)
    : r.tip === "il" ? (ilDuzeyi() ? ilYarisi(r.id) : OZ().tur_ad?.[S.secim]) : r.tip === "ilce" ? (ilDuzeyi() ? ilYarisi(ILC()?.[r.id]?.il) : OZ().tur_ad?.[S.secim])
    : (ilDuzeyi() ? ilYarisi(S.sec.il) : OZ().tur_ad?.[S.secim]);
  const kaynak = OZ()?.arsiv || OZ()?.sadece_il ? (OZ().kaynak || "YSK seçim arşivi") : OZ()?.tutanak ? "YSK ilçe birleştirme tutanakları" : "YSK Açık Veri Portalı, sandık sonuçları toplamı";
  const ek = `Seçim Atlası (${location.origin}), indirildi ${new Date().toISOString().slice(0, 10)}`;
  const satirlar = [["Seçim", "Yarış", "Düzey", ...kol.map(([, t]) => t), "Kaynak"].map(q).join(";"),
    ...R.map(r => [secimAd, yarisOf(r) || "", duzeyAd[r.tip] || r.tip, ...kol.map(([c]) => hucre(r, c)), `${kaynak} · ${ek}`].map(v => q(String(v))).join(";"))];
  const blob = new Blob(["\ufeff" + satirlar.join("\r\n")], { type: "text/csv;charset=utf-8" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob),
    download: `secim-atlasi_${sade(`${GRUPLAR[S.grup].ad} ${b} ${yarisDosya()}`).replace(/ /g, "-")}.csv` });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  bildir(`${fmt.format(R.length)} satır CSV olarak indirildi`);
}
function tablo() {
  let res;
  try { res = tabloSatirlari(); } catch { res = { baslik: "Yükleniyor…", rows: [] }; }
  const q = sade(document.getElementById("ara").value);
  const bask = !genel() && (S.secim === "2" || (S.secim === "ana" && res.rows[0]?.tip !== "il")) && S.mod !== "degisim";
  const R = res.rows.map(r => {
    const d = (S.mod === "degisim" ? degerOf(r.tip === "m" ? "mahalle" : r.tip, r.key) : deger(r.u)) || {};
    if (S.mod === "degisim" && secmenUyari(UNIT[r.tip === "m" ? "mahalle" : r.tip](r.key, YENI), UNIT[r.tip === "m" ? "mahalle" : r.tip](r.key, ESKI))) r.ust = (r.ust ? r.ust + " · " : "") + "⚠ seçmen değişti";
    const a = d.kazanan && r.aday ? r.aday(d.kazanan) : null;
    return { ...r, secmen: r.u?.secmen ?? null, katilim: d.katilim, kazanan: d.kazanan || "–",
      kazAday: a?.aday ? baslik(a.aday) : (r.kazAday ? baslik(r.kazAday) : ""), kazOran: d.kazOran, fark: d.fark,
      partiOran: d.partiOran, degisim: d.degisim, mv: d.mv ?? null, a };
  }).filter(r => !q || sade(r.ad).includes(q));  // üst aramayla aynı kural: "gorukle" = "Görükle"
  const { k, y } = S.sirala;
  R.sort((a, b2) => (typeof a[k] === "string" ? a[k].localeCompare(b2[k], "tr") : (a[k] ?? -1e9) - (b2[k] ?? -1e9)) * y);
  const kol = [["ad", "Ad"], ["ust", "Not"], ["secmen", "Seçmen"], ["katilim", "Katılım"], ["kazanan", "Birinci"]];
  if (bask) kol.push(["kazAday", "Aday"]);
  kol.push(["kazOran", oyYok() ? "Birinci mv %" : "Birinci %"], ["fark", "Fark (puan)"]);
  if (mvVar()) kol.push(["mv", "Milletvekili"]);
  if ((S.mod === "oran" || S.mod === "degisim") && S.parti) kol.push(["partiOran", `${S.parti} %`]);
  if (S.mod === "degisim") kol.push(["degisim", `Değişim ${YA(ESKI)}→${YA(YENI)}`]);
  SON_TABLO = { baslik: `${res.baslik} · ${baslikYil()}`, kol: kol.map(k => [...k]), R };  // CSV: dar ekranda gizlenen sütunlar da
  if (matchMedia("(max-width: 600px)").matches) {
    const tut = new Set(["ad", "kazanan", "kazOran", "fark", "mv", "partiOran", "degisim"]);
    for (let i = kol.length - 1; i >= 0; i--) if (!tut.has(kol[i][0])) kol.splice(i, 1);
    for (const k of kol) if (k[0] === "kazOran") k[1] = "%"; else if (k[0] === "fark") k[1] = "Fark";
  }
  const metin = new Set(["ad", "ust", "kazanan", "kazAday"]);
  const hucre = (r, c) => c === "ad" ? `<td class="sel" data-tip="${r.tip}" data-id="${r.id}">${esc(r.ad)}</td>`
    : c === "ust" || c === "kazAday" ? `<td style="text-align:left" class="muted">${esc(r[c])}</td>`
    : c === "kazanan" ? `<td style="text-align:left">${r.kazanan === "–" ? "–" : `<span class="sw-inline" style="background:${renkOf(r.kazanan)}"></span>${esc(etiket(r.kazanan, r.a))}`}</td>`
    : c === "secmen" || c === "mv" ? `<td>${r[c] == null ? "–" : fmt.format(r[c])}</td>`
    : c === "fark" ? `<td>${pct(r.fark).replace("%", "")}</td>` : c === "degisim" ? `<td>${puan(r.degisim == null ? null : farkPuan(r.partiOran, r.partiOran - r.degisim))}</td>` : `<td>${pct(r[c])}</td>`;
  document.getElementById("tabloKart").hidden = !res.rows.length;
  // tablo araması başka yere geçince korunur; sıfır sonuçta görünür bir çıkış
  const bosEl = document.getElementById("tabloBos");
  bosEl.hidden = !(q && res.rows.length && !R.length);
  bosEl.innerHTML = bosEl.hidden ? "" : `“${esc(document.getElementById("ara").value)}” için bu listede sonuç yok. <button type="button">Aramayı temizle</button>`;
  bosEl.querySelector("button")?.addEventListener("click", () => { document.getElementById("ara").value = ""; tablo(); document.getElementById("ara").focus(); });
  listeBag(document.getElementById("kart"));
  const csv = document.getElementById("csvIndir");
  csv.disabled = !R.length;
  csv.title = R.length ? "Görünen tabloyu CSV olarak indir" : "İndirilecek satır yok (tablo boş ya da arama sonuç vermedi)";
  document.getElementById("tabloBaslik").textContent = `${res.baslik} · ${baslikYil()} · ${R.length}`;
  document.getElementById("tablo").innerHTML = `<thead><tr>${kol.map(([c, t]) => `<th data-k="${c}"${metin.has(c) ? ' style="text-align:left"' : ""}>${esc(t)}${c === k ? (y > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}</tr></thead>
    <tbody>${R.slice(0, 1500).map(r => `<tr>${kol.map(([c]) => hucre(r, c)).join("")}</tr>`).join("")}</tbody>`;
}
