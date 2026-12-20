# Damar ölçümleri v1

Tamamlanmış bir segmentasyon veya karşılaştırma klasöründen çalışır.

```bash
uv run retinalab measure outputs/comparison-20261202T144323-523838Z
```

Kaynak klasörü korur. Yeni `outputs/morphometry-*/` altında her maskeye
bir satır ayırır. `measurements.csv` içindeki folder alanı ilgili çıktı
klasörünü gösterir. Aynı görüntü ve görüş alanına ait aynı referansı bir
kez ölçer. Referanssız çalışmada yalnız yöntem sonuçları bulunur.
İlk görüntünün önizlemesi her yöntem için ayrı kaydedilir.

## Ölçüm tanımları

- Alan, orijinal görüş alanı (FOV) içindeki damar piksel sayısıdır (px²).
  Yoğunluk bu sayının FOV piksel sayısına oranıdır.
- İskelet, ikili maskenin Zhang yöntemiyle inceltilmesiyle oluşur.
  Yatay ve düşey kenarlar 1 px, çaprazlar √2 px uzunluğundadır.
  Ortak yatay veya düşey komşusu olan çapraz bağlantı eklenmez.
  Toplam uzunluk her kenarı bir kez sayar. Tek pikselin uzunluğu sıfırdır.
- Komşu üç ve üzeri kollu pikseller tek düğümde toplanır. Dış kol sayısı
  üç veya fazlaysa kavşak sayılır. Üç kollular ve en az dört kollular
  ayrı kaydedilir. Kesişme ile anatomik dallanma tek fotoğraftan kesin
  ayırt edilemez. Tek komşulu pikseller uçtur. FOV dışına en çok 3 px
  mesafedekiler ayrıca işaretlenir. Kısa dallar otomatik budanmaz.
- Segmentler arasındaki kavşak içi kenarların uzunluğu ayrıca saklanır.
  Segment toplamıyla bu değer toplandığında tam iskelet uzunluğu elde edilir.
  Maskede sekiz komşuluk kullanılır. İskelet bileşenleri ayrıca sayılır.
  Sıkıştırılmış grafın bağımsız çevrim sayısı kenar − düğüm + bileşen sayısıdır.
- Kıvrımlılık, segment uzunluğunun uçları arasındaki düz mesafeye oranıdır.
  Kendi düğümüne dönen yollar ortalama dışıdır. Her geçerli segment eşit ağırlıktadır.
  Açılar her kavşağın tüm kol çiftleri için, düğüm sınırından itibaren
  5 px yol alan ilk piksele veya daha kısa kolun sonuna yönelerek hesaplanır.
  Ortalama tüm çiftler üzerindendir. Ana damar yönü varsayılmaz.
- Kalınlık tahmini, iskelet pikselinden en yakın arka plan piksel merkezine
  Öklid uzaklığının iki katından 1 px çıkarılarak hesaplanır. Görüntü dışı
  arka plandır. Bu düzeltme tek sayılı yatay şeritlerde piksel genişliğini
  verir. Çift sayılı genişlikler, eğim, uçlar ve kavşaklar tahmini etkiler.
  Dağılım için width_px.npy içindeki pozitif değerleri kullanın. Önizlemede
  çizgiler görünürlük için 3×3 maksimum filtresiyle genişletilir ve renk
  skalası 99. yüzdelikte doyuma ulaşır. Sayısal dosyada bu işlemler yoktur.
- Kutu sayımı damar maskesi üzerinde sol üst köşeden başlar. Kenarı 2 px
  ile kısa görüntü kenarının dörtte biri arasındaki ikinin kuvvetleri
  kullanılır. Dolu kutu sayısının logaritması ile ters ölçeğin logaritması
  arasındaki doğrusal uyumun eğimi boyut tahminidir. En az üç ölçek ve
  değişken sayım gerekir. boxes.json sayımları ve R² değerini içerir.
  Ölçek aralığı ve çözünürlük tahmini etkiler.
- network.json piksel yollarını (satır, sütun) olarak saklar. segments.csv
  ve angles.csv ilgili düğüm ve segment kimliklerini kullanır.
  Tanımsız istatistikler JSON içinde null, CSV içinde boştur.

## DRIVE doğrulama sonuçları

[Ölçüm tablosu](results/morphometry_drive_v1.csv) dört fotoğrafın 12 yöntem
maskesi ve dört referansını içerir. Aşağıdaki değerler her görüntüde
yöntem ile referans ölçümü arasındaki mutlak farkın dört görüntüdeki ortalamasıdır.

| Yöntem | Uzunluk (px) | Kavşak sayısı | Uç sayısı | Ortalama kalınlık (px) |
|---|---:|---:|---:|---:|
| Frangi | 1313,20 | 147,75 | 292,50 | 0,172 |
| Gabor | 2600,28 | 42,75 | 11,50 | 1,597 |
| Matched filter | 1612,91 | 20,00 | 66,75 | 1,789 |

DRIVE-37'de Frangi 433 kavşak ve 538 uç, uzman maskesi 186 kavşak ve
104 uç verdi. Kısa çıkıntılar ve kopukluklar bu sayıları artırabilir.
Sayıların benzer olması konumların eşleştiğini kanıtlamaz. Uzman maskelerine
de aynı ölçüm kodu uygulandı. Uzmanlar tek tek kavşakları etiketlemedi.
Dört görüntü genelleme için sınırlıdır. Fiziksel kalibrasyon ve klinik yorum yoktur.
