import os
import csv
import cv2
import numpy as np
from scipy.stats import chi2

# Karar eşiği: p değeri (%) bu sayıya eşit ya da büyükse "çiftler eşitlenmiş, gömülü olabilir" deriz
ESIK = 99.0
PENCERELER = [10, 25, 50, 100]  # görüntünün ilk yüzde kaçına bakılacak
SURUMLER = [  # (ad, klasör, gömme oranı)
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
sonuclar = {}  # (surum adı, pencere) -> [(dosya, p), ...]
satirlar = []  # csv için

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
        isaretli = sum(1 for _, p in liste if p >= ESIK)  # nan sayılmaz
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