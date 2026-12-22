import hashlib
import re
 
import cv2
import numpy as np
from scipy.stats import chi2
 
 
PENCERELER = [10, 25, 50, 100]


KI_KARE_EN_AZ_DEGER = 50000
TAHMIN_GURULTU_K = 25.0
TAHMIN_EN_YUKSEK_ESIK = 0.5


def etkin_oran_esigi(img, oran_esigi):
    piksel = img.shape[0] * img.shape[1]
    return max(oran_esigi, TAHMIN_GURULTU_K / piksel ** 0.5)
 
 
def esitlenme_p(degerler):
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
    duz = img.flatten()
    skorlar = {}
    for p in PENCERELER:
        parca = duz[:int(len(duz) * p / 100)]
        skorlar[p] = esitlenme_p(parca) if len(parca) >= KI_KARE_EN_AZ_DEGER else float("nan")
    return skorlar
 
 
def isaretli_pencereler(skorlar, esik, en_kucuk_pencere):
    sonuc = []
    for p, skor in skorlar.items():
        if p >= en_kucuk_pencere and not np.isnan(skor) and skor >= esik:
            sonuc.append(p)
    return sonuc
 
 
def cift_farklari(img, pencere):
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
    return max((img.size - 32) // 8, 0)
 
 
def mesaj_gom(img, mesaj):
    veri = mesaj.encode("utf-8")
    bitler = np.unpackbits(np.frombuffer(len(veri).to_bytes(4, "big") + veri, dtype=np.uint8))
    duz = img.flatten()
    if len(bitler) > len(duz):
        raise ValueError("Mesaj bu görüntü için çok uzun")
    duz[:len(bitler)] = (duz[:len(bitler)] & 0xFE) | bitler
    return duz.reshape(img.shape)
 
 
def mesaj_cikar(img):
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
    return max(((img.size - RESIM_BASLIK_BIT) // 8) // kanal, 0)
 
 
def resim_hazirla(gizli, kapasite_piksel, kanal):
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
 
 
def analiz_goruntusu(bayt):
    ham = cv2.imdecode(np.frombuffer(bayt, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if ham is None:
        return None
    derinlik = ham.dtype.itemsize * 8
    if derinlik != 8:
        ham = (ham & 0xFF).astype(np.uint8)
    alfa = None
    if ham.ndim == 3 and ham.shape[2] in (2, 4):
        alfa = ham[:, :, -1]
        ham = ham[:, :, :-1]
    if ham.ndim == 3 and ham.shape[2] == 1:
        ham = ham[:, :, 0]
    if (ham.ndim == 3 and np.array_equal(ham[:, :, 0], ham[:, :, 1])
            and np.array_equal(ham[:, :, 1], ham[:, :, 2])):
        ham = ham[:, :, 0]
    return ham, alfa, derinlik
 
 
def kanallar(img):
    if img.ndim == 2:
        return [("Gri", img)]
    return [(ad, img[:, :, i]) for i, ad in enumerate(["Mavi", "Yeşil", "Kırmızı"])]
 
 
def dosya_kontrolu(bayt, alfa=None, bit_derinligi=8):
    supheli, bilgi = [], []
    piksel_testi = True
 
    if bayt[:8] == b"\x89PNG\r\n\x1a\n":
        konum, son = 8, None
        while konum + 8 <= len(bayt):
            uzunluk = int.from_bytes(bayt[konum:konum + 4], "big")
            tur = bayt[konum + 4:konum + 8]
            veri = bayt[konum + 8:konum + 8 + uzunluk]
            if tur == b"IHDR" and len(veri) >= 10 and veri[9] == 3:
                bilgi.append("Paletli PNG: palet indekslerine gizlenen veriyi bu testler göremez.")
            if tur in (b"tEXt", b"zTXt", b"iTXt"):
                metin = veri[:120].replace(b"\0", b": ").decode("utf-8", "replace")
                bilgi.append("PNG metin alanı (elle incele): " + metin)
            konum += 12 + uzunluk
            if tur == b"IEND":
                son = konum
                break
        if son is not None and len(bayt) > son:
            supheli.append("Dosya sonuna eklenmiş " + str(len(bayt) - son) + " bayt var (IEND işaretinden sonra).")
    elif bayt[:2] == b"BM" and len(bayt) >= 6:
        boyut = int.from_bytes(bayt[2:6], "little")
        if 0 < boyut < len(bayt) and bayt[boyut:].strip(b"\0"):
            supheli.append("Dosya sonuna eklenmiş " + str(len(bayt) - boyut) + " bayt var (BMP başlığındaki boyuttan sonra).")
    elif bayt[:4] == b"RIFF" and bayt[8:12] == b"WEBP" and b"VP8L" not in bayt:
        piksel_testi = False
        bilgi.append("Kayıplı WEBP dosyası. Piksel LSB testleri kayıplı sıkıştırmada geçerli değildir.")
    elif bayt[:3] == b"\xff\xd8\xff":
        piksel_testi = False
        bilgi.append("Dosyanın içeriği aslında JPEG. Piksel LSB testleri JPEG için geçerli değildir.")
 
    if alfa is not None:
        if set(np.unique(alfa).tolist()) == {254, 255}:
            supheli.append("Alfa kanalı yalnızca 254 ve 255 içeriyor: alfa LSB'sine veri yazılmış olabilir.")
        else:
            bilgi.append("Alfa (saydamlık) kanalı var; piksel testleri bu kanalı incelemez.")
    if bit_derinligi != 8:
        bilgi.append(str(bit_derinligi) + " bit görüntü: alt bayt inceleniyor; bu durumda sonuçlar doğrulanmadı.")
    return supheli, bilgi, piksel_testi
 
 
def ek_ki_kare(img, esik, en_kucuk_pencere):
    satir = img.ravel()
    sutun = img.swapaxes(0, 1).ravel()
    taramalar = [
        ("tüm kanallar, satır sırası, sondan", satir[::-1]),
        ("tüm kanallar, sütun sırası, baştan", sutun),
        ("tüm kanallar, sütun sırası, sondan", sutun[::-1]),
    ]
    if img.ndim == 3:
        taramalar += [(ad + " kanalı, satır sırası, baştan", k.ravel()) for ad, k in kanallar(img)]
 
    bulgular = []
    for ad, duz in taramalar:
        for p in PENCERELER:
            if p < en_kucuk_pencere or int(len(duz) * p / 100) < KI_KARE_EN_AZ_DEGER:
                continue
            skor = esitlenme_p(duz[:int(len(duz) * p / 100)])
            if not np.isnan(skor) and skor >= esik:
                bulgular.append((ad, p, skor))
                break
    return bulgular
 
 
def _kok(a, b, c, mutlak_en_kucuk=False):
    if abs(a) < 1e-12:
        return -c / b if b else 0.0
    delta = b * b - 4 * a * c
    if delta < 0:
        return -b / (2 * a)
    kokler = [(-b + delta ** 0.5) / (2 * a), (-b - delta ** 0.5) / (2 * a)]
    return min(kokler, key=abs) if mutlak_en_kucuk else min(kokler)
 
 
def ornek_cifti_analizi(k):
    u = k[:, :-1].astype(np.int16).ravel()
    v = k[:, 1:].astype(np.int16).ravel()
    cift = (v & 1) == 0
    x = np.sum((cift & (u < v)) | (~cift & (u > v)))
    y = np.sum((cift & (u > v)) | (~cift & (u < v)))
    z = np.sum(u == v)
    w = np.sum(((u >> 1) == (v >> 1)) & (u != v))
    return float(_kok((w + z) / 2.0, 2.0 * x - u.size, float(y) - x))
 
 
def rs_analizi(k):
    genislik = k.shape[1] // 4 * 4
    gruplar = k[:, :genislik].astype(np.int16).reshape(-1, 4)
    maske = np.array([False, True, True, False])
 
    def puruzluluk(g):
        return np.abs(np.diff(g, axis=1)).sum(axis=1)
 
    def duzenli_eksi_tekil(g, negatif):
        h = g.copy()
        secili = g[:, maske]
        h[:, maske] = ((secili + 1) ^ 1) - 1 if negatif else secili ^ 1
        once, sonra = puruzluluk(g), puruzluluk(h)
        return np.mean(sonra > once) - np.mean(sonra < once)
 
    d0 = duzenli_eksi_tekil(gruplar, False)
    d1 = duzenli_eksi_tekil(gruplar ^ 1, False)
    m0 = duzenli_eksi_tekil(gruplar, True)
    m1 = duzenli_eksi_tekil(gruplar ^ 1, True)
    z = _kok(2 * (d1 + d0), m0 - m1 - d1 - 3 * d0, d0 - m0, mutlak_en_kucuk=True)
    return 1.0 if abs(z - 0.5) < 1e-12 else float(z / (z - 0.5))
 
 
def agirlikli_stego(k):
    s = k.astype(np.float64)
    filtre = np.array([[-1, 2, -1], [2, 0, 2], [-1, 2, -1]], dtype=np.float64) / 4
    ortu_tahmini = cv2.filter2D(s, -1, filtre)
    komsu = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.float64) / 8
    ortalama = cv2.filter2D(s, -1, komsu)
    varyans = cv2.filter2D(s * s, -1, komsu) - ortalama * ortalama
    agirlik = 1 / (5 + varyans)
    fark = s - (k ^ 1)
    ic = (slice(1, -1), slice(1, -1))
    return float(2 * np.sum((agirlik * fark * (s - ortu_tahmini))[ic]) / np.sum(agirlik[ic]))
 
 
YONTEMLER = [("SPA", ornek_cifti_analizi), ("RS", rs_analizi), ("WS", agirlikli_stego)]
 
 
def oran_tahminleri(img):
    sonuc = []
    for ad, k in kanallar(img):
        yeterli = min(k.shape) >= 8 and np.unique(k).size >= 8
        satir = {"kanal": ad}
        for yontem, fn in YONTEMLER:
            satir[yontem] = float(np.clip(fn(k), 0, 1)) if yeterli else float("nan")
        sonuc.append(satir)
    return sonuc
 
 
def en_yuksek_tahminler(tahminler):
    sonuc = {}
    for yontem, _ in YONTEMLER:
        degerler = [t[yontem] for t in tahminler if not np.isnan(t[yontem])]
        sonuc[yontem] = max(degerler) if degerler else float("nan")
    return sonuc


def ortanca_tahminler(tahminler):
    sonuc = {}
    for yontem, _ in YONTEMLER:
        degerler = [t[yontem] for t in tahminler if not np.isnan(t[yontem])]
        sonuc[yontem] = float(np.median(degerler)) if degerler else float("nan")
    return sonuc
 
 
def genel_karar(img, esik, en_kucuk_pencere, oran_esigi, dosya_supheli=(), piksel_testi=True):
    nedenler = list(dosya_supheli)
    skorlar, tahminler, ek_taramalar, uyarilar = {}, [], [], []
    esik_oran = etkin_oran_esigi(img, oran_esigi)
    guvenilir = esik_oran < TAHMIN_EN_YUKSEK_ESIK
    if piksel_testi:
        skorlar = pencere_skorlari(img)
        isaretli = isaretli_pencereler(skorlar, esik, en_kucuk_pencere)
        if isaretli:
            nedenler.append("Ki-kare (tüm kanallar, baştan): " + ", ".join("ilk %" + str(p) for p in isaretli))
        ek_taramalar = [ad + ": ilk %" + str(p) for ad, p, _ in ek_ki_kare(img, esik, en_kucuk_pencere)]
        tahminler = oran_tahminleri(img)
        ortanca = ortanca_tahminler(tahminler)
        az_pencere = [p for p in PENCERELER if p >= en_kucuk_pencere and int(img.size * p / 100) < KI_KARE_EN_AZ_DEGER]
        if az_pencere:
            uyarilar.append(
                "Ki-kare: en az " + str(KI_KARE_EN_AZ_DEGER) + " değer içermeyen pencereler karara katılmadı ("
                + ", ".join("ilk %" + str(p) for p in az_pencere) + ")."
            )
        if not guvenilir:
            uyarilar.append(
                "Görüntü çok küçük (" + str(img.shape[1]) + " x " + str(img.shape[0]) + "): SPA, RS ve WS tahminleri "
                "bu boyutta gürültüden ayırt edilemiyor, karara katılmadı."
            )
            asan = []
        else:
            if esik_oran > oran_esigi:
                uyarilar.append(
                    "Görüntü küçük (" + str(img.shape[1]) + " x " + str(img.shape[0]) + "): tahmin gürültüsü büyük olduğu için "
                    "oran eşiği %" + format(oran_esigi * 100, ".1f") + " yerine %" + format(esik_oran * 100, ".1f") + " alındı."
                )
            asan = [y for y, v in ortanca.items() if v > esik_oran]
        if len(asan) >= 2:
            nedenler.append(
                "Gömme oranı tahmini eşiği aşıyor (kanal ortancası): "
                + ", ".join(y + " %" + format(ortanca[y] * 100, ".0f") for y in asan)
            )
 
    hesap_var = any(not np.isnan(s) for p, s in skorlar.items() if p >= en_kucuk_pencere) or (guvenilir and any(
        not np.isnan(t[y]) for t in tahminler for y, _ in YONTEMLER
    ))
    durum = "supheli" if nedenler else ("kanit_yok" if hesap_var else "hesaplanamadi")
    return {"durum": durum, "nedenler": nedenler, "skorlar": skorlar, "tahminler": tahminler,
            "ek_taramalar": ek_taramalar, "uyarilar": uyarilar, "etkin_oran_esigi": esik_oran}
 


def blok_haritasi(img, blok):
    h, w = img.shape[:2]
    satir, sutun = h // blok, w // blok
    if satir < 2 or sutun < 2:
        return None
    filtre = np.array([[-1, 2, -1], [2, 0, 2], [-1, 2, -1]], dtype=np.float64) / 4
    komsu = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.float64) / 8
    ust, yan = satir * blok, sutun * blok
    toplam = np.zeros((satir, sutun))
    kanal_sayisi = 0
    for _, k in kanallar(img):
        s = k.astype(np.float64)
        ortu_tahmini = cv2.filter2D(s, -1, filtre)
        ortalama = cv2.filter2D(s, -1, komsu)
        varyans = cv2.filter2D(s * s, -1, komsu) - ortalama * ortalama
        agirlik = 1 / (5 + varyans)
        pay = agirlik * (s - (k ^ 1)) * (s - ortu_tahmini)
        for dizi in (agirlik, pay):
            dizi[[0, -1], :] = 0
            dizi[:, [0, -1]] = 0
        pay_blok = pay[:ust, :yan].reshape(satir, blok, sutun, blok).sum(axis=(1, 3))
        agirlik_blok = agirlik[:ust, :yan].reshape(satir, blok, sutun, blok).sum(axis=(1, 3))
        toplam += 2 * pay_blok / agirlik_blok
        kanal_sayisi += 1
    return np.clip(toplam / kanal_sayisi, 0, 1)


def bolge_gorselleri(goruntu, harita, blok, oran_esigi):
    h, w = goruntu.shape[:2]
    satir, sutun = harita.shape
    gri = np.uint8(np.round(harita * 255))

    def tam_boyut(kucuk):
        buyuk = cv2.resize(kucuk, (sutun * blok, satir * blok), interpolation=cv2.INTER_NEAREST)
        return cv2.copyMakeBorder(buyuk, 0, h - satir * blok, 0, w - sutun * blok, cv2.BORDER_REPLICATE)

    renkli = cv2.applyColorMap(tam_boyut(gri), cv2.COLORMAP_JET)
    bindirme = cv2.addWeighted(goruntu, 0.5, renkli, 0.5, 0)

    otsu, _ = cv2.threshold(gri, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    _, maske = cv2.threshold(gri, max(otsu, oran_esigi * 255), 255, cv2.THRESH_BINARY)
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    maske_tam = tam_boyut(maske)

    konturlar, _ = cv2.findContours(maske_tam, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    konturlu = goruntu.copy()
    cv2.drawContours(konturlu, konturlar, -1, (0, 255, 0), max(2, min(h, w) // 200))
    return bindirme, maske_tam, konturlu, float(np.count_nonzero(maske)) / maske.size


# ---------- Kenar tabanlı gömme ----------
def kenar_sirasi(img):
    """Piksel değerlerini en güçlü kenardan en düz alana doğru sıralar."""
    temiz = img & 0xFE  # son bit yok sayılır: gömmeden önce ve sonra aynı sonuç çıkar
    gri = cv2.cvtColor(temiz, cv2.COLOR_BGR2GRAY) if temiz.ndim == 3 else temiz
    yatay = cv2.Sobel(gri, cv2.CV_32F, 1, 0)
    dikey = cv2.Sobel(gri, cv2.CV_32F, 0, 1)
    guc = np.abs(yatay) + np.abs(dikey)
    if img.ndim == 3:
        guc = np.repeat(guc[:, :, None], 3, axis=2)  # her pikselde 3 renk değeri var
    return np.argsort(-guc.ravel(), kind="stable")


def kenar_gom(img, mesaj):
    veri = mesaj.encode("utf-8")
    bitler = np.unpackbits(np.frombuffer(len(veri).to_bytes(4, "big") + veri, dtype=np.uint8))
    duz = img.flatten()
    if len(bitler) > len(duz):
        raise ValueError("Mesaj bu görüntü için çok uzun")
    yerler = kenar_sirasi(img)[:len(bitler)]
    duz[yerler] = (duz[yerler] & 0xFE) | bitler
    return duz.reshape(img.shape)


def kenar_cikar(img):
    bitler = img.flatten()[kenar_sirasi(img)] & 1
    uzunluk = int.from_bytes(np.packbits(bitler[:32]).tobytes(), "big")
    if uzunluk == 0 or uzunluk * 8 > len(bitler) - 32:
        raise ValueError("Görüntüde geçerli bir mesaj bulunamadı")
    try:
        return np.packbits(bitler[32:32 + uzunluk * 8]).tobytes().decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Görüntüde geçerli bir mesaj bulunamadı")


# ---------- Dışarıdan gelen görseli tarama ----------
# Yazı sayılan baytlar: ASCII harf/rakam/işaretler ve UTF-8 Türkçe harfler
YAZI_DESENI = re.compile(
    rb"(?:[\x20-\x7e]|\xc3[\x87\x96\x9c\xa7\xb6\xbc]|\xc4[\x9e\x9f\xb0\xb1]|\xc5[\x9e\x9f]){8,}"
)


EN_KISA_TARAMA = 14  # daha kısa parçalar gürültüden ayırt edilemiyor


def anlamli_mi(yazi):
    """Rastgele bitlerden çıkan anlamsız parçaları eler."""
    harf = sum(c.isalnum() or c == " " for c in yazi)
    if len(yazi) < 9 or harf / len(yazi) < 0.85 or len(set(yazi)) < 4:
        return False
    # Gerçek yazıda karakter türü (harf, rakam, işaret) seyrek değişir, gürültüde sürekli değişir
    turler = ["k" if c.islower() else "b" if c.isupper() else "r" if c.isdigit() else "d" for c in yazi]
    degisim = sum(x != y and not (x == "b" and y == "k") and "d" not in (x, y) for x, y in zip(turler, turler[1:]))
    harfler = [c for c in yazi.lower() if c.isalpha()]
    sesli = sum(c in "aeıioöuü" for c in harfler)
    return degisim / (len(yazi) - 1) <= 0.25 and sesli >= 0.25 * len(harfler)


def lsb_tara(img, en_fazla_bayt=65536):
    """Son bitleri yaygın sıralarla okur ve okunabilir yazıları döndürür."""
    if img.ndim == 2:
        duzenler = [("Gri", img[:, :, None])]
    else:
        mavi, yesil, kirmizi = img[:, :, 0:1], img[:, :, 1:2], img[:, :, 2:3]
        duzenler = [("RGB", img[:, :, ::-1]), ("BGR", img), ("Kırmızı", kirmizi),
                    ("Yeşil", yesil), ("Mavi", mavi)]
    bulunan = {}
    for kanal_adi, dizi in duzenler:
        for yon, sirali in (("satır", dizi), ("sütun", dizi.swapaxes(0, 1))):
            tum_bitler = sirali.reshape(-1)[:en_fazla_bayt * 8 + 7] & 1
            for bit_adi, bit_sirasi in (("MSB önce", "big"), ("LSB önce", "little")):
                # Mesajın önünde başlık varsa harfler 8'in katında başlamayabilir: 8 kaymayı da dene
                for kayma in range(8):
                    veri = np.packbits(tum_bitler[kayma:], bitorder=bit_sirasi).tobytes()
                    for eslesme in YAZI_DESENI.finditer(veri):
                        yazi = eslesme.group().decode("utf-8")
                        if len(yazi) >= EN_KISA_TARAMA and anlamli_mi(yazi) and yazi not in bulunan:
                            bulunan[yazi] = {"Okuma sırası": kanal_adi + ", " + yon + ", " + bit_adi,
                                             "Başlangıç baytı": eslesme.start(), "Yazı": yazi[:300]}
    # Gerçek mesajlar genelde dosyanın başındadır: önce baştakiler, sonra uzun olanlar
    return sorted(bulunan.values(), key=lambda s: (s["Başlangıç baytı"] > 64, -len(s["Yazı"])))[:15]
