# LSB Steganografi ve Steganaliz Paneli

Dijital Görüntü Çözümleme dersi için hazırlanmış bir proje. Görüntülerin piksel değerlerinin
en düşük bitine (LSB) veri gizler ve gizli veri olup olmadığını ki-kare (chi-square) testiyle araştırır.
Her şey Python, OpenCV ve NumPy ile yazılmıştır, arayüz Streamlit ile hazırlanmıştır.

## Ne yapıyor?

- **Gömme:** Bir yazıyı, rastgele bitleri ya da başka bir resmi görüntünün son bitlerine yazar.
- **Çıkarma:** Gömülen yazıyı ya da resmi geri okur.
- **Tespit:** Piksel değerlerini (2k, 2k+1) çiftlerine ayırıp bu çiftlerin eşitlenip eşitlenmediğine
  bakan ki-kare testi uygular. Rastgele veri gömmek çiftleri eşitler.
- **Pencere yaklaşımı:** Gömme görüntünün üstünden başladığı için test görüntünün ilk %10, %25, %50 ve %100'üne
  ayrı ayrı uygulanır.

## Kurulum ve çalıştırma

```
pip install -r requirements.txt
python -m streamlit run panel.py
```

Panelde soldan bir PNG (ya da BMP) yüklenir. Sekmeler:

| Sekme | İçeriği |
|---|---|
| Karar | Pencerelere göre skor tablosu ve "temiz görünüyor / gizli veri olabilir" kararı |
| Histogram çiftleri | (2k, 2k+1) çiftlerinin sayı farkları |
| Bit düzlemi | Seçilen renk kanalının son bit düzlemi |
| Fark haritası | Orijinal görüntü de yüklenirse değişen pikseller |
| Gömme | Mesaj gömme, resim gömme (isteğe bağlı anahtarla karıştırma), doluluk oranıyla gömme, mesajı ve resmi çıkarma |

Karar eşiği ve karara katılacak en küçük pencere kenar çubuğundan ayarlanır.

## Toplu ölçüm

`temiz/` klasörüne PNG görüntüler konur, sonra:

```
python toplu_gomme.py      # her görüntüden %10, %25, %50, %100 dolulukta gömülü sürümler üretir (gomulu_10 ... gomulu_100)
python ki_kare_toplu.py    # tespit ve yanlış alarm oranlarını tablo olarak yazdırır, ki_kare_sonuclar.csv üretir
```

Kullanılan görüntüler JPEG fotoğraflardan PNG'ye çevrilmiş ve uzun kenarı 512 piksele küçültülmüştür.
JPEG gibi kayıplı formatlar son bitleri bozduğu için analizde yalnızca PNG/BMP kullanılmalıdır.

### Sonuçlar (yazarın kendi 34 fotoğrafı, rastgele bit gömme)


Bu ölçüm, gizlilik nedeniyle depoya konmayan 34 kişisel fotoğrafla yapılmıştır. Depodaki `temiz/` klasöründe
yalnızca 7 örnek görüntü vardır, bu yüzden `ki_kare_toplu.py` bu örneklerle çalıştırılınca sayılar `x/7`
biçiminde ve farklı çıkar. Kendi PNG görüntülerinizi `temiz/` klasörüne koyarak ölçümü tekrarlayabilirsiniz.

Hücreler, "gömülü olabilir" denilen görüntü sayısıdır. `*` işaretli hücreler pencerenin gömülü bölgenin içinde
kaldığı, yani yüksek olması beklenen hücrelerdir. `Temiz` satırı yanlış alarmdır.


Eşik: 90

| | ilk %10 | ilk %25 | ilk %50 | ilk %100 |
|---|---|---|---|---|
| Temiz | 7/34 | 5/34 | 1/34 | 0/34 |
| %10 gömülü | 31/34* | 11/34 | 6/34 | 0/34 |
| %25 gömülü | 32/34* | 34/34* | 9/34 | 1/34 |
| %50 gömülü | 32/34* | 34/34* | 34/34* | 5/34 |
| %100 gömülü | 31/34* | 34/34* | 34/34* | 34/34* |

Eşik: 99

| | ilk %10 | ilk %25 | ilk %50 | ilk %100 |
|---|---|---|---|---|
| Temiz | 4/34 | 2/34 | 1/34 | 0/34 |
| %10 gömülü | 29/34* | 6/34 | 3/34 | 0/34 |
| %25 gömülü | 29/34* | 29/34* | 9/34 | 1/34 |
| %50 gömülü | 30/34* | 32/34* | 33/34* | 2/34 |
| %100 gömülü | 25/34* | 30/34* | 34/34* | 34/34* |

Dosya bazlı ayrıntılar `sonuclar/ki_kare_sonuclar.csv` içindedir.

## Bulgular ve sınırlar

- **Eşik dengesi:** Eşiği yükseltmek yanlış alarmı azaltır ama gömülü görüntülerin bir kısmı kaçar.
- **Küçük pencereler:** Görüntünün küçük bir kısmına bakmak gömmeyi daha erken yakalar ama daha çok yanlış alarm verir.
  Bazı temiz görüntülerde (örneğin h, m, nn, z) çiftler doğal olarak zaten eşit olduğundan yanlış alarm sürer.
- **Tüm görüntü penceresi:** Kısmi gömmeleri neredeyse hiç görmez, çünkü gömülü bölge temiz bölgeye karışır.
- **Kısa mesajlar:** Birkaç kelimelik bir mesaj çok az bit değiştirdiği için bu test tarafından yakalanmaz.
- **Gizli resim verisi:** Ki-kare testi, gömülen bitlerin 0 ve 1 olarak dengeli dağılmasına dayanır. Düz, tek renkli alanlar içeren
  bir resim olduğu gibi gömülürse bitler dengesiz kalır ve test gömmeyi kaçırabilir (resim çıkarılabiliyor olsa bile).
  Panelde "anahtarla karıştır (XOR)" seçeneği işaretlenince bitler dengelenir ve aynı veri yakalanabilir.
  Bu karıştırma gerçek bir şifreleme değildir, yalnızca bit dengesini göstermek için basit bir benzeridir.
- **Varsayımlar:** Gömme görüntünün üstünden başlar ve test bunu varsayar. Ölçümler tek bir rastgele tohumla,
  34 görüntüde yapılmıştır. Skor, kesin bir olasılık değil, çiftlerin ne kadar eşitlendiğini gösteren bir göstergedir.
- **Bit düzlemi:** Telefon fotoğraflarının son biti zaten gürültülü olduğundan, temiz ve gömülü görüntüler son bit
  düzlemine bakarak gözle ayırt edilemedi. Bu yüzden istatistiksel teste ihtiyaç duyuldu.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `panel.py` | Streamlit arayüzü |
| `analiz.py` | Ki-kare testi, pencere skorları, gömme ve çıkarma fonksiyonları |
| `toplu_gomme.py` | Toplu gömülü görüntü üretimi |
| `ki_kare_toplu.py` | Toplu ölçüm ve sonuç tablosu |
| `temiz/` | Örnek temiz görüntüler |
| `sonuclar/` | Ölçüm çıktıları |

## Kaynaklar ve ilham

- Westfeld ve Pfitzmann, "Attacks on Steganographic Systems" (Information Hiding Workshop, 1999): LSB gömmeye karşı ki-kare saldırısı
- [kRystalDevv/steganalysis-detector](https://github.com/kRystalDevv/steganalysis-detector): benzer yöntemleri kullanan bir proje, fikir olarak incelendi.
- [Aperi'Solve](https://www.aperisolve.com/): görüntü steganografi analiz aracı, panel arayüzü için ilham alındı
