# LSB Steganografi ve Steganaliz Paneli

Dijital Görüntü Çözümleme dersi için hazırlanmış bir proje. Görüntülerin piksel değerlerinin
en düşük bitine (LSB) veri gizler ve gizli veri olup olmadığını ki-kare (chi-square) testi ile SPA, RS ve WS analizleriyle araştırır.
Her şey Python, OpenCV ve NumPy ile yazılmıştır, arayüz Streamlit ile hazırlanmıştır.

## Ne yapıyor?

- **Gömme:** Bir yazıyı, rastgele bitleri ya da başka bir resmi görüntünün son bitlerine yazar. Yazı, sıralı olarak ya da kenar piksellerine gömülebilir.
- **Çıkarma:** Panelin gömdüğü yazıyı ya da resmi geri okur.
- **Dış yazı okuma:** Başka bir araçla parolasız gizlenmiş düz yazıları yaygın okuma sıralarıyla arar.
- **Tespit:** Ki-kare testi ile SPA, RS ve WS analizleriyle gömme izi arar.
- **Pencere yaklaşımı:** Ki-kare testi görüntünün ilk %10, %25, %50 ve %100'üne ayrı ayrı uygulanır.

## Kurulum ve çalıştırma

```
pip install -r requirements.txt
pip install -U streamlit
python -m streamlit run panel.py
```

Arayüz güncel bir Streamlit sürümü ister (1.69 ile denendi).

Ana sayfadan bir araç seçilir, sonra görüntü yüklenir. PNG, BMP, JPG ve WEBP kabul edilir.
JPG ve kayıplı WEBP dosyalarının içine veri gömülebilir (çıktı PNG olur), ancak dosyanın kendisi üzerinde LSB testi yapılmaz.

| Bölüm | Araç | İçeriği |
|---|---|---|
| Gizle | Mesaj gömme | Mesajı baştan sırayla son bitlere yazar |
| Gizle | Resim gömme | Başka bir resmi gizler (isteğe bağlı anahtarla karıştırma) |
| Gizle | Doluluk oranıyla gömme | Seçilen oranda rastgele bit yazar, analiz denemeleri içindir |
| Gizle | Kenar tabanlı gömme | Mesajı en güçlü kenar piksellerinden başlayarak yazar |
| Çıkar | Mesajı çıkar | Panelin gömdüğü mesajı ve başka araçlarla parolasız gizlenen düz yazıları okur |
| Çıkar | Resmi çıkar, Kenar mesajını çıkar | Panelin kendi gömdüğü veriyi okur |
| Analiz | Karar | Birleşik karar, ki-kare skor tablosu ve SPA, RS, WS oran tahminleri |
| Analiz | Şüpheli bölge | Blok blok WS tahmini, Otsu eşikleme, morfolojik açma ve kontur |
| İncele | Histogram çiftleri | (2k, 2k+1) çiftlerinin sayı farkları |
| İncele | Bit düzlemi | Seçilen renk kanalının son bit düzlemi |
| İncele | Fark haritası | Orijinal görüntü de yüklenirse değişen pikseller |

Ki-kare eşiği, karara katılacak en küçük pencere ve oran tahmini eşiği araç sayfalarındaki **Ayarlar** bölümünden değiştirilir.
Varsayılanlar: ki-kare eşiği 99, en küçük pencere ilk %25, oran tahmini eşiği %5.

## Kenar tabanlı gömme

1. Her pikselin son biti sıfır sayılır ve Sobel filtresiyle kenar gücü hesaplanır.
2. Piksel değerleri en güçlü kenardan en düz alana doğru sıralanır.
3. Önce 32 bitlik mesaj uzunluğu, ardından mesaj bu sırayla son bitlere yazılır.

Gömme yalnızca son biti değiştirdiği için okuyan taraf aynı kenar sırasını yeniden üretir.
Az miktarda veri gömüldüğünde istatistik testleri bu yöntemi çoğu zaman fark edemez; mesaj yine de okunduğu için
**Karar** şüpheli der.

## Dış yazı okuma

**Mesajı çıkar** ve **Karar** araçları bu okumayı yapar. Panelin kendi gömdüğü mesajlar
(sıralı ve kenar tabanlı) da okunur. Başka araçların yazısı resmin başındaysa bulunur. Karar, okunabilir yazı
bulursa görüntüyü şüpheli sayar ve yazıyı gösterir.

Son bitler şu birleşimlerle okunur: RGB, BGR ve tek renk kanalı; satır ve sütun sırası; MSB ve LSB önce;
8 farklı bit kayması (mesajın önünde başlık varsa harfler 8'in katında başlamayabilir).
Her sırada yaklaşık ilk 64 KB incelenir. En az 14 karakterlik, düz yazıya benzeyen parçalar listelenir.

Parolayla şifrelenmiş, dağıtılmış, sıkıştırılmış ya da JPEG katsayılarına gömülmüş veriler okunamaz.
Temiz görüntülerde de ara sıra anlamsız parçalar çıkabilir.

## Ek analizler ve birleşik karar

Ki-kare testi gömmenin belirli bir sırada ve dengeli bitlerle yapıldığını varsayar. Bu yüzden şunlar eklendi:

- **SPA** (Dumitrescu, Wu, Wang 2003) ve **RS analizi** (Fridrich, Goljan, Du 2001): komşu piksel ilişkilerinden
  gömme oranını tahmin eder; gömmenin görüntünün neresinde olduğuna bağlı değildir.
- **Weighted Stego** (Ker ve Böhme 2008): her pikseli 3x3 filtreyle komşularından tahmin eder.
- **Dosya kontrolü:** dosya sonuna eklenmiş veri, alfa kanalı, metin alanları, paletli PNG, içeriği JPEG olan dosya, kayıplı WEBP.
  Dosya sonuna eklenmiş veri yalnızca PNG ve BMP'de kontrol edilir.
- **Okuma:** gri görüntüler tek kanal olarak incelenir (üç kopya olarak sayılırsa ki-kare istatistiği bozulur).
- **Şüpheli bölge haritası:** görüntü bloklara bölünür ve her blokta WS ile yerel gömme oranı tahmin edilir. Harita renklendirilip
  görüntünün üzerine bindirilir (`applyColorMap`, `addWeighted`), Otsu eşikleme ve morfolojik açma ile ikili maske çıkarılır,
  `findContours` ile şüpheli bölge çerçevelenir. Harita yaklaşıktır ve genel kararla birlikte yorumlanmalıdır.

Görüntü şu durumlardan biri varsa **şüpheli** sayılır: ana ki-kare penceresi eşiği aşarsa, SPA/RS/WS
yöntemlerinden en az ikisi (üç renk kanalının ortancası) oran eşiğini aşarsa ya da dosya kontrolü şüpheli bir şey bulursa ya da okunabilir gizli yazı bulunursa. Başka tarama
sıralarındaki ki-kare sonuçları yalnızca ipucu olarak gösterilir.

**Kanal ortancası:** SPA, RS ve WS tahminleri her renk kanalı için ayrı hesaplanır; karar için her yöntemde üç kanalın
ortancası alınır. İlk sürümde kanalların en büyüğü alınıyordu ve tek kanaldaki gürültü üç yöntemi birden eşiğin üstüne
çıkarabiliyordu. Örneğin temiz bir fotoğrafta yalnızca kırmızı kanal yüksekti (SPA %16, RS %12, WS %9), mavi ve yeşilde
RS ve WS yaklaşık 0 idi, karar yine de "şüpheli" çıktı. Gömme bitleri mavi, yeşil, kırmızı sırasıyla eşit dağıtıldığı için
gerçek bir gömmede üç kanal da benzer oranda yükselir; ortanca bunu korur, tek kanaldaki gürültüyü eler. Ölçüm sonuçları
aşağıdaki "Sonuçlar" bölümündedir.

Oran eşiği varsayılan olarak %5'tir. `ki_kare_toplu.py`'nin eşik taraması bu değeri destekledi: kanal ortancası kuralında
34 temiz görüntüde %5 ile %20 arasındaki hiçbir eşikte yanlış alarm olmadı ve gömmeyi en çok yakalayan değer %5 oldu
(%10 gömülü görüntülerde 30/34). Eşik başka görüntü kümeleriyle yeniden ayarlanmalıdır.

**Görüntü boyutu:** SPA, RS ve WS tahminlerinin gürültüsü görüntü küçüldükçe yaklaşık 1/√(piksel sayısı) ile büyür;
ki-kare ise az değer içeren pencerelerde temiz görüntüye de yüksek skor verir. Bu yüzden:

- Oran eşiği `max(ayarlanan eşik, 25 / √piksel sayısı)` olarak otomatik yükseltilir. 512x512'de 25/512 ≈ %4,9 eder; bu
  varsayılan %5 eşiğinin altında kaldığı için yaklaşık 500x500 ve daha büyük görüntülerde karar değişmez (`TAHMIN_GURULTU_K`).
- 50 000'den az değer içeren ki-kare pencereleri karara katılmaz (`KI_KARE_EN_AZ_DEGER`).
- Yaklaşık 50x50 pikselden küçük görüntülerde SPA, RS ve WS karara hiç katılmaz; karar "hesaplanamadı" olur.

Bedeli: eşik yükseldiği için küçük görüntülerde düşük doluluklu gömme artık kaçabilir; yalnızca yeterince dolu gömme
yakalanır. Düz alanlı görüntülerin küçük parçalarında yanlış alarm yine de görülebilir.

**Bilinen sınırlar:** LSB matching, birkaç yüz baytlık mesajlar, şifrelenmemiş düz alanlı resim verisi ve
JPEG katsayılarına gömme istatistik testleriyle güvenilir biçimde yakalanamaz. Kısa mesajlar yalnızca okunabilirse ayrıca bulunur. Yalnızca tek renk kanalına gömme de kaçabilir, çünkü karar
kanal ortancasıyla verilir. Gri ve çok dokulu görüntülerde (çim, çakıl gibi)
ki-kare temiz görüntüde de eşiği aşabilir.

## Toplu ölçüm

`temiz/` klasörüne PNG görüntüler konur, sonra:

```
python toplu_gomme.py      # her görüntüden %10, %25, %50, %100 dolulukta gömülü sürümler üretir (gomulu_10 ... gomulu_100)
python ki_kare_toplu.py    # ki-kare tablosunu ve SPA/RS/WS kural karşılaştırmasını yazdırır; ki_kare_sonuclar.csv ve oran_tahminleri.csv üretir
```

Kullanılan görüntüler JPEG fotoğraflardan PNG'ye çevrilmiş ve uzun kenarı 512 piksele küçültülmüştür.
JPEG gibi kayıplı formatlar son bitleri bozduğu için analizde yalnızca PNG/BMP kullanılmalıdır.

Toplu ölçüm panelin kurallarını ki-kare tablosunda birebir uygulamaz: 50 000'den az değer içeren pencereler de sayılır,
panelde ise karara katılmaz. Bu yüzden küçük görüntülerde (örneğin 288x512) ilk %10 penceresindeki yanlış alarm panelde
görünmeyebilir. SPA/RS/WS tabloları panelle aynı fonksiyonları ve aynı otomatik eşik yükseltmesini kullanır.

### Sonuçlar (yazarın kendi 34 fotoğrafı, rastgele bit gömme)


Bu ölçüm, gizlilik nedeniyle depoya konmayan 34 kişisel fotoğrafla yapılmıştır. Kendi PNG görüntülerinizi `temiz/` klasörüne koyarak ölçümü tekrarlayabilirsiniz.

Hücreler, "gömülü olabilir" denilen görüntü sayısıdır. `*` işaretli hücreler pencerenin gömülü bölgenin içinde
kaldığı, yani yüksek olması beklenen hücrelerdir. `Temiz` satırı yanlış alarmdır.


Eşik: 90

| | ilk %10 | ilk %25 | ilk %50 | ilk %100 |
|---|---|---|---|---|
| Temiz | 7/34 | 5/34 | 1/34 | 0/34 |
| %10 gömülü | 33/34* | 11/34 | 6/34 | 0/34 |
| %25 gömülü | 34/34* | 34/34* | 10/34 | 1/34 |
| %50 gömülü | 32/34* | 33/34* | 34/34* | 6/34 |
| %100 gömülü | 32/34* | 33/34* | 34/34* | 34/34* |

Eşik: 99

| | ilk %10 | ilk %25 | ilk %50 | ilk %100 |
|---|---|---|---|---|
| Temiz | 4/34 | 2/34 | 1/34 | 0/34 |
| %10 gömülü | 30/34* | 9/34 | 4/34 | 0/34 |
| %25 gömülü | 28/34* | 29/34* | 7/34 | 0/34 |
| %50 gömülü | 29/34* | 31/34* | 34/34* | 3/34 |
| %100 gömülü | 29/34* | 30/34* | 34/34* | 34/34* |

### SPA, RS ve WS oran kuralı (aynı 34 görüntü)

Hücreler, oran kuralıyla "şüpheli" denilen görüntü sayısıdır (ki-kare dahil değildir). `Temiz` satırı yanlış alarmdır.
Üç kural karşılaştırıldı; hepsinde en az iki yöntemin oran eşiğini aşması gerekir:

- **Mevcut:** her yöntem için üç kanalın en büyüğü (ilk sürümdeki kural).
- **Kanal oyu:** bir kanalda en az iki yöntem eşiği aşarsa kanal işaretlenir; en az iki kanal işaretliyse görüntü şüpheli.
- **Ortanca:** her yöntem için üç kanalın ortancası (paneldeki kural).

Oran eşiği %5:

| | Mevcut | Kanal oyu | Ortanca |
|---|---|---|---|
| Temiz | 5/34 | 1/34 | 0/34 |
| %10 gömülü | 31/34 | 30/34 | 30/34 |
| %25 gömülü | 33/34 | 33/34 | 33/34 |
| %50 gömülü | 34/34 | 34/34 | 34/34 |
| %100 gömülü | 34/34 | 34/34 | 34/34 |

Ortanca kuralında eşik taraması:

| | %5 | %7 | %10 | %12 | %15 | %20 |
|---|---|---|---|---|---|---|
| Temiz | 0/34 | 0/34 | 0/34 | 0/34 | 0/34 | 0/34 |
| %10 gömülü | 30/34 | 29/34 | 24/34 | 18/34 | 11/34 | 3/34 |
| %25 gömülü | 33/34 | 33/34 | 33/34 | 33/34 | 31/34 | 31/34 |
| %50 gömülü | 34/34 | 34/34 | 34/34 | 34/34 | 34/34 | 34/34 |
| %100 gömülü | 34/34 | 34/34 | 34/34 | 34/34 | 34/34 | 34/34 |

%7 eşikte temiz görüntülerde yanlış alarm Mevcut kuralda 4/34, Kanal oyunda 1/34, Ortancada 0/34 oldu. Temiz görüntülerde
tahminin 90. yüzdeliği kanalların en büyüğüyle SPA %12,2, RS %7,5 ve WS %5,0; ortancayla %2,1, %2,4 ve %1,4 çıktı.
%10 gömülü görüntülerde ortanca tahminlerin ortancası %12,5 ile %13,7 arasındadır. Yani temiz görüntülerin %90'ı
%2,4'ün altında, %10 gömülülerin yarısı %12,5'in üstünde kalır ve %5 eşiği bu iki değerin arasına düşer. Ortanca kuralı %5'te
%10 gömülü görüntülerin 30/34'ünü yakalar (Mevcut kural 31/34), karşılığında yanlış alarm 5/34'ten 0/34'e iner.

Dosya bazlı ayrıntılar, betik çalıştırıldığında `ki_kare_sonuclar.csv` ve `oran_tahminleri.csv` dosyalarına yazılır.

## Bulgular ve sınırlar

- **Eşik dengesi:** Eşiği yükseltmek yanlış alarmı azaltır ama gömülü görüntülerin bir kısmı kaçar.
- **Küçük pencereler:** Görüntünün küçük bir kısmına bakmak gömmeyi daha erken yakalar ama daha çok yanlış alarm verir.
  Bazı temiz görüntülerde çiftler doğal olarak zaten eşit olduğundan yanlış alarm sürer.
- **En küçük pencere seçimi (ki-kare):** Karara katılan en küçük pencere ilk %10 olursa temiz görüntülerde yanlış alarm
  4/34 (%12), ilk %25 olursa 2/34 (%6), ilk %50 olursa 1/34 (%3), ilk %100 olursa 0/34'tür (eşik 99; seçilen ve daha büyük
  pencerelerin en az birinde alarm veren farklı görüntüler sayıldı). %10 gömülü görüntüleri ilk %10 penceresi tek başına
  30/34, ilk %25 penceresi 9/34 yakalar. Oran kuralı pencere seçiminden bağımsız olarak %10 gömülülerin 30/34'ünü 0/34
  yanlış alarmla yakaladığı için varsayılan en küçük pencere ilk %25 bırakıldı; çok küçük gömmeler aranıyorsa ilk %10
  seçilebilir.
- **Tüm görüntü penceresi:** Kısmi gömmeleri neredeyse hiç görmez, çünkü gömülü bölge temiz bölgeye karışır.
- **Kısa mesajlar:** Birkaç kelimelik bir mesaj çok az bit değiştirdiği için bu test tarafından yakalanmaz.
- **Gizli resim verisi:** Ki-kare testi, gömülen bitlerin 0 ve 1 olarak dengeli dağılmasına dayanır. Düz, tek renkli alanlar içeren
  bir resim olduğu gibi gömülürse bitler dengesiz kalır ve test gömmeyi kaçırabilir (resim çıkarılabiliyor olsa bile).
  Panelde "anahtarla karıştır (XOR)" seçeneği işaretlenince bitler dengelenir ve aynı veri yakalanabilir.
  Bu karıştırma gerçek bir şifreleme değildir, yalnızca bit dengesini göstermek için basit bir benzeridir.
- **Varsayımlar:** Gömme görüntünün üstünden başlar ve ki-kare testi bunu varsayar. Ölçümler tek bir rastgele tohumla,
  34 görüntüde yapılmıştır. Skor, kesin bir olasılık değil, çiftlerin ne kadar eşitlendiğini gösteren bir göstergedir.
- **Bit düzlemi:** Telefon fotoğraflarının son biti zaten gürültülü olduğundan, temiz ve gömülü görüntüler son bit
  düzlemine bakarak gözle ayırt edilemedi. Bu yüzden istatistiksel teste ihtiyaç duyuldu.
- **Gürültülü görüntülerde yanlış alarm:** SPA, RS ve WS tahminleri yoğun tane dokusu olan, küçük ya da keskin kenarlı
  (posterize) görüntülerde dalgalanır. Gömme içermeyen bir illüstrasyonda (gürültü düzeyi yaklaşık 7) üç yöntem
  %7, %14 ve %7 tahmin etti ve karar "şüpheli" çıktı. Aynı görüntü dört şeride bölününce tahminler %3 ile %28 arasında
  rastgele dağıldı, son bit düzlemi ise dengeliydi (1'lerin oranı 0,50). Yumuşatılmış bir görüntüye sentetik gürültü
  eklenince de gürültü arttıkça temiz örneklerde %12'ye, sonra %45'e kadar tahmin görüldü. Sorun yalnızca gürültüyle
  sınırlı değil: bir kütüphane örnek fotoğrafı düşük gürültüye rağmen yanlış alarm verdi. Toplam
  12 temiz görüntünün 2'sinde yanlış alarm görüldü, bu yüzden sonuç kanıt değil ipucu olarak yorumlanmalıdır.
  Bu sayılar kanalların en büyüğünü alan ilk kurala aittir. Kanal ortancası kuralıyla 34 temiz görüntüde oran kuralı hiç
  yanlış alarm vermedi (ilk kuralla %5 eşikte 5/34, %7 eşikte 4/34). 0/34, gerçek yanlış alarm oranının %95 güvenle en çok
  yaklaşık %8 olduğunu gösterir; tek bir görüntü kümesiyle ölçüldüğü için sonuç yine kanıt değil ipucudur.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `panel.py` | Streamlit arayüzü |
| `.streamlit/config.toml` | Arayüzün koyu tema renkleri |
| `analiz.py` | Ki-kare, SPA, RS, WS analizleri, blok haritası ve bölge görselleri, dosya kontrolü, gömme ve çıkarma fonksiyonları, kenar tabanlı gömme, dış yazı okuma |
| `toplu_gomme.py` | Toplu gömülü görüntü üretimi |
| `ki_kare_toplu.py` | Toplu ölçüm: ki-kare tablosu, SPA/RS/WS kural karşılaştırması ve eşik taraması |
| `temiz/` | Toplu ölçüm için kendi temiz görüntülerinizi koyacağınız klasör (depoda yok) |

## Kaynaklar ve ilham

- Westfeld ve Pfitzmann, "Attacks on Steganographic Systems" (Information Hiding Workshop, 1999): LSB gömmeye karşı ki-kare saldırısı
- Dumitrescu, Wu ve Wang, "Detection of LSB steganography via sample pair analysis" (IEEE Transactions on Signal Processing, cilt 51, sayı 7, 2003, s. 1995-2007): SPA yöntemi
- Fridrich, Goljan ve Du, "Detecting LSB steganography in color and gray-scale images" (IEEE MultiMedia, cilt 8, sayı 4, 2001, s. 22-28): RS analizi
- Ker ve Böhme, "Revisiting weighted stego-image steganalysis" (Proc. SPIE 6819, Security, Forensics, Steganography, and Watermarking of Multimedia Contents X, 2008): Weighted Stego (WS) yöntemi
- [kRystalDevv/steganalysis-detector](https://github.com/kRystalDevv/steganalysis-detector): benzer yöntemleri kullanan bir proje, fikir olarak incelendi.
- [Aperi'Solve](https://www.aperisolve.com/): görüntü steganografi analiz aracı, panel arayüzü için ilham alındı
- [Stego Toolkit](https://stegotoolkit.com/): ana sayfa düzeni için ilham alındı.
