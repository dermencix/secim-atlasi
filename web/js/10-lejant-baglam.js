// Seçim Atlası · 10-lejant-baglam.js — bağlam satırı ve lejant.
// Klasik betik: dosyalar turkiye.html'deki sırayla yüklenir, üst düzey adlar ortaktır.
// ---------- lejant ve düzey notu ----------
// ---------- bağlam satırı ("Neye bakıyorum?") ----------
// Haritanın sol üstünde üç satır: 1) seçim ve yarış, yerin adıyla (Nilüfer'e bakarken "Bursa Büyükşehir Belediye
// Başkanlığı": Nilüfer Belediyesi sanılmasın); 2) rengin anlamı, düzey ve seçili yer; 3) tek not (uyarı ya da
// yakınlaştırma ipucu). Ekran okuyucu yalnız 1–2 değişince okur. Aynı metinden sekme başlığı.
const yerAdi = s => baslik(String(s || "").replace(/\s+(MAH\.?|MAHALLESİ|KÖYÜ|KÖY)$/i, ""));
const DUZEY_KISA = { il: "il", ilce: "ilçe", mahalle: "mahalle/köy" };
const YARIS_SIRA = { turkiye: 0, il: 1, ilce: 2, belde: 2.5, mahalle: 3 };
function baglam() {
  const O = OZ();
  if (!O) return null;
  const { il, ilce, m, belde } = S.sec, d = duzey(), i = il ? O.iller[il] : null;
  const ilAd = i ? baslik(i.ad) : null;
  const ilceAd = ilce ? baslik((ILC()?.[ilce] || ILC(YENI)?.[ilce])?.ad || "") : null;
  const beldeAd = belde ? baslik(beldeBul(il, ilce, belde)?.ad || beldeBul(il, ilce, belde, YENI)?.ad || "") : null;
  const mAd = m ? yerAdi(mahDosya(il, m)?.muhtarlik[m]?.ad || "") : null;
  // 1) yarış ve yarışın coğrafyası
  let yaris, yd;
  if (genel()) { yaris = O.tur_ad[parseInt(Object.keys(O.turkiye)[0])] || ""; yd = "turkiye"; }
  else if (yalnizTr()) { yaris = O.tur_ad[S.secim === "ana" ? 4 : S.secim]; yd = "turkiye"; }
  else if (S.secim === "ana") {
    yaris = i ? (i.ana === 6 ? `${ilAd} Büyükşehir Belediye Başkanlığı` : `${ilAd} İl Genel Meclisi`) : "Ana yarış: büyükşehir başkanlığı ya da il genel meclisi";
    yd = "il";
  } else if (S.secim === "4") { yaris = i ? `${ilAd} İl Genel Meclisi` : "İl Genel Meclisi"; yd = "il"; }
  else {
    const tur = O.tur_ad[S.secim];
    if (belToplam()) { yaris = `${tur} · ildeki bütün belediyelerin toplamı`; yd = "il"; }
    else if (belde && beldeAd) { yaris = `${beldeAd} ${tur}`; yd = "belde"; }
    else if (ilceAd) { yaris = `${ilceAd} ${tur}`; yd = "ilce"; }
    else { yaris = `${tur} · her ilçede ilçe (merkez) belediyesi`; yd = "ilce"; }
  }
  const ne = `${baslikYil()}${S.grup === "yerel" ? " Yerel Seçim" : ""} · ${yaris}`;
  // 2) ölçü, düzey, seçili yer
  const ref = genel() && Object.keys(O.turkiye)[0].startsWith("7");  // halkoylaması (aday_secimi de işaretli)
  const olcu = { kazanan: ref ? "Önde çıkan seçenek" : adaySecimi() ? "Birinci aday" : "Birinci parti", mvsay: "Çıkan milletvekili sayısı",
    oran: `${S.parti} oy oranı (%)`, katilim: "Katılım (%)", degisim: `${S.parti} oy oranındaki değişim (puan)` }[S.mod];
  const p = [olcu];
  if (!yalnizTr()) p.push(`${DUZEY_KISA[d]} bazında`);
  const [secTip, secAd] = mAd ? ["mahalle", mAd] : beldeAd ? ["belde", beldeAd] : ilceAd ? ["ilce", ilceAd] : ilAd ? ["il", ilAd] : [];
  if (secAd && YARIS_SIRA[secTip] > YARIS_SIRA[yd]) p.push(`seçili: ${bulunma(secAd)}ki oylar`);
  if (SURGU.aktif) p.push(`solda ${YA(SURGU.yil)}, sağda ${YA(S.yil)}`);
  if (S.mod !== "kazanan" && S.mod !== "mvsay" && S.olcek === "goreli") p.push("alan içi ölçek");
  // 3) not: önce durum/uyarı, sonra bilgi ya da yakınlaştırma ipucu
  const nt = [];
  let uyari = false;
  if (yalnizTr()) nt.push("Bu seçim için yalnız Türkiye toplamı var; harita boyanmaz.");
  else {
    if (S.mod === "oran" && PARTI_YOK) { nt.push(`${S.parti} bu seçimde yer almıyor; harita boyanmaz.`); uyari = true; }
    if (SURGU.aktif) nt.push(`Sürgü: aynı yarış ve renk ölçeği. Gri: o yıl sonuç yok ya da sınır eşleşmedi${SURGU.partiYok ? ` (${S.parti} ${yerde(SURGU.yil)} yok)` : ""}.`);
    if (!uyari && secTip && S.mod !== "degisim") {
      try {  // seçili birimin dayanağında dikkat satırı varsa (Notlar'daki ayrıntının kısası)
        const key = secTip === "mahalle" ? m : secTip === "belde" ? belde : secTip === "ilce" ? ilce : il;
        const uu = secTip === "mahalle" ? mahUnit(il, m) : secTip === "belde" ? (b => b?.[S.secim] || b?.["2"])(beldeBul(il, ilce, belde)) : secTip === "ilce" ? ilceUnit(ilce) : ilUnit(il);
        const w = [["Oy", oyDayanak(uu)], ["Eşleştirme", eslDayanak(secTip, il, key)], ["Sınır", sinirDayanak(secTip, il, key)]].find(([, [c]]) => c === "warn");
        // Oy satırında yalnız uyarının kendisi (kaynak adı Notlar'da)
        if (w) { nt.push(`${secAd} · ${w[0]}: ${w[0] === "Oy" ? w[1][1].split(" · ").filter(x => /tutarsız/.test(x)).join(" · ") || w[1][1] : w[1][1]}.`); uyari = true; }
      } catch {}
    }
    const yok = mahYok();
    if (ilYok()) nt.push(`Yalnız il sonuçları var.${SURUM ? ` İl sınırları ${YA(S.yil)} düzenine göre (${Object.keys(O.iller).length} il).` : ""}`);
    else if (!SURGU.aktif && !uyari) nt.push(d === "il" ? (yok ? "Yakınlaştırınca ilçe (bu yıl mahalle verisi yok)." : "Yakınlaştırınca ilçe, sonra mahalle.")
      : d === "ilce" ? (yok ? "Mahalle/köy sonucu yayımlanmamış; harita ilçede durur." : belediye() ? "Renk: ilçe (merkez) belediyesi; beldeler kartta. Yakınlaştırınca mahalle." : "Yakınlaştırınca mahalle.")
      : "");
  }
  return { ne, nasil: p.join(" · "), not: nt.filter(Boolean).join(" "), uyari,
    baslik: `${secAd ? secAd + " · " : ""}${baslikYil()} ${yd === "turkiye" || secAd ? yaris.split(" · ")[0] : GRUPLAR[S.grup].ad} · Seçim Atlası` };
}
const BAGLAM_KISA = "secim-baglam-kisa";
function duzeyNot() {
  const b = baglam();
  if (!b) return;
  const yaz = (id, t) => { const e = document.getElementById(id); if (e.textContent !== t) e.textContent = t; };  // değişmeyen satır yeniden okunmasın
  yaz("bgNe", b.ne); yaz("bgNasil", b.nasil); yaz("bgNot", b.not);
  document.getElementById("bgNot").classList.toggle("uyari", b.uyari);
  document.title = b.baslik;
}
function baglamKur() {
  const el = document.getElementById("duzey");
  try { el.classList.toggle("kisa", localStorage.getItem(BAGLAM_KISA) === "1"); } catch {}
  document.getElementById("bgDegistir").onclick = e => { e.stopPropagation(); seceneklerAc(true); };
  el.onclick = () => {  // telefonda dokununca tek satıra küçülür / açılır (tercih saklanır)
    if (!matchMedia("(max-width: 600px)").matches) return;
    const k = el.classList.toggle("kisa");
    try { localStorage.setItem(BAGLAM_KISA, k ? "1" : "0"); } catch {}
  };
}
let LEJ_ACIK = false;  // lejantta "daha" bölümü açık kalsın (yeniden çizimde kapanmasın)
function lejant() {
  const el = document.getElementById("legend");
  if (yalnizTr()) { el.innerHTML = `<div class="ttl">${YA(S.yil)} · harita boyanmaz</div><div class="muted">İl sonuçları yayımlanmamış; YSK arşivinde yalnız Türkiye toplamı var. Sonuç sağdaki kartta.</div>`; return; }
  const rampa = (cols, esik, ttl, alt, ilkEtiket) => `<div class="ttl">${ttl}</div><div class="ramp">${cols.map(c => `<span style="background:${c}"></span>`).join("")}</div>
    <div class="rampLbl">${esik.map((v, i) => `<span>${i === 0 && ilkEtiket != null ? ilkEtiket : v.toLocaleString("tr-TR")}</span>`).join("")}</div>
    <div class="muted" style="margin-top:4px">${alt}</div>`;
  if (S.mod === "kazanan") {
    // Sayılar seçili yerle sınırlı: Nilüfer seçiliyken Nilüfer'in mahalleleri (Türkiye geneli değil)
    const { il, ilce } = S.sec, dz = duzey(), yk = S.mod === "degisim" ? YENI : S.yil;
    let anah = gorunenAnahtarlar(), yer = "";
    if (dz === "mahalle" && il) {
      anah = anah.filter(([, k]) => Number(k[0]) === il && (!ilce || ILD(il, yk)?.muhtarlik[k[1]]?.ilce_id === ilce)
        && (!S.sec.belde || S.sec.m || ILD(il, yk)?.muhtarlik[k[1]]?.belde_id === S.sec.belde));
      yer = S.sec.belde && !S.sec.m ? (beldeBul(il, ilce, S.sec.belde, yk)?.ad || "") : ilce ? (ILC(yk)?.[ilce] || ILC()?.[ilce])?.ad : OZ().iller[il]?.ad;
    } else if (dz === "ilce" && il) {
      anah = anah.filter(([, k]) => (ILC(yk)?.[k] || ILC()?.[k])?.il === il); yer = OZ().iller[il]?.ad;
    }
    const say = {};
    anah.forEach(([t, k]) => { const d = degerOf(t, k); if (d) say[d.kazanan] = (say[d.kazanan] || 0) + 1; });
    const mahIller = dz === "mahalle" ? [...new Set(anah.map(([, k]) => k[0]))] : [];
    const n = anah.length, birimAd = { il: "il", ilce: "ilçe", mahalle: "mahalle/köy" }[dz];
    const kapsam = yer ? `${esc(bulunma(yer))}ki ${fmt.format(n)} ${birimAd}` : dz === "il" ? `${fmt.format(n)} il` : dz === "ilce" ? `Türkiye geneli, ${fmt.format(n)} ilçe` : mahIller.length === 1 ? `${esc(bulunma(OZ().iller[mahIller[0]]?.ad))}ki ${fmt.format(n)} ${birimAd}` : `${mahIller.length} ilde ${fmt.format(n)} ${birimAd}`;
    const sirali = Object.entries(say).sort((a, b) => b[1] - a[1]);
    const renkliler = sirali.filter(([p]) => renkli(p)), dig = sirali.filter(([p]) => !renkli(p));
    const enb = Math.max(1, ...sirali.map(x => x[1]));
    const satir = ([p, n]) => `<div class="row"><span class="sw" style="background:${renkOf(p)}"></span><span class="ad">${esc(p)}</span><span class="mini" aria-hidden="true"><i style="width:${(100 * n / enb).toFixed(1)}%;background:${renkOf(p)}"></i></span><b class="cnt">${fmt.format(n)}</b></div>`;
    let h = `<div class="ttl">Birinci ${adaySecimi() ? "" : "parti "}${oyYok() ? "(milletvekili çoğunluğu) " : ""}· ${YA(S.yil)}<span class="kapsam">${kapsam}</span></div>`;
    // uzun lejant haritayı kaplamasın: ilk 5 renk açık, gerisi açılır
    const ilk = renkliler.slice(0, 5), arta = renkliler.slice(5);
    h += ilk.map(satir).join("");
    const digerSatir = dig.length ? `<div class="row"><span class="sw" style="background:${DIGER}"></span><span class="ad">Diğer</span><span class="mini"></span><b class="cnt">${fmt.format(dig.reduce((s, x) => s + x[1], 0))}</b></div>`
      + dig.slice(0, 5).map(([p, n]) => `<div class="others">${esc(etiket(p))} · ${fmt.format(n)}</div>`).join("") + (dig.length > 5 ? `<div class="others">… ${dig.length - 5} diğer</div>` : "") : "";
    if (arta.length || dig.length > 0 && ilk.length >= 5) h += `<details class="lej-dah"${LEJ_ACIK ? " open" : ""}><summary>${arta.length + (dig.length ? 1 : 0)} satır daha</summary>${arta.map(satir).join("")}${digerSatir}</details>`;
    else h += digerSatir;
    h += `<div class="row yok"><span class="sw" style="background:${VERI_YOK}"></span><span class="ad">Sonuç yok / seçim yapılmadı</span></div>`;
    el.innerHTML = h;
    el.querySelector(".lej-dah")?.addEventListener("toggle", e => { LEJ_ACIK = e.target.open; });
  } else if (S.mod === "mvsay") {
    el.innerHTML = rampa(RAMPA, S.esik, `Milletvekili sayısı · ${YA(S.yil)}`, "İlin çıkardığı milletvekili sayısı (TÜİK yayını).", S.olcek === "goreli" ? null : "1");
  } else if (S.mod === "degisim") {
    const g = S.olcek === "goreli";
    el.innerHTML = rampa(IRAKSAK, S.esik, `${esc(S.parti)} oy oranı değişimi, ${YA(ESKI)} → ${YA(YENI)} (puan)`,
      `<span class="yon" style="color:${IRAKSAK[0]}">◀</span> düşüş · gri: ±${g ? Math.abs(S.esik[4]) : 1} puan · artış <span class="yon" style="color:${IRAKSAK[8]}">▶</span>${g ? "<br><b>Alan içi ölçek:</b> en büyük değişime göre simetrik." : ""}<br>Açık gri dolgu: karşılaştırılamaz (sonuç yok ya da parti o yıl aday/liste göstermemiş).`) ;
  } else {
    const goreli = S.olcek === "goreli";
    if (S.mod === "oran" && PARTI_YOK) {
      el.innerHTML = `<div class="ttl">${esc(S.parti)} oy oranı · ${YA(S.yil)}</div><p class="muted" style="margin:0"><b>${esc(S.parti)}</b> bu seçimde yer almıyor; harita nötr. Seçim korunur: ${esc(S.parti)} bulunan bir yıla geçince harita yeniden boyanır.</p>`;
      return;
    }
    const ttl = S.mod === "oran" ? `${esc(S.parti)} oy oranı · ${YA(S.yil)} (%)` : `Katılım · ${YA(S.yil)} (%)`;
    el.innerHTML = rampa(RAMPA, S.esik, ttl, goreli ? "<b>Alan içi ölçek:</b> yalnızca bu düzeydeki birimler arasında karşılaştırılabilir." : "Sabit aralıklar; düzeyler ve seçimler arasında aynı renk aynı oranı gösterir.",
      goreli ? null : (S.mod === "oran" ? "0" : "<" + S.esik[1]));
  }
}
