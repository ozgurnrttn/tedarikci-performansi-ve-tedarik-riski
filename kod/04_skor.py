# -*- coding: utf-8 -*-
"""Bilesik tedarikci skoru + agirlik duyarliligi.

Skor dort boyuttan UCU ile kurulur; kalite boyutu bu veri setinde olculemedigi icin
agirligi sifirdir ve bu rapor boyunca acikca belirtilir.
  G) Guvenilirlik    : kuculterek duzeltilmis (shrunk) gec teslim orani
  O) Ongorulebilirlik: tedarik suresinin standart sapmasi (gun) - emniyet stogunu belirleyen olcu
  M) Maliyet         : ayni urunde pazar medyanina gore fiyat primi
  S) Sure            : medyan tedarik suresi
Her boyut 20 satici icinde yuzdelik siraya cevrilir (0 = en kotu, 100 = en iyi).
"""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "veri.pkl")
S = {}
rng = np.random.default_rng(42)

dd = d[d.dogrudan & ~d.tarih_hatasi].copy()
ESIK = 30
sayac = dd.satici.value_counts()
sat = sorted(sayac[sayac >= ESIK].index.tolist())
x = dd[dd.satici.isin(sat)].copy()

# ---------------------------------------------------------------- 1) HAM BOYUTLAR
# G) gec teslim orani, k=30 ile genel ortalamaya cekilmis
p0 = float((x.gecikme > 0).mean()); K_SHRINK = 30
g = x.groupby("satici").gecikme.agg(n="size", gec=lambda s: (s > 0).sum())
g["gec_ham"] = (g.gec / g.n * 100).round(2)
g["gec_duz"] = ((g.gec + p0 * K_SHRINK) / (g.n + K_SHRINK) * 100).round(2)

# O) ve S) tedarik suresi
s_ = x[(x.sure_gercek >= 0) & (x.sure_gercek <= 900)]
t = s_.groupby("satici").sure_gercek.agg(sure_n="size", sure_med="median", sure_ort="mean", sure_std="std")
t["cv"] = (t.sure_std / t.sure_ort).round(3)

# M) fiyat primi: ayni urun-yil icinde pazar medyanina gore
f = x[x.fiyat_gecerli].copy()
cok = f.groupby("urun").satici.nunique()
f = f[f.urun.isin(cok[cok >= 2].index)].copy()
f["pazar"] = f.groupby(["urun", "yil"]).birim_fiyat.transform("median")
f = f[f.pazar > 0]
f["prim"] = f.birim_fiyat / f.pazar - 1
pr = f.groupby("satici").apply(
    lambda s: pd.Series({"prim": float(np.average(s.prim, weights=s.tutar.clip(lower=1))),
                         "prim_n": len(s), "prim_tutar": float(s.tutar.sum())}),
    include_groups=False)

B = g[["n", "gec_ham", "gec_duz"]].join(t[["sure_n", "sure_med", "sure_ort", "sure_std", "cv"]]).join(pr)
B["tutar"] = x.groupby("satici").tutar.sum()
B["kritik_pay"] = (x.groupby("satici").kritik.mean() * 100).round(1)
B["prim"] = B.prim.fillna(0.0)          # eslenebilir urunu olmayan satici: notr
B["prim_eslendi"] = B.prim_n.notna()
B["cv"] = B.cv.replace([np.inf, -np.inf], np.nan).fillna(B.cv.median())
B["sure_std"] = B.sure_std.fillna(B.sure_std.median())
S["esleme_yok"] = B.index[~B.prim_eslendi].tolist()

# ---------------------------------------------------------------- 2) YUZDELIK SIRA (yuksek = iyi)
def puan(seri, ters=True):
    r = seri.rank(ascending=not ters, pct=True)      # ters=True: kucuk deger iyi
    return (r * 100).round(1)

B["P_guven"] = puan(B.gec_duz)
B["P_ongoru"] = puan(B.sure_std)
B["P_maliyet"] = puan(B.prim)
B["P_sure"] = puan(B.sure_med)
BOYUT = ["P_guven", "P_ongoru", "P_maliyet", "P_sure"]

AGIRLIK = {"P_guven": 0.35, "P_ongoru": 0.25, "P_maliyet": 0.25, "P_sure": 0.15}
B["skor"] = sum(B[k] * v for k, v in AGIRLIK.items()).round(1)
B = B.sort_values("skor", ascending=False)
B["sira"] = range(1, len(B) + 1)

S["agirlik"] = AGIRLIK
S["shrink_k"] = K_SHRINK
S["genel_gec_oran"] = round(p0 * 100, 2)
S["esik"] = ESIK
S["satici_sayisi"] = len(B)
S["tablo"] = B.reset_index().to_dict("records")

# ---------------------------------------------------------------- 3) DUYARLILIK
# a) Her boyut tek basina %100
senaryo = {}
for b in BOYUT:
    sr = B[b].rank(ascending=False, method="min").astype(int)
    senaryo[b] = sr
S["tek_boyut"] = {b: {"ilk3": B.index[senaryo[b].argsort()[:3]].tolist()} for b in BOYUT}

# b) 2000 rastgele agirlik (Dirichlet) - sira dagilimi
N = 2000
W = rng.dirichlet(np.ones(4) * 2.0, N)
M = B[BOYUT].to_numpy()
skorlar = M @ W.T                                   # satici x deneme
siralar = (-skorlar).argsort(axis=0).argsort(axis=0) + 1
S["duyarlilik"] = []
for i, ad in enumerate(B.index):
    r = siralar[i]
    S["duyarlilik"].append({
        "satici": ad, "temel_sira": int(B.sira.iloc[i]),
        "medyan_sira": int(np.median(r)), "min_sira": int(r.min()), "max_sira": int(r.max()),
        "ilk5_oran": round(float((r <= 5).mean()) * 100, 1),
        "son5_oran": round(float((r > len(B) - 5).mean()) * 100, 1),
    })
S["duyarlilik_ozet"] = {
    "deneme": N,
    "sira_araligi_medyan": float(np.median(siralar.max(axis=1) - siralar.min(axis=1))),
    "siralamasi_hic_degismeyen": int((siralar.max(axis=1) == siralar.min(axis=1)).sum()),
    "5_siradan_fazla_oynayan": int(((siralar.max(axis=1) - siralar.min(axis=1)) > 5).sum()),
}

# c) Boyutlar arasi korelasyon (bilesen gercekten farkli bilgi mi tasiyor)
S["korelasyon"] = B[BOYUT].corr(method="spearman").round(2).to_dict()

json.dump(S, open(OUT / "skor.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=lambda o: None if pd.isna(o) else float(o))

print("genel gec oran %.2f%% | shrink k=%d | satici %d" % (p0 * 100, K_SHRINK, len(B)))
print("\n--- SKOR TABLOSU")
print(B[["n", "gec_ham", "gec_duz", "sure_med", "sure_std", "cv", "prim", "P_guven", "P_ongoru",
         "P_maliyet", "P_sure", "skor"]].round(2).to_string())
print("\n--- DUYARLILIK (2000 rastgele agirlik)")
print(pd.DataFrame(S["duyarlilik"])[["satici", "temel_sira", "medyan_sira", "min_sira",
                                     "max_sira", "ilk5_oran", "son5_oran"]].to_string(index=False))
print("\nozet:", S["duyarlilik_ozet"])
print("\n--- BOYUT KORELASYONU (Spearman)")
print(B[BOYUT].corr(method="spearman").round(2).to_string())
print("\ncikti/skor.json yazildi")
