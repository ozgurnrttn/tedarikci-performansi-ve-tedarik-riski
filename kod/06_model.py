# -*- coding: utf-8 -*-
"""Gec teslim riski tahmini. Zaman bazli ayrim, yalnizca karar aninda bilinen alanlar.

SIZINTI KURALLARI
 1) Hedef, sevkiyatin kendi gelecegindendir; hicbir ozellik PO/planlama anindan sonrasini icermez.
 2) Gerceklesen teslim tarihi, kayit tarihi, gerceklesen tedarik suresi, navlun ve agirlik
    yalnizca sevkiyat tamamlandiktan sonra bilinir: hicbiri kullanilmaz.
 3) Satici/ulke/molekul gecmis gec oranlari YALNIZCA egitim penceresinden hesaplanir ve
    teste oldugu gibi tasinir; egitimde de kendi satirini icermeyen pencereden gelir.
 4) Ayrim rastgele degil takvimseldir: egitim 2006-2012, test 2013-2015.
"""
import pathlib, json
import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "veri.pkl")
M = {}
rng = np.random.default_rng(42)

x = d[~d.tarih_hatasi & d.gecikme.notna()].copy()
x["hedef"] = (x.gecikme > 0).astype(int)
x["po_ay"] = x.po_td.dt.month.fillna(x.vaat.dt.month)
x["vaat_ay"] = x.vaat.dt.month
x["vaat_yil"] = x.vaat.dt.year
x["log_tutar"] = np.log1p(x.tutar)
x["log_miktar"] = np.log1p(x.miktar)

KES = 2013
eg = x[x.vaat_yil < KES].copy()
te = x[x.vaat_yil >= KES].copy()
M["kesim"] = f"{KES}-01-01"
M["egitim"] = {"n": int(len(eg)), "pozitif": int(eg.hedef.sum()),
               "oran": round(float(eg.hedef.mean()) * 100, 2),
               "donem": [str(eg.vaat.min())[:10], str(eg.vaat.max())[:10]]}
M["test"] = {"n": int(len(te)), "pozitif": int(te.hedef.sum()),
             "oran": round(float(te.hedef.mean()) * 100, 2),
             "donem": [str(te.vaat.min())[:10], str(te.vaat.max())[:10]]}
print("egitim", M["egitim"]); print("test  ", M["test"])

# gecmis oranlar: yalnizca egitim penceresi, k=30 ile duzeltilmis
GENEL = float(eg.hedef.mean())
def gecmis(kol, k=30):
    g = eg.groupby(kol).hedef.agg(["sum", "size"])
    return ((g["sum"] + GENEL * k) / (g["size"] + k))
for kol in ["satici", "ulke", "molekul", "uretim_tesisi"]:
    h = gecmis(kol)
    eg[f"g_{kol}"] = eg[kol].map(h).fillna(GENEL)
    te[f"g_{kol}"] = te[kol].map(h).fillna(GENEL)

SAYISAL = ["sure_vaat", "log_tutar", "log_miktar", "paket_fiyat", "birim_fiyat", "paket_adet",
           "po_ay", "vaat_ay", "g_satici", "g_ulke", "g_molekul", "g_uretim_tesisi"]
KATEGORIK = ["satici", "ulke", "urun_grubu", "alt_sinif", "inco", "sevk_modu"]
BOOL = ["dogrudan", "kritik"]
M["ozellik"] = {"sayisal": SAYISAL, "kategorik": KATEGORIK, "ikili": BOOL,
                "toplam": len(SAYISAL) + len(KATEGORIK) + len(BOOL)}
M["kullanilmayan"] = ["teslim", "kayit", "gecikme", "sure_gercek", "navlun", "agirlik",
                      "kayit_gecikmesi", "tam_gun"]

def hazirla(df):
    X = df[SAYISAL].astype(float).copy()
    for b in BOOL: X[b] = df[b].astype(float)
    for c in KATEGORIK: X[c] = df[c].astype("object").fillna("bilinmiyor")
    return X

Xe, Xt = hazirla(eg), hazirla(te)
ye, yt = eg.hedef.to_numpy(), te.hedef.to_numpy()

p0 = np.full(len(yt), ye.mean())                      # temel 1: genel oran
p1 = Xt["g_satici"].to_numpy()                        # temel 2: saticinin gecmisi
p1b = (~te.dogrudan).astype(float).to_numpy()         # temel 3: tek bayrak (RDC mi)

on = ColumnTransformer([("k", OneHotEncoder(handle_unknown="ignore", min_frequency=20,
                                            sparse_output=False), KATEGORIK)], remainder="passthrough")
lr = make_pipeline(ColumnTransformer(
        [("k", OneHotEncoder(handle_unknown="ignore", min_frequency=20), KATEGORIK),
         ("s", StandardScaler(), SAYISAL + BOOL)]),
    LogisticRegression(max_iter=3000, C=0.4))
med = Xe.median(numeric_only=True)
lr.fit(Xe.fillna(med), ye); p2 = lr.predict_proba(Xt.fillna(med))[:, 1]

gb = make_pipeline(on, HistGradientBoostingClassifier(
    max_iter=400, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=30,
    l2_regularization=1.0, early_stopping=True, validation_fraction=0.2, random_state=42))
gb.fit(Xe, ye); p3 = gb.predict_proba(Xt)[:, 1]

def boot_auc(y, p, n=400):
    v = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        if y[i].sum() in (0, len(i)): continue
        v.append(roc_auc_score(y[i], p[i]))
    return round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)

M["sonuc"] = {}
for ad, p in [("Genel ortalama (temel)", p0), ("Satıcının geçmiş oranı (temel)", p1),
              ("Tek bayrak: RDC kanalı mı (temel)", p1b),
              ("Lojistik regresyon", p2), ("Gradyan artırma", p3)]:
    tek = len(set(np.round(p, 9))) > 1
    M["sonuc"][ad] = {
        "auc": round(float(roc_auc_score(yt, p)), 4) if tek else None,
        "auc_gg": boot_auc(yt, p) if tek else None,
        "pr_auc": round(float(average_precision_score(yt, p)), 4),
        "brier": round(float(brier_score_loss(yt, p)), 5)}

taban = float(yt.mean())
for ad, p in [("Lojistik regresyon", p2), ("Gradyan artırma", p3)]:
    s = pd.Series(p)
    for q, k in [(0.90, "ust10"), (0.80, "ust20")]:
        m = (s >= s.quantile(q)).to_numpy()
        M["sonuc"][ad][k] = {"oran": round(float(yt[m].mean()) * 100, 2),
                             "lift": round(float(yt[m].mean()) / taban, 2),
                             "yakalanan": round(float(yt[m].sum()) / float(yt.sum()) * 100, 1)}

# kanal ici ayirt edicilik: model, "RDC mi" bayraginin otesinde bilgi katiyor mu?
M["kanal_ici"] = []
for ad, mask in [("Doğrudan sevkiyat", te.dogrudan.to_numpy()), ("RDC sevkiyatı", (~te.dogrudan).to_numpy())]:
    yv = yt[mask]
    if yv.sum() == 0 or yv.sum() == len(yv):
        continue
    M["kanal_ici"].append({
        "kanal": ad, "n": int(mask.sum()), "pozitif": int(yv.sum()),
        "taban": round(float(yv.mean()) * 100, 2),
        "gb_auc": round(float(roc_auc_score(yv, p3[mask])), 4),
        "satici_gecmisi_auc": round(float(roc_auc_score(yv, p1[mask])), 4),
        "gb_pr_auc": round(float(average_precision_score(yv, p3[mask])), 4)})

# dilimler ve kalibrasyon (gradyan artirma)
dil = pd.qcut(pd.Series(p3).rank(method="first"), 10, labels=False)
M["dilim"] = [{"dilim": int(10 - q), "oran": round(float(yt[(dil == q).to_numpy()].mean()) * 100, 2),
               "lift": round(float(yt[(dil == q).to_numpy()].mean()) / taban, 2),
               "n": int((dil == q).sum())} for q in range(9, -1, -1)]
fr, ort = calibration_curve(yt, p3, n_bins=8, strategy="quantile")
M["kalibrasyon"] = [{"tahmin": round(float(a) * 100, 2), "gerceklesen": round(float(b) * 100, 2)}
                    for a, b in zip(ort, fr)]

AD = {"g_satici": "Satıcının geçmiş geç oranı", "g_ulke": "Ülkenin geçmiş geç oranı",
      "g_molekul": "Molekülün geçmiş geç oranı", "g_uretim_tesisi": "Üretim tesisinin geçmiş oranı",
      "sure_vaat": "Vaat edilen tedarik süresi (gün)", "log_tutar": "Satır tutarı (log)",
      "log_miktar": "Miktar (log)", "paket_fiyat": "Paket fiyatı", "birim_fiyat": "Birim fiyat",
      "paket_adet": "Paketteki birim sayısı", "po_ay": "Sipariş ayı", "vaat_ay": "Vaat edilen ay",
      "satici": "Satıcı", "ulke": "Ülke", "urun_grubu": "Ürün grubu", "alt_sinif": "Alt sınıf",
      "inco": "Teslim şekli (INCO)", "sevk_modu": "Sevk modu", "dogrudan": "Doğrudan sevkiyat mı",
      "kritik": "Birinci basamak ürün mü"}
pi = permutation_importance(gb, Xt, yt, n_repeats=8, random_state=42, scoring="roc_auc", n_jobs=1)
M["onem"] = sorted([{"ozellik": AD.get(c, c), "onem": round(float(v), 5)}
                    for c, v in zip(Xt.columns, pi.importances_mean)], key=lambda r: -r["onem"])[:12]

json.dump(M, open(OUT / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in M["sonuc"].items():
    print(f"  {k:34s} AUC {v['auc']} {v['auc_gg']}  PR-AUC {v['pr_auc']}  Brier {v['brier']}"
          + (f"  ust10 lift {v['ust10']['lift']}" if "ust10" in v else ""))
print("\nDILIM:", [(r["dilim"], r["oran"], r["lift"]) for r in M["dilim"]])
print("\nONEM:"); [print(f"  {o['ozellik']:34s} {o['onem']}") for o in M["onem"][:8]]
print("\ncikti/model.json yazildi")
