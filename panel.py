import os
 
import cv2
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
 
from analiz import (
    PENCERELER, cift_farklari,
    mesaj_kapasitesi, mesaj_gom, mesaj_cikar, rastgele_gom, psnr,
    resim_kapasitesi_piksel, resim_hazirla, resim_gom, resim_cikar,
    analiz_goruntusu, dosya_kontrolu, genel_karar, YONTEMLER,
)
 
st.set_page_config(page_title="LSB Steganaliz Paneli", layout="wide")
st.title("LSB Steganaliz Paneli")
st.caption("Görüntülere LSB yöntemiyle veri gizler ve gizli veri olup olmadığını ki-kare, SPA, RS ve WS analizleriyle araştırır.")
 
 
def goruntu_oku(yuklenen):
    veri = np.frombuffer(yuklenen.getvalue(), dtype=np.uint8)
    return cv2.imdecode(veri, cv2.IMREAD_COLOR)
 
 
def png_bayt(goruntu):
    return cv2.imencode(".png", goruntu)[1].tobytes()
 
 
with st.sidebar:
    st.header("Ayarlar")
    yuklenen = st.file_uploader("Görüntü (PNG veya BMP)", type=["png", "bmp"], key="ana")
    esik = st.slider(
        "Karar eşiği (%)",
        min_value=50.0, max_value=99.9, value=99.0, step=0.1,
        help="Skor bu değere eşit ya da büyükse pencere 'gömülü olabilir' sayılır. "
             "Eşik yükselince yanlış alarm azalır ama gömme kaçırılabilir.",
    )
    en_kucuk = st.selectbox(
        "Karar için en küçük pencere",
        PENCERELER, index=1,
        format_func=lambda p: "ilk %" + str(p),
        help="Küçük pencere gömmeyi daha erken yakalar ama daha çok yanlış alarm verir.",
    )
    oran_esigi = st.slider(
        "Oran tahmini eşiği (%)", min_value=1, max_value=30, value=5, step=1,
        help="SPA, RS ve WS yöntemlerinden en az ikisi bu oranın üstünü tahmin ederse görüntü şüpheli sayılır. "
             "5 bir deneme değeridir; kendi temiz fotoğraflarınla ayarla (genis_olcum.py).",
    ) / 100
    st.caption("Yalnızca kayıpsız formatlar (PNG, BMP) uygundur. JPEG sıkıştırması son bitleri bozar.")
 
if yuklenen is None:
    st.info("Başlamak için soldan bir PNG görüntü yükle.")
    st.stop()
 
img = goruntu_oku(yuklenen)
okunan = analiz_goruntusu(yuklenen.getvalue())
if img is None or okunan is None:
    st.error("Görüntü okunamadı. Dosyanın bozuk olmadığından emin ol.")
    st.stop()
 
yuk, gen = img.shape[:2]
ham, alfa, derinlik = okunan
dosya_supheli, dosya_bilgi, piksel_testi = dosya_kontrolu(yuklenen.getvalue(), alfa, derinlik)
 
 
@st.cache_data(show_spinner="Analiz ediliyor...")
def karar_hesapla(goruntu, esik_degeri, pencere, oran_degeri, supheli, piksel_gecerli):
    return genel_karar(goruntu, esik_degeri, pencere, oran_degeri, supheli, piksel_gecerli)
 
 
def yuzde_yazi(deger):
    return "-" if np.isnan(deger) else format(deger * 100, ".1f")
 
 
def karar_bloku(goruntu, supheli=(), bilgi=(), piksel_gecerli=True):
    sonuc = karar_hesapla(goruntu, esik, en_kucuk, oran_esigi, tuple(supheli), piksel_gecerli)
    if sonuc["durum"] == "supheli":
        st.error("Şüpheli: gizli veri olabilir.\n\n" + "\n".join("- " + n for n in sonuc["nedenler"]))
    elif sonuc["durum"] == "kanit_yok":
        st.success("Bu testlerle kanıt bulunamadı. Bu, görüntünün temiz olduğunu garanti etmez.")
    else:
        st.warning("Hesaplanamadı: görüntü bu testler için uygun değil.")
    for not_metni in bilgi:
        st.text(not_metni)
 
    if not piksel_gecerli:
        return sonuc
 
    st.markdown("**Ki-kare (tüm kanallar, baştan)**")
    satirlar = []
    for p in PENCERELER:
        skor = sonuc["skorlar"][p]
        if np.isnan(skor):
            durum = "hesaplanamadı"
            skor_yazi = "-"
        else:
            skor_yazi = format(skor, ".1f")
            if p < en_kucuk:
                durum = "karara dahil değil"
            elif skor >= esik:
                durum = "eşik aşıldı"
            else:
                durum = "eşik aşılmadı"
        satirlar.append({"Pencere": "ilk %" + str(p), "Skor (%)": skor_yazi, "Sonuç": durum})
    st.table(satirlar)
    if sonuc["ek_taramalar"]:
        st.caption(
            "Başka tarama sıralarında ya da tek kanalda eşiği aşanlar (karara katılmaz, yalnızca ipucu): "
            + "; ".join(sonuc["ek_taramalar"])
        )
 
    st.markdown("**Tahmini gömme oranı, %** (SPA, RS, WS; gömmenin yerinden bağımsız)")
    st.table([
        dict({"Kanal": t["kanal"]}, **{y: yuzde_yazi(t[y]) for y, _ in YONTEMLER})
        for t in sonuc["tahminler"]
    ])
    return sonuc
 
 
sol, sag = st.columns([1, 2])
 
with sol:
    st.subheader("Görüntü")
    st.image(img, channels="BGR", caption=yuklenen.name + "  |  " + str(gen) + " x " + str(yuk) + " piksel")
 
with sag:
    sekme_karar, sekme_hist, sekme_bit, sekme_fark, sekme_gomme = st.tabs(
        ["Karar", "Histogram çiftleri", "Bit düzlemi", "Fark haritası", "Gömme"]
    )
 
    with sekme_karar:
        sonuc = karar_bloku(ham, dosya_supheli, dosya_bilgi, piksel_testi)
 
        if piksel_testi:
            skorlar = sonuc["skorlar"]
            fig, ax = plt.subplots(figsize=(6, 3))
            degerler = [0 if np.isnan(skorlar[p]) else skorlar[p] for p in PENCERELER]
            ax.bar(["ilk %" + str(p) for p in PENCERELER], degerler, color="#4C78A8")
            ax.axhline(esik, color="red", linestyle="--", label="Eşik (" + format(esik, ".1f") + ")")
            ax.set_ylim(0, 100)
            ax.set_ylabel("Ki-kare skoru (%)")
            ax.legend()
            st.pyplot(fig)
            plt.close(fig)
 
        st.caption(
            "Skorlar ve oran tahminleri kesin olasılık değildir; temiz görüntülerde de yanlış alarm olabilir. "
            "Ki-kare tarama sırasına ve gömülen bitlerin dengeli olmasına bağlıdır. "
            "SPA, RS ve WS konumdan bağımsızdır; ancak LSB matching, çok kısa mesajlar ve şifrelenmemiş düz alanlı resim verisi güvenilir biçimde yakalanamaz."
        )
 
    with sekme_hist:
        pencere = st.selectbox(
            "Hangi pencereye bakılsın", PENCERELER, index=len(PENCERELER) - 1,
            format_func=lambda p: "ilk %" + str(p), key="hist_pencere",
        )
        oran, gecerli = cift_farklari(ham, pencere)
 
        fig, ax = plt.subplots(figsize=(7, 3))
        ax.bar(np.arange(len(oran)), oran, color="#F58518", width=1.0)
        ax.set_xlabel("Çift numarası k  (değerler 2k ve 2k+1)")
        ax.set_ylabel("|a - b| / (a + b)")
        ax.set_ylim(0, 1)
        st.pyplot(fig)
        plt.close(fig)
 
        if gecerli.sum() > 0:
            st.metric("Ortalama çift farkı", format(oran[gecerli].mean(), ".3f"))
        st.caption(
            "Her çubuk bir (2k, 2k+1) çiftinin iki değerinin sayısı arasındaki göreli farkı gösterir. "
            "LSB gömme bu farkı sıfıra yaklaştırır. Çok gürültülü fotoğraflarda temiz görüntüde de fark zaten küçük olabilir."
        )
 
    with sekme_bit:
        if ham.ndim == 3:
            kanal_adi = st.radio("Renk kanalı", ["Mavi", "Yeşil", "Kırmızı"], horizontal=True)
            kanal_no = {"Mavi": 0, "Yeşil": 1, "Kırmızı": 2}[kanal_adi]
            kanal_verisi = ham[:, :, kanal_no]
        else:
            kanal_adi = "Gri"
            kanal_verisi = ham
        duzlem = ((kanal_verisi & 1) * 255).astype(np.uint8)
        st.image(duzlem, caption=kanal_adi + " kanalının son bit düzlemi (siyah = 0, beyaz = 1)", clamp=True)
        st.caption(
            "Telefon fotoğraflarında son bit zaten gürültülüdür; bu yüzden temiz ve gömülü görüntüler gözle çoğu zaman ayırt edilemez. "
            "Bu, istatistiksel teste neden ihtiyaç duyulduğunu gösterir."
        )
 
    with sekme_fark:
        st.write("Temiz (orijinal) görüntüyü de yüklersen, hangi piksellerin değiştiğini görebilirsin.")
        temiz_yuk = st.file_uploader("Temiz görüntü (PNG veya BMP)", type=["png", "bmp"], key="temiz")
        if temiz_yuk is not None:
            temiz = goruntu_oku(temiz_yuk)
            if temiz is None:
                st.error("Temiz görüntü okunamadı.")
            elif temiz.shape != img.shape:
                st.warning("İki görüntünün boyutları farklı, karşılaştırılamaz.")
            else:
                degisen = np.any(temiz != img, axis=2)
                st.image(
                    (degisen * 255).astype(np.uint8),
                    caption="Beyaz: değişen pikseller  |  Değişen piksel oranı: %" + format(degisen.mean() * 100, ".1f"),
                    clamp=True,
                )
                st.caption("Bu harita orijinal görüntü gerektirir, bu yüzden bir tespit yöntemi değil, gösterim aracıdır.")
 
    with sekme_gomme:
        mod = st.radio(
            "Ne yapmak istiyorsun?",
            ["Mesaj gömme", "Resim gömme", "Doluluk oranıyla gömme", "Mesajı çıkar", "Resmi çıkar"],
            horizontal=True, key="gomme_modu",
        )
        dosya_govdesi = os.path.splitext(yuklenen.name)[0]
 
        def gomulu_sonuc_goster(gomulu, indirme_adi):
            c1, c2 = st.columns(2)
            with c1:
                st.image(img, channels="BGR", caption="Orijinal")
            with c2:
                st.image(gomulu, channels="BGR", caption="Gömülü")
 
            degisen_sayi = int(np.count_nonzero(img != gomulu))
            en_buyuk = int(np.max(np.abs(img.astype(int) - gomulu.astype(int))))
            psnr_deger = psnr(img, gomulu)
            m1, m2, m3 = st.columns(3)
            m1.metric("Değişen değer sayısı", str(degisen_sayi))
            m2.metric("En büyük fark", str(en_buyuk))
            m3.metric("PSNR (dB)", "sonsuz" if psnr_deger == float("inf") else format(psnr_deger, ".1f"))
 
            st.download_button(
                "Gömülü görüntüyü indir (PNG)",
                data=png_bayt(gomulu),
                file_name=indirme_adi,
                mime="image/png",
            )
 
            st.markdown("**Bu gömülü görüntünün analizi** (kenar çubuğundaki eşik ve pencere ayarlarıyla)")
            karar_bloku(gomulu)
 
        if mod == "Mesaj gömme":
            kapasite = mesaj_kapasitesi(img)
            mesaj = st.text_area("Gizlenecek mesaj", value="Merhaba, bu gizli bir mesajdir.", key="gizli_mesaj")
            st.caption("Bu görüntü en fazla " + str(kapasite) + " bayt (yaklaşık o kadar harf) taşıyabilir.")
            if mesaj.strip() == "":
                st.info("Bir mesaj yaz.")
            else:
                try:
                    gomulu = mesaj_gom(img, mesaj)
                except ValueError as hata:
                    st.error(str(hata) + ". Daha kısa bir mesaj dene.")
                else:
                    gomulu_sonuc_goster(gomulu, "gomulu_" + dosya_govdesi + ".png")
                    st.caption(
                        "Kısa bir mesaj görüntünün çok az bitini değiştirir; ki-kare ve oran tahmini yöntemleri bunu çoğu zaman yakalayamaz. "
                        "Bu, yöntemin bilinen bir sınırıdır."
                    )
 
        elif mod == "Resim gömme":
            st.write("Başka bir resmi, yüklediğin görüntünün içine gizle.")
            gizli_yuk = st.file_uploader(
                "Gizlenecek resim (PNG, JPG veya BMP)", type=["png", "jpg", "jpeg", "bmp"], key="gizli_resim"
            )
            tur = st.radio(
                "Gizli resim türü",
                ["Gri tonlama (daha büyük resim sığar)", "Renkli"],
                horizontal=True, key="gizli_tur",
            )
            kanal = 1 if tur.startswith("Gri") else 3
            kapasite_px = resim_kapasitesi_piksel(img, kanal)
            hedef_yuzde = st.slider(
                "Gizli resim en fazla kapasitenin yüzde kaçını doldursun",
                min_value=5, max_value=100, value=50, step=5, key="gizli_boyut",
                help="Büyük resimler bu sınıra sığana kadar küçültülür. Küçük resimler büyütülmez.",
            )
            hedef_px = max(1, int(kapasite_px * hedef_yuzde / 100))
            st.caption(
                "Bu görüntüye en fazla " + str(kapasite_px) + " piksellik gizli resim sığar "
                "(yaklaşık " + str(int(kapasite_px ** 0.5)) + " x " + str(int(kapasite_px ** 0.5)) + "). "
                "Seçtiğin sınırda en fazla " + str(hedef_px) + " piksel kullanılır."
            )
            karistir = st.checkbox(
                "Veriyi anahtarla karıştır (XOR)", value=False, key="karistir",
                help="Gizli resmin bitleri anahtardan üretilen rastgele bir dizi ile karıştırılır. "
                     "Bitler dengeli hale gelir ve ki-kare testi gömmeyi daha kolay yakalar. "
                     "Çıkarırken aynı anahtar gerekir.",
            )
            anahtar = None
            if karistir:
                anahtar = st.text_input("Anahtar", value="gizli-anahtar", key="anahtar_metin") or None
            if gizli_yuk is None:
                st.info("Gizlenecek bir resim yükle.")
            else:
                gizli_ham = goruntu_oku(gizli_yuk)
                if gizli_ham is None:
                    st.error("Gizli resim okunamadı.")
                else:
                    try:
                        hazir = resim_hazirla(gizli_ham, hedef_px, kanal)
                        gomulu, kullanilan_bit = resim_gom(img, hazir, anahtar)
                    except ValueError as hata:
                        st.error(str(hata) + ".")
                    else:
                        hh, ww = hazir.shape[:2]
                        g1, g2 = st.columns(2)
                        with g1:
                            st.image(gizli_ham, channels="BGR",
                                     caption="Yüklenen gizli resim (" + str(gizli_ham.shape[1]) + " x " + str(gizli_ham.shape[0]) + ")")
                        with g2:
                            st.image(hazir, channels="BGR" if kanal == 3 else "RGB",
                                     caption="Gömülen hali (" + str(ww) + " x " + str(hh) + ", " + ("gri" if kanal == 1 else "renkli") + ")")
                        doluluk = kullanilan_bit / img.size * 100
                        bit1 = float(np.mean(gomulu.flatten()[:kullanilan_bit] & 1))
                        d1, d2 = st.columns(2)
                        d1.metric("Doluluk oranı", "%" + format(doluluk, ".1f"))
                        d2.metric("Gömülen bitlerde 1'lerin oranı", format(bit1, ".2f"))
                        st.caption(
                            "Gizli veri görüntünün üstteki yaklaşık %" + format(doluluk, ".1f") + "'lik kısmını kaplıyor. "
                            "Ki-kare testi, gömülen bitlerin 0 ve 1 olarak dengeli (yaklaşık 0,50) dağılmasına dayanır. "
                            "Gizli resimde düz, tek renkli alanlar çoksa bu oran 0,50'den uzaklaşır ve ki-kare de oran tahmini yöntemleri de gömmeyi kaçırabilir."
                        )
                        gomulu_sonuc_goster(gomulu, "gomulu_resim_" + dosya_govdesi + ".png")
 
        elif mod == "Doluluk oranıyla gömme":
            oran = st.slider("Doluluk oranı (%)", min_value=1, max_value=100, value=50, step=1, key="doluluk")
            st.caption(
                "Görüntünün üstten başlayarak bu kadarının son bitlerine rastgele bit yazılır. "
                "Analiz yöntemini denemek için kullanılır."
            )
            gomulu = rastgele_gom(img, oran)
            gomulu_sonuc_goster(gomulu, "gomulu_" + str(oran) + "_" + dosya_govdesi + ".png")
 
        elif mod == "Mesajı çıkar":
            st.write("Kenar çubuğundan yüklenen görüntüdeki gizli mesaj aranır.")
            try:
                bulunan = mesaj_cikar(img)
            except ValueError as hata:
                st.warning(str(hata) + ". Bu görüntüye 'Mesaj gömme' ile yazılmış bir mesaj olmayabilir.")
            else:
                st.success("Gizli mesaj bulundu:")
                st.code(bulunan, language=None)
 
        else:
            st.write("Kenar çubuğundan yüklenen görüntüdeki gizli resim aranır.")
            cikar_anahtar = st.text_input(
                "Anahtar (gömerken karıştırma kullandıysan gir, yoksa boş bırak)", value="", key="cikar_anahtar"
            ) or None
            try:
                cikan = resim_cikar(img, cikar_anahtar)
            except ValueError as hata:
                st.warning(
                    str(hata) + ". Bu görüntüye 'Resim gömme' ile yazılmış bir resim olmayabilir; "
                    "karıştırma kullanıldıysa anahtar yanlış olabilir."
                )
            else:
                st.success("Gizli resim bulundu (" + str(cikan.shape[1]) + " x " + str(cikan.shape[0]) + "):")
                st.image(cikan, channels="BGR" if cikan.ndim == 3 else "RGB")
                st.download_button(
                    "Çıkarılan resmi indir (PNG)",
                    data=png_bayt(cikan),
                    file_name="cikarilan_" + dosya_govdesi + ".png",
                    mime="image/png",
                )
 import os

import cv2
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt

from analiz import (
    PENCERELER, pencere_skorlari, isaretli_pencereler, cift_farklari,
    mesaj_kapasitesi, mesaj_gom, mesaj_cikar, rastgele_gom, psnr,
    resim_kapasitesi_piksel, resim_hazirla, resim_gom, resim_cikar,
)

st.set_page_config(page_title="LSB Steganaliz Paneli", layout="wide")
st.title("LSB Steganaliz Paneli")
st.caption("Görüntülere LSB yöntemiyle veri gizler ve gizli veri olup olmadığını ki-kare testiyle araştırır.")


def goruntu_oku(yuklenen):
    veri = np.frombuffer(yuklenen.getvalue(), dtype=np.uint8)
    return cv2.imdecode(veri, cv2.IMREAD_COLOR)


def png_bayt(goruntu):
    return cv2.imencode(".png", goruntu)[1].tobytes()


with st.sidebar:
    st.header("Ayarlar")
    yuklenen = st.file_uploader("Görüntü (PNG veya BMP)", type=["png", "bmp"], key="ana")
    esik = st.slider(
        "Karar eşiği (%)",
        min_value=50.0, max_value=99.9, value=99.0, step=0.1,
        help="Skor bu değere eşit ya da büyükse pencere 'gömülü olabilir' sayılır. "
             "Eşik yükselince yanlış alarm azalır ama gömme kaçırılabilir.",
    )
    en_kucuk = st.selectbox(
        "Karar için en küçük pencere",
        PENCERELER, index=1,
        format_func=lambda p: "ilk %" + str(p),
        help="Küçük pencere gömmeyi daha erken yakalar ama daha çok yanlış alarm verir.",
    )
    st.caption("Yalnızca kayıpsız formatlar (PNG, BMP) uygundur. JPEG sıkıştırması son bitleri bozar.")

if yuklenen is None:
    st.info("Başlamak için soldan bir PNG görüntü yükle.")
    st.stop()

img = goruntu_oku(yuklenen)
if img is None:
    st.error("Görüntü okunamadı. Dosyanın bozuk olmadığından emin ol.")
    st.stop()

yuk, gen = img.shape[:2]


def karar_bloku(skorlar):
    isaretli = isaretli_pencereler(skorlar, esik, en_kucuk)
    if isaretli:
        st.error(
            "Gizli veri olabilir. Eşiği aşan pencereler: "
            + ", ".join("ilk %" + str(p) for p in isaretli)
        )
    else:
        st.success("Temiz görünüyor. Seçilen pencerelerde eşik aşılmadı.")

    satirlar = []
    for p in PENCERELER:
        skor = skorlar[p]
        if np.isnan(skor):
            durum = "hesaplanamadı"
            skor_yazi = "-"
        else:
            skor_yazi = format(skor, ".1f")
            if p < en_kucuk:
                durum = "karara dahil değil"
            elif skor >= esik:
                durum = "gömülü olabilir"
            else:
                durum = "temiz görünüyor"
        satirlar.append({"Pencere": "ilk %" + str(p), "Skor (%)": skor_yazi, "Sonuç": durum})
    st.table(satirlar)


sol, sag = st.columns([1, 2])

with sol:
    st.subheader("Görüntü")
    st.image(img, channels="BGR", caption=yuklenen.name + "  |  " + str(gen) + " x " + str(yuk) + " piksel")

with sag:
    sekme_karar, sekme_hist, sekme_bit, sekme_fark, sekme_gomme = st.tabs(
        ["Karar", "Histogram çiftleri", "Bit düzlemi", "Fark haritası", "Gömme"]
    )

    with sekme_karar:
        skorlar = pencere_skorlari(img)
        karar_bloku(skorlar)

        fig, ax = plt.subplots(figsize=(6, 3))
        degerler = [0 if np.isnan(skorlar[p]) else skorlar[p] for p in PENCERELER]
        ax.bar(["ilk %" + str(p) for p in PENCERELER], degerler, color="#4C78A8")
        ax.axhline(esik, color="red", linestyle="--", label="Eşik (" + format(esik, ".1f") + ")")
        ax.set_ylim(0, 100)
        ax.set_ylabel("Skor (%)")
        ax.legend()
        st.pyplot(fig)
        plt.close(fig)

        st.caption(
            "Skor kesin bir olasılık değildir; çiftlerin ne kadar eşitlendiğini gösterir. "
            "Küçük pencerelerde ve bazı gürültülü fotoğraflarda temiz görüntüler de yüksek skor alabilir (yanlış alarm). "
            "Test, gömmenin görüntünün üstünden başladığı varsayımıyla çalışır."
        )

    with sekme_hist:
        pencere = st.selectbox(
            "Hangi pencereye bakılsın", PENCERELER, index=len(PENCERELER) - 1,
            format_func=lambda p: "ilk %" + str(p), key="hist_pencere",
        )
        oran, gecerli = cift_farklari(img, pencere)

        fig, ax = plt.subplots(figsize=(7, 3))
        ax.bar(np.arange(len(oran)), oran, color="#F58518", width=1.0)
        ax.set_xlabel("Çift numarası k  (değerler 2k ve 2k+1)")
        ax.set_ylabel("|a - b| / (a + b)")
        ax.set_ylim(0, 1)
        st.pyplot(fig)
        plt.close(fig)

        if gecerli.sum() > 0:
            st.metric("Ortalama çift farkı", format(oran[gecerli].mean(), ".3f"))
        st.caption(
            "Her çubuk bir (2k, 2k+1) çiftinin iki değerinin sayısı arasındaki göreli farkı gösterir. "
            "LSB gömme bu farkı sıfıra yaklaştırır. Çok gürültülü fotoğraflarda temiz görüntüde de fark zaten küçük olabilir."
        )

    with sekme_bit:
        kanal_adi = st.radio("Renk kanalı", ["Mavi", "Yeşil", "Kırmızı"], horizontal=True)
        kanal_no = {"Mavi": 0, "Yeşil": 1, "Kırmızı": 2}[kanal_adi]
        duzlem = ((img[:, :, kanal_no] & 1) * 255).astype(np.uint8)
        st.image(duzlem, caption=kanal_adi + " kanalının son bit düzlemi (siyah = 0, beyaz = 1)", clamp=True)
        st.caption(
            "Telefon fotoğraflarında son bit zaten gürültülüdür; bu yüzden temiz ve gömülü görüntüler gözle çoğu zaman ayırt edilemez. "
            "Bu, istatistiksel teste neden ihtiyaç duyulduğunu gösterir."
        )

    with sekme_fark:
        st.write("Temiz (orijinal) görüntüyü de yüklersen, hangi piksellerin değiştiğini görebilirsin.")
        temiz_yuk = st.file_uploader("Temiz görüntü (PNG veya BMP)", type=["png", "bmp"], key="temiz")
        if temiz_yuk is not None:
            temiz = goruntu_oku(temiz_yuk)
            if temiz is None:
                st.error("Temiz görüntü okunamadı.")
            elif temiz.shape != img.shape:
                st.warning("İki görüntünün boyutları farklı, karşılaştırılamaz.")
            else:
                degisen = np.any(temiz != img, axis=2)
                st.image(
                    (degisen * 255).astype(np.uint8),
                    caption="Beyaz: değişen pikseller  |  Değişen piksel oranı: %" + format(degisen.mean() * 100, ".1f"),
                    clamp=True,
                )
                st.caption("Bu harita orijinal görüntü gerektirir, bu yüzden bir tespit yöntemi değil, gösterim aracıdır.")

    with sekme_gomme:
        mod = st.radio(
            "Ne yapmak istiyorsun?",
            ["Mesaj gömme", "Resim gömme", "Doluluk oranıyla gömme", "Mesajı çıkar", "Resmi çıkar"],
            horizontal=True, key="gomme_modu",
        )
        dosya_govdesi = os.path.splitext(yuklenen.name)[0]

        def gomulu_sonuc_goster(gomulu, indirme_adi):
            """Gömülü görüntüyü, sayısal farkları, indirme düğmesini ve analiz sonucunu gösterir."""
            c1, c2 = st.columns(2)
            with c1:
                st.image(img, channels="BGR", caption="Orijinal")
            with c2:
                st.image(gomulu, channels="BGR", caption="Gömülü")

            degisen_sayi = int(np.count_nonzero(img != gomulu))
            en_buyuk = int(np.max(np.abs(img.astype(int) - gomulu.astype(int))))
            psnr_deger = psnr(img, gomulu)
            m1, m2, m3 = st.columns(3)
            m1.metric("Değişen değer sayısı", str(degisen_sayi))
            m2.metric("En büyük fark", str(en_buyuk))
            m3.metric("PSNR (dB)", "sonsuz" if psnr_deger == float("inf") else format(psnr_deger, ".1f"))

            st.download_button(
                "Gömülü görüntüyü indir (PNG)",
                data=png_bayt(gomulu),
                file_name=indirme_adi,
                mime="image/png",
            )

            st.markdown("**Bu gömülü görüntünün analizi** (kenar çubuğundaki eşik ve pencere ayarlarıyla)")
            karar_bloku(pencere_skorlari(gomulu))

        if mod == "Mesaj gömme":
            kapasite = mesaj_kapasitesi(img)
            mesaj = st.text_area("Gizlenecek mesaj", value="Merhaba, bu gizli bir mesajdir.", key="gizli_mesaj")
            st.caption("Bu görüntü en fazla " + str(kapasite) + " bayt (yaklaşık o kadar harf) taşıyabilir.")
            if mesaj.strip() == "":
                st.info("Bir mesaj yaz.")
            else:
                try:
                    gomulu = mesaj_gom(img, mesaj)
                except ValueError as hata:
                    st.error(str(hata) + ". Daha kısa bir mesaj dene.")
                else:
                    gomulu_sonuc_goster(gomulu, "gomulu_" + dosya_govdesi + ".png")
                    st.caption(
                        "Kısa bir mesaj görüntünün çok az bitini değiştirir; ki-kare testi bunu çoğu zaman yakalayamaz. "
                        "Bu, yöntemin bilinen bir sınırıdır."
                    )

        elif mod == "Resim gömme":
            st.write("Başka bir resmi, yüklediğin görüntünün içine gizle.")
            gizli_yuk = st.file_uploader(
                "Gizlenecek resim (PNG, JPG veya BMP)", type=["png", "jpg", "jpeg", "bmp"], key="gizli_resim"
            )
            tur = st.radio(
                "Gizli resim türü",
                ["Gri tonlama (daha büyük resim sığar)", "Renkli"],
                horizontal=True, key="gizli_tur",
            )
            kanal = 1 if tur.startswith("Gri") else 3
            kapasite_px = resim_kapasitesi_piksel(img, kanal)
            hedef_yuzde = st.slider(
                "Gizli resim en fazla kapasitenin yüzde kaçını doldursun",
                min_value=5, max_value=100, value=50, step=5, key="gizli_boyut",
                help="Büyük resimler bu sınıra sığana kadar küçültülür. Küçük resimler büyütülmez.",
            )
            hedef_px = max(1, int(kapasite_px * hedef_yuzde / 100))
            st.caption(
                "Bu görüntüye en fazla " + str(kapasite_px) + " piksellik gizli resim sığar "
                "(yaklaşık " + str(int(kapasite_px ** 0.5)) + " x " + str(int(kapasite_px ** 0.5)) + "). "
                "Seçtiğin sınırda en fazla " + str(hedef_px) + " piksel kullanılır."
            )
            karistir = st.checkbox(
                "Veriyi anahtarla karıştır (XOR)", value=False, key="karistir",
                help="Gizli resmin bitleri anahtardan üretilen rastgele bir dizi ile karıştırılır. "
                     "Bitler dengeli hale gelir ve ki-kare testi gömmeyi daha kolay yakalar. "
                     "Çıkarırken aynı anahtar gerekir.",
            )
            anahtar = None
            if karistir:
                anahtar = st.text_input("Anahtar", value="gizli-anahtar", key="anahtar_metin") or None
            if gizli_yuk is None:
                st.info("Gizlenecek bir resim yükle.")
            else:
                gizli_ham = goruntu_oku(gizli_yuk)
                if gizli_ham is None:
                    st.error("Gizli resim okunamadı.")
                else:
                    try:
                        hazir = resim_hazirla(gizli_ham, hedef_px, kanal)
                        gomulu, kullanilan_bit = resim_gom(img, hazir, anahtar)
                    except ValueError as hata:
                        st.error(str(hata) + ".")
                    else:
                        hh, ww = hazir.shape[:2]
                        g1, g2 = st.columns(2)
                        with g1:
                            st.image(gizli_ham, channels="BGR",
                                     caption="Yüklenen gizli resim (" + str(gizli_ham.shape[1]) + " x " + str(gizli_ham.shape[0]) + ")")
                        with g2:
                            st.image(hazir, channels="BGR" if kanal == 3 else "RGB",
                                     caption="Gömülen hali (" + str(ww) + " x " + str(hh) + ", " + ("gri" if kanal == 1 else "renkli") + ")")
                        doluluk = kullanilan_bit / img.size * 100
                        bit1 = float(np.mean(gomulu.flatten()[:kullanilan_bit] & 1))
                        d1, d2 = st.columns(2)
                        d1.metric("Doluluk oranı", "%" + format(doluluk, ".1f"))
                        d2.metric("Gömülen bitlerde 1'lerin oranı", format(bit1, ".2f"))
                        st.caption(
                            "Gizli veri görüntünün üstteki yaklaşık %" + format(doluluk, ".1f") + "'lik kısmını kaplıyor. "
                            "Ki-kare testi, gömülen bitlerin 0 ve 1 olarak dengeli (yaklaşık 0,50) dağılmasına dayanır. "
                            "Gizli resimde düz, tek renkli alanlar çoksa bu oran 0,50'den uzaklaşır ve analiz gömmeyi yakalayamayabilir."
                        )
                        gomulu_sonuc_goster(gomulu, "gomulu_resim_" + dosya_govdesi + ".png")

        elif mod == "Doluluk oranıyla gömme":
            oran = st.slider("Doluluk oranı (%)", min_value=1, max_value=100, value=50, step=1, key="doluluk")
            st.caption(
                "Görüntünün üstten başlayarak bu kadarının son bitlerine rastgele bit yazılır. "
                "Analiz yöntemini denemek için kullanılır."
            )
            gomulu = rastgele_gom(img, oran)
            gomulu_sonuc_goster(gomulu, "gomulu_" + str(oran) + "_" + dosya_govdesi + ".png")

        elif mod == "Mesajı çıkar":
            st.write("Kenar çubuğundan yüklenen görüntüdeki gizli mesaj aranır.")
            try:
                bulunan = mesaj_cikar(img)
            except ValueError as hata:
                st.warning(str(hata) + ". Bu görüntüye 'Mesaj gömme' ile yazılmış bir mesaj olmayabilir.")
            else:
                st.success("Gizli mesaj bulundu:")
                st.code(bulunan, language=None)

        else:
            st.write("Kenar çubuğundan yüklenen görüntüdeki gizli resim aranır.")
            cikar_anahtar = st.text_input(
                "Anahtar (gömerken karıştırma kullandıysan gir, yoksa boş bırak)", value="", key="cikar_anahtar"
            ) or None
            try:
                cikan = resim_cikar(img, cikar_anahtar)
            except ValueError as hata:
                st.warning(
                    str(hata) + ". Bu görüntüye 'Resim gömme' ile yazılmış bir resim olmayabilir; "
                    "karıştırma kullanıldıysa anahtar yanlış olabilir."
                )
            else:
                st.success("Gizli resim bulundu (" + str(cikan.shape[1]) + " x " + str(cikan.shape[0]) + "):")
                st.image(cikan, channels="BGR" if cikan.ndim == 3 else "RGB")
                st.download_button(
                    "Çıkarılan resmi indir (PNG)",
                    data=png_bayt(cikan),
                    file_name="cikarilan_" + dosya_govdesi + ".png",
                    mime="image/png",
                )
