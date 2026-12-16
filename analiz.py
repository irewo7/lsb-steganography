import hashlib

import numpy as np
from scipy.stats import chi2


PENCERELER = [10, 25, 50, 100]


def esitlenme_p(degerler):
    """Ki-kare çift testi. Yüksek değer: (2k, 2k+1) çiftleri eşitlenmiş görünüyor."""
    sayim = np.bincount(degerler, minlength=256).astype(float)
    cift_a = sayim[0::2]
    cift_b = sayim[1::2]
    beklenen = (cift_a + cift_b) / 2
    gecerli = beklenen >= 5  
    serbestlik = int(gecerli.sum()) - 1
    if serbestlik < 1:
        return float("nan")
    istatistik = np.sum((cift_a[gecerli] - beklenen[gecerli]) ** 2 / beklenen[gecerli])
    return float((1 - chi2.cdf(istatistik, serbestlik)) * 100)


def pencere_skorlari(img):
    """Her pencere için skor döndürür: {10: 12.3, 25: 99.8, ...}"""
    duz = img.flatten()  
    skorlar = {}
    for p in PENCERELER:
        parca = duz[:int(len(duz) * p / 100)]
        skorlar[p] = esitlenme_p(parca)
    return skorlar


def isaretli_pencereler(skorlar, esik, en_kucuk_pencere):
    """Eşiği aşan pencereleri döndürür (sadece en_kucuk_pencere ve büyükleri sayılır)."""
    sonuc = []
    for p, skor in skorlar.items():
        if p >= en_kucuk_pencere and not np.isnan(skor) and skor >= esik:
            sonuc.append(p)
    return sonuc


def cift_farklari(img, pencere):
    """Her (2k, 2k+1) çifti için |a-b| / (a+b). Gömülü bölgede sıfıra yaklaşır."""
    duz = img.flatten()
    parca = duz[:int(len(duz) * pencere / 100)]
    sayim = np.bincount(parca, minlength=256).astype(float)
    a = sayim[0::2]
    b = sayim[1::2]
    toplam = a + b
    gecerli = toplam >= 5
    oran = np.zeros_like(toplam)
    oran[gecerli] = np.abs(a[gecerli] - b[gecerli]) / toplam[gecerli]
    return oran, gecerli




def mesaj_kapasitesi(img):
    """Görüntünün taşıyabileceği en fazla mesaj boyutu (bayt)."""
    return max((img.size - 32) // 8, 0)


def mesaj_gom(img, mesaj):
    """Mesajı UTF-8 bitlerine çevirip piksel değerlerinin son bitine yazar.
    İlk 32 bit mesajın bayt uzunluğudur. Orijinal görüntüyü değiştirmez."""
    veri = mesaj.encode("utf-8")
    bitler = np.unpackbits(np.frombuffer(len(veri).to_bytes(4, "big") + veri, dtype=np.uint8))
    duz = img.flatten()
    if len(bitler) > len(duz):
        raise ValueError("Mesaj bu görüntü için çok uzun")
    duz[:len(bitler)] = (duz[:len(bitler)] & 0xFE) | bitler
    return duz.reshape(img.shape)


def mesaj_cikar(img):
    """mesaj_gom ile gömülmüş mesajı geri okur. Geçerli mesaj yoksa ValueError verir."""
    bitler = img.flatten() & 1
    if len(bitler) < 32:
        raise ValueError("Görüntüde geçerli bir mesaj bulunamadı")
    uzunluk = int.from_bytes(np.packbits(bitler[:32]).tobytes(), "big")
    if uzunluk == 0 or uzunluk * 8 > len(bitler) - 32:
        raise ValueError("Görüntüde geçerli bir mesaj bulunamadı")
    govde = bitler[32:32 + uzunluk * 8]
    try:
        return np.packbits(govde).tobytes().decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Görüntüde geçerli bir mesaj bulunamadı")


def rastgele_gom(img, oran_yuzde, tohum=42):
    """Görüntünün üstten başlayarak oran_yuzde kadarının son bitlerine rastgele bit yazar."""
    rng = np.random.default_rng(tohum)
    duz = img.flatten()
    n = int(len(duz) * oran_yuzde / 100)
    bitler = rng.integers(0, 2, size=n, dtype=np.uint8)
    duz[:n] = (duz[:n] & 0xFE) | bitler
    return duz.reshape(img.shape)


def psnr(a, b):
    mse = np.mean((a.astype(float) - b.astype(float)) ** 2)
    if mse == 0:
        return float("inf")
    return float(10 * np.log10(255.0 ** 2 / mse))



RESIM_IMZA = b"IMG1"
RESIM_BASLIK_BIT = 72


def anahtar_akisi(anahtar, uzunluk):
    """Anahtardan (metin) belirlenimci sahte rastgele bayt dizisi üretir (XOR karıştırma için).
    Bloklar halinde üretildiği için kısa akış, uzun akışın başıyla aynıdır."""
    tohum = int.from_bytes(hashlib.sha256(anahtar.encode("utf-8")).digest()[:8], "big")
    rng = np.random.default_rng(tohum)
    parcalar = []
    kalan = uzunluk
    while kalan > 0:
        parcalar.append(rng.integers(0, 256, size=4096, dtype=np.uint8))
        kalan -= 4096
    if not parcalar:
        return np.zeros(0, dtype=np.uint8)
    return np.concatenate(parcalar)[:uzunluk]


def resim_kapasitesi_piksel(img, kanal):
    """Taşıyıcı görüntüye en fazla kaç piksellik gizli resim sığar (kanal: 1 gri, 3 renkli)."""
    return max(((img.size - RESIM_BASLIK_BIT) // 8) // kanal, 0)


def resim_hazirla(gizli, kapasite_piksel, kanal):
    """Gizli resmi gerekirse gri tonlamaya çevirir ve kapasiteye sığacak şekilde küçültür."""
    import cv2
    if kapasite_piksel < 1:
        raise ValueError("Taşıyıcı görüntü gizli resim için çok küçük")
    if kanal == 1 and gizli.ndim == 3:
        gizli = cv2.cvtColor(gizli, cv2.COLOR_BGR2GRAY)
    h, w = gizli.shape[:2]
    if w * h > kapasite_piksel:
        olcek = (kapasite_piksel / (w * h)) ** 0.5
        yw = max(1, int(w * olcek))
        yh = max(1, int(h * olcek))
        while yw * yh > kapasite_piksel and (yw > 1 or yh > 1):
            if yw >= yh and yw > 1:
                yw -= 1
            else:
                yh -= 1
        gizli = cv2.resize(gizli, (yw, yh), interpolation=cv2.INTER_AREA)
    h, w = gizli.shape[:2]
    if w > 65535 or h > 65535:
        raise ValueError("Gizli resim çok büyük")
    return np.ascontiguousarray(gizli)


def resim_gom(img, gizli, anahtar=None):
    """Hazırlanmış gizli resmi (gri HxW ya da renkli HxWx3, uint8) taşıyıcının son bitlerine yazar.
    anahtar verilirse veri önce XOR ile karıştırılır (bitler dengeli hale gelir)."""
    h, w = gizli.shape[:2]
    kanal = 1 if gizli.ndim == 2 else 3
    yuk = RESIM_IMZA + w.to_bytes(2, "big") + h.to_bytes(2, "big") + bytes([kanal]) + gizli.tobytes()
    bayt = np.frombuffer(yuk, dtype=np.uint8)
    if anahtar:
        bayt = bayt ^ anahtar_akisi(anahtar, len(bayt))
    bitler = np.unpackbits(bayt)
    duz = img.flatten()
    if len(bitler) > len(duz):
        raise ValueError("Gizli resim bu görüntüye sığmıyor")
    duz[:len(bitler)] = (duz[:len(bitler)] & 0xFE) | bitler
    return duz.reshape(img.shape), len(bitler)


def resim_cikar(img, anahtar=None):
    """resim_gom ile gömülmüş resmi geri oluşturur. Geçerli resim yoksa ValueError verir."""
    bitler = img.flatten() & 1
    if len(bitler) < RESIM_BASLIK_BIT:
        raise ValueError("Görüntüde geçerli bir gizli resim bulunamadı")
    baslik_bayt = np.packbits(bitler[:RESIM_BASLIK_BIT])
    if anahtar:
        baslik_bayt = baslik_bayt ^ anahtar_akisi(anahtar, len(baslik_bayt))
    baslik = baslik_bayt.tobytes()
    if baslik[:4] != RESIM_IMZA:
        raise ValueError("Görüntüde geçerli bir gizli resim bulunamadı")
    w = int.from_bytes(baslik[4:6], "big")
    h = int.from_bytes(baslik[6:8], "big")
    kanal = baslik[8]
    if w < 1 or h < 1 or kanal not in (1, 3):
        raise ValueError("Görüntüde geçerli bir gizli resim bulunamadı")
    gerekli = RESIM_BASLIK_BIT + w * h * kanal * 8
    if gerekli > len(bitler):
        raise ValueError("Görüntüde geçerli bir gizli resim bulunamadı")
    veri_bayt = np.packbits(bitler[RESIM_BASLIK_BIT:gerekli])
    if anahtar:
        baslik_uzunlugu = RESIM_BASLIK_BIT // 8
        veri_bayt = veri_bayt ^ anahtar_akisi(anahtar, baslik_uzunlugu + len(veri_bayt))[baslik_uzunlugu:]
    dizi = np.frombuffer(veri_bayt.tobytes(), dtype=np.uint8)
    if kanal == 1:
        return dizi.reshape(h, w).copy()
    return dizi.reshape(h, w, 3).copy()
