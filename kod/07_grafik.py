# -*- coding: utf-8 -*-
"""Cevrimdisi calisan gomulu SVG grafikler. Renkler CSS degiskeninden, yedegi koyu tema."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
H = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
K = json.load(open(OUT / "kpi.json", encoding="utf-8"))
S = json.load(open(OUT / "skor.json", encoding="utf-8"))
R = json.load(open(OUT / "risk.json", encoding="utf-8"))
MD = json.load(open(OUT / "model.json", encoding="utf-8"))

AC = "var(--ch-a,#8b5cf6)"; AC2 = "var(--ch-b,#22d3ee)"; AC3 = "var(--ch-c,#f472b6)"
WARN = "var(--ch-w,#fbbf24)"; YES = "var(--ch-g,#34d399)"; GRID = "var(--ch-grid,#2a2738)"
TXT = "var(--ch-tx,#b2bed6)"; TXT2 = "var(--ch-tx2,#8793ad)"; NOTR = "#4b5878"

def svg(w, h, ic, aria):
    return (f'<svg class="grafik" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{aria}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{ic}</svg>')

def yazi(x, y, t, boy=10, renk=None, hiza="start", kalin=False, dondur=None):
    r = renk or TXT2
    d = f' transform="rotate({dondur},{x:.1f},{y:.1f})"' if dondur else ""
    a = ' font-weight="600"' if kalin else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{r}" text-anchor="{hiza}"{a}{d}>{t}</text>'

def izgara(x0, x1, y0, y1, n, enb, enk=0, bicim="{:.0f}", birim="", onek=""):
    p = []
    for i in range(n + 1):
        v = enk + (enb - enk) * i / n
        y = y1 - (y1 - y0) * i / n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, onek + bicim.format(v) + birim, 9, TXT2, "end"))
    return "".join(p)

def tr(x, ond=0):
    return f"{x:,.{ond}f}".replace(",", "\u00a0").replace(".", ",")

def kutu(x, y, w, h, renk, rx=3):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.1):.1f}" height="{max(h,0.1):.1f}" rx="{rx}" fill="{renk}"/>'

def lejant(ogeler, x, y, bosluk=170):
    p = []
    for i, (ad, renk) in enumerate(ogeler):
        cx = x + i * bosluk
        p.append(kutu(cx, y - 9, 11, 11, renk, 2.5))
        p.append(yazi(cx + 16, y, ad, 10, TXT))
    return "".join(p)

# satici adlarini kisalt (grafik ekseni icin)
KISA = {
 "MYLAN LABORATORIES LTD (FORMERLY MATRIX LABORATORIES)": "Mylan",
 "ABBVIE LOGISTICS (FORMERLY ABBOTT LOGISTICS BV)": "AbbVie",
 "MERCK SHARP & DOHME IDEA GMBH (FORMALLY MERCK SHARP & DOHME B.V.)": "MSD",
 "SHANGHAI KEHUA BIOENGINEERING CO.,LTD.  (KHB)": "Shanghai KHB",
 "CHEMBIO DIAGNOSTIC SYSTEMS, INC.": "Chembio", "Standard Diagnostics, Inc.": "Standard Diag.",
 "Orasure Technologies Inc.": "OraSure", "JSI R&T INSTITUTE, INC.": "JSI R&T",
 "HETERO LABS LIMITED": "Hetero", "CIPLA LIMITED": "Cipla", "Orgenics, Ltd": "Orgenics",
 "Aurobindo Pharma Limited": "Aurobindo", "Trinity Biotech, Plc": "Trinity Biotech",
 "S. BUYS WHOLESALER": "S. Buys", "PHARMACY DIRECT": "Pharmacy Direct",
 "STRIDES ARCOLAB LIMITED": "Strides", "EMCURE PHARMACEUTICALS LTD": "Emcure",
 "ASPEN PHARMACARE": "Aspen", "BRISTOL-MYERS SQUIBB": "BMS", "MICRO LABS LIMITED": "Micro Labs",
}
def ks(ad): return KISA.get(ad, ad if len(ad) <= 16 else ad[:15] + "…")

G = {}
SAT = pd.DataFrame(K["satici"])
SKOR = pd.DataFrame(S["tablo"])
RISK = pd.DataFrame(R["matris"])

# ---------------------------------------------------------------- 1) olcum: tam-gun orani
def g_olcum():
    x0, x1, y0, y1 = 62, 700, 32, 220
    yk = pd.DataFrame(H["olcum"]["yil_kanal"]).dropna(subset=["yil"])
    n = len(yk)
    p = [izgara(x0, x1, y0, y1, 5, 100, 0, "{:.0f}", "%")]
    gw = (x1 - x0) / n
    for i, r in yk.reset_index(drop=True).iterrows():
        cx = x0 + gw * i + gw / 2
        for j, (kol, renk) in enumerate([("dogrudan", AC), ("rdc", AC2)]):
            v = r.get(kol)
            if pd.isna(v): continue
            bw = gw * 0.34
            bx = cx - bw - 1 + j * (bw + 2)
            h = (y1 - y0) * float(v) / 100
            p.append(kutu(bx, y1 - h, bw, h, renk))
            p.append(yazi(bx + bw / 2, y1 - h - 5, f"{v:.0f}", 8.5, TXT, "middle"))
        p.append(yazi(cx, y1 + 16, str(int(r.yil)), 9.5, TXT2, "middle"))
    p.append(yazi(x0, y0 - 10, "Teslim tarihi, vaat edilen tarihe birebir eşit olan satırların payı",
                  10.5, TXT, kalin=True))
    p.append(lejant([("Doğrudan sevkiyat", AC), ("RDC sevkiyatı", AC2)], x0, y1 + 38))
    return svg(790, 272, "".join(p), "Tam gununde teslim orani, yil ve kanal bazinda")
G["olcum"] = g_olcum()

# ---------------------------------------------------------------- 2) yil bazinda gec oran
def g_trend():
    x0, x1, y0, y1 = 62, 726, 30, 216
    a = pd.DataFrame(K["yil"]); b = pd.DataFrame(K["yil_rdc"])
    yillar = sorted(set(a.yil.astype(int)) | set(b.yil.astype(int)))
    n = len(yillar)
    enb = 40
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}", "%")]
    for df, renk, ad in [(a, AC, "Doğrudan"), (b, AC2, "RDC")]:
        d2 = df.set_index(df.yil.astype(int))
        pts = []
        for i, y in enumerate(yillar):
            if y not in d2.index: continue
            v = float(d2.gec_oran[y])
            pts.append((x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * min(v, enb) / enb))
        d = " ".join(f"{'M' if i==0 else 'L'}{px:.1f},{py:.1f}" for i, (px, py) in enumerate(pts))
        p.append(f'<path d="{d}" fill="none" stroke="{renk}" stroke-width="2.4" stroke-linejoin="round"/>')
        for px, py in pts:
            p.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.8" fill="{renk}"/>')
    for i, y in enumerate(yillar):
        p.append(yazi(x0 + (x1 - x0) * i / (n - 1), y1 + 16, str(y), 9.5, TXT2, "middle"))
    p.append(yazi(x0, y0 - 9, "Geç teslim oranı (vaat edilen tarihten sonra teslim edilen satırlar)",
                  10.5, TXT, kalin=True))
    p.append(lejant([("Doğrudan sevkiyat", AC), ("RDC sevkiyatı", AC2)], x0, y1 + 38))
    return svg(790, 268, "".join(p), "Yillara gore gec teslim orani")
G["trend"] = g_trend()

# ---------------------------------------------------------------- 3) satici gec oran (yatay)
def g_satici():
    df = SAT.sort_values("gec_oran", ascending=False).reset_index(drop=True)
    n = len(df)
    x0, x1 = 150, 650
    y0 = 26; sh = 17.5
    h = y0 + n * sh + 50
    enb = max(16, float(df.gec_oran.max()) * 1.15)
    p = []
    for i in range(5):
        v = enb * i / 4
        x = x0 + (x1 - x0) * i / 4
        p.append(f'<line x1="{x:.1f}" y1="{y0-4}" x2="{x:.1f}" y2="{y0+n*sh:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 + n * sh + 16, f"%{v:.0f}", 9, TXT2, "middle"))
    for i, r in df.iterrows():
        y = y0 + i * sh
        w = (x1 - x0) * float(r.gec_oran) / enb
        renk = AC3 if r.gec_oran >= 10 else (WARN if r.gec_oran >= 4 else AC)
        p.append(kutu(x0, y + 2.5, w, sh - 7, renk, 2.5))
        p.append(yazi(x0 - 8, y + sh / 2 + 1.5, ks(r.satici), 9.5, TXT, "end"))
        p.append(yazi(x0 + w + 6, y + sh / 2 + 1.5, f"%{r.gec_oran:.1f}", 9, TXT))
        p.append(yazi(x1 + 58, y + sh / 2 + 1.5, f"n={int(r.satir)}", 8.5, TXT2, "end"))
        p.append(yazi(x1 + 128, y + sh / 2 + 1.5, "$" + tr(r.tutar / 1e6, 1) + " mn", 8.5, TXT2, "end"))
    return svg(790, h, "".join(p), "Satici bazinda gec teslim orani")
G["satici"] = g_satici()

# ---------------------------------------------------------------- 4) tedarik suresi: medyan + sapma
def g_sure():
    df = SKOR.dropna(subset=["sure_med"]).sort_values("sure_med").reset_index(drop=True)
    n = len(df); x0, x1 = 150, 690
    y0 = 30; sh = 17.5; h = y0 + n * sh + 52
    enb = 330
    for i in range(6):
        pass
    p = []
    for i in range(6):
        v = enb * i / 5
        x = x0 + (x1 - x0) * v / enb
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y0+n*sh:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 + n * sh + 16, f"{v:.0f}", 9, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y0 + n * sh + 32, "gün", 9, TXT2, "middle"))
    for i, r in df.iterrows():
        y = y0 + i * sh + sh / 2
        m = float(r.sure_med); sd = float(r.sure_std)
        xa = x0 + (x1 - x0) * max(m - sd, 0) / enb
        xb = x0 + (x1 - x0) * min(m + sd, enb) / enb
        xm = x0 + (x1 - x0) * m / enb
        p.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="{AC2}" stroke-width="4" stroke-linecap="round" opacity="0.5"/>')
        p.append(f'<circle cx="{xm:.1f}" cy="{y:.1f}" r="4" fill="{AC}"/>')
        p.append(yazi(x0 - 8, y + 3, ks(r.satici), 9.5, TXT, "end"))
        p.append(yazi(x1 + 46, y + 3, f"σ {sd:.0f}", 8.5, TXT2, "end"))
    p.append(yazi(x0 - 8, y0 - 14, "Sipariş → teslim süresi: nokta medyan, çubuk ±1 standart sapma",
                  10.5, TXT, kalin=True))
    return svg(790, h, "".join(p), "Satici bazinda tedarik suresi ve degiskenligi")
G["sure"] = g_sure()

# ---------------------------------------------------------------- 5) hacim etkisi
def g_hacim():
    df = pd.DataFrame(K["hacim_etkisi"])
    x0, x1, y0, y1 = 62, 700, 34, 200
    n = len(df); enb = 16
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}", "%")]
    gw = (x1 - x0) / n
    for i, r in df.iterrows():
        cx = x0 + gw * i + gw / 2
        lo, hi = float(r.min_gec), float(r.max_gec)
        ya = y1 - (y1 - y0) * min(hi, enb) / enb
        yb = y1 - (y1 - y0) * min(lo, enb) / enb
        p.append(f'<line x1="{cx:.1f}" y1="{ya:.1f}" x2="{cx:.1f}" y2="{yb:.1f}" stroke="{AC2}" stroke-width="7" stroke-linecap="round" opacity="0.45"/>')
        ym = y1 - (y1 - y0) * min(float(r.ort_gec), enb) / enb
        p.append(f'<circle cx="{cx:.1f}" cy="{ym:.1f}" r="4.5" fill="{AC}"/>')
        p.append(yazi(cx, y1 + 16, r.bant + " satır", 9.5, TXT, "middle"))
        p.append(yazi(cx, y1 + 29, f"{int(r.satici)} satıcı", 8.5, TXT2, "middle"))
        p.append(yazi(cx, ya - 7, f"%{hi:.1f}", 8.5, TXT2, "middle"))
    p.append(yazi(x0, y0 - 12, "Satıcı başına satır sayısına göre geç teslim oranı: nokta ortalama, çubuk en düşük–en yüksek",
                  10.5, TXT, kalin=True))
    return svg(790, 250, "".join(p), "Hacim etkisi: az satirli saticilarda oran oynakligi")
G["hacim"] = g_hacim()

# ---------------------------------------------------------------- 6) fiyat endeksi
def g_fiyat():
    df = pd.DataFrame(K["fiyat_endeks"]).dropna(subset=["endeks"])
    x0, x1, y0, y1 = 62, 726, 32, 210
    n = len(df); enb = 110
    p = [izgara(x0, x1, y0, y1, 5, enb, 0, "{:.0f}")]
    pts = [(x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * float(r.endeks) / enb)
           for i, (_, r) in enumerate(df.iterrows())]
    d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    p.append(f'<path d="{d} L{pts[-1][0]:.1f},{y1} L{pts[0][0]:.1f},{y1} Z" fill="{AC}" opacity="0.12"/>')
    p.append(f'<path d="{d}" fill="none" stroke="{AC}" stroke-width="2.6" stroke-linejoin="round"/>')
    for i, (x, y) in enumerate(pts):
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{AC}"/>')
        p.append(yazi(x, y - 9, f"{df.endeks.iloc[i]:.0f}", 8.5, TXT, "middle"))
        p.append(yazi(x, y1 + 16, str(int(df.yil.iloc[i])), 9.5, TXT2, "middle"))
    p.append(yazi(x0, y0 - 10, "Eşdeğer ürün bazında zincirleme birim fiyat endeksi (2006 = 100)",
                  10.5, TXT, kalin=True))
    p.append(yazi(x0, y1 + 36, "Her yıl, bir önceki yılda da alınan ürünlerin tutar ağırlıklı medyan fiyat oranıyla zincirlenir.",
                  9, TXT2))
    return svg(790, 262, "".join(p), "Esdeger urun bazinda fiyat endeksi")
G["fiyat"] = g_fiyat()

# ---------------------------------------------------------------- 7) skor bilesenleri
def g_skor():
    df = SKOR.sort_values("skor", ascending=False).reset_index(drop=True)
    n = len(df); x0, x1 = 150, 650
    y0 = 34; sh = 17.5; h = y0 + n * sh + 56
    A = S["agirlik"]
    bil = [("P_guven", "Güvenilirlik", AC), ("P_ongoru", "Öngörülebilirlik", AC2),
           ("P_maliyet", "Maliyet", YES), ("P_sure", "Süre", WARN)]
    p = []
    for i in range(5):
        x = x0 + (x1 - x0) * i / 4
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y0+n*sh:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 + n * sh + 16, f"{25*i}", 9, TXT2, "middle"))
    for i, r in df.iterrows():
        y = y0 + i * sh; cx = x0
        for kol, _, renk in bil:
            w = (x1 - x0) * float(r[kol]) * A[kol] / 100
            p.append(kutu(cx, y + 2.5, w, sh - 7, renk, 1.5))
            cx += w
        p.append(yazi(x0 - 8, y + sh / 2 + 1.5, ks(r.satici), 9.5, TXT, "end"))
        p.append(yazi(cx + 7, y + sh / 2 + 1.5, f"{r.skor:.1f}", 9, TXT, kalin=True))
    p.append(yazi(x0 - 8, y0 - 16, "Bileşik skor ve bileşenlerinin katkısı (0–100)", 10.5, TXT, kalin=True))
    p.append(lejant([(f"{ad} ·{int(A[k]*100)}%", c) for k, ad, c in bil], x0 - 8, y0 + n * sh + 38, 125))
    return svg(790, h, "".join(p), "Bilesik tedarikci skoru ve bilesenleri")
G["skor"] = g_skor()

# ---------------------------------------------------------------- 8) duyarlilik: sira araligi
def g_duyarlilik():
    df = pd.DataFrame(S["duyarlilik"]).sort_values("temel_sira").reset_index(drop=True)
    n = len(df); x0, x1 = 150, 680
    y0 = 34; sh = 17.5; h = y0 + n * sh + 62
    enb = n
    p = []
    for i in range(0, n + 1, 5):
        v = max(i, 1)
        x = x0 + (x1 - x0) * (v - 1) / (enb - 1)
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y0+n*sh:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 + n * sh + 16, str(v), 9, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y0 + n * sh + 32, "sıra (1 = en iyi)", 9, TXT2, "middle"))
    for i, r in df.iterrows():
        y = y0 + i * sh + sh / 2
        xa = x0 + (x1 - x0) * (float(r.min_sira) - 1) / (enb - 1)
        xb = x0 + (x1 - x0) * (float(r.max_sira) - 1) / (enb - 1)
        xm = x0 + (x1 - x0) * (float(r.medyan_sira) - 1) / (enb - 1)
        xt = x0 + (x1 - x0) * (float(r.temel_sira) - 1) / (enb - 1)
        p.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="{AC2}" stroke-width="5" stroke-linecap="round" opacity="0.4"/>')
        p.append(f'<circle cx="{xm:.1f}" cy="{y:.1f}" r="3.2" fill="{AC2}"/>')
        p.append(f'<circle cx="{xt:.1f}" cy="{y:.1f}" r="4" fill="none" stroke="{AC}" stroke-width="2"/>')
        p.append(yazi(x0 - 8, y + 3, ks(r.satici), 9.5, TXT, "end"))
    p.append(yazi(x0 - 8, y0 - 16, f"{S['duyarlilik_ozet']['deneme']} rastgele ağırlık setinde sıranın gezdiği aralık",
                  10.5, TXT, kalin=True))
    p.append(lejant([("Temel ağırlıkla sıra", AC), ("Rastgele ağırlıklarda medyan", AC2)],
                    x0 - 8, y0 + n * sh + 48, 200))
    return svg(790, h, "".join(p), "Agirlik duyarliligi: sira araligi")
G["duyarlilik"] = g_duyarlilik()

# ---------------------------------------------------------------- 9) risk matrisi
def g_risk():
    df = RISK.copy()
    x0, x1, y0, y1 = 70, 700, 32, 390
    p = []
    for i in range(6):
        v = 20 * i
        x = x0 + (x1 - x0) * v / 100
        y = y1 - (y1 - y0) * v / 100
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 16, str(v), 9, TXT2, "middle"))
        p.append(yazi(x0 - 7, y + 3.2, str(v), 9, TXT2, "end"))
    # bolgeler
    for ca, cb, renk, ad in [(60, 100, AC3, "Kritik"), (40, 60, WARN, "Yüksek")]:
        pass
    p.append(f'<path d="M{x0},{y1} L{x1},{y0} " fill="none" stroke="{GRID}" stroke-width="1" stroke-dasharray="4 4"/>')
    enb_t = float(df.tutar.max())
    etiketli = set(df.nlargest(7, "risk").satici) | set(df.nlargest(4, "tutar").satici)
    kon = []
    for _, r in df.iterrows():
        cx = x0 + (x1 - x0) * float(r.etki) / 100
        cy = y1 - (y1 - y0) * float(r.olasilik) / 100
        rad = 5 + 18 * (float(r.tutar) / enb_t) ** 0.5
        renk = {"Kritik": AC3, "Yuksek": WARN, "Orta": AC2, "Dusuk": NOTR}[r.sinif]
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{renk}" opacity="0.55" stroke="{renk}" stroke-width="1.5"/>')
        if r.satici in etiketli:
            ey = cy - rad - 6
            while any(abs(ey - oy) < 11 and abs(cx - ox) < 70 for ox, oy in kon):
                ey -= 11
            kon.append((cx, ey))
            p.append(yazi(cx, ey, ks(r.satici), 9, TXT, "middle"))
    p.append(yazi((x0 + x1) / 2, y1 + 34, "ETKİ  (harcama %40 · kritiklik %25 · baskın molekül %20 · ülke yaygınlığı %15)",
                  9.5, TXT2, "middle"))
    p.append(yazi(x0 - 46, (y0 + y1) / 2, "OLASILIK", 9.5, TXT2, "middle", dondur=-90))
    p.append(yazi(x0, y0 - 11, "Risk = etki × olasılık. Daire alanı yıllık harcamayla orantılı.",
                  10.5, TXT, kalin=True))
    p.append(lejant([("Kritik", AC3), ("Yüksek", WARN), ("Orta", AC2), ("Düşük", NOTR)], x0, y1 + 54, 96))
    return svg(790, 450, "".join(p), "Tedarikci risk matrisi: etki ve olasilik")
G["risk"] = g_risk()

# ---------------------------------------------------------------- 10) yogunlasma
def g_yogun():
    mol = pd.DataFrame(R["molekul"]).nlargest(14, "tutar").reset_index(drop=True)
    n = len(mol); x0, x1 = 230, 650
    y0 = 32; sh = 18; h = y0 + n * sh + 50
    p = []
    for i in range(6):
        x = x0 + (x1 - x0) * i / 5
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y0+n*sh:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 + n * sh + 16, f"%{20*i}", 9, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y0 + n * sh + 32, "en büyük satıcının harcamadaki payı", 9, TXT2, "middle"))
    for i, r in mol.iterrows():
        y = y0 + i * sh
        w = (x1 - x0) * float(r.ana_pay) / 100
        renk = AC3 if r.ana_pay >= 90 else (WARN if r.ana_pay >= 60 else AC)
        p.append(kutu(x0, y + 3, w, sh - 8, renk, 2.5))
        ad = r.molekul if len(r.molekul) <= 34 else r.molekul[:33] + "…"
        p.append(yazi(x0 - 8, y + sh / 2 + 1.5, ad, 9, TXT, "end"))
        p.append(yazi(x0 + w + 6, y + sh / 2 + 1.5, f"%{r.ana_pay:.0f}", 8.5, TXT))
        p.append(yazi(x1 + 62, y + sh / 2 + 1.5, f"{int(r.satici)} satıcı", 8.5, TXT2, "end"))
        p.append(yazi(x1 + 128, y + sh / 2 + 1.5, "$" + tr(float(r.tutar) / 1e6, 1) + " mn", 8.5, TXT2, "end"))
    p.append(yazi(x0 - 8, y0 - 14, "En çok harcama yapılan 14 molekülde tedarik yoğunlaşması", 10.5, TXT, kalin=True))
    return svg(790, h, "".join(p), "Molekul bazinda tedarik yogunlasmasi")
G["yogun"] = g_yogun()

# ---------------------------------------------------------------- 11) ulke
def g_ulke():
    df = pd.DataFrame(K["ulke"]).nlargest(12, "tutar").reset_index(drop=True)
    n = len(df); x0, x1 = 120, 620
    y0 = 32; sh = 18; h = y0 + n * sh + 48
    enb = max(24, float(df.gec_oran.max()) * 1.12)
    p = []
    for i in range(5):
        x = x0 + (x1 - x0) * i / 4
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y0+n*sh:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 + n * sh + 16, f"%{enb*i/4:.0f}", 9, TXT2, "middle"))
    for i, r in df.iterrows():
        y = y0 + i * sh
        w = (x1 - x0) * float(r.gec_oran) / enb
        renk = AC3 if r.gec_oran >= 15 else (WARN if r.gec_oran >= 6 else AC)
        p.append(kutu(x0, y + 3, w, sh - 8, renk, 2.5))
        p.append(yazi(x0 - 8, y + sh / 2 + 1.5, r.ulke, 9.5, TXT, "end"))
        p.append(yazi(x0 + w + 6, y + sh / 2 + 1.5, f"%{r.gec_oran:.1f}", 8.5, TXT))
        p.append(yazi(x1 + 96, y + sh / 2 + 1.5, "$" + tr(float(r.tutar) / 1e6, 1) + " mn", 8.5, TXT2, "end"))
        p.append(yazi(x1 + 150, y + sh / 2 + 1.5, f"n={int(r.satir)}", 8.5, TXT2, "end"))
    p.append(yazi(x0 - 8, y0 - 14, "Harcaması en büyük 12 ülkede geç teslim oranı (doğrudan sevkiyat)",
                  10.5, TXT, kalin=True))
    return svg(790, h, "".join(p), "Ulke bazinda gec teslim orani")
G["ulke"] = g_ulke()

# ---------------------------------------------------------------- 12) model dilimleri
def g_model():
    df = pd.DataFrame(MD["dilim"])
    x0, x1, y0, y1 = 62, 700, 44, 212
    n = len(df); taban = MD["test"]["oran"]
    enb = max(32, float(df.oran.max()) * 1.18)
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}", "%")]
    gw = (x1 - x0) / n
    yt_ = y1 - (y1 - y0) * taban / enb
    p.append(f'<line x1="{x0}" y1="{yt_:.1f}" x2="{x1}" y2="{yt_:.1f}" stroke="{AC3}" stroke-width="1.6" stroke-dasharray="5 4"/>')
    p.append(yazi(x1 + 4, yt_ + 3.2, f"taban %{taban:.1f}", 9, AC3))
    for i, r in df.iterrows():
        cx = x0 + gw * i + gw / 2
        bw = gw * 0.56
        h = (y1 - y0) * float(r.oran) / enb
        p.append(kutu(cx - bw / 2, y1 - h, bw, h, AC2))
        p.append(yazi(cx, y1 - h - 6, f"%{r.oran:.0f}", 9, TXT, "middle"))
        p.append(yazi(cx, y1 + 16, str(int(r.dilim)), 9.5, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y1 + 32, "risk dilimi (1 = en riskli %10)", 9, TXT2, "middle"))
    p.append(yazi(x0, y0 - 22, "Test penceresinde gerçekleşen geç teslim oranı, model risk dilimine göre",
                  10.5, TXT, kalin=True))
    return svg(790, 264, "".join(p), "Model risk dilimlerinde gerceklesen gec teslim orani")
G["model"] = g_model()

# ---------------------------------------------------------------- 13) kalibrasyon
def g_kalib():
    df = pd.DataFrame(MD["kalibrasyon"])
    x0, x1, y0, y1 = 58, 330, 30, 268
    enb = max(float(df.tahmin.max()), float(df.gerceklesen.max())) * 1.15
    p = []
    for i in range(5):
        v = enb * i / 4
        x = x0 + (x1 - x0) * i / 4; y = y1 - (y1 - y0) * i / 4
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, f"%{v:.0f}", 9, TXT2, "end"))
        p.append(yazi(x, y1 + 15, f"%{v:.0f}", 9, TXT2, "middle"))
    p.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y0}" stroke="{TXT2}" stroke-width="1.2" stroke-dasharray="4 4"/>')
    pts = [(x0 + (x1 - x0) * float(r.tahmin) / enb, y1 - (y1 - y0) * float(r.gerceklesen) / enb)
           for _, r in df.iterrows()]
    d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    p.append(f'<path d="{d}" fill="none" stroke="{AC}" stroke-width="2.2"/>')
    for x, y in pts:
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{AC}"/>')
    p.append(yazi((x0 + x1) / 2, y1 + 32, "tahmin edilen risk", 9, TXT2, "middle"))
    p.append(yazi(x0 - 42, (y0 + y1) / 2, "gerçekleşen", 9, TXT2, "middle", dondur=-90))
    p.append(yazi(x0 - 10, y0 - 12, "Kalibrasyon", 10.5, TXT, kalin=True))
    return svg(380, 308, "".join(p), "Model kalibrasyon egrisi")
G["kalib"] = g_kalib()

json.dump(G, open(OUT / "grafik.json", "w", encoding="utf-8"), ensure_ascii=False)
print("grafik:", ", ".join(G), "| toplam", sum(len(v) for v in G.values()), "karakter")
