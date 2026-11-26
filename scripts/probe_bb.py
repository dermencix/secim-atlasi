"""Büyükşehir belediye başkanlığı (tür 6) sorgu kalıbını Ordu (52) için yoklar."""
import sys
sys.path.insert(0, "scripts")
from ysk_fetch import fetch

S, T, IL = 20260, 6, 52
def q(ilce="", belde="", cevre=""):
    return (f"getSecimSandikSonucList?secimId={S}&secimTuru={T}&ilId={IL}&ilceId={ilce}&beldeId={belde}"
            f"&birimId=&muhtarlikId=&cezaeviId=&sandikTuru=&sandikNoIlk=&sandikNoSon=&ulkeId="
            f"&disTemsilcilikId=&gumrukId=&yurtIciDisi=1&sandikRumuzIlk=&sandikRumuzSon="
            f"&secimCevresiId={cevre}&sandikId=&sorguTuru=")
_, ils = fetch(f"getIlList?secimId={S}&secimTuru={T}&sandikTuru=&yurtIciDisi=1", "2024_t6_il_list.json")
cev = next(x["secim_CEVRESI_ID"] for x in ils if x["il_ID"] == IL)
print("çevre", cev)
_, ilce = fetch(f"getIlceListWithSecim?secimId={S}&secimTuru={T}&ilId={IL}&secimCevresiId={cev}&sandikTuru=0&yurtIciDisi=1", "2024_t6_il52_ilce_list.json")
print("ilçe listesi:", len(ilce), ilce[:3])
_, agg = fetch(q(cevre=cev), "2024_t6_il52_agg.json")
print("il sorgusu:", len(agg), [(r["ilce_ADI"], r["gecerli_OY_TOPLAMI"]) for r in agg][:20])
_, hdr = fetch(f"getSandikSecimSonucBaslikList?secimId={S}&secimCevresiId={cev}&ilId={IL}&bagimsiz=1&secimTuru={T}&yurtIciDisi=1", "2024_t6_il52_baslik.json")
print("başlık:", [(h["ad"], h["column_NAME"]) for h in hdr])
if ilce:
    i0 = ilce[0]
    _, rows = fetch(q(i0["ilce_ID"], i0["belde_ID"], cev), f"2024_t6_il52_ilce{i0['ilce_ID']}_sandik.json")
    print("ilk ilçe sandık:", len(rows), "geçerli:", sum(r["gecerli_OY_TOPLAMI"] for r in rows),
          "muhtarlık:", len({r["muhtarlik_ID"] for r in rows}), "belde_ID:", {r["belde_ID"] for r in rows})
