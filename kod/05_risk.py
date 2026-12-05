# -*- coding: utf-8 -*-
"""Tedarik riski: etki x olasilik matrisi, tek kaynak yogunlasmasi, emniyet stogu onerisi."""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "veri.pkl")
SK = json.load(open(OUT / "skor.json", encoding="utf-8"))
R = {}

dd = d[d.dogrudan & ~d.tarih_hatasi].copy()
B = pd.DataFrame(SK["tablo"]).set_index("satici")
sat = B.index.tolist()
x = dd[dd.satici.isin(sat)].copy()

# ---------------------------------------------------------------- 1) TEK KAYNAK YOGUNLASMASI
mol = dd.groupby("molekul").agg(satici=("satici", "nunique"), satir=("ID", "size"),
                                tutar=("tutar", "sum"), kritik=("kritik", "mean"),
                                ulke=("ulke", "nunique"))
mol = mol[mol.satir >= 10].sort_values("tutar", ascending=False)
# Herfindahl: bir molekulde harcamanin saticilara dagilimi
pay = dd.groupby(["molekul", "satici"]).tutar.sum()
hhi = pay.groupby("molekul").apply(lambda s: float(((s / s.sum()) ** 2).sum()))
mol["hhi"] = hhi.reindex(mol.index).round(3)
mol["ana_satici"] = pay.groupby("molekul").idxmax().reindex(mol.index).map(lambda t: t[1] if isinstance(t, tuple) else None)
mol["ana_pay"] = (pay.groupby("molekul").max() / pay.groupby("molekul").sum()).reindex(mol.index).mul(100).round(1)

R["molekul"] = mol.reset_index().round(3).to_dict("records")
R["yogunlasma"] = {
    "molekul_sayisi": int(len(mol)),
    "tek_satici": int((mol.satici == 1).sum()),
    "tek_satici_tutar_pay": round(float(mol[mol.satici == 1].tutar.sum() / mol.tutar.sum()) * 100, 2),
    "hhi_0_5_uzeri": int((mol.hhi >= 0.5).sum()),
    "hhi_0_5_uzeri_tutar_pay": round(float(mol[mol.hhi >= 0.5].tutar.sum() / mol.tutar.sum()) * 100, 2),
    "kritik_tek_satici": int(((mol.satici == 1) & (mol.kritik > 0.5)).sum()),
    "uretim_tesisi": int(dd.uretim_tesisi.nunique()),
}
# tek tesise bagli molekuller
tes = dd.groupby("molekul").uretim_tesisi.nunique()
R["yogunlasma"]["tek_tesis"] = int((tes.reindex(mol.index) == 1).sum())

# ---------------------------------------------------------------- 2) ETKI
E = pd.DataFrame(index=sat)
E["tutar"] = x.groupby("satici").tutar.sum()
E["kritik_pay"] = x.groupby("satici").kritik.mean() * 100
E["ulke"] = x.groupby("satici").ulke.nunique()
# bu saticinin tek kaynak oldugu molekullerdeki harcamasi
tekli = mol.index[mol.satici == 1]
E["tek_kaynak_tutar"] = x[x.molekul.isin(tekli)].groupby("satici").tutar.sum().reindex(sat).fillna(0)
# baskin oldugu (>=%60 pay) molekullerdeki harcama
bask = mol.index[mol.ana_pay >= 60]
E["baskin_tutar"] = x[x.molekul.isin(bask)].groupby("satici").tutar.sum().reindex(sat).fillna(0)

def nrm(s):
    s = s.astype(float)
    return ((s - s.min()) / (s.max() - s.min()) * 100).round(1) if s.max() > s.min() else s * 0 + 50

E["E_harcama"] = nrm(np.log1p(E.tutar))
E["E_kritik"] = E.kritik_pay.round(1)
E["E_yayginlik"] = nrm(E.ulke)
E["E_tekkaynak"] = nrm(np.log1p(E.baskin_tutar))
E["etki"] = (0.40 * E.E_harcama + 0.25 * E.E_kritik + 0.15 * E.E_yayginlik + 0.20 * E.E_tekkaynak).round(1)

# ---------------------------------------------------------------- 3) OLASILIK
P = pd.DataFrame(index=sat)
P["gec_duz"] = B.gec_duz
P["sure_std"] = B.sure_std
# son 3 yil vs onceki: kotulesme var mi
son = x[x.yil >= 2013].groupby("satici").gecikme.apply(lambda s: (s > 0).mean() * 100)
onc = x[x.yil < 2013].groupby("satici").gecikme.apply(lambda s: (s > 0).mean() * 100)
P["gec_son"] = son.reindex(sat); P["gec_onceki"] = onc.reindex(sat)
P["trend"] = (P.gec_son - P.gec_onceki)
P["P_gec"] = nrm(P.gec_duz)
P["P_degisken"] = nrm(P.sure_std)
P["P_trend"] = nrm(P.trend.fillna(0))
P["olasilik"] = (0.45 * P.P_gec + 0.35 * P.P_degisken + 0.20 * P.P_trend).round(1)

M = E.join(P)
M["risk"] = (M.etki * M.olasilik / 100).round(1)
M["sinif"] = pd.cut(M.risk, [-1, 20, 40, 60, 101], labels=["Dusuk", "Orta", "Yuksek", "Kritik"])
M = M.sort_values("risk", ascending=False)
M["skor"] = B.skor.reindex(M.index)
R["matris"] = M.reset_index().rename(columns={"index": "satici"}).round(2).to_dict("records")
R["agirlik"] = {"etki": {"harcama": .40, "kritiklik": .25, "ulke_yayginligi": .15, "baskin_molekul": .20},
                "olasilik": {"gec_teslim": .45, "sure_degiskenligi": .35, "kotulesme_trendi": .20}}
R["sinif_dagilim"] = M.sinif.value_counts().to_dict()

# ---------------------------------------------------------------- 4) KANIT: ilk 5 risk
kanit = []
for s in M.index[:5]:
    xs = x[x.satici == s]
    yil = xs.groupby("yil").apply(lambda g: pd.Series(
        {"n": len(g), "gec": round((g.gecikme > 0).mean() * 100, 1)}), include_groups=False)
    kanit.append({
        "satici": s, "risk": float(M.risk[s]), "sinif": str(M.sinif[s]),
        "tutar": float(M.tutar[s]), "satir": int(len(xs)),
        "gec_duz": float(M.gec_duz[s]), "sure_std": float(M.sure_std[s]),
        "kritik_pay": round(float(M.kritik_pay[s]), 1), "ulke": int(M.ulke[s]),
        "en_buyuk_molekul": xs.groupby("molekul").tutar.sum().idxmax(),
        "en_buyuk_molekul_pay": round(float(xs.groupby("molekul").tutar.sum().max() / xs.tutar.sum()) * 100, 1),
        "en_kotu_yil": {"yil": int(yil.gec.idxmax()), "gec": float(yil.gec.max())} if len(yil) else None,
        "yil": yil.reset_index().to_dict("records"),
        "gec_satir": int((xs.gecikme > 0).sum()),
        "gec_tutar": float(xs.loc[xs.gecikme > 0, "tutar"].sum()),
        "en_uzun_gecikme": int(xs.gecikme.max()),
    })
R["kanit"] = kanit

# ---------------------------------------------------------------- 5) EMNIYET STOGU
# Emniyet stogu gun cinsinden = z * sigma_LT  (talep sabit varsayimiyla, gun bazli)
Z = {"%90": 1.2816, "%95": 1.6449, "%98": 2.0537}
es = []
for s in M.index:
    sd = float(M.sure_std[s]); md = float(B.sure_med[s]) if pd.notna(B.sure_med[s]) else None
    es.append({"satici": s, "sure_medyan": md, "sure_std": round(sd, 1),
               **{f"gun_{k}": round(z * sd) for k, z in Z.items()}})
R["emniyet_stogu"] = es
R["z"] = Z

# ---------------------------------------------------------------- 6) ULKE RISKI
u = dd.groupby("ulke").agg(satir=("ID", "size"), tutar=("tutar", "sum"),
                           gec=("gecikme", lambda s: (s > 0).mean() * 100),
                           satici=("satici", "nunique"), kritik=("kritik", "mean"))
u = u[u.satir >= 50].sort_values("tutar", ascending=False)
R["ulke"] = u.round(2).reset_index().to_dict("records")

json.dump(R, open(OUT / "risk.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=lambda o: None if (isinstance(o, float) and pd.isna(o)) else str(o))
print("--- YOGUNLASMA"); print(json.dumps(R["yogunlasma"], ensure_ascii=False, indent=1))
print("\n--- RISK MATRISI")
print(M[["tutar", "kritik_pay", "ulke", "etki", "gec_duz", "sure_std", "olasilik", "risk", "sinif"]]
      .round(1).to_string())
print("\n--- SINIF"); print(R["sinif_dagilim"])
print("\n--- EMNIYET STOGU (ilk 8)")
print(pd.DataFrame(es).head(8).to_string(index=False))
print("\ncikti/risk.json yazildi")
