# Tedarikçi Performansı ve Tedarik Riski

ABD'nin PEPFAR sağlık programının dokuz yıllık gerçek tedarik kaydı üzerinden 72 tedarikçinin
teslimat güvenilirliği, tedarik süresi, fiyat konumu ve yoğunlaşma riskini değerlendiren vaka
çalışması. Ana teslimat tek dosyalık **`rapor.html`** — çevrimdışı açılır, 13 grafiğin hepsi
HTML içine gömülü SVG'dir, tek harici bağlantı kaynak atfıdır.

| | |
|---|---|
| Veri dönemi | 2 Mayıs 2006 – 14 Eylül 2015 |
| Kaynak | SCMS Delivery History (USAID / PEPFAR) — `VERI.md` |
| Lisans | Belirsiz (CC BY-ND olduğu aktarılıyor) · **ham veri paylaşılmaz** |
| Hacim | 10 324 ham satır · 4 900 doğrudan sevkiyat · 72 tedarikçi · 40 ülke · 542 mn $ |
| Rapor | `rapor.html` (~174 KB, Türkçe, mobil uyumlu) |

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | 40 ülkeye HIV ilacı ve test kiti gönderen bir tedarik programında hangi tedarikçinin güvenilir olduğunu ve asıl riskin nerede olduğunu bulmak. |
| **Yaklaşım** | PEPFAR'ın dokuz yıllık, 542 milyon dolarlık gerçek tedarik kaydında teslim performansını, tedarik süresinin değişkenliğini, fiyat konumunu ve tek kaynak bağımlılığını ölçtüm; bileşik skoru 2.000 farklı ağırlıkla sınadım. |
| **Bulgu** | Teslim tarihlerinin %86,5'i vaat edilen tarihe birebir eşit, yani performans farkı büyük ölçüde ölçülmemiş. Ölçülebilen asıl risk gecikme değil değişkenlik: tedarik süresinin standart sapması 79 gün, 10 molekülde tek kaynak var. |
| **Önerilen aksiyon** | Önce teslim tarihini gerçekten ölçmek; emniyet stoğunu ortalamaya değil değişkenliğe göre kurmak; tek kaynaklı 10 molekül için fiyat pazarlığından önce ikinci kaynak bulmak; bileşik skoru sıralama için değil yalnızca uçları ayırmak için kullanmak. |

Ayrıntılı anlatım: [ozgurnurettinozturk.com/projeler/tedarikci-performansi-ve-tedarik-riski](https://ozgurnurettinozturk.com/projeler/tedarikci-performansi-ve-tedarik-riski)
<!-- /ozet -->

## Boru hattı

Sırayla çalıştır. Toplam birkaç dakika sürer; büyük bellek istemez.

```
python kod/01_incele.py veri     # sentinel değerler, tarih ayrıştırma, anahtar bütünlüğü
python kod/02_hazirla.py veri    # hazırlama kararları -> cikti/veri.pkl + hazirlik.json
python kod/03_kpi.py             # KPI'lar, kırılımlar, hacim etkisi, fiyat endeksi
python kod/04_skor.py            # bileşik skor + 2000 denemelik ağırlık duyarlılığı
python kod/05_risk.py            # etki × olasılık matrisi, yoğunlaşma, emniyet stoğu
python kod/06_model.py           # gecikme riski: zaman bazlı ayrım, 4 sızıntı kuralı
python kod/07_grafik.py          # 13 gömülü SVG grafik
python kod/08_rapor.py           # rapor.html
```

## Yöntem notları

**Depo çıkışları ayrıldı.** Satırların 5 404'ünde tedarikçi alanı `SCMS from RDC`, yani
programın kendi bölgesel deposu. Bu bir firmanın performansı değil; tedarikçi değerlendirmesi
yalnızca doğrudan sevkiyat satırlarında yapıldı (takvim hatalı 20 satır çıkınca 4 900 satır). Depo kanalı atılmadı, ölçüm güvenilirliği
testinde karşılaştırma noktası olarak kullanıldı.

**Teslim tarihinin güvenilirliği test edildi.** Doğrudan sevkiyatların %86,5'inde teslim tarihi
vaat edilen tarihe birebir eşit; bazı tedarikçilerde oran %97–100. Aynı dosyadaki depo kanalında
oran 2010 sonrasında %6–22. Teslim tarihi ile kayıt tarihinin farklı olduğu satırlarda tam-gün
oranı %65'ten %44'e düşüyor. Bu üç işaret, teslim tarihinin bir kısmının bağımsız gözlem olmadığına
işaret ediyor. Rapor bunu gizlemek yerine 4. bölümün tamamını buna ayırıyor ve geç teslim
oranlarını **alt sınır** olarak etiketliyor.

**İki KPI bilerek üretilmedi.** Brief'in istediği kusur oranı ve sipariş karşılama oranı bu veri
setinde hesaplanamaz: kusur/ret/kalite kaydı ve sipariş edilen miktar alanları yok. İptal oranı da
yok. Üçü de formülüyle tanımlandı, hangi alanın gerektiği yazıldı, **sayı uydurulmadı**. Tedarikçi
skoru bu yüzden kalite boyutundan yoksundur ve rapor bunu skorun en büyük eksiği olarak adlandırır.

**Çapraz referanslar çözüldü.** Navlun ve ağırlık alanları 2 445 satırda `See DN-1234 (ID#:5678)`
biçiminde başka bir satıra referans veriyor. Bu referanslar hedef satırdan çözülerek 2 340 navlun
ve 2 319 ağırlık değeri kurtarıldı. Geriye kalan eksikler (navlun mal bedeline dahil, ayrı
faturalanmış) sıfır yazılmadı, yapısal eksik olarak işaretlendi.

**Hacim etkisi düzeltildi.** 39 tedarikçinin beş veya daha az satırı var ve hepsinin geç teslim oranı
tam %0 — bu bir başarı değil, ölçüm yokluğu. Tablolar en az 30 satırı olan tedarikçilerle
sınırlandı ve skorda ham oran yerine küçültülmüş oran kullanıldı: `(geç + p₀·k) / (n + k)`, k=30.

**Bileşik skor duyarlılıkla birlikte sunuldu.** Ağırlıklar 2 000 kez rastgele yeniden çekildi
(Dirichlet). 19 tedarikçinin sırası 5 basamaktan fazla oynadı, hiçbirinin sırası sabit kalmadı;
yalnızca en üst ve en alt birkaç isim ağırlıktan bağımsız. Rapor skoru bir sıralama olarak değil,
bu sınırla birlikte sunuyor.

**Model dürüstçe değerlendirildi.** Takvim bazlı ayrım (eğitim 2006–2012, test 2013–2015), dört
yazılı sızıntı kuralı, bootstrap güven aralıkları. Sonuç: gradyan artırma AUC 0,674 iken
"bu sevkiyat depodan mı çıkıyor?" tek bayrağı 0,748 alıyor — model tek bir yapısal ayrımı geçemiyor.
Kanal içine bakıldığında doğrudan sevkiyatlarda model gerçek bilgi katıyor (AUC 0,697), depo
kanalında rastgeleye eşit (0,523). Rapor bu ayrımı ve modelin yalnızca "güvenli" sevkiyatı
ayırmakta güçlü olduğunu açıkça anlatıyor.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `rapor.html` | **Ana teslimat.** 14 bölüm, 13 gömülü SVG, veri sözlüğü, metrik sözlüğü, risk matrisi |
| `VERI.md` | Ham veriyi indirme adımları ve lisans notu |
| `kod/01_incele.py` … `08_rapor.py` | Boru hattı |
| `kod/stil.css` | Raporun stili (üretici içine gömer) |
| `cikti/*.json` | Rapora giren tüm sayılar (`hazirlik`, `kpi`, `skor`, `risk`, `model`, `grafik`) |
| `cikti/veri.pkl` | Temizlenmiş ara veri — yerel (depoya alınmaz) |
| `requirements.txt` | Gereken paketler |
| `veri/` | Ham CSV — **paylaşılmaz** |

## Sınırlamalar

Raporun 14. bölümü on maddede ayrıntılandırıyor. Özetle: teslim tarihinin bağımsızlığı şüpheli;
kalite hiç ölçülemedi; sipariş edilen miktar yok, dolayısıyla hiç teslim edilmemiş siparişler
veride görünmüyor; bileşik skor bir tercihtir, ölçüm değil; ülke etkisi tedarikçiden
ayrıştırılmadı; tedarik süresi yalnızca 4 586 satırda hesaplanabiliyor; veri 2015'te bitiyor,
bugünkü bir satın alma kararına dayanak yapılamaz; depo kanalındaki gecikmeler veri setindeki
hiçbir alanla açıklanamıyor.
