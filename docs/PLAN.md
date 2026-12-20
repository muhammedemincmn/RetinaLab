# RetinaLab geliştirme planı

## Sabit kapsam

Model eğitimi ve epoch yoktur. Frangi, Gabor ve Gaussian matched filter bağımsız
çalışır. Sonuçlar damar maskesi, morfolojik ölçümler ve akademik değerlendirmedir.
Tanı ve hastalık risk skoru üretilmez. Kalibrasyonsuz uzunluk/kalınlık piksel,
alan piksel² olarak sunulur. Gerçek veriler yerine üretilmiş veriler kullanılmaz.
Testlerdeki yapay küçük diziler yalnızca yazılım davranışını sınar; deney verisi değildir.

## Sıralı aşamalar ve geçiş koşulları

1. **Temel yapı ve veri sözleşmesi:** Python 3.11, kilitli ortam, RGB uint8 görüntü,
   bool maskeler, açık eşleştirme manifesti, ön işleme, birim testleri, gerçek retina
   ile ön işleme kontrolü. Başarı metriği üretmeden doğrulanır.
2. **Veri seti adaptörleri:** DRIVE, STARE, CHASE_DB1 dosyaları ve gözlemci seçimi.
   Eksik/çakışan eşleşmelerde hata; görüntü boyutunu değiştirmeden maskeleri doğrulama.
   Kaynaklar, kullanım koşulları ve referans repo lisansları kayda alınır.
3. **İlk uçtan uca sonuç:** Frangi → FOV içi eşikleme → temizleme → maske.
   Gerçek görüntüde kontrol ve referans maske ile FOV içi metrikler.
4. **Diğer yöntemler:** Çok açılı/ölçekli Gabor ve sıfır ortalamalı Gaussian matched
   filter. Aynı giriş, ön işleme, değerlendirme ve çıktı sözleşmesiyle karşılaştırma.
5. **Morfolojik analiz:** Ağırlıklı iskelet uzunluğu (yatay/dikey 1, çapraz √2),
   distance transform tabanlı yaklaşık kalınlık, yoğunluk, uçlar ve graf yapısı.
   Komşu kavşak piksellerini tek düğüm olarak birleştirme; kavşakları gerçek damar
   kesişmelerinden ayırmanın sınırlılıklarını açıklama. Ardından kıvrımlılık,
   dallanma açıları ve fraktal boyut; tanımları ve geçersiz durumları belgelemek.
6. **Deneyler:** Görüntü bazlı geliştirme/doğrulama/test ayrımı. DRIVE test sabit;
   STARE ve CHASE_DB1 üzerinde yeniden ayar yapmadan genelleme. Sabit ayarlar,
   veri kimlikleri, sürümler, çalışma süreleri, görüntü bazlı sonuçlar ve özet CSV.
   CLAHE/arka plan/temizleme/histerezis ablation deneyleri. İnce damar ve optik disk
   hata analizi için bölge tanımlarını açıkça belirleme; olmayan anotasyonları uydurmama.
7. **Türkçe Streamlit arayüzü:** Ana analiz/ara aşamalar, damar ölçümleri,
   algoritma karşılaştırması ve akademik deneyler. PNG/CSV dışa aktarma.
   Referanssız görüntüde doğruluk metriklerini gizleme. Taslak ekranlardaki sayıları
   gerçek sonuçlar yerine kullanmama.
8. **Son doğrulama:** Tam veri setlerinde deney, hata durumları, kurulum ve kullanım
   belgeleri; gerçek ekran görüntüleri ve sunum materyalleri.

## Mimari

```text
src/retinalab/
  io.py                 RGB görüntü ve maske okuma/yazma
  datasets.py           açık manifest, örnek ve maske doğrulama
  preprocessing.py      yeşil kanal, FOV, CLAHE, gürültü/arka plan
  cli.py                arayüzden bağımsız çalıştırma ve kayıt
  algorithms/           Frangi, Gabor, matched filter (sonraki aşama)
  segmentation/         eşikleme ve morfoloji (sonraki aşama)
  morphometry.py        iskelet, grafik ve ölçümler
  measurement_report.py kayıtlı maskelerden rapor üretimi
  evaluation/           FOV içi metrikler ve deneyler (sonraki aşama)
app.py                  Streamlit başlangıç dosyası (retinalab.dashboard)
tests/                  anlamlı birim ve entegrasyon testleri
data/                   yerel görüntüler, maskeler ve manifestler (Git dışı)
outputs/                gerçek koşuların çıktıları (Git dışı)
```

## Doğruluk ilkeleri

- Uzman damar maskesi ile FOV maskesi farklı veri türleridir; birbirine karıştırılmaz.
- Verilen FOV korunur. Tahmini FOV kullanılırsa çıktıda açıkça belirtilir.
- ROC-AUC, eşiklenmemiş sürekli yanıtla; diğer metrikler bool maskelerle hesaplanır.
- Sensitivity=Recall, ikili Dice=F1 eşdeğerlikleri arayüzde açıklanır.
- Test görüntüleri parametre seçimine dahil edilmez; sonuçlar görüntü başına raporlanır.
- Segmentasyon hataları morfolojik ölçümlere yansır; maskeden ölçülen değerler
  anatomik gerçekliğin hatasız ölçümü olarak sunulmaz.
- Zamanlar ölçülmeden, referanslar karşılaştırılmadan başarı iddiası yapılmaz.
- Farklı tarihler arasında karşılaştırma hizalama/kalibrasyon doğrulanmadan yapılmaz;
  bu aşamada otomatik takip veya hastalık ilerleme çıktısı taahhüt edilmez.
