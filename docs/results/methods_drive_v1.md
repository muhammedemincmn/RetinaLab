# Frangi, Gabor ve matched filter — ilk karşılaştırma

2 Aralık 2026. Tablolar gerçek görüntü işleme koşularından hesaplandı.

## Protokol

DRIVE-21–36: 16 geliştirme görüntüsü; her yöntemin ayarı bu bölümde seçildi.
DRIVE-37–40: 4 doğrulama görüntüsü; üç profil de bu bölüm görülmeden sabitlendi.
Gabor ve matched filter için 36'şar aday, Frangi için önceki aşamada 36 aday
değerlendirildi. Seçim ölçütü görüntü başına ortalama Dice; arama ayrıntıları
`docs/FRANGI.md` ve `docs/FILTER_BANKS.md` içinde.

STARE, CHASE_DB1 ve DRIVE test kullanılmadı. Dört görüntü üzerindeki farklar
genel bir üstünlük veya klinik başarı kanıtı olarak yorumlanamaz.

## Seçilen profiller

- Frangi: sigma 1/2/3, histerezis 0,01/0,04; önceki profil korundu.
- Gabor: sigma 1/2/3, 12 yön, dalga boyu oranı 4, en/boy 0,5, global eşik 0,12.
- Matched filter: sigma 1/2/3, 12 yön, uzunluk 9 piksel, global eşik 0,12.

Üçünde CLAHE 2,0; medyan 3; arka plan sigma 15; kapama yarıçapı 1;
en küçük bileşen 30 piksel. Eşikler her yöntemin yanıtı için geliştirmede seçildi.
Bu karşılaştırma aynı eşik değerinin üç farklı yanıta dayatıldığı bir deney değildir.

## Geliştirme — 16 görüntü, görüntü başına ortalama

| Yöntem | Dice | IoU | Duyarlılık | Precision | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Frangi | 0,7032 | 0,5454 | 0,7051 | 0,7124 | 0,8807 |
| Gabor | 0,7132 | 0,5578 | 0,7161 | 0,7269 | 0,9339 |
| Matched filter | 0,6985 | 0,5418 | 0,7693 | 0,6556 | 0,9334 |

## Ayrı doğrulama — 4 görüntü, görüntü başına ortalama

| Yöntem | Dice | IoU | Duyarlılık | Precision | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Frangi | 0,7410 | 0,5889 | 0,7849 | 0,7028 | 0,9099 |
| Gabor | 0,7312 | 0,5764 | 0,7657 | 0,7019 | 0,9456 |
| Matched filter | 0,7073 | 0,5472 | 0,8147 | 0,6261 | 0,9484 |

Sürekli yanıttan AUC ile seçilmiş eşiğin Dice'ı farklı özellikleri ölçer;
matched filter'ın daha yüksek AUC ve daha düşük Dice vermesi tutarsızlık değildir.
Bu koşuda matched filter daha fazla referans damar pikseli yakalarken daha fazla
yanlış pozitif üretti. Bazı ince damarlar üç yöntemde de kaçıyor.

Görüş alanı veri setinin orijinal FOV maskesidir; daraltılmış işlem maskesi
değerlendirme alanı olarak kullanılmadı. Referans hiçbir filtreye girdi verilmedi.

## Çalışma süreleri

Doğrulamada ortalama ön işleme+segmentasyon: Frangi 0,259 sn, Gabor 0,246 sn,
matched filter 0,244 sn. Yöntemler sırayla aynı makinede çalıştırıldı; ilk
çekirdek oluşturma/önbellek ve sistem yükü etkileri var. Bunlar sınırlı koşu
gözlemleridir, kapsamlı hız benchmark'ı değildir. Dosya okuma, metrik hesabı ve
PNG yazma süreleri dahil değildir.

## Kayıtlar

- Gabor araması: `outputs/tuning-gabor-20261202T144039-746794Z/`.
- Matched filter araması: `outputs/tuning-matched_filter-20261202T144158-016321Z/`.
- Geliştirme karşılaştırması: `outputs/comparison-20261202T144250-485466Z/`.
- Doğrulama karşılaştırması: `outputs/comparison-20261202T144323-523838Z/`.
- Profiller ve seçim kayıtları: `configs/*_drive_v1.json`, yanlarındaki provenance kayıtları.
- Bu klasörde `methods_drive_v1_development.csv`, `methods_drive_v1_validation.csv`
  yöntem ortalamaları; `_images.csv` dosyaları görüntü başına sonuçlardır.

Karşılaştırma görseli sıralamadaki ilk örnek DRIVE-37'yi gösterir, ortalama başarı
gibi sunulmaz. Eski Frangi koşusunun 16 geliştirme görüntüsündeki tüm sürekli
yanıtları ve metrikleri yeni ortak hatla birebir aynı bulundu.
