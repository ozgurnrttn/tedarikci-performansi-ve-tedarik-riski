# -*- coding: utf-8 -*-
"""Ham SCMS teslimat kaydini analize hazirla.

Veri hazirlama kararlari burada verilir ve hepsi cikti/hazirlik.json'a yazilir:
  1) 'From RDC' satirlari tedarikci performansindan cikarilir (satici bir depo, firma degil).
  2) Sentinel tarih metinleri ('N/A - From RDC', 'Date Not Captured') eksik kabul edilir.
  3) Navlun/agirlik capraz referanslari ('See DN-x (ID#:N)') hedef satirdan cozulur.
  4) Takvim hatalari (|gecikme| > 180 gun, teslim < PO) isaretlenir, metrik disinda birakilir.
  5) Sifir fiyatli satirlar bagis/bedelsiz kabul edilir, fiyat analizinden cikarilir.
"""
import pathlib, json, sys
import pandas as pd, numpy as np

V = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "veri")
OUT = pathlib.Path("cikti"); OUT.mkdir(exist_ok=True)
H = {}

d = pd.read_csv(V / "SCMS_Delivery_History_Dataset.csv", low_memory=False)
H["ham_satir"] = len(d)
H["ham_sutun"] = len(d.columns)

# ---------------------------------------------------------------- 1) TARIHLER
for c, f in [("Scheduled Delivery Date", "%d-%b-%y"), ("Delivered to Client Date", "%d-%b-%y"),
             ("Delivery Recorded Date", "%d-%b-%y")]:
    d[c] = pd.to_datetime(d[c], format=f, errors="coerce")
d["po_td"] = pd.to_datetime(d["PO Sent to Vendor Date"], format="%m/%d/%y", errors="coerce")
d["pq_td"] = pd.to_datetime(d["PQ First Sent to Client Date"], format="%m/%d/%y", errors="coerce")

d = d.rename(columns={"Scheduled Delivery Date": "vaat", "Delivered to Client Date": "teslim",
                      "Delivery Recorded Date": "kayit", "Vendor": "satici",
                      "Country": "ulke", "Product Group": "urun_grubu",
                      "Sub Classification": "alt_sinif", "Item Description": "urun",
                      "Molecule/Test Type": "molekul", "Line Item Quantity": "miktar",
                      "Line Item Value": "tutar", "Pack Price": "paket_fiyat",
                      "Unit Price": "birim_fiyat", "Manufacturing Site": "uretim_tesisi",
                      "Shipment Mode": "sevk_modu", "Vendor INCO Term": "inco",
                      "First Line Designation": "birinci_basamak",
                      "Unit of Measure (Per Pack)": "paket_adet"})
d["urun"] = d["urun"].str.strip()
d["po_no"] = d["PO / SO #"].str.strip()

H["tarih_eksik"] = {
    "po_na_rdc": int((d["PO Sent to Vendor Date"] == "N/A - From RDC").sum()),
    "po_kaydedilmemis": int((d["PO Sent to Vendor Date"] == "Date Not Captured").sum()),
    "pq_on_surec": int((d["PQ First Sent to Client Date"] == "Pre-PQ Process").sum()),
    "vaat_ayristi": int(d.vaat.notna().sum()), "teslim_ayristi": int(d.teslim.notna().sum()),
}

# ---------------------------------------------------------------- 2) NAVLUN / AGIRLIK
def coz(kol):
    """Sayiya cevir; 'See DN-x (ID#:N)' referanslarini hedef satirdan al."""
    s = d[kol].astype(str)
    sayi = pd.to_numeric(s, errors="coerce")
    ref = s.str.extract(r"ID#:(\d+)")[0]
    harita = pd.Series(sayi.values, index=d.ID.values)
    cozulen = ref.dropna().astype(int).map(harita)
    n_once = int(sayi.notna().sum())
    sayi = sayi.fillna(cozulen)
    return sayi, n_once, int(sayi.notna().sum()) - n_once, int(ref.notna().sum())

d["navlun"], n0, nc, nr = coz("Freight Cost (USD)")
H["navlun"] = {"dogrudan_sayi": n0, "referanstan_cozulen": nc, "referans_veren": nr,
               "yapisal_eksik": int(d.navlun.isna().sum()),
               "eksik_nedenleri": d.loc[d.navlun.isna(), "Freight Cost (USD)"].astype(str)
                   .str.replace(r"\d+", "N", regex=True).value_counts().head(5).to_dict()}
d["agirlik"], w0, wc, wr = coz("Weight (Kilograms)")
H["agirlik"] = {"dogrudan_sayi": w0, "referanstan_cozulen": wc, "yapisal_eksik": int(d.agirlik.isna().sum())}

# ---------------------------------------------------------------- 3) TURETILMIS OLCULER
d["gecikme"] = (d.teslim - d.vaat).dt.days                  # + : gec, - : erken
d["sure_gercek"] = (d.teslim - d.po_td).dt.days             # PO -> teslim (gercek tedarik suresi)
d["sure_vaat"] = (d.vaat - d.po_td).dt.days                 # PO -> vaat (vaat edilen sure)
d["kayit_gecikmesi"] = (d.kayit - d.teslim).dt.days
d["yil"] = d.vaat.dt.year
d["ceyrek"] = d.vaat.dt.to_period("Q").astype(str)
d["dogrudan"] = d["Fulfill Via"] == "Direct Drop"
d["kritik"] = d.birinci_basamak == "Yes"

# takvim hatalari
d["tarih_hatasi"] = (d.gecikme.abs() > 180) | (d.sure_gercek < 0) | (d.sure_vaat < 0)
H["tarih_hatasi"] = {"toplam": int(d.tarih_hatasi.sum()),
                     "gecikme_180_asan": int((d.gecikme.abs() > 180).sum()),
                     "teslim_po_oncesi": int((d.sure_gercek < 0).sum()),
                     "vaat_po_oncesi": int((d.sure_vaat < 0).sum())}

# fiyat gecerliligi
d["fiyat_gecerli"] = (d.paket_fiyat > 0) & (d.birim_fiyat > 0) & (d.miktar > 0)
H["fiyat"] = {"sifir_paket_fiyat": int((d.paket_fiyat <= 0).sum()),
              "sifir_birim_fiyat": int((d.birim_fiyat <= 0).sum()),
              "sifir_tutar": int((d.tutar <= 0).sum()),
              "deger_tutarsizligi": int(((d.paket_fiyat * d.miktar - d.tutar).abs() > 1).sum())}

# ---------------------------------------------------------------- 4) KANAL AYRIMI
H["kanal"] = {"dogrudan_satir": int(d.dogrudan.sum()), "rdc_satir": int((~d.dogrudan).sum()),
              "dogrudan_satici": int(d.loc[d.dogrudan, "satici"].nunique()),
              "rdc_satici_adi": sorted(d.loc[~d.dogrudan, "satici"].unique().tolist())}

# ---------------------------------------------------------------- 5) OLCUM GUVENILIRLIGI
# Teslim tarihi vaat tarihine birebir esitse, bagimsiz bir gozlem olup olmadigi belirsizdir.
d["tam_gun"] = d.gecikme == 0
H["olcum"] = {
    "tam_gun_tum": round(float(d.tam_gun.mean()) * 100, 1),
    "tam_gun_dogrudan": round(float(d.loc[d.dogrudan, "tam_gun"].mean()) * 100, 1),
    "tam_gun_rdc": round(float(d.loc[~d.dogrudan, "tam_gun"].mean()) * 100, 1),
    "yil_kanal": d.pivot_table(index="yil", columns="dogrudan", values="tam_gun",
                               aggfunc="mean").mul(100).round(1).rename(
                                   columns={True: "dogrudan", False: "rdc"}).reset_index().to_dict("records"),
    "kayit_farki_var": int((d.kayit_gecikmesi > 0).sum()),
    "tam_gun_kayit_farki_var": round(float(d.loc[d.kayit_gecikmesi > 0, "tam_gun"].mean()) * 100, 1),
    "tam_gun_kayit_farki_yok": round(float(d.loc[d.kayit_gecikmesi == 0, "tam_gun"].mean()) * 100, 1),
    "inco": d.groupby("inco").tam_gun.agg(n="size", tam=lambda s: round(s.mean() * 100, 1))
             .reset_index().to_dict("records"),
}

# ---------------------------------------------------------------- 6) OLMAYAN ALANLAR
H["olmayan_alan"] = ["kusur / ret / kalite kaydi", "siparis iptali", "kismi teslimat",
                     "siparis edilen miktar (yalnizca teslim edilen var)", "sozlesme / anlasma kimligi",
                     "tedarikci degerlendirme notu"]

d.to_pickle(OUT / "veri.pkl")
json.dump(H, open(OUT / "hazirlik.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(H, ensure_ascii=False, indent=1)[:2600])
print("\ncikti/veri.pkl + hazirlik.json yazildi | satir", len(d))
