# Ham veri nasıl alınır

Ham veri bu depoda **yok**. Kaynağın lisans ifadesi belirsiz (aşağıya bakın), bu yüzden
yeniden dağıtılmıyor.

## Veri seti

**SCMS Delivery History Dataset** — USAID / PEPFAR Supply Chain Management System.
HIV ilaçları (antiretroviral) ve test kitlerinin 2006–2015 arası sevkiyat kaydı.
10 324 sipariş satırı, 73 tedarikçi, 43 ülke, 33 sütun.

- Resmî kaynak: `https://data.usaid.gov/HIV-AIDS/Supply-Chain-Shipment-Pricing-Dataset/a3rc-nmf6`
  — **bu adres proje hazırlanırken erişilemiyordu** (DNS çözülmüyor).
- Kullanılan kopya: https://www.kaggle.com/datasets/divyeshardeshana/supply-chain-shipment-pricing-data
  (dosya: `SCMS_Delivery_History_Dataset.csv`, 3,8 MB)

## İndirme

```
pip install kaggle
python -m kaggle auth login
python -m kaggle datasets download -d divyeshardeshana/supply-chain-shipment-pricing-data -p veri --unzip
```

Sonuç: `veri/SCMS_Delivery_History_Dataset.csv`

## Lisans notu

Resmî USAID sayfasında lisansın **Attribution–NoDerivatives 4.0 (CC BY-ND)** olarak göründüğü
aktarılıyor; Kaggle aynaları MIT ve CC BY-ND olmak üzere farklı ifadeler taşıyor. Tutarsızlık
doğrulanamadı, çünkü resmî sayfa erişime kapalı. Bu nedenle:

- `veri/` klasörü yerelde kalır, paylaşılmaz.
- Raporda hiçbir ham satır yer almaz; yalnızca toplulaştırılmış sonuçlar vardır.
- Kaynak, raporun kapağında ve altbilgisinde adıyla anılır.

USAID, veri setiyle birlikte **ürün ve ülke kırılımında tedarik süresi ile maliyet
sonuçlarının kesin olmayacağı** uyarısını yayınlamıştı. Rapor bu uyarıyı 4. ve 14. bölümlerde
açıkça aktarır ve kendi ölçüm güvenilirliği testini kurar.
