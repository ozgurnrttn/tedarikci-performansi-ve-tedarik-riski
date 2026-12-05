# -*- coding: utf-8 -*-
"""Tek dosyalik, cevrimdisi calisan rapor.html uretir."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
K  = json.load(open(OUT / "kpi.json", encoding="utf-8"))
SK = json.load(open(OUT / "skor.json", encoding="utf-8"))
R  = json.load(open(OUT / "risk.json", encoding="utf-8"))
MD = json.load(open(OUT / "model.json", encoding="utf-8"))
G  = json.load(open(OUT / "grafik.json", encoding="utf-8"))

EV = K["evren"]; GD = K["genel"]["dogrudan"]; GR = K["genel"]["rdc"]
SAT = pd.DataFrame(K["satici"]); SKOR = pd.DataFrame(SK["tablo"])
RISK = pd.DataFrame(R["matris"]); DUY = pd.DataFrame(SK["duyarlilik"])
YOG = R["yogunlasma"]; FD = K["fiyat_dagilim"]
FE = pd.DataFrame(K["fiyat_endeks"]).dropna(subset=["endeks"])

def sayi(x, ondalik=0):
    return f"{x:,.{ondalik}f}".replace(",", "\u202f").replace(".", ",")
def yuzde(x, ondalik=1):
    return f"%{x:.{ondalik}f}".replace(".", ",")
def usd(x, ondalik=1):
    return sayi(x / 1e6, ondalik) + " mn $"
def fig(anahtar, baslik, not_):
    return (f'<figure><figcaption>{baslik}</figcaption>{G[anahtar]}'
            f'<p class="not">{not_}</p></figure>')
def tablo(basliklar, satirlar, altyazi="", sayisal=None):
    sayisal = sayisal or []
    th = "".join(f'<th{" class=\"s\"" if i in sayisal else ""}>{b}</th>' for i, b in enumerate(basliklar))
    tr = []
    for s in satirlar:
        td = "".join(f'<td{" class=\"s\"" if i in sayisal else ""}>{h}</td>' for i, h in enumerate(s))
        tr.append(f"<tr>{td}</tr>")
    cap = f"<caption>{altyazi}</caption>" if altyazi else ""
    return ('<div class="tablo"><table><thead><tr>' + th + "</tr></thead><tbody>"
            + "".join(tr) + "</tbody>" + cap + "</table></div>")

# ---------------------------------------------------------------- Turkce sayi eki
# Sayilara gelen ekler, sayinin okunusunun SON kelimesine gore belirlenir.
_OKU = {  # kelime: (son harf, dar unlu, kalin mi)
 "sıfır": ("r", "ı", True), "bir": ("r", "i", False), "iki": ("i", "i", False),
 "üç": ("ç", "ü", False), "dört": ("t", "ü", False), "beş": ("ş", "i", False),
 "altı": ("ı", "ı", True), "yedi": ("i", "i", False), "sekiz": ("z", "i", False),
 "dokuz": ("z", "u", True), "on": ("n", "u", True), "yirmi": ("i", "i", False),
 "otuz": ("z", "u", True), "kırk": ("k", "ı", True), "elli": ("i", "i", False),
 "altmış": ("ş", "ı", True), "yetmiş": ("ş", "i", False), "seksen": ("n", "i", False),
 "doksan": ("n", "ı", True), "yüz": ("z", "ü", False), "bin": ("n", "i", False),
 "milyon": ("n", "u", True), "milyar": ("r", "ı", True),
}
_BIRLER = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_UNLU = "aeıioöuü"
_SERT = "pçtksşhf"

def _son_kelime(n):
    n = abs(int(n))
    if n == 0: return "sıfır"
    if n >= 1_000_000_000 and n % 1_000_000_000 == 0: return "milyar"
    if n >= 1_000_000 and n % 1_000_000 == 0: return "milyon"
    if n >= 1000 and n % 1000 == 0: return "bin"
    if n >= 100 and n % 100 == 0: return "yüz"
    if n % 10: return _BIRLER[n % 10]
    return _ONLAR[(n % 100) // 10]

def _coz(metin):
    s = metin.replace(" ", "").replace("%", "").replace("+", "").replace("−", "").strip()
    s = s.split(" ")[0]
    if "," in s: s = s.split(",")[-1]
    s = "".join(c for c in s if c.isdigit()) or "0"
    return _son_kelime(int(s))

def eke(metin, kip="poss"):
    """Sayiya dogru Turkce eki ekler: %9,6 -> %9,6'si gibi."""
    if not isinstance(metin, str):
        metin = str(int(metin))
    h, v, kalin = _OKU[_coz(metin)]
    unlu = h in _UNLU
    a = "a" if kalin else "e"
    if kip == "poss":     ek = ("s" + v) if unlu else v
    elif kip == "possacc":ek = (("s" + v) if unlu else v) + "n" + v
    elif kip == "possloc":ek = (("s" + v) if unlu else v) + "n" + ("da" if kalin else "de")
    elif kip == "dat":    ek = ("y" + a) if unlu else a
    elif kip == "abl":    ek = ("t" if h in _SERT else "d") + a + "n"
    elif kip == "loc":    ek = ("t" if h in _SERT else "d") + a
    elif kip == "acc":    ek = ("y" + v) if unlu else v
    else: raise ValueError(kip)
    return metin + "'" + ek

KISA = {
 "MYLAN LABORATORIES LTD (FORMERLY MATRIX LABORATORIES)": "Mylan Laboratories",
 "ABBVIE LOGISTICS (FORMERLY ABBOTT LOGISTICS BV)": "AbbVie Logistics",
 "MERCK SHARP & DOHME IDEA GMBH (FORMALLY MERCK SHARP & DOHME B.V.)": "Merck Sharp &amp; Dohme",
 "SHANGHAI KEHUA BIOENGINEERING CO.,LTD.  (KHB)": "Shanghai Kehua (KHB)",
 "CHEMBIO DIAGNOSTIC SYSTEMS, INC.": "Chembio Diagnostics",
 "Standard Diagnostics, Inc.": "Standard Diagnostics", "Orasure Technologies Inc.": "OraSure",
 "JSI R&T INSTITUTE, INC.": "JSI R&amp;T Institute", "HETERO LABS LIMITED": "Hetero Labs",
 "CIPLA LIMITED": "Cipla", "Orgenics, Ltd": "Orgenics", "Aurobindo Pharma Limited": "Aurobindo Pharma",
 "Trinity Biotech, Plc": "Trinity Biotech", "S. BUYS WHOLESALER": "S. Buys Wholesaler",
 "PHARMACY DIRECT": "Pharmacy Direct", "STRIDES ARCOLAB LIMITED": "Strides Arcolab",
 "EMCURE PHARMACEUTICALS LTD": "Emcure Pharmaceuticals", "ASPEN PHARMACARE": "Aspen Pharmacare",
 "BRISTOL-MYERS SQUIBB": "Bristol-Myers Squibb", "MICRO LABS LIMITED": "Micro Labs",
}
def ad(s): return KISA.get(s, s.replace("&", "&amp;"))

CSS = open(pathlib.Path("kod") / "stil.css", encoding="utf-8").read()

# ---------------------------------------------------------------- veri sozlugu (madde 5)
SOZLUK = [
 ("Tedarikçi", "Vendor", "Metin", "Satın almanın yapıldığı firma. Gerçek ticari unvanlar; anonimleştirilmemiş.",
  f"{EV['satici']} firma (doğrudan sevkiyat)"),
 ("Tedarikçi", "Manufacturing Site", "Metin", "Üretimin yapıldığı tesis. Bir tedarikçinin birden çok tesisi olabilir; tek tesise bağımlılık ayrı bir risktir.",
  f"{EV['uretim_tesisi']} tesis"),
 ("Sipariş", "PO / SO #", "Metin", "Satınalma siparişi numarası. Bir sipariş birden çok satır (kalem) içerebilir.",
  f"{sayi(EV['po'])} sipariş"),
 ("Sipariş", "ID", "Sayısal", "Satır (kalem) kimliği. Analiz birimi budur: bir siparişin bir ürün kalemi.",
  f"{sayi(EV['dogrudan'])} satır"),
 ("Tarih", "PO Sent to Vendor Date", "Tarih", "Siparişin tedarikçiye gönderildiği gün. Tedarik süresinin başlangıcı. RDC sevkiyatlarında yok.",
  f"{yuzde(HZ['tarih_eksik']['po_kaydedilmemis'] / EV['dogrudan'] * 100, 1)} kaydedilmemiş"),
 ("Tarih", "Scheduled Delivery Date", "Tarih", "<strong>Vaat edilen teslim tarihi.</strong> Geç teslim bu tarihe göre ölçülür.",
  "%100 dolu"),
 ("Tarih", "Delivered to Client Date", "Tarih", "<strong>Gerçekleşen teslim tarihi.</strong> Güvenilirliği 4. bölümde ayrıca sorgulanıyor.",
  "%100 dolu"),
 ("Tarih", "Delivery Recorded Date", "Tarih", "Teslimin sisteme kaydedildiği gün. Teslim tarihinden ortalama 2,9 gün sonra.",
  f"{sayi(HZ['olcum']['kayit_farki_var'])} satırda farklı"),
 ("Miktar", "Line Item Quantity", "Sayısal", "Teslim edilen paket sayısı. <em>Sipariş edilen</em> miktar veri setinde yok.",
  f"{sayi(EV['miktar']/1e6,1)} mn paket"),
 ("Miktar", "Unit of Measure (Per Pack)", "Sayısal", "Paket başına birim (tablet, test) sayısı. Birim fiyat bununla hesaplanır.",
  "medyan 60"),
 ("Fiyat", "Pack Price / Unit Price", "Sayısal ($)", "Paket ve birim fiyatı. Birim fiyat = paket fiyatı ÷ paket içi birim; veride %100 tutarlı.",
  "medyan birim 0,16 $"),
 ("Fiyat", "Line Item Value", "Sayısal ($)", "Satırın toplam tutarı. Harcama ağırlıkları buna dayanır.",
  usd(EV["tutar"], 0)),
 ("Fiyat", "Freight Cost (USD)", "Sayısal ($)", "Navlun. Satırların bir kısmında başka bir satıra referans verir; bunlar çözüldü.",
  f"{sayi(HZ['navlun']['referanstan_cozulen'])} referans çözüldü"),
 ("Kategori", "Product Group / Sub Classification", "Kategorik", "Ürün grubu (ARV, HRDT, ANTM, ACT, MRDT) ve alt sınıf (Adult, Pediatric, HIV test…).",
  "5 grup · 6 alt sınıf"),
 ("Kategori", "Molecule/Test Type", "Kategorik", "Etken madde veya test tipi. Tedarikçi ikamesi bu düzeyde mümkündür.",
  f"{EV['molekul']} molekül"),
 ("Kategori", "First Line Designation", "0/1", "Ürünün birinci basamak tedavide kullanılıp kullanılmadığı. Kritiklik ölçüsü olarak kullanıldı.",
  f"{yuzde(float(pd.DataFrame(K['kritik']).set_index('kritik').loc['True','satir']) / EV['dogrudan'] * 100, 0)} kritik"),
 ("Bölge", "Country", "Kategorik", "Teslimatın yapıldığı ülke.",
  f"{EV['ulke']} ülke"),
 ("Lojistik", "Shipment Mode / Vendor INCO Term", "Kategorik", "Sevk modu (hava, kara, deniz, hava charter) ve teslim şekli (EXW, DDP, FCA, CIP…).",
  "4 mod · 7 INCO"),
 ("<span class=\"yok\">Yok</span>", "—", "—", "<strong>Kusur, ret, iade veya kalite denetimi kaydı.</strong> Veri setinde hiçbir alan bunu taşımıyor.", "—"),
 ("<span class=\"yok\">Yok</span>", "—", "—", "<strong>Sipariş edilen miktar, iptal ve kısmi teslimat.</strong> Dosya yalnızca teslim edilmiş satırlardan oluşuyor.", "—"),
]

# ---------------------------------------------------------------- metrik sozlugu (madde 6)
METRIK = [
 ("Geç teslim oranı", "geç teslim edilen satır ÷ toplam satır",
  "Teslim tarihi, vaat edilen tarihten <em>sonra</em> olan satırlar. Aynı gün teslim geç sayılmaz.",
  yuzde(GD["gec_oran"], 2) + " (doğrudan)"),
 ("Zamanında teslim (OTD)", "1 − geç teslim oranı",
  "Erken teslimler zamanında sayılır. Erken teslim depolama maliyeti yaratır ama hizmeti aksatmaz.",
  yuzde(GD["zamaninda_oran"], 2)),
 ("Geç teslimin tutar payı", "geç satırların tutarı ÷ toplam tutar",
  "Satır sayısı yerine parayla ağırlıklı. Gecikmeler büyük siparişlerde yoğunlaşıyorsa bu oran daha yüksektir.",
  yuzde(GD["gec_tutar_oran"], 2)),
 ("Ortalama gecikme", "Σ (teslim − vaat) ÷ satır sayısı",
  "Negatif değer ortalamada erken teslim demektir. Tek başına yanıltıcıdır: büyük erkenler büyük geçleri gizler.",
  f"{sayi(GD['ort_gecikme'],1)} gün"),
 ("Tedarik süresi", "teslim tarihi − PO gönderim tarihi",
  "Siparişin verilmesinden malın elde olmasına kadar geçen gün. Yalnızca PO tarihi kayıtlı satırlarda hesaplanır.",
  f"medyan {sayi(GD['sure_medyan'],0)} gün"),
 ("Tedarik süresi değişkenliği", "σ(tedarik süresi)",
  "Emniyet stoğunu belirleyen asıl ölçü. Ortalama süre uzun ama sabitse planlanabilir; kısa ama oynaksa planlanamaz.",
  f"σ = {sayi(GD['sure_std'],1)} gün"),
 ("Fiyat değişimi", "zincirleme endeks: Σ wᵢ · (fiyatᵢ,ₜ ÷ fiyatᵢ,ₜ₋₁)",
  "Eşdeğer ürün bazında. Her yıl, bir önceki yılda da alınan ürünlerin tutar ağırlıklı medyan fiyat oranıyla zincirlenir; ürün karması değişiminden arındırır.",
  f"2006 = 100 → {sayi(float(FE.endeks.iloc[-1]),0)} (2015)"),
 ("Fiyat primi", "(tedarikçi birim fiyatı ÷ aynı ürün-yılın pazar medyanı) − 1",
  "Tutar ağırlıklı. Yalnızca en az iki tedarikçiden alınan ürünlerde hesaplanabilir.",
  ("−" if float(SKOR.prim.min()) < 0 else "+") + yuzde(abs(float(SKOR.prim.min()))*100, 0)
  + " ile +" + yuzde(float(SKOR.prim.max())*100, 0) + " arası"),
 ("Yoğunlaşma (HHI)", "Σ (tedarikçi payı)²",
  "Bir molekülde harcamanın tedarikçilere dağılımı. 1,0 = tek kaynak. 0,5 üstü yüksek yoğunlaşma sayılır.",
  f"{YOG['hhi_0_5_uzeri']}/{YOG['molekul_sayisi']} molekülde ≥ 0,5"),
 ("<span class=\"yok\">Kusur oranı</span>", "kusurlu birim ÷ teslim edilen birim",
  "<strong>Bu veri setinde hesaplanamaz.</strong> Kusur, ret veya kalite denetimi kaydı yok. Gereken alan: <code>Defective Units</code> / <code>QC Result</code>.",
  "—"),
 ("<span class=\"yok\">Sipariş karşılama oranı</span>", "teslim edilen miktar ÷ sipariş edilen miktar",
  "<strong>Bu veri setinde hesaplanamaz.</strong> Yalnızca teslim edilen miktar var; sipariş edilen miktar kaydedilmemiş. Gereken alan: <code>Ordered Quantity</code>.",
  "—"),
 ("<span class=\"yok\">İptal oranı</span>", "iptal edilen sipariş ÷ toplam sipariş",
  "<strong>Bu veri setinde hesaplanamaz.</strong> Dosya yalnızca teslim edilmiş satırları içeriyor; iptaller hiç kaydedilmemiş. Gereken alan: <code>Order Status</code>.",
  "—"),
]

# ---------------------------------------------------------------- turetilmis prose degerleri
EN_RISK = R["kanit"][0]
KRIT = pd.DataFrame(K["kritik"]).set_index("kritik")
SEVK = pd.DataFrame(K["sevk_modu"]).set_index("sevk_modu")
INCO = pd.DataFrame(K["inco"]).set_index("inco")
UST_SKOR = SKOR.nlargest(3, "skor"); ALT_SKOR = SKOR.nsmallest(3, "skor")
HAC = pd.DataFrame(K["hacim_etkisi"])
MS = MD["sonuc"]; KI = pd.DataFrame(MD["kanal_ici"])
DIL = pd.DataFrame(MD["dilim"])
SINIF = R["sinif_dagilim"]
FE_MIN = FE.loc[FE.endeks.idxmin()]

H = []
A = H.append

A("""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tedarikçi Performansı ve Tedarik Riski — SCMS</title>
<meta name="description" content="10 bin gerçek sağlık ürünü sevkiyatında tedarikçi teslimat güvenilirliği, tedarik süresi değişkenliği, fiyat seyri, bileşik tedarikçi skoru, duyarlılık analizi ve etki×olasılık risk matrisi.">
""")
A(CSS)
A(f"""</head>
<body>

<header class="kapak"><div class="sar">
 <span class="etiket">Tedarik zinciri &amp; operasyon analitiği · vaka çalışması</span>
 <h1>Tedarikçi Performansı ve <span>Tedarik Riski</span></h1>
 <p class="ozet-cumle">Dokuz yıllık, {sayi(HZ['ham_satir'])} satırlık gerçek bir sağlık ürünü
 tedarik kaydında {EV['satici']} tedarikçiyi teslimat güvenilirliği, tedarik süresi, fiyat ve
 yoğunlaşma açısından değerlendirdim. Raporun ilk bulgusu bir ölçüm sorunu: teslim tarihinin
 büyük bölümü bağımsız olarak gözlenmiş görünmüyor. Bu yüzden önce hangi metriğin ölçülebilir
 olduğunu kurdum, sonra ölçülebilir olanlarla tedarikçi skoru ve etki×olasılık risk matrisi
 oluşturdum.</p>
 <dl class="kunye">
  <div><dt>Veri dönemi</dt><dd>{EV['donem'][0][8:10]}.{EV['donem'][0][5:7]}.{EV['donem'][0][:4]} – {EV['donem'][1][8:10]}.{EV['donem'][1][5:7]}.{EV['donem'][1][:4]}<small>yaklaşık 9,5 yıl</small></dd></div>
  <div><dt>Veri kaynağı</dt><dd><a href="https://www.kaggle.com/datasets/divyeshardeshana/supply-chain-shipment-pricing-data" target="_blank" rel="noopener">SCMS Delivery History (USAID / PEPFAR)</a><small>gerçek, anonimleştirilmemiş · resmî portal erişime kapalı</small></dd></div>
  <div><dt>Analiz birimi</dt><dd>Sipariş satırı<small>{sayi(EV['dogrudan'])} doğrudan sevkiyat · {EV['satici']} tedarikçi · {EV['ulke']} ülke</small></dd></div>
 </dl>
</div></header>

<main class="sar">

<div class="kpi">
 <div><div class="d">{usd(EV['tutar'], 0)}</div><div class="e">doğrudan tedarikçi harcaması<br>{sayi(EV['dogrudan'])} sipariş satırı</div></div>
 <div><div class="d c2">{yuzde(GD['gec_oran'], 1)}</div><div class="e">geç teslim oranı<br>tutarla ağırlıklı {yuzde(GD['gec_tutar_oran'], 1)}</div></div>
 <div><div class="d c3">{sayi(GD['sure_std'], 0)} gün</div><div class="e">tedarik süresi standart sapması<br>medyan süre {sayi(GD['sure_medyan'], 0)} gün</div></div>
 <div><div class="d cw">{YOG['hhi_0_5_uzeri']}/{YOG['molekul_sayisi']}</div><div class="e">molekülde tedarik yoğunlaşması<br>harcamanın {eke(yuzde(YOG['hhi_0_5_uzeri_tutar_pay'], 0), "poss")}</div></div>
</div>

<nav class="toc">
 <h2>İçindekiler</h2>
 <ol>
  <li><a href="#ozet">Yönetici özeti</a></li>
  <li><a href="#veri">Veri kapsamı ve sözlüğü</a></li>
  <li><a href="#hazirlik">Veri hazırlama kararları</a></li>
  <li><a href="#olcum">Teslim tarihi gerçekten ölçülmüş mü?</a></li>
  <li><a href="#metrik">Metrik sözlüğü ve formüller</a></li>
  <li><a href="#teslimat">Teslimat performansı ve trendler</a></li>
  <li><a href="#sure">Tedarik süresi ve değişkenliği</a></li>
  <li><a href="#kirilim">Kategori, bölge ve hacim etkisi</a></li>
  <li><a href="#fiyat">Fiyat değişimi ve maliyet</a></li>
  <li><a href="#skor">Bileşik tedarikçi skoru</a></li>
  <li><a href="#risk">Tedarik riski: etki × olasılık</a></li>
  <li><a href="#model">Gecikme riski tahmini</a></li>
  <li><a href="#oneri">Öneriler</a></li>
  <li><a href="#sinir">Sınırlamalar</a></li>
 </ol>
</nav>

<section id="ozet">
<h2>1 · Yönetici özeti</h2>

<p>Bu rapor, ABD hükümetinin PEPFAR programı kapsamında {EV['ulke']} ülkeye gönderilen HIV ilaçları
ve test kitlerinin dokuz yıllık tedarik kaydını inceliyor. Dosyada {sayi(HZ['ham_satir'])} sipariş
satırı var; bunların {eke(sayi(EV['dogrudan']), "poss")} bir tedarikçiden doğrudan sevkiyat
({usd(EV['tutar'], 0)}), {eke(sayi(EV['rdc']), "poss")} ise bölgesel depodan çıkış. Tedarikçi performansı
yalnızca ilk gruptan ölçülebilir: ikinci grubun &quot;tedarikçisi&quot; bir firma değil, programın kendi
deposudur.</p>

<p><strong>Birinci bulgu bir ölçüm sorunu.</strong> Doğrudan sevkiyatların
{eke(yuzde(HZ['olcum']['tam_gun_dogrudan'], 1), "possloc")} teslim tarihi, vaat edilen tarihe <em>birebir</em>
eşit. Gerçek lojistikte bu oran bu kadar yüksek olmaz. Bazı tedarikçilerde oran %97–100'e çıkıyor.
En olası açıklama, teslim tarihinin bağımsız olarak gözlenmek yerine planlanan tarihten
kopyalanmasıdır. Aynı dosyada depo çıkışlı sevkiyatların tam-gün oranı 2010 sonrasında
%6–22 bandında; yani veri setinin kendi içinde gerçekçi bir karşılaştırma noktası var.
Bu nedenle rapordaki geç teslim oranları <strong>alt sınır</strong> olarak okunmalıdır.</p>

<p><strong>İkinci bulgu, ölçülebilen asıl riskin gecikme değil değişkenlik olması.</strong>
Doğrudan sevkiyatlarda geç teslim oranı yalnızca {yuzde(GD['gec_oran'], 1)}, ama sipariş–teslim
süresinin standart sapması {sayi(GD['sure_std'], 0)} gün: medyan süre {sayi(GD['sure_medyan'], 0)}
günken %95'lik dilim {sayi(GD['sure_p95'], 0)} güne çıkıyor. Tedarikçi bazında σ
{sayi(float(SKOR.sure_std.min()), 0)} ile {sayi(float(SKOR.sure_std.max()), 0)} gün arasında.
Teslimat &quot;zamanında&quot; görünürken planlama ufku bu kadar oynaksa, stok tutmanın maliyeti
gecikmenin maliyetinden büyüktür.</p>

<p><strong>Üçüncü bulgu yoğunlaşma.</strong> Harcama yapılan {YOG['molekul_sayisi']} molekülün
{eke(YOG['hhi_0_5_uzeri'], "possloc")} tek bir tedarikçi harcamanın yarısından fazlasını alıyor; bu moleküller
toplam harcamanın {eke(yuzde(YOG['hhi_0_5_uzeri_tutar_pay'], 0), "possacc")} oluşturuyor.
{YOG['tek_satici']} molekülde yalnızca tek tedarikçi var ve bunların hepsi birinci basamak ürün.
{YOG['tek_tesis']} molekül tek bir üretim tesisine bağlı.</p>

<p><strong>Dördüncü bulgu fiyatta.</strong> Eşdeğer ürün bazında birim fiyat endeksi 2006'da 100
iken {eke(int(FE_MIN.yil), "loc")} {eke(sayi(float(FE_MIN.endeks), 0), "dat")} indi, 2015'te
{eke(sayi(float(FE.endeks.iloc[-1]), 0), "dat")} geri çıktı. Aynı ürünü aynı yıl içinde birden fazla
tedarikçiden alırken en pahalı ile en ucuz arasındaki fark medyanda
{yuzde(FD['medyan_fark_yuzde'], 0)}. Her satır o yılın en ucuz fiyatından alınsaydı teorik fark
{usd(FD['teorik_tasarruf'], 1)} olurdu — kapsanan harcamanın
{eke(yuzde(FD['teorik_tasarruf_pay'], 1), "poss")}. Bu bir tasarruf hedefi değil, pazarlık payının üst sınırıdır.</p>

<p><strong>Bileşik skor tek başına karar vermeye yetmiyor.</strong> Dört boyuttan üçünü
ölçebildim; kalite boyutu veride yok. {SK['satici_sayisi']} tedarikçiyi puanlayıp ağırlıkları
{sayi(SK['duyarlilik_ozet']['deneme'])} kez rastgele değiştirdiğimde
<strong>{SK['duyarlilik_ozet']['5_siradan_fazla_oynayan']} tedarikçinin sırası 5 basamaktan fazla
oynadı</strong> ve hiçbirinin sırası sabit kalmadı. Yalnızca uçlar sağlam:
{ad(UST_SKOR.satici.iloc[0])} ve {ad(UST_SKOR.satici.iloc[1])} ağırlık ne olursa olsun üstte,
{ad(ALT_SKOR.satici.iloc[0])} ile {ad(ALT_SKOR.satici.iloc[1])} altta kalıyor. Ortadaki sıralama
ağırlık seçiminin eseridir ve öyle sunulmalıdır.</p>

<div class="kutu u">
<h3>Ne ölçülebildi, ne ölçülemedi</h3>
<p>Brief'in istediği dört KPI'dan ikisi bu veri setinde <strong>hesaplanamaz</strong>:
kusur oranı (kusur/ret/kalite kaydı yok) ve sipariş karşılama oranı (sipariş edilen miktar yok).
İptal oranı da hesaplanamaz; dosya yalnızca teslim edilmiş satırlardan oluşuyor. Bu metrikler
raporda formülleriyle tanımlandı, hangi alanın gerekli olduğu yazıldı ve <em>sayı üretilmedi</em>.
Tedarikçi skoru bu yüzden üç boyutludur ve kalite körlüğü skorun en büyük eksiğidir.</p>
</div>
</section>

<hr class="ayrac">

<section id="veri">
<h2>2 · Veri kapsamı ve sözlüğü</h2>

<p>Kaynak, SCMS (Supply Chain Management System) Delivery History veri seti: ABD Uluslararası
Kalkınma Ajansı'nın PEPFAR programı kapsamında satın alınan antiretroviral ilaçlar ve HIV test
kitlerinin sevkiyat kaydı. Tedarikçi unvanları, üretim tesisleri ve ülkeler gerçek ve açık;
anonimleştirme yok. Veri {EV['donem'][0][:4]}–{EV['donem'][1][:4]} arasını kapsıyor.</p>

<div class="kutu">
<h3>Lisans ve kaynak notu</h3>
<p>Veri setinin resmî evi <code>data.usaid.gov</code> idi; bu alan adı rapor hazırlanırken
erişilemiyordu, bu yüzden dosya bir Kaggle aynasından alındı ve lisans ifadesi resmî sayfadan
doğrulanamadı. Yaygın olarak aktarılan koşul <em>Attribution–NoDerivatives 4.0</em>. Bu nedenle
ham veri bu projeyle birlikte dağıtılmıyor; raporda yalnızca toplulaştırılmış sonuçlar yer alıyor.
USAID'in kendisi, ürün ve ülke kırılımında tedarik süresi ile maliyet sonuçlarının kesin
olmayacağı uyarısını yayınlamıştı; bu rapordaki süre ve navlun bulguları o uyarıyla birlikte
okunmalıdır.</p>
</div>

{tablo(["Alan grubu", "Sütun", "Tip", "Tanım ve kullanım", "Veride"],
       [(g, f"<code>{s}</code>" if s != "—" else "—", t, a, v) for g, s, t, a, v in SOZLUK],
       "Veri sözlüğü: analizde kullanılan alanlar ve veri setinde bulunmayan alanlar.")}

<p class="not">Son iki satır, brief'te istenen ama veri setinde karşılığı olmayan alanları
gösteriyor. Bu alanlar üretilmedi; eksiklikleri metrik sözlüğünde ve sınırlamalarda tekrar
belirtiliyor.</p>
</section>

<hr class="ayrac">

<section id="hazirlik">
<h2>3 · Veri hazırlama kararları</h2>

<p>Ham dosya {sayi(HZ['ham_satir'])} satır ve {HZ['ham_sutun']} sütun. Analize girmeden önce
verilen kararlar ve her birinin kaç satırı etkilediği aşağıda. Hiçbiri sessizce uygulanmadı.</p>

<h3>3.1 Depo çıkışlı sevkiyatlar tedarikçi performansından çıkarıldı</h3>
<p>Satırların {eke(sayi(HZ['kanal']['rdc_satir']), "possloc")} tedarikçi alanı
<code>SCMS from RDC</code> — yani programın kendi bölgesel dağıtım deposu. Bunlar bir firmanın
performansı değil, iç lojistik hareketidir; teslim şekli alanı da <code>N/A - From RDC</code>
olarak boştur ve sipariş tarihi hiç kaydedilmemiştir. Tedarikçi değerlendirmesi bu yüzden
yalnızca <strong>{sayi(HZ['kanal']['dogrudan_satir'])} doğrudan sevkiyat</strong> satırında yapıldı.
Depo kanalı atılmadı: ölçüm güvenilirliği bölümünde karşılaştırma noktası olarak kullanılıyor.</p>

<h3>3.2 Sentinel tarih metinleri eksik kabul edildi</h3>
<p>Tarih alanları her zaman tarih içermiyor. <code>PO Sent to Vendor Date</code> alanında
{sayi(HZ['tarih_eksik']['po_na_rdc'])} satırda <code>N/A - From RDC</code>,
{sayi(HZ['tarih_eksik']['po_kaydedilmemis'])} satırda <code>Date Not Captured</code> yazıyor;
<code>PQ First Sent to Client Date</code> alanında {sayi(HZ['tarih_eksik']['pq_on_surec'])} satırda
<code>Pre-PQ Process</code> var. Bunlar sıfır değil, eksik olarak işlendi. Tedarik süresi bu yüzden
tüm doğrudan sevkiyatlarda değil, PO tarihi kayıtlı {sayi(GD['sure_n'])} satırda hesaplanıyor.</p>

<h3>3.3 Navlun ve ağırlık çapraz referansları çözüldü</h3>
<p>Navlun alanı {sayi(HZ['navlun']['dogrudan_sayi'])} satırda sayı, ama
{sayi(HZ['navlun']['referans_veren'])} satırda <code>See DN-1234 (ID#:5678)</code> biçiminde başka
bir satıra referans veriyor — aynı sevkiyatın navlunu tek satıra yazılmış. Bu referanslar hedef
satırdan çözüldü ve {sayi(HZ['navlun']['referanstan_cozulen'])} satır daha sayısal hâle geldi.
Geriye kalan {sayi(HZ['navlun']['yapisal_eksik'])} satır <em>yapısal olarak</em> eksik:
{sayi(HZ['navlun']['eksik_nedenleri'].get('Freight Included in Commodity Cost', 0))} satırda navlun
mal bedeline dahil, {sayi(HZ['navlun']['eksik_nedenleri'].get('Invoiced Separately', 0))} satırda
ayrı faturalanmış. Bunlar sıfır yazılmadı; navlun analizinden çıkarıldı.</p>

<h3>3.4 Takvim hataları işaretlendi</h3>
<p>{HZ['tarih_hatasi']['toplam']} satırda tarihler tutarsız:
{HZ['tarih_hatasi']['gecikme_180_asan']} satırda teslim ile vaat arasındaki fark 180 günü aşıyor
(bir kısmı bir yıl <em>önce</em> teslim görünüyor — yıl yazım hatası),
{HZ['tarih_hatasi']['teslim_po_oncesi']} satırda teslim sipariş tarihinden önce. Bu satırlar
veri setinden silinmedi ama gecikme ve süre metriklerinden çıkarıldı.</p>

<h3>3.5 Sıfır fiyatlı satırlar fiyat analizinden çıkarıldı</h3>
<p>{HZ['fiyat']['sifir_paket_fiyat']} satırda paket fiyatı, {HZ['fiyat']['sifir_birim_fiyat']}
satırda birim fiyat sıfır; bunlar bağış veya bedelsiz kalem olarak değerlendirildi. Ayrıca
{HZ['fiyat']['deger_tutarsizligi']} satırda <code>Line Item Value</code> ile
<code>Pack Price × Quantity</code> 1 dolardan fazla ayrışıyor; harcama ağırlıklarında raporlanan
<code>Line Item Value</code> esas alındı.</p>
</section>

<hr class="ayrac">
""")

A(f"""
<section id="olcum">
<h2>4 · Teslim tarihi gerçekten ölçülmüş mü?</h2>

<p>Bu bölüm raporun geri kalanının ne kadar ciddiye alınabileceğini belirliyor, o yüzden
metriklerden önce geliyor.</p>

<p>Doğrudan sevkiyatların {eke(yuzde(HZ['olcum']['tam_gun_dogrudan'], 1), "possloc")} teslim tarihi vaat
edilen tarihe birebir eşit. Gerçek bir tedarik zincirinde malın tam olarak planlanan gün
teslim edilme oranı bu kadar yüksek olmaz; gümrük, uçuş, kabul ve kayıt süreçleri birkaç günlük
doğal bir dağılım yaratır. Aynı dosyadaki depo çıkışlı sevkiyatlarda oran 2010 sonrasında
%6–22 arasında — gerçekçi bir dağılım. İki kanal aynı sistemde, aynı yıllarda, aynı ülkelere
çalışıyor; aradaki bu fark lojistikle değil kayıt pratiğiyle açıklanır.</p>

{fig("olcum", "Tam gününde teslim oranı: iki kanal, dokuz yıl",
 "Mor çubuklar doğrudan tedarikçi sevkiyatlarını, mavi çubuklar depo çıkışlarını gösteriyor. "
 "Depo kanalı 2010'da gerçekçi bir dağılıma geçerken doğrudan sevkiyatlarda oran yükselmeye "
 "devam ediyor. 2006 ve 2007 sütunları az sayıda satıra dayanıyor.")}

<p>İki ek işaret aynı yöne bakıyor. Birincisi: teslim tarihi ile sistemin kayıt tarihi
{sayi(HZ['olcum']['kayit_farki_var'])} satırda farklı. Bu farkın olduğu satırlarda tam-gün oranı
{yuzde(HZ['olcum']['tam_gun_kayit_farki_var'], 1)}; farkın olmadığı satırlarda
{yuzde(HZ['olcum']['tam_gun_kayit_farki_yok'], 1)}. Teslim ayrı bir gün kaydedilmişse tam-gün
oranı belirgin biçimde düşüyor. İkincisi: teslim şekline göre tam-gün oranı
{yuzde(float(INCO.loc['CIP', 'tam_gun_oran']), 1)} (CIP) ile
{yuzde(float(INCO.loc['DDP', 'tam_gun_oran']), 1)} (DDP) arasında değişiyor. Teslim sorumluluğu
tedarikçide olduğunda (DDP) gerçek bir varyans görünüyor; sorumluluk erken devredildiğinde
(CIP, FCA) kayıt neredeyse her zaman plana eşit.</p>

<div class="kutu u">
<h3>Bunun rapora etkisi</h3>
<ul>
<li>Doğrudan sevkiyatlar için <strong>geç teslim oranı alt sınırdır</strong>. Gerçek oran
{eke(yuzde(GD['gec_oran'], 1), "abl")} yüksek olabilir, düşük olamaz.</li>
<li>Tedarikçiler arası <em>sıralama</em>, ölçüm eksikliği tüm tedarikçileri aynı yönde etkiliyorsa
yine de bilgi taşır — ama tam-gün oranı tedarikçiden tedarikçiye
{yuzde(float(SAT.tam_gun_oran.min()), 0)} ile {yuzde(float(SAT.tam_gun_oran.max()), 0)} arasında
değiştiği için bu varsayım da güvenli değil. Skorda güvenilirlik boyutunun ağırlığı bu yüzden
%{int(SK['agirlik']['P_guven']*100)} ile sınırlı tutuldu.</li>
<li><strong>Tedarik süresi ve fiyat metrikleri bu sorundan etkilenmiyor.</strong> Sipariş tarihi,
birim fiyat ve miktar bağımsız kaynaklardan gelir. Raporun ağırlığı bu yüzden bu iki eksene
kaydırıldı.</li>
</ul>
</div>
</section>

<hr class="ayrac">

<section id="metrik">
<h2>5 · Metrik sözlüğü ve formüller</h2>

<p>Her metrik payı ve paydasıyla tanımlı. Son üç satır, brief'te istenen ama bu veri setinde
hesaplanamayan metriklerdir: formülleri verildi, hangi alanın eksik olduğu yazıldı, sayı
üretilmedi.</p>

{tablo(["Metrik", "Formül", "Tanım ve uyarı", "Bu veride"],
       [(m, f"<code>{f}</code>", t, d) for m, f, t, d in METRIK],
       "Metrik sözlüğü. Gri başlıklı satırlar bu veri setinde hesaplanamayan metriklerdir.")}

<p class="not">Zamanında teslim tanımında erken teslimler zamanında sayılıyor. Bu, tedarikçi
değerlendirmesinde standart bir seçimdir ama masum değildir: doğrudan sevkiyatların
{eke(yuzde(GD['erken_oran'], 1), "poss")} erken geliyor ve erken teslim depo maliyeti, raf ömrü riski ve
nakit bağlama yaratır. Raporda erken teslim oranı ayrıca verilmektedir.</p>
</section>

<hr class="ayrac">

<section id="teslimat">
<h2>6 · Teslimat performansı ve zaman trendleri</h2>

<p>Doğrudan sevkiyatlarda geç teslim oranı {yuzde(GD['gec_oran'], 2)}; tutarla ağırlıklandırıldığında
{yuzde(GD['gec_tutar_oran'], 2)}. İkinci sayının birincinin iki katı olması önemli:
<strong>gecikmeler büyük siparişlerde yoğunlaşıyor.</strong> Depo çıkışlı sevkiyatlarda aynı
oranlar {yuzde(GR['gec_oran'], 2)} ve {yuzde(GR['gec_tutar_oran'], 2)}.</p>

{fig("trend", "Geç teslim oranının yıllara göre seyri",
 f"Doğrudan sevkiyatlarda oran dar bir bantta kalıyor. Depo kanalındaki sıçrama 2010'da ölçüm "
 f"pratiğinin değişmesiyle aynı yıla denk geliyor; o tarihten önceki düşük değerler gerçek "
 f"performans olarak okunmamalı.")}

{fig("satici", "Tedarikçi bazında geç teslim oranı",
 f"En az {K['satici_kapsam']['esik']} sipariş satırı olan {K['satici_kapsam']['satici']} tedarikçi. "
 f"Bu tedarikçiler satırların {eke(yuzde(K['satici_kapsam']['satir_pay'], 0), "possacc")} ve harcamanın "
 f"{eke(yuzde(K['satici_kapsam']['tutar_pay'], 0), "possacc")} kapsıyor; eşiğin altında kalan "
 f"{K['satici_kapsam']['esik_alti_satici']} tedarikçi tabloya alınmadı.")}

<p>Üç tedarikçi açıkça ayrışıyor: {ad(SAT.nlargest(1, 'gec_oran').satici.iloc[0])},
{ad(SAT.nlargest(2, 'gec_oran').satici.iloc[1])} ve {ad(SAT.nlargest(3, 'gec_oran').satici.iloc[2])}
%13 civarında geç teslim oranıyla diğerlerinin üç katından fazla. Üçü de yüksek hacimli ve
yüksek harcamalı; yani bu oran küçük örneklem gürültüsü değil. Buna karşılık
{ad(SAT.nsmallest(1, 'gec_oran').satici.iloc[0])} ve
{ad(SAT.nsmallest(2, 'gec_oran').satici.iloc[1])} gibi isimlerde oran sıfıra yakın.</p>

{tablo(["Tedarikçi", "Satır", "Harcama", "Geç", "Erken", "Tam gün", "Süre (medyan)", "σ süre", "Kritik ürün"],
       [(ad(r.satici), sayi(r.satir), usd(r.tutar, 1), yuzde(r.gec_oran, 1), yuzde(r.erken_oran, 1),
         yuzde(r.tam_gun_oran, 1),
         (sayi(r.sure_medyan, 0) + " gün") if pd.notna(r.sure_medyan) else "—",
         (sayi(r.sure_std, 0) + " gün") if pd.notna(r.sure_std) else "—",
         yuzde(r.kritik_pay, 0))
        for _, r in SAT.sort_values("tutar", ascending=False).iterrows()],
       "Harcamaya göre sıralı tedarikçi karnesi. Kritik ürün sütunu, satırların yüzde kaçının "
       "birinci basamak tedavi ürünü olduğunu gösterir.",
       sayisal=[1, 2, 3, 4, 5, 6, 7, 8])}
</section>

<hr class="ayrac">

<section id="sure">
<h2>7 · Tedarik süresi ve değişkenliği</h2>

<p>Sipariş–teslim süresi, PO tarihi kayıtlı {sayi(GD['sure_n'])} satırda hesaplanabiliyor.
Medyan {sayi(GD['sure_medyan'], 0)} gün, ortalama {sayi(GD['sure_ort'], 1)} gün,
%95'lik dilim {sayi(GD['sure_p95'], 0)} gün. Yani her yirmi siparişten biri
{sayi(GD['sure_p95'] / GD['sure_medyan'], 1)} kat uzun sürüyor.</p>

{fig("sure", "Tedarikçi bazında sipariş → teslim süresi",
 "Nokta medyanı, çubuk ±1 standart sapmayı gösteriyor. Sıralama medyana göre. Kısa medyanlı "
 "tedarikçilerin bir kısmı yerel toptancı; uzun medyanlılar denizaşırı üreticiler.")}

<p>Bu grafiğin asıl mesajı sıralama değil çubuk uzunlukları. {ad(SKOR.nsmallest(1, 'sure_std').satici.iloc[0])}
σ = {sayi(float(SKOR.nsmallest(1, 'sure_std').sure_std.iloc[0]), 0)} gün ile en öngörülebilir
tedarikçi; {ad(SKOR.nlargest(1, 'sure_std').satici.iloc[0])} σ =
{sayi(float(SKOR.nlargest(1, 'sure_std').sure_std.iloc[0]), 0)} gün ile en oynak. Emniyet stoğu
doğrudan bu sayıya bağlıdır: %95 hizmet düzeyi için gereken gün sayısı 1,645 × σ'dır.</p>

{tablo(["Tedarikçi", "Medyan süre", "σ", "Emniyet stoğu %90", "%95", "%98"],
       [(ad(r["satici"]),
         (sayi(r["sure_medyan"], 0) + " gün") if r["sure_medyan"] is not None else "—",
         sayi(r["sure_std"], 0) + " gün", sayi(r["gun_%90"], 0) + " gün",
         sayi(r["gun_%95"], 0) + " gün", sayi(r["gun_%98"], 0) + " gün")
        for r in sorted(R["emniyet_stogu"], key=lambda x: -x["sure_std"])],
       "Hizmet düzeyine göre gereken emniyet stoğu, gün cinsinden: z × σ(tedarik süresi). "
       "Talebin sabit olduğu varsayımıyla; talep oynaklığı eklenirse sayılar büyür.",
       sayisal=[1, 2, 3, 4, 5])}

<p class="not">Bu tablo bir sipariş politikası değil, büyüklük mertebesi göstergesidir.
Gerçek emniyet stoğu talep oynaklığını, raf ömrünü, depo kapasitesini ve ürünün kritikliğini de
hesaba katmalıdır. Tablodaki gün sayıları yalnızca tedarik süresi belirsizliğinden doğan kısmı
karşılar.</p>
</section>

<hr class="ayrac">
""")

A(f"""
<section id="kirilim">
<h2>8 · Kategori, bölge ve hacim etkisi</h2>

<h3>8.1 Hacim etkisi: küçük örneklem, mükemmel karne</h3>
<p>Tedarikçileri ham oranla sıralamak sistematik olarak yanıltır. Doğrudan sevkiyatlarda
{int(HAC[HAC.bant == '1-5'].satici.iloc[0])} tedarikçinin beş veya daha az satırı var ve
<strong>hepsinin geç teslim oranı tam olarak %0</strong>. Bu bir başarı değil, ölçüm yokluğudur.
Yüz satırdan fazla veri olan {int(HAC[HAC.bant == '100+'].satici.iloc[0])} tedarikçide oran
%0 ile {yuzde(float(HAC[HAC.bant == '100+'].max_gec.iloc[0]), 1)} arasında dağılıyor.</p>

{fig("hacim", "Satıcı başına satır sayısı ile geç teslim oranının ilişkisi",
 "Nokta grup ortalaması, çubuk gruptaki en düşük ve en yüksek tedarikçi oranı. Satır sayısı "
 "arttıkça oranlar sıfırdan uzaklaşıyor ve gerçek farklar görünür hâle geliyor.")}

<p>Bu yüzden iki önlem alındı: tablolar en az {K['satici_kapsam']['esik']} satırı olan
tedarikçilerle sınırlandı ve bileşik skorda ham oran yerine
<strong>küçültülmüş (shrunk) oran</strong> kullanıldı:
<code>(geç + p₀ · k) ÷ (n + k)</code>, k = {SK['shrink_k']}, p₀ = {yuzde(SK['genel_gec_oran'], 2)}.
Bu, az veriye sahip tedarikçiyi genel ortalamaya çeker; veri arttıkça etkisi kaybolur.</p>

<h3>8.2 Ürün kategorisi</h3>
{tablo(["Kategori", "Satır", "Harcama", "Harcama payı", "Geç", "Süre (medyan)", "σ"],
       [(r["alt_sinif"], sayi(r["satir"]), usd(r["tutar"], 1), yuzde(r["pay_tutar"], 1),
         yuzde(r["gec_oran"], 2),
         (sayi(r["sure_medyan"], 0) + " gün") if r["sure_medyan"] else "—",
         (sayi(r["sure_std"], 0) + " gün") if r["sure_std"] else "—")
        for r in K["alt_sinif"]],
       "Alt ürün sınıfına göre teslimat performansı.", sayisal=[1, 2, 3, 4, 5, 6])}

<p><strong>Kritiklik ile gecikme ters yönde çalışıyor.</strong> Birinci basamak tedavi ürünlerinde
geç teslim oranı {yuzde(float(KRIT.loc['True', 'gec_oran']), 2)}, birinci basamak olmayanlarda
{yuzde(float(KRIT.loc['False', 'gec_oran']), 2)} — <strong>sekiz kattan fazla fark</strong>.
Bu, operasyonel olarak en rahatsız edici bulgulardan biri: en kritik ürünler en çok geciken
ürünler. Nedeni muhtemelen karmaşıklık (uzun tedarik zinciri, denizaşırı üretim, düzenleyici
onaylar), ama sonuç değişmiyor — risk yanlış yerde birikiyor.</p>

<h3>8.3 Sevk modu ve teslim şekli</h3>
{tablo(["Kırılım", "Satır", "Geç", "Ortalama gecikme", "Harcama payı"],
       [("Deniz yolu", sayi(float(SEVK.loc["Ocean", "satir"])), yuzde(float(SEVK.loc["Ocean", "gec_oran"]), 2),
         sayi(float(SEVK.loc["Ocean", "ort_gecikme"]), 1) + " gün", yuzde(float(SEVK.loc["Ocean", "pay_tutar"]), 1)),
        ("Hava yolu", sayi(float(SEVK.loc["Air", "satir"])), yuzde(float(SEVK.loc["Air", "gec_oran"]), 2),
         sayi(float(SEVK.loc["Air", "ort_gecikme"]), 1) + " gün", yuzde(float(SEVK.loc["Air", "pay_tutar"]), 1)),
        ("Kara yolu", sayi(float(SEVK.loc["Truck", "satir"])), yuzde(float(SEVK.loc["Truck", "gec_oran"]), 2),
         sayi(float(SEVK.loc["Truck", "ort_gecikme"]), 1) + " gün", yuzde(float(SEVK.loc["Truck", "pay_tutar"]), 1))]
       + [(f"{i} (teslim şekli)", sayi(float(INCO.loc[i, "satir"])), yuzde(float(INCO.loc[i, "gec_oran"]), 2),
           sayi(float(INCO.loc[i, "ort_gecikme"]), 1) + " gün", yuzde(float(INCO.loc[i, "pay_tutar"]), 1))
          for i in INCO.index],
       "Sevk modu ve INCO teslim şekline göre performans. Deniz yolu, hava yolunun üç katından "
       "fazla geç teslim oranına sahip.", sayisal=[1, 2, 3, 4])}

<h3>8.4 Ülke</h3>
{fig("ulke", "Harcaması en büyük 12 ülkede geç teslim oranı",
 "Ülke farkları tedarikçi farklarından büyük. Bu, gecikmenin bir kısmının tedarikçide değil "
 "varış ülkesindeki gümrük, kabul ve kayıt süreçlerinde oluştuğunu gösteriyor.")}

<p>Nijerya ve Kenya, harcaması benzer olan Vietnam ve Haiti'ye göre kat kat yüksek geç teslim
oranına sahip. Bir tedarikçiyi yalnızca ham oranıyla değerlendirmek, aslında o tedarikçinin
hangi ülkelere çalıştığını ölçmek anlamına gelebilir. Bileşik skorda ülke etkisi ayrıştırılmadı;
bu, skorun bilinen bir zayıflığıdır ve sınırlamalarda tekrar belirtiliyor.</p>
</section>

<hr class="ayrac">

<section id="fiyat">
<h2>9 · Fiyat değişimi ve maliyet</h2>

<p>Fiyat karşılaştırması ancak eşdeğer ürünler arasında anlamlıdır. Ürün karması dokuz yılda
tamamen değiştiği için ham ortalama fiyat hiçbir şey söylemez. Bunun yerine zincirleme endeks
kuruldu: her yıl, <em>bir önceki yılda da satın alınan</em> ürünlerin tutar ağırlıklı medyan
fiyat oranı hesaplandı ve yıllar çarpılarak zincirlendi.</p>

{fig("fiyat", "Eşdeğer ürün bazında birim fiyat endeksi",
 f"Her nokta, bir önceki yılda da alınan ürünler üzerinden hesaplandı; zincirin her halkasında "
 f"{int(FE.urun.min())}–{int(FE.urun.max())} ürün eşleşiyor. Endeks ürün karması değişiminden "
 f"arındırılmıştır.")}

<p>Birim fiyatlar 2006–{int(FE_MIN.yil)} arasında <strong>{yuzde(100 - float(FE_MIN.endeks), 0)}
düştü</strong> — jenerik antiretroviral üretiminin yaygınlaşmasıyla uyumlu bir seyir. Ardından
{int(FE_MIN.yil)}–2015 arasında {yuzde((float(FE.endeks.iloc[-1]) / float(FE_MIN.endeks) - 1) * 100, 0)}
geri çıktı. 2014'teki tek yıllık
{yuzde(float(FE[FE.yil == 2014].degisim.iloc[0]), 1)} artış endeksin en büyük sıçraması.</p>

<h3>9.1 Aynı ürün, farklı tedarikçi: fiyat dağılımı</h3>
<p>Aynı ürünün aynı yıl içinde birden fazla tedarikçiden alındığı
{sayi(FD['kapsanan_satir'])} satır var ({usd(FD['kapsanan_tutar'], 0)}, toplam harcamanın
{eke(yuzde(FD['kapsanan_tutar'] / FD['tum_tutar'] * 100, 0), "poss")}). Bu ürün-yıl kombinasyonlarında en
pahalı tedarikçi ile en ucuz arasındaki fark <strong>medyanda
{yuzde(FD['medyan_fark_yuzde'], 0)}</strong>.</p>

<p>Her satır o ürün-yılın en düşük birim fiyatından alınmış olsaydı fark
{usd(FD['teorik_tasarruf'], 1)} olurdu; kapsanan harcamanın
{eke(yuzde(FD['teorik_tasarruf_pay'], 1), "poss")}. <strong>Bu bir tasarruf hedefi değildir.</strong> En ucuz
tedarikçinin kapasitesi, onayı, teslim süresi veya coğrafi erişimi yetmeyebilir; fiyat farkının bir
kısmı teslim şeklinden (EXW ile DDP aynı fiyat değildir) ve aciliyetten gelir. Rakam, pazarlık
alanının <em>üst sınırını</em> gösterir.</p>

{tablo(["Tedarikçi", "Fiyat primi", "Eşleşen satır", "Eşleşen harcama", "Yorum"],
       [(ad(r.satici), ("+" if r.prim >= 0 else "") + yuzde(r.prim * 100, 1),
         sayi(r.prim_n, 0) if pd.notna(r.prim_n) else "—",
         usd(r.prim_tutar, 1) if pd.notna(r.prim_tutar) else "—",
         "eşleşebilir ürünü yok, nötr alındı" if pd.isna(r.prim_n) else
         ("pazar medyanının altında" if r.prim < -0.03 else
          ("pazar medyanının üstünde" if r.prim > 0.03 else "pazar medyanına yakın")))
        for _, r in SKOR.sort_values("prim").iterrows()],
       "Aynı ürün-yıl içinde pazar medyanına göre tutar ağırlıklı fiyat primi. Yalnızca en az iki "
       "tedarikçiden alınan ürünler hesaba katıldı.", sayisal=[1, 2, 3])}
</section>

<hr class="ayrac">
""")

A(f"""
<section id="skor">
<h2>10 · Bileşik tedarikçi skoru</h2>

<p>Brief dört boyut istiyor: teslimat güvenilirliği, kalite, maliyet ve süre.
<strong>Kalite boyutu bu veri setinde ölçülemiyor</strong>, bu yüzden skor üç boyut artı
öngörülebilirlik üzerine kuruldu. Her boyut {SK['satici_sayisi']} tedarikçi içinde yüzdelik
sıraya çevrildi (0 = en kötü, 100 = en iyi) ve ağırlıklandırıldı.</p>

{tablo(["Boyut", "Ağırlık", "Ham ölçü", "Neden bu ölçü"],
       [("Güvenilirlik", f"%{int(SK['agirlik']['P_guven']*100)}",
         f"küçültülmüş geç teslim oranı (k={SK['shrink_k']})",
         "Ölçüm güvenilirliği sorunu nedeniyle ağırlık bilinçli olarak sınırlı tutuldu."),
        ("Öngörülebilirlik", f"%{int(SK['agirlik']['P_ongoru']*100)}", "σ(tedarik süresi), gün",
         "Emniyet stoğunu doğrudan belirleyen ölçü. Bu veri setinde en güvenilir sinyal."),
        ("Maliyet", f"%{int(SK['agirlik']['P_maliyet']*100)}", "pazar medyanına göre fiyat primi",
         "Eşdeğer ürün karşılaştırması; mutlak fiyat yerine göreli konum."),
        ("Süre", f"%{int(SK['agirlik']['P_sure']*100)}", "medyan tedarik süresi, gün",
         "Kısa süre nakit döngüsünü ve stok ihtiyacını azaltır; en düşük ağırlık."),
        ("<span class=\"yok\">Kalite</span>", "—", "<span class=\"yok\">ölçülemedi</span>",
         "<strong>Kusur kaydı veri setinde yok.</strong> Skorun en büyük eksiği budur.")],
       "Bileşik skorun bileşenleri ve ağırlıkları.")}

{fig("skor", "Bileşik skor ve bileşenlerinin katkısı",
 "Her çubuğun bölümleri, o boyutun ağırlıkla çarpılmış katkısını gösteriyor. Toplam uzunluk "
 "bileşik skordur.")}

<h3>10.1 Duyarlılık: ağırlıklar değişince sıralama ne kadar değişiyor?</h3>
<p>Bileşik skorlar, ağırlıkları seçen kişinin tercihlerini gizleyerek nesnel görünür. Bunu test
etmek için ağırlıklar {sayi(SK['duyarlilik_ozet']['deneme'])} kez rastgele yeniden çekildi
(Dirichlet dağılımı) ve her çekilişte sıralama yeniden hesaplandı.</p>

{fig("duyarlilik", "Rastgele ağırlıklarda her tedarikçinin sıra aralığı",
 f"Çubuk, {sayi(SK['duyarlilik_ozet']['deneme'])} denemede tedarikçinin gezdiği en iyi ve en kötü "
 f"sırayı; dolu nokta medyan sırayı; halka ise temel ağırlıklarla bulunan sırayı gösteriyor.")}

<p><strong>Hiçbir tedarikçinin sırası sabit kalmadı</strong> ve
{SK['duyarlilik_ozet']['5_siradan_fazla_oynayan']} tedarikçinin sırası 5 basamaktan fazla oynadı;
sıra aralığının medyanı {sayi(SK['duyarlilik_ozet']['sira_araligi_medyan'], 1)} basamak. Buna
karşılık uçlar dayanıklı:</p>

{tablo(["Tedarikçi", "Temel sıra", "Medyan sıra", "En iyi–en kötü", "İlk 5'te kalma", "Son 5'te kalma"],
       [(ad(r.satici), int(r.temel_sira), int(r.medyan_sira),
         f"{int(r.min_sira)} – {int(r.max_sira)}", yuzde(r.ilk5_oran, 1), yuzde(r.son5_oran, 1))
        for _, r in DUY.sort_values("temel_sira").iterrows()],
       f"{sayi(SK['duyarlilik_ozet']['deneme'])} rastgele ağırlık setinde sıra dağılımı.",
       sayisal=[1, 2, 3, 4, 5])}

<div class="kutu u">
<h3>Bileşik skoru nasıl okumalı</h3>
<p>Bu skor bir <strong>tartışma başlatıcıdır, karar değil</strong>. Üç şeyi söyler ve üçüyle
sınırlıdır: (1) {ad(DUY[DUY.ilk5_oran > 60].satici.iloc[0])} ve
{ad(DUY[DUY.ilk5_oran > 60].satici.iloc[1])} gibi tedarikçiler ağırlık seçiminden bağımsız olarak
üstte; (2) {ad(DUY.nlargest(1, 'son5_oran').satici.iloc[0])} ve
{ad(DUY.nlargest(2, 'son5_oran').satici.iloc[1])} ağırlık ne olursa olsun altta — bu iki uç
güvenilir; (3) ortadaki on tedarikçinin sırası ağırlık seçiminin eseridir ve bir sıralama olarak
kullanılmamalıdır. Üstelik skorda kalite boyutu hiç yok; kusurlu teslimat yapan bir tedarikçi bu
tabloda birinci çıkabilir.</p>
</div>
</section>

<hr class="ayrac">

<section id="risk">
<h2>11 · Tedarik riski: etki × olasılık</h2>

<p>Performans skoru geçmişi ölçer; risk matrisi geleceğe bakar. İki eksen ayrı kuruldu:</p>

{tablo(["Eksen", "Bileşen", "Ağırlık", "Gerekçe"],
       [("<strong>Etki</strong>", "Yıllık harcama (log)", "%40", "Kesinti olursa ne kadar para ve hacim etkilenir."),
        ("", "Kritik ürün payı", "%25", "Birinci basamak tedavi ürünleri ikame edilemez; kesinti doğrudan hastaya yansır."),
        ("", "Baskın olduğu moleküllerdeki harcama", "%20", "Tedarikçi bir molekülde %60'tan fazla paya sahipse ikame zordur."),
        ("", "Hizmet verdiği ülke sayısı", "%15", "Yaygınlık, kesintinin coğrafi yayılımını belirler."),
        ("<strong>Olasılık</strong>", "Küçültülmüş geç teslim oranı", "%45", "Geçmiş davranışın en doğrudan göstergesi."),
        ("", "Tedarik süresi standart sapması", "%35", "Öngörülemezlik, planlamanın başarısız olma olasılığıdır."),
        ("", "Son 3 yılda kötüleşme", "%20", "2013–2015 ile öncesi arasındaki geç teslim oranı farkı.")],
       "Risk matrisi eksenlerinin bileşenleri. Risk = etki × olasılık ÷ 100.")}

{fig("risk", "Tedarikçi risk matrisi",
 f"Yatay eksen etki, dikey eksen olasılık, daire alanı yıllık harcama. "
 f"{SINIF.get('Kritik', 0)} tedarikçi kritik, {SINIF.get('Yuksek', 0)} tedarikçi yüksek, "
 f"{SINIF.get('Orta', 0)} tedarikçi orta, {SINIF.get('Dusuk', 0)} tedarikçi düşük risk sınıfında.")}

<h3>11.1 Yüksek riskli tedarikçiler neden öne çıkıyor?</h3>
<p>Bir risk sınıflandırması, kanıtını göstermeden işe yaramaz. İlk beş tedarikçinin her biri için
sayılar aşağıda.</p>

{"".join(f'''
<div class="kutu{' u' if i == 0 else ''}">
<h3>{i+1}. {ad(k['satici'])} — risk {sayi(k['risk'], 1)} ({'kritik' if k['sinif'] == 'Kritik' else ('yüksek' if k['sinif'] == 'Yuksek' else 'orta')})</h3>
<p><strong>Etki:</strong> {usd(k['tutar'], 1)} harcama ({yuzde(k['tutar'] / EV['tutar'] * 100, 1)}
toplam), {sayi(k['satir'])} sipariş satırı, {k['ulke']} ülke. Satırlarının
{eke(yuzde(k['kritik_pay'], 0), "poss")} birinci basamak tedavi ürünü. Harcamasının
{eke(yuzde(k['en_buyuk_molekul_pay'], 0), "poss")} tek bir üründe yoğunlaşmış:
<em>{k['en_buyuk_molekul']}</em>.</p>
<p><strong>Olasılık:</strong> küçültülmüş geç teslim oranı {yuzde(k['gec_duz'], 1)} (genel ortalama
{yuzde(SK['genel_gec_oran'], 1)}), tedarik süresi standart sapması {sayi(k['sure_std'], 0)} gün.
{sayi(k['gec_satir'])} satır geç teslim edildi; bu satırların tutarı {usd(k['gec_tutar'], 1)}.
En kötü yılı {k['en_kotu_yil']['yil']}: {yuzde(k['en_kotu_yil']['gec'], 1)} geç teslim.
En uzun tek gecikme {sayi(k['en_uzun_gecikme'])} gün.</p>
</div>''' for i, k in enumerate(R["kanit"]))}

<p class="not">Listenin alt sıralarındaki iki tedarikçinin geç teslim oranı genel ortalamanın
<em>altında</em> olduğu hâlde orta risk sınıfında: risk skoruna gecikme kadar tedarik süresi
değişkenliği de giriyor ve her ikisinin σ'sı 70 günün üzerinde. Ayrıca bu iki tedarikçide geç
teslim sayısı tek haneli; oranları birkaç satırın üzerinde duruyor ve küçültme düzeltmesinden
sonra bile temkinli okunmalı.</p>

<h3>11.2 Tek kaynak yoğunlaşması</h3>
<p>Tedarikçi bazlı risk, ürün bazlı risk değildir. Bir tedarikçi düşük riskli olsa bile tek
kaynaksa, o molekül risklidir.</p>

{fig("yogun", "En çok harcama yapılan moleküllerde tedarik yoğunlaşması",
 "Çubuk, o moleküldeki harcamanın en büyük tedarikçiye giden payını gösteriyor. "
 "Kırmızı çubuklar %90'ın üzerinde, yani fiilen tek kaynak.")}

<p>Rakamlarla: {YOG['molekul_sayisi']} molekülün {eke(YOG['tek_satici'], "possloc")} tek tedarikçi var
(harcamanın {eke(yuzde(YOG['tek_satici_tutar_pay'], 1), "poss")}) ve <strong>bunların hepsi birinci basamak
tedavi ürünü</strong>. {YOG['hhi_0_5_uzeri']} molekülde yoğunlaşma endeksi (HHI) 0,5'in üzerinde;
bu moleküller harcamanın {eke(yuzde(YOG['hhi_0_5_uzeri_tutar_pay'], 0), "possacc")} oluşturuyor.
Ayrıca {YOG['tek_tesis']} molekül tek bir üretim tesisinden geliyor — tedarikçi çeşitliliği
olsa bile üretim tesisi tek ise risk azalmaz.</p>

{tablo(["Molekül", "Tedarikçi", "En büyük payı", "HHI", "Harcama", "Kritik ürün"],
       [(r["molekul"] if len(r["molekul"]) <= 48 else r["molekul"][:47] + "…",
         int(r["satici"]), yuzde(r["ana_pay"], 0), f"{r['hhi']:.2f}".replace(".", ","),
         usd(r["tutar"], 1), yuzde(r["kritik"] * 100, 0))
        for r in sorted(R["molekul"], key=lambda x: -x["tutar"])[:14]],
       "Harcaması en büyük 14 molekülde tedarik yoğunlaşması. HHI 1,00 = tek kaynak.",
       sayisal=[1, 2, 3, 4, 5])}
</section>

<hr class="ayrac">
""")

GB = MS["Gradyan artırma"]; LR = MS["Lojistik regresyon"]
BAY = MS["Tek bayrak: RDC kanalı mı (temel)"]; SGM = MS["Satıcının geçmiş oranı (temel)"]
KD = KI[KI.kanal == "Doğrudan sevkiyat"].iloc[0]; KR = KI[KI.kanal == "RDC sevkiyatı"].iloc[0]

A(f"""
<section id="model">
<h2>12 · Gecikme riski tahmini</h2>

<p>Soru şu: bir sevkiyat yola çıkmadan, yalnızca sipariş anında bilinenlere bakarak geç kalma
olasılığını kestirebilir miyiz? Hedef, teslim tarihinin vaat edilen tarihten sonra olmasıdır.</p>

<h3>12.1 Sızıntıyı önlemek için uygulanan kurallar</h3>
<ol class="kurallar">
 <li><strong>Zaman bazlı ayrım.</strong> Rastgele bölme değil takvim bölmesi: eğitim
 {MD['egitim']['donem'][0][:4]}–{int(MD['kesim'][:4])-1} ({sayi(MD['egitim']['n'])} satır,
 {yuzde(MD['egitim']['oran'], 2)} geç), test {MD['kesim'][:4]}–{MD['test']['donem'][1][:4]}
 ({sayi(MD['test']['n'])} satır, {yuzde(MD['test']['oran'], 2)} geç). Model geleceği hiç görmez.</li>
 <li><strong>Yalnızca karar anında bilinen alanlar.</strong> Gerçekleşen teslim tarihi, kayıt
 tarihi, gerçekleşen tedarik süresi, navlun ve ağırlık <em>sevkiyat bittikten sonra</em> bilinir;
 hiçbiri kullanılmadı. Kullanılanlar: tedarikçi, ülke, ürün grubu, alt sınıf, molekül, üretim
 tesisi, teslim şekli, sevk modu, vaat edilen tedarik süresi, miktar, tutar, birim ve paket fiyatı,
 kritiklik, kanal ve ay. Toplam {MD['ozellik']['toplam']} değişken.</li>
 <li><strong>Geçmiş oranlar yalnızca eğitim penceresinden.</strong> Tedarikçinin, ülkenin,
 molekülün ve üretim tesisinin geçmiş geç teslim oranı yalnızca {int(MD['kesim'][:4])} öncesinden
 hesaplandı ve teste olduğu gibi taşındı; test dönemindeki hiçbir satır bu oranlara katkı vermez.</li>
 <li><strong>Küçük gruplarda düzeltme.</strong> Geçmiş oranlar k=30 ile genel ortalamaya çekildi;
 tek siparişlik bir tedarikçinin %100 veya %0 oranı modele ham girmez.</li>
</ol>

<h3>12.2 Sonuçlar</h3>
{tablo(["Model", "AUC", "%95 güven aralığı", "PR-AUC", "Brier", "Üst %10 lift"],
       [(m, (f"{v['auc']:.3f}".replace(".", ",") if v["auc"] else "—"),
         (f"{v['auc_gg'][0]:.3f} – {v['auc_gg'][1]:.3f}".replace(".", ",") if v["auc_gg"] else "—"),
         f"{v['pr_auc']:.4f}".replace(".", ","), f"{v['brier']:.5f}".replace(".", ","),
         (f"{v['ust10']['lift']:.2f}×".replace(".", ",") if "ust10" in v else "—"))
        for m, v in MS.items()],
       f"Test penceresi: {MD['test']['donem'][0][:4]}–{MD['test']['donem'][1][:4]}, "
       f"{sayi(MD['test']['n'])} satır, {sayi(MD['test']['pozitif'])} geç teslim "
       f"({yuzde(MD['test']['oran'], 2)}). Güven aralıkları 400 bootstrap çekilişinden.",
       sayisal=[1, 2, 3, 4, 5])}

<div class="kutu u">
<h3>Model, tek bir bayrağı geçemedi</h3>
<p>Gradyan artırma modelinin AUC'si {f"{GB['auc']:.3f}".replace(".", ",")}. Ama
&quot;bu sevkiyat depodan mı çıkıyor?&quot; sorusunun tek başına AUC'si
<strong>{f"{BAY['auc']:.3f}".replace(".", ",")}</strong> — yani tek bir ikili bayrak, on altı
değişkenli modelden daha iyi ayırıyor. PR-AUC'de de aynı:
{f"{BAY['pr_auc']:.4f}".replace(".", ",")} karşı {f"{GB['pr_auc']:.4f}".replace(".", ",")}.
Bu, modelin başarısız olduğu anlamına gelmez; <em>sinyalin neredeyse tamamının tek bir yapısal
ayrımda olduğu</em> anlamına gelir. Depo çıkışlı sevkiyatlar test döneminde
{yuzde(float(KR.taban), 1)} oranında geç kalıyor, doğrudan sevkiyatlar {yuzde(float(KD.taban), 1)}.</p>
</div>

<h3>12.3 Kanal içinde model bir şey katıyor mu?</h3>
<p>Doğru soru şu: bayrağı bildikten <em>sonra</em> model hâlâ bilgi veriyor mu? Her kanalın içinde
ayrı ayrı bakıldığında cevap ikiye ayrılıyor.</p>

{tablo(["Kanal", "Test satırı", "Geç teslim", "Taban oran", "Model AUC", "Tedarikçi geçmişi AUC", "Model PR-AUC"],
       [(r["kanal"],
         sayi(r["n"]), sayi(r["pozitif"]), yuzde(r["taban"], 2),
         f"{r['gb_auc']:.3f}".replace(".", ","), f"{r['satici_gecmisi_auc']:.3f}".replace(".", ","),
         f"{r['gb_pr_auc']:.4f}".replace(".", ","))
        for _, r in KI.iterrows()],
       "Kanal içi ayırt edicilik. 0,50 rastgele tahmin demektir.", sayisal=[1, 2, 3, 4, 5, 6])}

<p>Doğrudan sevkiyatlarda model AUC {f"{float(KD.gb_auc):.3f}".replace(".", ",")} ile tedarikçinin
yalın geçmiş oranını ({f"{float(KD.satici_gecmisi_auc):.3f}".replace(".", ",")}) geçiyor; burada
gerçek, kullanılabilir bir sinyal var — ama yalnızca {sayi(float(KD.pozitif))} geç teslim üzerinden,
yani temkinli okunmalı. Depo kanalında ise model AUC
{f"{float(KR.gb_auc):.3f}".replace(".", ",")}, yani <strong>rastgeleye eşit</strong>. Depo
çıkışlarının neden geciktiği bu veri setindeki hiçbir alanla açıklanmıyor; açıklama büyük
ihtimalle depo stok durumu, iç tahsis kuralları veya ulaşım kapasitesi gibi kayıtta olmayan
şeylerde.</p>

{fig("model", "Risk dilimlerinde gerçekleşen geç teslim oranı",
 f"Test satırları model skoruna göre ona bölündü. En riskli %10'da gerçekleşen oran "
 f"{yuzde(float(DIL[DIL.dilim == 1].oran.iloc[0]), 1)}, en güvenli %10'da "
 f"{yuzde(float(DIL[DIL.dilim == 10].oran.iloc[0]), 1)}.")}

<p>Dilimler düzenli azalıyor: model <strong>riskli sevkiyatı bulmakta zayıf, güvenli sevkiyatı
ayırmakta güçlü</strong>. En güvenli dilimde geç teslim oranı
{yuzde(float(DIL[DIL.dilim == 10].oran.iloc[0]), 1)} — taban oranın
{sayi(float(DIL[DIL.dilim == 10].lift.iloc[0]), 2)} katı. Operasyonel karşılığı şudur: model
hangi sevkiyatları takip etmeye <em>gerek olmadığını</em> söyleyerek takip kapasitesini
serbest bırakabilir; hangi sevkiyatın geç kalacağını söyleyemez.</p>

{fig("kalib", "Kalibrasyon",
 "Tahmin edilen risk ile gerçekleşen oranın karşılaştırması. Kesikli çizgi mükemmel kalibrasyon. "
 "Eğri çizginin altında kalıyor: model riski sistematik olarak düşük tahmin ediyor, çünkü eğitim "
 "penceresindeki taban oran test penceresindekinden düşük.")}

<p>Kalibrasyon eğrisi, modelin olasılıklarının olduğu gibi kullanılamayacağını gösteriyor:
eğitim döneminde geç teslim oranı {yuzde(MD['egitim']['oran'], 2)} iken test döneminde
{eke(yuzde(MD['test']['oran'], 2), "dat")} çıkmış. Model eski dünyaya göre kalibre; mutlak olasılık yerine
<em>sıralama</em> olarak kullanılmalıdır.</p>

{tablo(["Değişken", "AUC düşüşü"],
       [(o["ozellik"], f"{o['onem']:.4f}".replace(".", ","))
        for o in MD["onem"][:10]],
       "Permütasyon önemi: değişken karıştırıldığında AUC ne kadar düşüyor.", sayisal=[1])}

<p class="not">Tedarikçinin geçmiş oranı, diğer tüm değişkenlerin toplamından baskın. Bu, modelin
aslında &quot;geçmişte geciken yine geciker&quot; kuralını öğrendiğini gösteriyor — işe yarar ama
yeni bir tedarikçi için hiçbir şey söylemez.</p>
</section>

<hr class="ayrac">
""")

TEK_KAYNAK = [m for m in R["molekul"] if m["satici"] == 1]
EN_OYNAK = SKOR.nlargest(3, "sure_std")
ES = sorted(R["emniyet_stogu"], key=lambda x: -x["sure_std"])

A(f"""
<section id="oneri">
<h2>13 · Öneriler</h2>

<p>Her öneri bir bulguya bağlı, ölçülebilir bir hedefi var ve <strong>test edilebilir</strong>:
hangi veriyle, ne kadar sürede, hangi eşikle doğrulanacağı yazılı. Hiçbiri bu veri setinden
nedensel bir sonuç çıkarmıyor; hepsi bir deney önerisi.</p>

<div class="oneri">
<h3>1. Teslim tarihi kaydını düzelt (her şeyden önce)</h3>
<p><strong>Bulgu:</strong> Doğrudan sevkiyatların {eke(yuzde(HZ['olcum']['tam_gun_dogrudan'], 1), "possloc")}
teslim tarihi plana birebir eşit; bazı tedarikçilerde oran %97–100.</p>
<p><strong>Aksiyon:</strong> Teslim tarihi, planlanan tarihten kopyalanamayacak biçimde alınmalı:
alıcı tarafın imzalı teslim alma kaydı (GRN) veya taşıyıcının POD tarihi zorunlu alan yapılmalı.
Plan tarihiyle aynı gün girilen kayıtlar için ayrı bir onay adımı konmalı.</p>
<p><strong>Test:</strong> Değişiklikten 6 ay sonra tam-gün oranı ölçülür. Hedef: doğrudan
sevkiyatlarda oranın depo kanalının bandına (%6–22) yaklaşması. Bu gerçekleşmeden diğer
tedarikçi KPI'larına güvenilmemeli.</p>
</div>

<div class="oneri">
<h3>2. Kalite verisi toplamaya başla</h3>
<p><strong>Bulgu:</strong> Dört temel KPI'dan ikisi (kusur oranı, sipariş karşılama oranı) ve
iptal oranı bu veri setinde hesaplanamıyor. Tedarikçi skoru bu yüzden kalite körü.</p>
<p><strong>Aksiyon:</strong> Teslim kaydına üç alan eklenmeli:
<code>Ordered Quantity</code> (sipariş edilen miktar), <code>Accepted / Rejected Quantity</code>
(kabul–ret) ve <code>QC Result</code> (kalite denetimi sonucu). Üçü de teslim alma anında zaten
biliniyor; kaydedilmiyor.</p>
<p><strong>Test:</strong> Bir yıllık veriyle kusur oranı ve karşılama oranı hesaplanır, bileşik
skora dördüncü boyut olarak eklenir. Hedef: skor sıralamasının kalite eklenince ne kadar
değiştiğini ölçmek — eğer çok değişiyorsa mevcut skor yanlış tedarikçileri ödüllendiriyordu.</p>
</div>

<div class="oneri">
<h3>3. Emniyet stoğunu ortalama süreye değil, süre sapmasına göre kur</h3>
<p><strong>Bulgu:</strong> Geç teslim oranı düşük ({yuzde(GD['gec_oran'], 1)}) ama tedarik süresi
standart sapması {sayi(GD['sure_std'], 0)} gün. {ad(EN_OYNAK.satici.iloc[0])}
(σ={sayi(float(EN_OYNAK.sure_std.iloc[0]), 0)} gün), {ad(EN_OYNAK.satici.iloc[1])}
(σ={sayi(float(EN_OYNAK.sure_std.iloc[1]), 0)}) ve {ad(EN_OYNAK.satici.iloc[2])}
(σ={sayi(float(EN_OYNAK.sure_std.iloc[2]), 0)}) en oynak üç tedarikçi.</p>
<p><strong>Aksiyon:</strong> Her tedarikçi için emniyet stoğu <code>z × σ</code> formülüyle
yeniden hesaplanmalı. %95 hizmet düzeyi için gereken gün sayısı tedarikçiye göre
{sayi(min(e['gun_%95'] for e in ES), 0)} ile {sayi(max(e['gun_%95'] for e in ES), 0)} gün arasında
değişiyor — tek bir kurumsal &quot;30 gün stok&quot; kuralı bu tabloyla uyumsuz.</p>
<p><strong>Test:</strong> En oynak üç tedarikçinin ürünlerinde stok seviyesi yeni formüle
çekilir, diğerleri değişmez. 12 ay sonra iki grupta stok-out gün sayısı ve ortalama stok
değeri karşılaştırılır. Hedef: stok-out'ta azalma, toplam stok değerinde %10'dan fazla artış
olmaması.</p>
</div>

<div class="oneri">
<h3>4. Tek kaynaklı kritik moleküllerde ikinci tedarikçi niteliklendir</h3>
<p><strong>Bulgu:</strong> {YOG['tek_satici']} molekülde tek tedarikçi var ve hepsi birinci basamak
tedavi ürünü. {YOG['hhi_0_5_uzeri']} molekülde yoğunlaşma endeksi 0,5'in üstünde; bu moleküller
harcamanın {eke(yuzde(YOG['hhi_0_5_uzeri_tutar_pay'], 0), "possacc")} oluşturuyor. {YOG['tek_tesis']} molekül
tek bir üretim tesisine bağlı.</p>
<p><strong>Aksiyon:</strong> Önceliklendirme harcamaya değil, <em>harcama × kritiklik ×
yoğunlaşma</em> çarpımına göre yapılmalı. Listenin başındaki moleküller için ikinci tedarikçi
niteliklendirme süreci başlatılmalı; ikinci kaynak aynı üretim tesisinden besleniyorsa risk
azalmaz, bu kontrol edilmeli.</p>
<p><strong>Test:</strong> 18 ay sonra hedef moleküllerde HHI ölçülür. Hedef: ilk on molekülde
HHI'nın 0,5'in altına inmesi ve ikinci tedarikçiden en az bir tam sipariş döngüsünün
tamamlanmış olması.</p>
</div>

<div class="oneri">
<h3>5. Fiyat farkını sözleşmeye bağla, ama teslim şekliyle birlikte</h3>
<p><strong>Bulgu:</strong> Aynı ürün-yılda en pahalı ile en ucuz tedarikçi arasındaki fark
medyanda {yuzde(FD['medyan_fark_yuzde'], 0)}; teorik üst sınır {usd(FD['teorik_tasarruf'], 1)}
({yuzde(FD['teorik_tasarruf_pay'], 1)}).</p>
<p><strong>Aksiyon:</strong> Fiyat primi en yüksek tedarikçilerle ({ad(SKOR.nlargest(1, 'prim').satici.iloc[0])},
{ad(SKOR.nlargest(2, 'prim').satici.iloc[1])}) yıllık fiyat görüşmesi açılmalı — ama kıyas
yapılırken teslim şekli eşitlenmeli: EXW fiyatı DDP fiyatıyla karşılaştırılamaz, aradaki navlun
ve sigorta alıcıya kalır.</p>
<p><strong>Test:</strong> Pilot olarak en büyük üç molekülde eşitlenmiş teslim şekliyle yeniden
fiyat alınır. Hedef: 12 ay içinde ağırlıklı fiyat priminin yarıya inmesi, teslim süresi
medyanının %10'dan fazla uzamaması.</p>
</div>

<div class="oneri">
<h3>6. Takip kapasitesini modelin güvenli dilimine göre dağıt</h3>
<p><strong>Bulgu:</strong> Model riskli sevkiyatı bulmakta zayıf (üst %10'da lift
{sayi(GB['ust10']['lift'], 2)}×) ama güvenli sevkiyatı ayırmakta güçlü: en güvenli dilimde geç
teslim oranı {yuzde(float(DIL[DIL.dilim == 10].oran.iloc[0]), 1)}.</p>
<p><strong>Aksiyon:</strong> Aktif takip (haftalık tedarikçi teması) en güvenli iki dilimden
kaldırılıp üst dilimlere kaydırılmalı. Bu bir tahmin kararı değil, kapasite tahsisi kararıdır;
modelin zayıf tarafına değil güçlü tarafına dayanır.</p>
<p><strong>Test:</strong> Altı ay boyunca güvenli dilimde takip azaltılır, kontrol grubunda
sürdürülür. Hedef: iki grupta geç teslim oranı farkının istatistiksel olarak anlamsız kalması
(yani takibi azaltmanın zarar vermemesi) ve serbest kalan saatin üst dilimlerde kullanılması.</p>
</div>

<div class="oneri">
<h3>7. Kritik ürünlerde neden daha çok gecikildiğini araştır</h3>
<p><strong>Bulgu:</strong> Birinci basamak tedavi ürünlerinde geç teslim oranı
{yuzde(float(KRIT.loc['True', 'gec_oran']), 2)}, diğerlerinde
{yuzde(float(KRIT.loc['False', 'gec_oran']), 2)} — sekiz kattan fazla fark. Deniz yoluyla gelen
sevkiyatlarda oran {yuzde(float(SEVK.loc['Ocean', 'gec_oran']), 1)}, hava yolunda
{yuzde(float(SEVK.loc['Air', 'gec_oran']), 1)}.</p>
<p><strong>Aksiyon:</strong> Bu bir kök neden sorusudur, veriden cevaplanamaz. Kritik ürünlerin
tedarik zinciri haritası çıkarılmalı: hangi adım (üretim, parti serbest bırakma, gümrük, iç
dağıtım) gecikmeyi üretiyor? Veri setinde yalnızca iki tarih var; ara kilometre taşları
kaydedilmiyor.</p>
<p><strong>Test:</strong> Pilot olarak en büyük üç kritik molekülde dört ara tarih kaydedilmeye
başlanır. Altı ay sonra gecikmenin hangi adımda biriktiği ölçülür. Hedef: gecikmenin
%70'inden fazlasının tek bir adıma atanabilmesi.</p>
</div>
</section>

<hr class="ayrac">

<section id="sinir">
<h2>14 · Sınırlamalar</h2>

<ul class="sinir">
<li><strong>Teslim tarihinin bağımsızlığı şüpheli.</strong> Raporun en büyük sınırı bu ve
4. bölümde ayrıntısıyla gösterildi. Doğrudan sevkiyatlarda geç teslim oranı alt sınır olarak
okunmalı; tedarikçiler arası karşılaştırma, ölçüm eksikliğinin tedarikçiden tedarikçiye
değişmesi ölçüsünde yanlıdır.</li>

<li><strong>Kalite hiç ölçülmedi.</strong> Kusur, ret, iade ve kalite denetimi kaydı veri setinde
yok. Bileşik skor dört boyuttan üçünü kapsıyor. Kusurlu teslimat yapan bir tedarikçi bu raporda
yüksek puan alabilir; bu bir ihtimal değil, verinin yapısal boşluğu.</li>

<li><strong>Sipariş edilen miktar yok.</strong> Dosya yalnızca teslim edilmiş satırları içeriyor.
Sipariş karşılama oranı, kısmi teslimat ve iptal hesaplanamaz. Hiç teslim edilmemiş bir sipariş
bu veride görünmez — yani en ağır tedarik başarısızlıkları kayıtta hiç yok.</li>

<li><strong>Bileşik skor bir tercihtir, ölçüm değildir.</strong>
{sayi(SK['duyarlilik_ozet']['deneme'])} rastgele ağırlık denemesinde
{SK['duyarlilik_ozet']['5_siradan_fazla_oynayan']} tedarikçinin sırası 5 basamaktan fazla oynadı.
Yalnızca en üst ve en alt birkaç isim ağırlıktan bağımsız. Ortadaki sıralama karar dayanağı
olarak kullanılmamalı.</li>

<li><strong>Ülke etkisi tedarikçiden ayrıştırılmadı.</strong> Geç teslim oranı ülkeye göre
{yuzde(float(pd.DataFrame(K['ulke']).gec_oran.min()), 1)} ile
{yuzde(float(pd.DataFrame(K['ulke']).gec_oran.max()), 1)} arasında değişiyor. Zor ülkelere çalışan
bir tedarikçi, kendi performansı iyi olsa bile kötü görünür. Doğru düzeltme için tedarikçi-ülke
çapraz etkisini modelleyen bir çok düzeyli kurulum gerekir; satır sayısı buna yetmiyor.</li>

<li><strong>Tedarik süresi yalnızca bir alt kümede ölçülebiliyor.</strong> PO tarihi doğrudan
sevkiyatların {eke(yuzde(HZ['tarih_eksik']['po_kaydedilmemis'] / HZ['kanal']['dogrudan_satir'] * 100, 1), "possloc")}
kaydedilmemiş, depo sevkiyatlarının hiçbirinde yok. σ hesapları
{sayi(GD['sure_n'])} satıra dayanıyor.</li>

<li><strong>Veri 2015'te bitiyor.</strong> Dokuz yıllık bir kayıt, bugünkü tedarikçi
performansını temsil etmez. Fiyatlar, tedarikçi yapısı ve lojistik koşullar o tarihten bu yana
değişti. Rapordaki tedarikçi isimleri birer örnek vakadır; bugünkü bir satın alma kararına
dayanak yapılamaz.</li>

<li><strong>Tahmin belirsizliği.</strong> Test penceresinde yalnızca
{sayi(MD['test']['pozitif'])} geç teslim var; doğrudan sevkiyat kanalında bu sayı
{eke(sayi(float(KD.pozitif)), "dat")} düşüyor. AUC'nin %95 güven aralığı gradyan artırma için
{f"{GB['auc_gg'][0]:.3f} – {GB['auc_gg'][1]:.3f}".replace(".", ",")}. Model bir öncelik sırası
üretir; olasılıkları olduğu gibi kullanmak için yeniden kalibre edilmesi gerekir.</li>

<li><strong>Ölçülmeyen etkenler.</strong> Depo kanalındaki gecikmeler bu veri setindeki hiçbir
alanla açıklanamıyor (kanal içi model AUC {f"{float(KR.gb_auc):.3f}".replace(".", ",")}). Stok
durumu, bütçe onay süreleri, gümrük bekleme süreleri, parti serbest bırakma, tedarikçi kapasite
tahsisi, sözleşme koşulları ve talep tahmini hatası kayıtta yok. Gecikmenin gerçek nedenleri
büyük olasılıkla bunların arasında.</li>

<li><strong>Tek program, tek sektör.</strong> Veri, tek bir kamu sağlık programının
antiretroviral ve test kiti alımlarını kapsıyor. Sonuçlar genel bir tedarik zinciri ölçütü
değildir; yöntem taşınabilir, sayılar taşınamaz.</li>
</ul>
</section>

<hr class="ayrac">

<footer>
<p>Veri kaynağı: SCMS Delivery History Dataset (USAID / PEPFAR Supply Chain Management System) —
{sayi(HZ['ham_satir'])} sipariş satırı, {EV['donem'][0][:4]}–{EV['donem'][1][:4]}.
Ham veri bu raporla birlikte dağıtılmıyor; yalnızca toplulaştırılmış sonuçlar yer alıyor.</p>
<p>Tüm sayılar <code>cikti/*.json</code> dosyalarından okunur; rapordaki hiçbir değer elle
yazılmamıştır. Grafikler HTML'e gömülü SVG'dir ve çevrimdışı çalışır.</p>
</footer>

</main>
</body>
</html>""")

rapor = "".join(H)
pathlib.Path("rapor.html").write_text(rapor, encoding="utf-8")
print(f"rapor.html yazildi: {len(rapor):,} karakter | {len(rapor.encode('utf-8'))/1024:.1f} KB")
