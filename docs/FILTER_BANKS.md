# Gabor ve Gaussian matched filter

İki yöntem bağımsız modüllerdir. Aynı `segment` hattında Frangi ile ortak ön
işleme, eşikleme, temizleme ve FOV değerlendirmesi kullanılır. Eğitilmiş model yoktur.

## Gabor

OpenCV `getGaborKernel` ile Gaussian zarf içinde kosinüs çekirdekleri oluşturulur.
Faz π seçilerek koyu damar merkezi negatif ağırlık alır. Varsayılan 12 yön,
0–180° arasında eşit aralıklıdır. Her yönde birden fazla sigma uygulanır.
Dalga boyu `sigma × wavelength_ratio`; varsayılan oran 4, zarfın en/boy oranı 0,5.
Çekirdek ortalaması çıkarılır; pozitif ağırlıkların toplamı 1'e normalize edilir.

## Matched filter

Damar kesitine uygun `-exp(-u²/(2σ²))` profili, damara paralel L uzunluğunda
tekrarlanır. Destek `|u|≤3σ, |v|≤L/2`; varsayılan L=9 pikseldir. Bu destek
içindeki ortalama çıkarılır ve pozitif ağırlık toplamı 1 yapılır. Döndürülen
çekirdeklerin köşeleri kesilmez. Varsayılan 12 yön kullanılır.

FDoG ile yanlış pozitif bastırma ve genetik algoritma mevcut uygulamaya dahil değildir;
bu yöntem yalın, sıfır ortalamalı çok yönlü Gaussian matched filter'dır.

## Ortak yanıt sözleşmesi

- Girdi koyu damarları koruyan uint8 gri görüntü ve bool FOV.
- FOV dışı en yakın iç pikselle doldurulur; siyah kenar artefaktı azaltılır.
- Açılar ve ölçekler üzerinde pozitif maksimum yanıt alınır.
- Negatif yanıtlar sıfırlanır; çıktı float32 [0,1], kalibre olasılık değildir.
- Görüntü başına maksimuma bölerek normalizasyon yapılmaz.
- Sabit FOV içeriğinde tam sıfır yanıt; FOV dışı tam sıfır.
- Kaynak çözünürlüğü korunur; ölçekler ve uzunluklar piksel birimindedir.

## Ayar seçimi ve karşılaştırma

```bash
uv run retinalab tune gabor data/manifests/drive_development.json
uv run retinalab tune matched_filter data/manifests/drive_development.json
```

Her yöntem için 36 aday: iki arka plan ayarı (sigma 15/0), iki ölçek kümesi
(1/2/3 ve 1/2/3/4) ve dokuz eşik seçeneği. Otsu; global 0,03/0,05/0,08/0,12/0,18;
histerezis (0,03;0,10), (0,05;0,15), (0,08;0,20). Diğer ayarlar sabittir.
Seçim sadece 16 etiketli geliştirme görüntüsünde ortalama Dice ile yapılır.
ROC-AUC eşik adaylarını ayırt etmediğinden arama iç döngüsünde hesaplanmaz;
son değerlendirme koşularında sürekli yanıttan tam olarak hesaplanır.

Her yöntemin profili farklı olabilir; bunlar aynı ortak kodla, yönteme göre
geliştirmede seçilmiş profillerin karşılaştırmasıdır. Frangi profili önceki
aşamada sabitlendi; yeni yöntemlerin doğrulama sonucuna göre değiştirilmez.

```bash
uv run retinalab compare data/manifests/drive_validation.json \
  --frangi configs/frangi_drive_v1.json \
  --gabor configs/gabor_drive_v1.json \
  --matched-filter configs/matched_filter_drive_v1.json
```

Her yöntem aynı manifestte sırayla çalışır; kimlik, fotoğraf, referans ve FOV
hashleri eşleşmezse karşılaştırma reddedilir. Karşılaştırma parametre araması yapmaz.
`comparison.csv` yöntem ortalamaları, `comparison.json` alt koşu yolları,
`request.json` kullanılan tam profiller, `comparison.png` aynı ilk görüntünün üç gerçek sonucudur.
Alt koşularda görüntü bazlı CSV, sürekli NPY yanıtlar, PNG ve metrikler korunur.

## Kaynaklar ve uygulama kökeni

- OpenCV resmi filtreleme/Gabor API'si:
  https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html
- Connor323 reposunun README'sindeki matched filter/FDoG yaklaşımı incelendi;
  repo MIT lisanslı olarak listelenir. Bu aşamada repo kodu kopyalanmadı, FDoG
  veya genetik algoritma uygulanmadı:
  https://github.com/Connor323/Eye-Fundus-Image-Segmentation
- Li-hr reposunda 2D Gaussian matched filter belirtilir; açık lisans doğrulanmadığı
  için kod alınmadı: https://github.com/Li-hr/retinal-vessel-segmentation

Çekirdekler bu projede yukarıdaki formüllerle bağımsız yazıldı.
