import os
import cv2
import numpy as np

TEMIZ_KLASOR = "temiz"
ORANLAR = [10, 25, 50, 100]  # doluluk yüzdeleri
TOHUM = 42  # aynı sonucu tekrar üretebilmek için sabit sayı

rng = np.random.default_rng(TOHUM)


def rastgele_gom(img, oran_yuzde):
    duz = img.flatten()
    bit_sayisi = int(len(duz) * oran_yuzde / 100)
    bitler = rng.integers(0, 2, size=bit_sayisi, dtype=np.uint8)
    duz[:bit_sayisi] = (duz[:bit_sayisi] & 0xFE) | bitler
    return duz.reshape(img.shape), bitler


toplam = 0
for oran in ORANLAR:
    os.makedirs("gomulu_" + str(oran), exist_ok=True)

for dosya in sorted(os.listdir(TEMIZ_KLASOR)):
    if not dosya.lower().endswith(".png"):
        continue

    img = cv2.imread(os.path.join(TEMIZ_KLASOR, dosya))
    if img is None:
        print("Okunamadı:", dosya)
        continue

    for oran in ORANLAR:
        gomulu, bitler = rastgele_gom(img, oran)
        yol = os.path.join("gomulu_" + str(oran), dosya)
        cv2.imwrite(yol, gomulu)

        # kontrol: kaydedilen dosyadan bitleri geri okuyup karşılaştır
        geri = cv2.imread(yol).flatten()[:len(bitler)] & 1
        if not np.array_equal(geri, bitler):
            print("UYARI: bitler tutmadı ->", yol)
        toplam += 1

    print(dosya, "tamam")

print("Toplam", toplam, "gömülü görüntü üretildi.")