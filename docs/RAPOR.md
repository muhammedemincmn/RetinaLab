# RetinaLab
## Klasik görüntü işleme ile retina damarlarının segmentasyonu ve morfolojik analizi

### Özet

Bu çalışmada retina fotoğraflarından damar haritası çıkarmak, damar uzunluğunu ve kavşak sayısını ölçmek için Python ve OpenCV tabanlı bir uygulama geliştirdik. Üç filtreyi aynı fotoğraflarda karşılaştırdık. DRIVE doğrulamasında ve STARE’de Frangi, CHASE_DB1’de Gabor en yüksek ortalama Dice skorunu verdi. Kavşakları ayrıca değerlendirdik. Kısa uç dallarını sayım dışında tutmak, dört DRIVE doğrulama görüntüsünde Frangi’nin ortalama mutlak kavşak sayısı hatasını 147,75’ten 23’e düşürdü.

### 1. Araştırma sorusu ve deney düzeni

Uzmanların elle çizdiği damar ağına klasik filtrelerle ne kadar yaklaşabiliriz? Piksel düzeyindeki örtüşme, uzunluk ve kavşak ölçümlerine nasıl yansır? Bu soruları incelemek için 88 özgün fotoğraf içeren üç veri setini kullandık.

- DRIVE’ın uzman maskeli 20 fotoğrafının 16’sında (21–36) yöntem başına 36 parametre birleşimini karşılaştırdık. Kalan dört fotoğrafı (37–40) doğrulamaya ayırdık. Uzman çizimi bulunmayan 20 test fotoğrafına başarı skoru vermedik.
- STARE’de 20 fotoğrafı AH ve VK çizimleriyle, CHASE_DB1’de 14 kişiye ait 28 göz fotoğrafını iki uzmanın maskeleriyle ayrı ayrı değerlendirdik. Her yöntemin aynı tahminini iki referansla karşılaştırdık. Bu nedenle dış testte 48 farklı fotoğraf vardır. Aynı kişinin iki gözü bağımsız örnekler olmayabilir.
- DRIVE’da verilen görüş alanını, diğer iki sette görüntünün en büyük aydınlık bölgesinden hesapladığımız alanı kullandık. Kenar etkisini azaltmak için işlem alanını 3 piksel daralttık. Puanlamayı daraltma öncesindeki alanda yaptık.

### 2. Yöntem

Yeşil kanala CLAHE (kontrast sınırı 2, 8 × 8 bölge), 3 × 3 medyan filtresi ve arka plan düzeltmesi (σ = 15 px) uyguladık. Üç yöntemde 1, 2 ve 3 piksel ölçeklerini kullandık. Frangi, ikinci türevlerden damar benzeri yapıları belirginleştirir. Gabor farklı yönlerdeki çizgisel dokulara, eşleşmiş filtre ise koyu Gauss kesitlerine yanıt verir. Son iki filtre 12 yönde çalışır.

Frangi’de alt eşiği 0,01 ve üst eşiği 0,04 olan histerezis, diğer iki yöntemde 0,12 sabit eşik kullandık. Bir piksel yarıçapla kapama yaptıktan sonra 30 pikselden küçük bileşenleri eledik. Filtre ayarlarını geliştirme grubunda seçtik ve dış testte değiştirmedik. Bu işlemlerde model eğitimi ve epoch yoktur.

### 3. Segmentasyon başarısı

Dice = 2TP / (2TP + FP + FN). Her görüntüyü ayrı puanlayıp grup içinde aritmetik ortalamayı aldık. ROC-AUC için eşik öncesi sürekli yanıtı kullandık. Kalın yazı satırdaki en yüksek Dice değerini gösterir.

| Grup | Fotoğraf | Frangi | Gabor | Eşleşmiş filtre |
|---|---:|---:|---:|---:|
| DRIVE doğrulama | 4 | **0,7410** | 0,7312 | 0,7073 |
| STARE AH | 20 | **0,6006** | 0,5666 | 0,5655 |
| STARE VK | 20 | **0,6013** | 0,5717 | 0,5871 |
| CHASE_DB1 uzman 1 | 28 | 0,4095 | **0,6700** | 0,6014 |
| CHASE_DB1 uzman 2 | 28 | 0,3925 | **0,6534** | 0,5879 |

CHASE_DB1’de Frangi’nin Dice değeri DRIVE doğrulamasına göre belirgin biçimde düştü. Sabit piksel ölçekleri ve tahmini görüş alanı farklı görüntü boyutlarında farklı etkiler yaratabilir. Deney bu etkenlerin paylarını ayrı ayrı göstermiyor.

Ön işleme ve segmentasyon için bu çalıştırmada görüntü başına ortalama süreler sırasıyla Frangi, Gabor ve eşleşmiş filtre için DRIVE’da 0,350 / 0,291 / 0,264 sn, STARE’de 0,354 / 0,336 / 0,303 sn, CHASE_DB1’de 0,839 / 0,737 / 0,720 sn oldu. Ölçümler dosya okuma, puanlama ve morfometrik analizi kapsamaz. Donanım ve işlem yükü süreleri etkiler.

### 4. İşlem adımlarının etkisi

Dört DRIVE doğrulama fotoğrafında her seferinde tek bileşeni değiştirdik. Aşağıdaki sayılar ortalama Dice değerleridir.

| İşlem | Frangi | Gabor | Eşleşmiş filtre |
|---|---:|---:|---:|
| Tam profil | 0,7410 | 0,7312 | 0,7073 |
| CLAHE kapalı | 0,7481 | 0,7165 | 0,7124 |
| Arka plan düzeltmesi kapalı | 0,7551 | 0,4033 | 0,4628 |
| Morfolojik temizleme kapalı | 0,7128 | 0,7330 | 0,7064 |
| Otsu | 0,4051 | 0,6961 | 0,6887 |
| Sabit eşik | 0,5025 | 0,7312 | 0,7073 |
| Histerezis | 0,7410 | 0,5652 | 0,4626 |

Alternatif sabit eşik Frangi’de 0,10, alternatif histerezis Gabor ve eşleşmiş filtrede 0,05 / 0,15 idi. Frangi’de yalnızca 0,04 üst eşiğini kullandığımızda Dice 0,7036 oldu. Alternatifleri yeniden optimize etmedik. Frangi’de arka plan düzeltmesini kapatmak Dice’ı yükseltse de ince damar merkezlerini yakalama oranını %76,29’dan %64,87’ye düşürdü.

### 5. Bölgesel hatalar

**Damar genişliği.** Uzman iskeletinde tahmini genişliği 3 piksele kadar olan merkezleri ince, diğerlerini kalın kabul ettik. DRIVE’da ince ve kalın merkezlerin yakalanma oranı Frangi’de %76,29 ve %97,46, Gabor’da %57,72 ve %97,32, eşleşmiş filtrede %63,08 ve %98,60 oldu. Bu oran yanlış pozitifleri cezalandırmaz. Aynı piksel sınırı farklı çözünürlüklerde aynı fiziksel kalınlığı göstermez.

**Kontrast.** Her veri setinde yeşil kanalın görüş alanı içindeki standart sapması grup medyanına eşit veya altında kalan fotoğrafları düşük kontrast grubuna aldık. STARE AH’de Frangi ortalama Dice değeri bu grupta 0,583, üst grupta 0,618 oldu. VK için değerler 0,564 ve 0,639 idi. DRIVE’da aynı yönde bir düşüş gözlemedik. Bu sınıflandırma yerel damar kontrastını doğrudan ölçmez.

**Optik disk çevresi.** DRIVE 37–40 için görsel incelemeyle yaklaşık (x,y) merkezlerini sırasıyla (473,288), (483,271), (100,261) ve (493,271) seçtik. Yarıçapı 50 piksel olan dairede ve kalan görüş alanında (FP + FN) / bölge piksel sayısını hesapladık. İç ve dış hata oranları Frangi’de %14,20 / %6,44, Gabor’da %22,13 / %6,30, eşleşmiş filtrede %23,12 / %7,67 oldu. Merkezlerin uzman doğrulaması yoktur. Bu keşifsel sonuç damar yoğunluğundan da etkilenir.

### 6. Uzunluk ve kavşak analizi

İskelet grafında yatay ve dikey kenarları 1, çaprazları √2 piksel saydık. Komşu kavşak piksellerini birleştirdik. Referans noktalarını uzman maskesine aynı iskelet algoritmasını uygulayarak elde ettik. Uzmanlar tek tek kavşakları ayrıca işaretlemedi.

Frangi için 0, 2, 3, 4, 5, 6, 8 ve 10 px sınırlarını yalnızca 16 geliştirme görüntüsünde karşılaştırdık. Beş piksel uzaklık içinde bire bir eşleşme sayısını en yüksek yapan eşlemeyi kullandık. F1 = 2 × eşleşme sayısı / (tahmin sayısı + referans sayısı). Geliştirme grubunda en yüksek ortalama F1’i 6 px verdi. Bu sınırdan kısa uç dallarını sayım dışı bıraktıktan sonra en az üç kolu kalan kavşakları koruduk. Maske ve toplam uzunluk sabit kaldı.

| DRIVE doğrulama ortalaması | Ham | Süzülmüş |
|---|---:|---:|
| Kavşak adayı | 306,75 | 182,00 |
| Referansla eşleşen | 108,00 | 101,25 |
| Mutlak sayı hatası | 147,75 | 23,00 |
| Konumsal F1 | 0,4742 | 0,6039 |

DRIVE-37’de ham sayı 433, süzülmüş sayı 247, referans 186 idi. Aynı örnekte tahmini uzunluk 12.041 px, referans uzunluğu 9.682 px idi. Filtre bazı geçerli eşleşmeleri de eledi. Bu kuralı diğer veri setlerinde doğrulamadık. Dört görüntüde önceki ham hataları görmüş olduğumuz için bu ek analiz keşifseldir.

### 7. Sonuç ve sınırlar

Uygulama, damar haritası ile sayısal ölçümleri birlikte incelemeye olanak veriyor. Veri seti değiştiğinde yöntem sıralaması değişti. Yalnızca piksel örtüşmesiyle kavşak ölçümüne güvenmek yeterli görünmüyor. Kopukluklar ve damar kesişmeleri sayımı etkiliyor. Fiziksel kalibrasyon olmadan uzunluk ve kalınlık piksel cinsindedir. Sistem tanı koymaz ve klinik kullanım için doğrulanmamıştır.

### Kaynaklar ve yeniden üretim

- [Veri setleri ve yerel kaynak kayıtları](../data/README.md), [Frangi](FRANGI.md), [filtre bankaları](FILTER_BANKS.md) ve [ölçüm tanımları](MORPHOMETRY.md).
- [Görüntü başına sonuçlar](results/study_images.csv), [ortalamalar](results/study_summary.csv), [ortam ve profil kayıtları](results/study.json), [kavşaklar](results/branches.csv) ve [disk bölgeleri](results/disk_region.csv).
- Proje kökünde `PYTHONPATH=src uv run python scripts/study.py` toplu sonuçları yeniden üretir. `scripts/branches.py` ve `scripts/disk_region.py` yerel DRIVE karşılaştırma klasörlerini kullanır.
