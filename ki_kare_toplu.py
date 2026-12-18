import os
import csv
import cv2
import numpy as np
from scipy.stats import chi2

from analiz import (
    YONTEMLER, TAHMIN_EN_YUKSEK_ESIK, analiz_goruntusu,
    en_yuksek_tahminler, etkin_oran_esigi, oran_tahminleri,
)


ESIK = 99.0
PENCERELER = [10, 25, 50, 100]
SURUMLER = [  
    ("Temiz", "temiz", 0),
    ("%10 gömülü", "gomulu_10", 10),
    ("%25 gömülü", "gomulu_25", 25),
    ("%50 gömülü", "gomulu_50", 50),
    ("%100 gömülü", "gomulu_100", 100),
]


def esitlenme_p(degerler):
    sayim = np.bincount(degerler, minlength=256).astype(float)
    cift_a = sayim[0::2]
    cift_b = sayim[1::2]
    beklenen = (cift_a + cift_b) / 2
    gecerli = beklenen >= 5
    serbestlik = gecerli.sum() - 1
    if serbestlik < 1:
        return float("nan")
    istatistik = np.sum((cift_a[gecerli] - beklenen[gecerli]) ** 2 / beklenen[gecerli])
    return (1 - chi2.cdf(istatistik, serbestlik)) * 100


dosyalar = sorted(f for f in os.listdir("temiz") if f.lower().endswith(".png"))
sonuclar = {} 
satirlar = []  

for dosya in dosyalar:
    for ad, klasor, oran in SURUMLER:
        img = cv2.imread(os.path.join(klasor, dosya))
        if img is None:
            print("Okunamadı:", klasor + "/" + dosya)
            continue
        duz = img.flatten()
        for pencere in PENCERELER:
            parca = duz[:int(len(duz) * pencere / 100)]
            p = esitlenme_p(parca)
            sonuclar.setdefault((ad, pencere), []).append((dosya, p))
            satirlar.append([dosya, ad, pencere, round(p, 2)])

print("Görüntü sayısı:", len(dosyalar), "| Eşik: p >= %" + str(ESIK))
print("Hücre: kaç görüntüde 'gömülü olabilir' denildi. * = bu pencere gömülü bölgenin içinde (yüksek olmasını bekleriz)")
print("Temiz satırındaki sayılar yanlış alarmdır (düşük olmasını bekleriz)")
print()
print("{:<14}".format("") + "".join("{:>11}".format("ilk %" + str(p)) for p in PENCERELER))

for ad, klasor, oran in SURUMLER:
    satir = "{:<14}".format(ad)
    for pencere in PENCERELER:
        liste = sonuclar.get((ad, pencere), [])
        isaretli = sum(1 for _, p in liste if p >= ESIK)  
        hucre = str(isaretli) + "/" + str(len(liste))
        if oran > 0 and pencere <= oran:
            hucre += "*"
        satir += "{:>11}".format(hucre)
    print(satir)

print()
for pencere in PENCERELER:
    yanlis = [d for d, p in sonuclar.get(("Temiz", pencere), []) if p >= ESIK]
    print("Yanlış alarm veren temiz görüntüler (ilk %" + str(pencere) + "):", yanlis if yanlis else "yok")

with open("ki_kare_sonuclar.csv", "w", newline="", encoding="utf-8") as f:
    yazar = csv.writer(f)
    yazar.writerow(["dosya", "surum", "pencere_yuzde", "p_degeri"])
    yazar.writerows(satirlar)
print()
print("Ayrıntılı sonuçlar ki_kare_sonuclar.csv dosyasına kaydedildi.")



ORAN_ESIKLERI = [5, 7, 10, 12, 15, 20]   
REFERANS_ESIK = 7                       


def tahminleri_oku(yol):
    try:
        with open(yol, "rb") as f:
            veri = f.read()
    except OSError:
        return None, None
    okunan = analiz_goruntusu(veri)
    if okunan is None:
        return None, None
    ham = okunan[0]
    return ham, oran_tahminleri(ham)


def kanal_en_buyuk(tahminler, yontem):
    degerler = [t[yontem] for t in tahminler if not np.isnan(t[yontem])]
    return max(degerler) if degerler else float("nan")


def kanal_ortancasi(tahminler, yontem):
    degerler = [t[yontem] for t in tahminler if not np.isnan(t[yontem])]
    return float(np.median(degerler)) if degerler else float("nan")


def kural_mevcut(tahminler, esik):
    
    en_yuksek = en_yuksek_tahminler(tahminler)
    return sum(1 for y, _ in YONTEMLER if en_yuksek[y] > esik) >= 2


def kural_kanal_oyu(tahminler, esik):
    isaretli = sum(1 for t in tahminler if sum(1 for y, _ in YONTEMLER if t[y] > esik) >= 2)
    return isaretli >= min(2, len(tahminler))


def kural_ortanca(tahminler, esik):
    return sum(1 for y, _ in YONTEMLER if kanal_ortancasi(tahminler, y) > esik) >= 2


KURALLAR = [
    ("Mevcut", "her yöntemin kanallar arası en büyüğü, en az 2 yöntem", kural_mevcut),
    ("Kanal oyu", "kanalda en az 2 yöntem, en az 2 kanal", kural_kanal_oyu),
    ("Ortanca", "her yöntemin kanal ortancası, en az 2 yöntem", kural_ortanca),
]

sayac = {}          
alarmlar = {}       
dagilim = {}       
tahmin_satirlari = []

for dosya in dosyalar:
    for ad, klasor, oran in SURUMLER:
        ham, tahminler = tahminleri_oku(os.path.join(klasor, dosya))
        if ham is None:
            continue
        yukseklik, genislik = ham.shape[:2]
        for t in tahminler:
            tahmin_satirlari.append(
                [dosya, ad, genislik, yukseklik, t["kanal"]] + [round(t[y] * 100, 2) for y, _ in YONTEMLER]
            )
        for y, _ in YONTEMLER:
            dagilim.setdefault((ad, y, "en_buyuk"), []).append(kanal_en_buyuk(tahminler, y))
            dagilim.setdefault((ad, y, "ortanca"), []).append(kanal_ortancasi(tahminler, y))
        for esik_yuzde in ORAN_ESIKLERI:
            etkin = etkin_oran_esigi(ham, esik_yuzde / 100)
            guvenilir = etkin < TAHMIN_EN_YUKSEK_ESIK
            for kural_adi, _, kural in KURALLAR:
                isaretli = guvenilir and kural(tahminler, etkin)
                hucre = sayac.setdefault((kural_adi, ad, esik_yuzde), [0, 0])
                hucre[0] += int(isaretli)
                hucre[1] += 1
                if isaretli and ad == "Temiz" and esik_yuzde == REFERANS_ESIK:
                    alarmlar.setdefault(kural_adi, []).append(dosya)

print()
print("=" * 72)
print("SPA / RS / WS oran kuralı (ki-kare hariç)")
print("Hücre: kaç görüntüde 'şüpheli' denildi. Temiz satırı yanlış alarmdır (düşük olmalı),")
print("gömülü satırlar yakalamadır (yüksek olmalı). Sütun başlığı: oran eşiği.")
for kural_adi, aciklama, _ in KURALLAR:
    print()
    print(kural_adi + " (" + aciklama + ")")
    print("{:<14}".format("") + "".join("{:>9}".format("%" + str(e)) for e in ORAN_ESIKLERI))
    for ad, klasor, oran in SURUMLER:
        satir = "{:<14}".format(ad)
        for e in ORAN_ESIKLERI:
            isaretli, toplam = sayac.get((kural_adi, ad, e), [0, 0])
            satir += "{:>9}".format(str(isaretli) + "/" + str(toplam))
        print(satir)

print()
for kural_adi, _, _ in KURALLAR:
    yanlis = alarmlar.get(kural_adi, [])
    print("Yanlış alarm veren temiz görüntüler (%" + str(REFERANS_ESIK) + ", " + kural_adi + "):", yanlis if yanlis else "yok")


def ozet(degerler):
    gecerli = [d for d in degerler if not np.isnan(d)]
    if not gecerli:
        return "-"
    return format(np.median(gecerli) * 100, ".1f") + " / " + format(np.percentile(gecerli, 90) * 100, ".1f")


for tur, tur_adi in (("en_buyuk", "kanalların en büyüğü"), ("ortanca", "kanal ortancası")):
    print()
    print("Tahmin (%), " + tur_adi + ": görüntüler üzerinde ortanca / 90. yüzdelik")
    print("{:<14}".format("") + "".join("{:>14}".format(y) for y, _ in YONTEMLER))
    for ad, klasor, oran in SURUMLER:
        satir = "{:<14}".format(ad)
        for y, _ in YONTEMLER:
            satir += "{:>14}".format(ozet(dagilim.get((ad, y, tur), [])))
        print(satir)

with open("oran_tahminleri.csv", "w", newline="", encoding="utf-8") as f:
    yazar = csv.writer(f)
    yazar.writerow(["dosya", "surum", "genislik", "yukseklik", "kanal"] + [y + "_yuzde" for y, _ in YONTEMLER])
    yazar.writerows(tahmin_satirlari)
print()
print("Kanal bazlı tahminler oran_tahminleri.csv dosyasına kaydedildi.")
