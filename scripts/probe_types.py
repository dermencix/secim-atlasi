"""Bayburt (69) için 4 seçim türünün API davranışını yoklar."""
import json, sys
sys.path.insert(0, "scripts")
from ysk_fetch import fetch

S = 20260
def sandik_q(t, il, ilce="", belde="", cevre="", sorgu=""):
    return (f"getSecimSandikSonucList?secimId={S}&secimTuru={t}&ilId={il}&ilceId={ilce}&beldeId={belde}"
            f"&birimId=&muhtarlikId=&cezaeviId=&sandikTuru=&sandikNoIlk=&sandikNoSon=&ulkeId="
            f"&disTemsilcilikId=&gumrukId=&yurtIciDisi=1&sandikRumuzIlk=&sandikRumuzSon="
            f"&secimCevresiId={cevre}&sandikId=&sorguTuru={sorgu}")

for t in (2, 3, 4, 6):
    st, il_list = fetch(f"getIlList?secimId={S}&secimTuru={t}&sandikTuru=&yurtIciDisi=1", f"2024_t{t}_il_list.json")
    print(f"--- tür {t}: il listesi {len(il_list)} kayıt; ör: {il_list[0] if il_list else None}")
    st, ilce = fetch(f"getIlceListWithSecim?secimId={S}&secimTuru={t}&ilId=69&secimCevresiId=&sandikTuru=0&yurtIciDisi=1",
                     f"2024_t{t}_il69_ilce_list.json")
    print("  ilçe/çevre:", [(x['ilce_ID'], x['belde_ID'], x['secim_CEVRESI_ID'], x['ilce_ADI']) for x in ilce])
    st, ilagg = fetch(sandik_q(t, 69), f"2024_t{t}_il69_agg.json")
    print("  il-sorgusu satır:", len(ilagg), [(r['ilce_ADI'], r.get('belde_ID'), r['gecerli_OY_TOPLAMI']) for r in ilagg][:8])
    # ilçe 660 (Aydıntepe) sandık düzeyi
    cev = next((x['secim_CEVRESI_ID'] for x in ilce if x['ilce_ID'] == 660), "")
    st, rows = fetch(sandik_q(t, 69, 660, 0, cev), f"2024_t{t}_il69_ilce660_sandik.json")
    st, hdr = fetch(f"getSandikSecimSonucBaslikList?secimId={S}&secimCevresiId={cev}&ilId=69&bagimsiz=1&secimTuru={t}&yurtIciDisi=1",
                    f"2024_t{t}_il69_ilce660_baslik.json")
    print("  Aydıntepe sandık:", len(rows), "geçerli toplam:", sum(r['gecerli_OY_TOPLAMI'] or 0 for r in rows),
          "| başlık:", [(h['ad'], h['column_NAME']) for h in hdr])
    print("  muhtarlıklar:", sorted({(r['muhtarlik_ID'], r['muhtarlik_ADI']) for r in rows}))
