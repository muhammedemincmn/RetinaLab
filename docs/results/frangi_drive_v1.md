# İlk gerçek Frangi sonuçları — 2 Aralık 2026

Bu rapor gerçek retina fotoğrafları ve uzman maskelerinden hesaplandı.
Temsili tasarım ekranlarındaki sayılar kullanılmadı.

## Protokol

- Başlangıç ayarı: `configs/frangi_baseline.json` (Frangi + Otsu).
- 21–36 kimlikli 16 DRIVE geliştirme görüntüsünde, önceden tanımlı 36 aday
  karşılaştırıldı. Seçim ölçütü görüntü başına ortalama Dice.
- Seçilen profil: `configs/frangi_drive_v1.json`. CLAHE 2,0; medyan 3;
  arka plan sigma 15; Frangi sigma 1/2/3; histerezis 0,01/0,04;
  açma kapalı, kapama yarıçapı 1, en küçük bileşen 30 piksel.
- Seçim tamamlandıktan sonra profil sabitlenerek, seçimde hiç kullanılmayan
  37–40 kimlikli 4 DRIVE doğrulama görüntüsünde bir kez çalıştırıldı.
- DRIVE test, STARE ve CHASE_DB1 bu seçim veya değerlendirmede kullanılmadı.
- Değerlendirme orijinal, veri setiyle verilen FOV'un tamamında; ROC-AUC
  kayıpsız float32 Frangi yanıtından yapıldı. Özetler görüntü başına aritmetik ortalama.

## Ölçülen sonuçlar

| Koşu | Görüntü | Dice | IoU | Duyarlılık | Precision | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Başlangıç / geliştirme | 16 | 0,3638 | 0,2247 | 0,2264 | 0,9661 | 0,8807 |
| Seçilen profil / geliştirme | 16 | 0,7032 | 0,5454 | 0,7051 | 0,7124 | 0,8807 |
| Seçilen profil / doğrulama | 4 | 0,7410 | 0,5889 | 0,7849 | 0,7028 | 0,9099 |

Geliştirme başarısı parametre seçiminde kullanıldığı için bağımsız test başarısı
olarak sunulmaz. Dört görüntülük doğrulama kümesi küçüktür; dış veri seti
genellemesi henüz ölçülmedi. Validation görüldükten sonra bu profil değiştirilmedi.

Doğrulama koşusunda ortalama ön işleme+segmentasyon süresi 0,276 sn/görüntü,
geliştirmede 0,265 sn/görüntü ölçüldü. Bu koşular aynı anda çalıştırıldı; bu nedenle
süreler kontrollü bir algoritma hız karşılaştırması değildir. Yükleme, değerlendirme,
PNG yazımı ve önizleme üretimi bu süreye dahil değildir.

## Dosyalar

- Arama: `outputs/tuning-frangi-20261202T131622-773764Z/`.
- Başlangıç koşusu: `outputs/frangi-20261202T131356-965547Z/`.
- Seçilen profil/geliştirme: `outputs/frangi-20261202T131731-872386Z/`.
- Seçilen profil/doğrulama: `outputs/frangi-20261202T131731-257877Z/`.
- Görüntü bazlı CSV kopyaları bu klasörde: `frangi_drive_v1_development.csv`,
  `frangi_drive_v1_validation.csv`.
- DRIVE-37 gerçek önizleme: doğrulama koşusunun `sample-001/preview.png` dosyası.

## Gözlenen sınırlılıklar

Başlangıç Otsu profili damarların çoğunu kaçırıyordu. Histerezis, daha düşük
yanıtlı bağlantılı damarları koruyarak duyarlılığı artırdı. Bazı bölgelerde
damar olmayan çizgisel doku da maskeye giriyor; bazı ince damarlar hâlâ kaçıyor.
Bu hatalar gelecekteki uzunluk/dallanma ölçümlerini de etkileyebilir.

Henüz uzunluk, dallanma sayısı, kalınlık veya klinik yorum üretilmedi.

## Yeniden çalıştırma

```bash
uv run retinalab segment data/manifests/drive_development.json --config configs/frangi_drive_v1.json
uv run retinalab segment data/manifests/drive_validation.json --config configs/frangi_drive_v1.json
```

Aynı ortam/kaynaklar ve parametrelerle sayısal sonuçların tekrar elde edilmesi
beklenir; çalışma süreleri makine yüküne göre değişir.
