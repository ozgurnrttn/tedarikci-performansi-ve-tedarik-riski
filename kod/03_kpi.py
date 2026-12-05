# -*- coding: utf-8 -*-
"""KPI tanimlari ve kirilimlar. Tum sayilar cikti/kpi.json'a yazilir.

Tedarikci performansi YALNIZCA 'Direct Drop' satirlarinda olculur; 'From RDC' satirlari
bir depodan sevkiyattir, bir tedarikcinin performansi degildir. RDC kanali yalnizca
karsilastirma olarak raporlanir.
"""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "veri.pkl")
K = {}

ok = d[~d.tarih_hatasi].copy()                 # takvim hatalari metrik disinda
dd = ok[ok.dogrudan].copy()                    # tedarikci performansi evreni
rdc = ok[~ok.dogrudan].copy()

K["evren"] = {
    "ham": int(len(d)), "takvim_hatasi_cikan": int(d.tarih_hatasi.sum()),
    "dogrudan": int(len(dd)), "rdc": int(len(rdc)),
    "satici": int(dd.satici.nunique()), "ulke": int(dd.ulke.nunique()),
    "urun": int(dd.urun.nunique()), "molekul": int(dd.molekul.nunique()),
    "uretim_tesisi": int(dd.uretim_tesisi.nunique()), "po": int(dd.po_no.nunique()),
    "donem": [str(dd.vaat.min())[:10], str(dd.vaat.max())[:10]],
    "tutar": float(dd.tutar.sum()), "miktar": float(dd.miktar.sum()),
}

# ---------------------------------------------------------------- 1) GENEL KPI
def kpi(x):
    g = x.gecikme.dropna()
    s = x.sure_gercek.dropna()
    s = s[(s >= 0) & (s <= 900)]
    sap = (x.sure_gercek - x.sure_vaat).dropna()
    return {
        "satir": int(len(x)), "tutar": float(x.tutar.sum()),
        "gec_oran": round(float((g > 0).mean()) * 100, 2),
        "zamaninda_oran": round(float((g <= 0).mean()) * 100, 2),
        "erken_oran": round(float((g < 0).mean()) * 100, 2),
        "tam_gun_oran": round(float((g == 0).mean()) * 100, 2),
        "ort_gecikme": round(float(g.mean()), 1),
        "medyan_gecikme": float(g.median()),
        "p95_gecikme": float(g.quantile(0.95)),
        "gec_tutar_oran": round(float(x.loc[g.index][g > 0].tutar.sum() / x.tutar.sum()) * 100, 2)
                          if x.tutar.sum() > 0 else None,
        "sure_medyan": float(s.median()) if len(s) else None,
        "sure_ort": round(float(s.mean()), 1) if len(s) else None,
        "sure_std": round(float(s.std()), 1) if len(s) > 1 else None,
        "sure_p95": float(s.quantile(0.95)) if len(s) else None,
        "sure_n": int(len(s)),
        "sapma_medyan": float(sap.median()) if len(sap) else None,
    }

K["genel"] = {"dogrudan": kpi(dd), "rdc": kpi(rdc)}

# ---------------------------------------------------------------- 2) OLCULEMEYENLER
# Formulleri raporda tanimlanir; bu veri setinde payi veya paydasi yok.
K["olculemeyen"] = {
    "kusur_orani": {"formul": "kusurlu birim / teslim edilen birim",
                    "eksik": "kusur, ret, iade veya kalite denetimi kaydi veri setinde yok",
                    "gereken_alan": "Defective Units / Rejected Quantity / QC Result"},
    "siparis_karsilama": {"formul": "teslim edilen miktar / siparis edilen miktar",
                          "eksik": "yalnizca teslim edilen miktar var; siparis edilen miktar yok",
                          "gereken_alan": "Ordered Quantity"},
    "iptal_orani": {"formul": "iptal edilen siparis / toplam siparis",
                    "eksik": "veri yalnizca teslim edilmis satirlari icerir; iptaller hic kaydedilmemis",
                    "gereken_alan": "Order Status"},
}

# ---------------------------------------------------------------- 3) SATICI KIRILIMI
def satici_tablo(x, en_az=30):
    g = x.groupby("satici").apply(lambda s: pd.Series(kpi(s)), include_groups=False)
    g["pay_satir"] = (g.satir / len(x) * 100).round(2)
    g["pay_tutar"] = (g.tutar / x.tutar.sum() * 100).round(2)
    g["ulke"] = x.groupby("satici").ulke.nunique()
    g["urun"] = x.groupby("satici").urun.nunique()
    g["kritik_pay"] = (x.groupby("satici").kritik.mean() * 100).round(1)
    g["ilk_yil"] = x.groupby("satici").yil.min()
    g["son_yil"] = x.groupby("satici").yil.max()
    return g[g.satir >= en_az].sort_values("tutar", ascending=False)

ST = satici_tablo(dd)
K["satici"] = ST.reset_index().to_dict("records")
K["satici_kapsam"] = {"esik": 30, "satici": int(len(ST)),
                      "satir_pay": round(float(ST.satir.sum() / len(dd)) * 100, 1),
                      "tutar_pay": round(float(ST.tutar.sum() / dd.tutar.sum()) * 100, 1),
                      "esik_alti_satici": int(dd.satici.nunique() - len(ST))}

# hacim etkisi: az satirli saticilarda oran oynakligi
hv = dd.groupby("satici").agg(n=("ID", "size"), gec=("gecikme", lambda s: (s > 0).mean() * 100))
hv["bant"] = pd.cut(hv.n, [0, 5, 15, 30, 100, 10000],
                    labels=["1-5", "6-15", "16-30", "31-100", "100+"])
K["hacim_etkisi"] = hv.groupby("bant", observed=True).agg(
    satici=("n", "size"), satir=("n", "sum"), ort_gec=("gec", "mean"),
    std_gec=("gec", "std"), min_gec=("gec", "min"), max_gec=("gec", "max")
).round(1).reset_index().astype({"bant": str}).to_dict("records")

# ---------------------------------------------------------------- 4) KATEGORI / BOLGE / DONEM
def kir(kol, x=dd, en_az=30):
    g = x.groupby(kol).apply(lambda s: pd.Series(kpi(s)), include_groups=False)
    g = g[g.satir >= en_az]
    g["pay_tutar"] = (g.tutar / x.tutar.sum() * 100).round(2)
    return g.sort_values("tutar", ascending=False).reset_index().astype({kol: str}).to_dict("records")

K["urun_grubu"] = kir("urun_grubu", en_az=10)
K["alt_sinif"] = kir("alt_sinif", en_az=10)
K["ulke"] = kir("ulke", en_az=50)
K["sevk_modu"] = kir("sevk_modu", en_az=30)
K["inco"] = kir("inco", en_az=30)
K["yil"] = kir("yil", en_az=1)
K["yil_rdc"] = kir("yil", x=rdc, en_az=1)
K["kritik"] = kir("kritik", en_az=1)

# satici x yil (ilk 8 satici)
ust = ST.head(8).index.tolist()
sy = dd[dd.satici.isin(ust)].groupby(["satici", "yil"]).apply(
    lambda s: pd.Series({"n": len(s), "gec": round((s.gecikme > 0).mean() * 100, 1),
                         "sure": float(s.sure_gercek.median()) if s.sure_gercek.notna().any() else None}),
    include_groups=False).reset_index()
K["satici_yil"] = sy.to_dict("records")
K["ust_satici"] = ust

# ---------------------------------------------------------------- 5) FIYAT DEGISIMI
# Esdeger karsilastirma: ayni urun (Item Description), yil bazinda medyan birim fiyat.
# Zincirleme endeks: ardisik iki yilda da alinan urunlerin tutar agirlikli medyan oran degisimi.
f = dd[dd.fiyat_gecerli].copy()
py = f.groupby(["urun", "yil"]).apply(
    lambda s: pd.Series({"fiyat": float(np.median(s.birim_fiyat)), "tutar": float(s.tutar.sum())}),
    include_groups=False).reset_index()
yillar = sorted(py.yil.unique())
endeks, hal = [], 100.0
for i in range(1, len(yillar)):
    a_, b_ = yillar[i - 1], yillar[i]
    m = py[py.yil == a_].merge(py[py.yil == b_], on="urun", suffixes=("_a", "_b"))
    m = m[(m.fiyat_a > 0) & (m.fiyat_b > 0)]
    if len(m) < 5:
        endeks.append({"yil": int(b_), "endeks": None, "urun": int(len(m)), "degisim": None}); continue
    w = m.tutar_b.clip(lower=1)
    oran = float(np.average(m.fiyat_b / m.fiyat_a, weights=w))
    hal *= oran
    endeks.append({"yil": int(b_), "endeks": round(hal, 1), "urun": int(len(m)),
                   "degisim": round((oran - 1) * 100, 2)})
K["fiyat_endeks"] = [{"yil": int(yillar[0]), "endeks": 100.0, "urun": None, "degisim": None}] + endeks

# ayni urun-yil icinde saticilar arasi fiyat farki ve teorik tasarruf
cok = f.groupby(["urun", "yil"]).satici.nunique()
cf = f.set_index(["urun", "yil"]).loc[cok[cok >= 2].index].reset_index()
cf["en_ucuz"] = cf.groupby(["urun", "yil"]).birim_fiyat.transform("min")
cf["fazla"] = (cf.birim_fiyat - cf.en_ucuz) * cf.miktar * cf.paket_adet
K["fiyat_dagilim"] = {
    "kapsanan_satir": int(len(cf)), "kapsanan_tutar": float(cf.tutar.sum()),
    "tum_tutar": float(dd.tutar.sum()),
    "medyan_fark_yuzde": round(float(((cf.groupby(["urun", "yil"]).birim_fiyat.max() /
                                       cf.groupby(["urun", "yil"]).birim_fiyat.min()) - 1).median()) * 100, 1),
    "teorik_tasarruf": float(cf.fazla.sum()),
    "teorik_tasarruf_pay": round(float(cf.fazla.sum() / cf.tutar.sum()) * 100, 2),
}
# en buyuk urunlerde fiyat seyri
buyuk = f.groupby("urun").tutar.sum().nlargest(6).index.tolist()
K["fiyat_urun"] = py[py.urun.isin(buyuk)].round(4).to_dict("records")
K["fiyat_urun_listesi"] = buyuk

json.dump(K, open(OUT / "kpi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=lambda o: None if pd.isna(o) else float(o))
print("--- EVREN"); print(json.dumps(K["evren"], ensure_ascii=False))
print("\n--- GENEL"); print(json.dumps(K["genel"], ensure_ascii=False, indent=1))
print("\n--- HACIM ETKISI"); print(pd.DataFrame(K["hacim_etkisi"]).to_string(index=False))
print("\n--- SATICI (ilk 12)")
print(ST.head(12)[["satir", "tutar", "gec_oran", "tam_gun_oran", "sure_medyan", "sure_std",
                   "pay_tutar", "kritik_pay"]].round(1).to_string())
print("\ncikti/kpi.json yazildi")
