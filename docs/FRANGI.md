# İlk Frangi segmentasyon hattı

Model eğitimi içermez. Filtreleme, eşikleme ve morfolojik temizleme ayrı modüllerdir.

## Çalıştırma

```bash
uv run retinalab segment data/manifests/drive_development.json --config configs/frangi_baseline.json
```

Tek örnek:

```bash
uv run retinalab segment data/manifests/drive_development.json --sample DRIVE-21 --config configs/frangi_baseline.json
```

Yüklenen manifest hiçbir şekilde değiştirilmez. `outputs/frangi-.../` her koşuya
ayrı dizindir. Aynı parametreler her görüntüye uygulanır; Otsu'nun görüntüden
eşik çıkarması referans maskesi kullanmaz.

## Yöntem

1. Yeşil kanal → isteğe bağlı CLAHE → medyan filtre → isteğe bağlı arka plan düzeltme.
2. FOV dışını en yakın FOV değeriyle doldurma, siyah kenarların filtre etkisini azaltır.
3. Çok ölçekli Frangi: koyu damarlar için `black_ridges=True`. Ölçekler piksel birimindedir.
4. Otsu/global/histerezis; histogram ve bağlantılar işlem maskesiyle sınırlandırılır.
5. İsteğe bağlı açma/kapama ve 8-komşuluklu küçük bileşen temizliği.
6. Referans mevcutsa **orijinal FOV'un tamamında** değerlendirme. Daraltılan işlem
   kenarındaki kaçırılmış damarlar da hata sayılır.

Frangi yanıtı damar olasılığı olarak kalibre edilmemiştir. `response.npy` sürekli
float32 yanıtı kayıpsız saklar; ROC-AUC bu diziden hesaplanır. `response.png`
yalnızca 8-bit gösterimdir, AUC hesabında kullanılmaz. Önizleme panelinin görsel
kontrastı maksimum yanıta göre ölçeklenir; bu işlem kaydedilen sayısal yanıtı değiştirmez.

## Çıktılar

- `run.json`: parametreler, ortam, manifest ve dosya SHA-256 bilgileri, işlem durumu.
- `metrics.csv`: görüntü başına metrikler ve ön işleme+filtre+segmentasyon süresi.
- `summary.json`: her metriğin görüntü başına aritmetik ortalaması ve geçerli örnek sayısı.
- `sample-001/` vb.: ara aşamalar, sürekli yanıt, ikili maske, renkli damar haritası,
  varsa uzman referansı ve hata haritası. Kimlik → klasör eşleşmesi `run.json` içindedir.
- İlk örnekte `preview.png`: orijinal, yanıt, maske, referans, overlay ve hatalar.

Hata haritası: beyaz TP, kırmızı FP, mavi FN; siyah TN veya FOV dışı.
Karışıklık matrisi düzeni `[[TN, FP], [FN, TP]]` olarak ayrıca kaydedilir.
Referanssız görüntünün metrikleri null, CSV hücreleri boş kalır.
Sensitivity=Recall, ikili Dice=F1. Paydası sıfır precision/sensitivity/specificity
null'dır; her iki maske boşsa Dice/IoU=1, referans tek sınıfsa ROC-AUC=null kabul edilir.

## Parametre seçiminin sınırı

```bash
uv run retinalab tune-frangi data/manifests/drive_development.json
```

Bu komut önceden tanımlı 36 adayı yalnız etiketli `development` kayıtlarında
karşılaştırır: arka plan sigma 15/0, Frangi ölçekleri 1–3/1–4 ve dokuz eşikleme
seçeneği. Diğer ayarlar sabittir. Görüntü başına ortalama Dice'a göre seçim yapılır.
Aramanın tüm adayları ve görüntü bazlı sonuçları CSV/JSON, seçilen parametreler
`selected_config.json` olarak saklanır. `validation`, `test`, `unassigned` veya
referanssız örnekler reddedilir. Seçim başarısı genelleme/test başarısı değildir.

Seçilen dosyayla ayrı doğrulama koşusu:

```bash
uv run retinalab segment data/manifests/drive_validation.json --config outputs/tuning-frangi-KOSU/selected_config.json
```

Bu ilk hattın sabit eşikleri daha yüksek çözünürlüklü CHASE_DB1'e ölçek uyarlaması
gerektirebilir; testte yeniden ayar yapmak yerine ayrı deney tasarımı gerekir.
Henüz damar uzunluğu, kalınlığı veya dallanma ölçümü yapılmaz.

## Teknik kaynaklar

- https://scikit-image.org/docs/stable/api/skimage.filters.html#skimage.filters.frangi
- https://scikit-image.org/docs/stable/api/skimage.filters.html#skimage.filters.apply_hysteresis_threshold
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html
