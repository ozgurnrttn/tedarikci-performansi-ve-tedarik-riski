# -*- coding: utf-8 -*-
"""Ham veriyi tani: sentinel degerler, tarih ayristirma, anahtar butunlugu."""
import pandas as pd, numpy as np, sys, pathlib
V = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "veri")
d = pd.read_csv(V / "SCMS_Delivery_History_Dataset.csv", low_memory=False)
pd.set_option("display.width", 200)

print("satir", len(d))
for c in ["PQ First Sent to Client Date", "PO Sent to Vendor Date", "Scheduled Delivery Date",
          "Delivered to Client Date", "Delivery Recorded Date"]:
    s = d[c].astype(str)
    ayr = pd.to_datetime(s, format="%d-%b-%y", errors="coerce")
    print(f"\n{c}: ayristi {ayr.notna().sum():5d} / {len(d)}  ({ayr.min()} - {ayr.max()})")
    print("  ayristmayanlar:", s[ayr.isna()].value_counts().head(5).to_dict())

for c in ["Weight (Kilograms)", "Freight Cost (USD)"]:
    s = d[c].astype(str)
    sayi = pd.to_numeric(s, errors="coerce")
    print(f"\n{c}: sayi {sayi.notna().sum():5d} / {len(d)}")
    print("  metin degerler:", s[sayi.isna()].str.replace(r"\d+", "N", regex=True).value_counts().head(6).to_dict())

print("\n--- KATEGORIK")
for c in ["Managed By", "Fulfill Via", "Vendor INCO Term", "Shipment Mode", "Product Group",
          "Sub Classification", "First Line Designation", "Dosage Form"]:
    print(f"{c:26s}", d[c].value_counts(dropna=False).head(8).to_dict())

print("\n--- SATICI (ilk 15)")
print(d.Vendor.value_counts().head(15).to_string())
print("\ntekil satici", d.Vendor.nunique(), "| tekil uretim tesisi", d["Manufacturing Site"].nunique())
print("tekil ulke", d.Country.nunique())

print("\n--- PO/SO basina satir")
print(d.groupby("PO / SO #").size().describe().to_dict())
print("mukerrer ID:", d.ID.duplicated().sum())

print("\n--- TUTAR")
print(d[["Line Item Quantity", "Line Item Value", "Pack Price", "Unit Price",
         "Unit of Measure (Per Pack)"]].describe().round(2).to_string())
print("\nsifir/negatif:", {c: int((d[c] <= 0).sum()) for c in
      ["Line Item Quantity", "Line Item Value", "Pack Price", "Unit Price"]})
# tutarlilik: Line Item Value ?= Pack Price * Quantity
hes = d["Pack Price"] * d["Line Item Quantity"]
fark = (hes - d["Line Item Value"]).abs()
print("Value = PackPrice*Qty uyumu: tam %.1f%% | 1$ icinde %.1f%%"
      % ((fark < 0.005).mean() * 100, (fark < 1).mean() * 100))
# Unit Price ?= Pack Price / Unit of Measure
up = d["Pack Price"] / d["Unit of Measure (Per Pack)"].replace(0, np.nan)
print("UnitPrice = PackPrice/UoM uyumu (0.01 icinde): %.1f%%" % ((up - d["Unit Price"]).abs().lt(0.011).mean() * 100))
