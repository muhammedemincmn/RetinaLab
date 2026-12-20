# Yerel veri ve kaynak takibi

DRIVE ana geliştirme verisidir; STARE ve CHASE_DB1 ayrı genelleme deneyleri için
kullanılacaktır. Üçüncü taraf kopyalarının kaynak bilgileri ayrıca tutulur.

## Mevcut veri durumu — 2 Aralık 2026

- **CHASE_DB1:** Kullanıcının sağladığı klasörden 28 JPG ve iki uzmanın toplam
  56 PNG maskesi doğrulandı. Tüm görüntüler 999×960; boyutlar değiştirilmedi.
  Dosyalar `raw/CHASE_DB1/` altına SHA-256 doğrulamasıyla kopyalandı. Kaynak
  Downloads klasöründe korunur. Kaynak kaydı: `metadata/chase_db1_source.json`;
  boyut/maske kontrolü: `metadata/chase_db1_validation.json`. Resmi kaynak
  sayfasında CC BY 4.0 belirtilir; atıf DOI: `10.1109/TBME.2012.2205687`.
  Resmi arşivle bağımsız checksum karşılaştırması yapılmamıştır.
- **STARE:** Kullanıcının `Downloads/STARE/1stare_doktor_20goruntu/` altındaki
  `stare-images` klasöründen 20 retina fotoğrafı, `labels-ah` ve `labels-vk`
  klasörlerinden iki uzmanın toplam 40 damar maskesi doğrulandı. Tamamı 700×605;
  maskeler ikili. Kaynaklar korunarak `raw/STARE/` altına SHA-256 kontrolüyle kopyalandı.
  Kaynak: `metadata/stare_source.json`; kontrol: `metadata/stare_validation.json`.
  Aynı üst klasördeki 397 ham fotoğraf deney manifestine alınmadı. Etiketli alt
  kümenin 20 fotoğrafı, geniş koleksiyondaki aynı kimlikli dosyalarla birebir aynı.
  Eski ham koleksiyon envanteri `metadata/stare_kaggle_inventory.json` tarihsel kayıt
  olarak korunur. Resmi arşivle birebir kimlik/lisans doğrulaması tamamlanmadı.
- **DRIVE:** Kullanıcının Kaggle `andrewmvd` kopyasından 40 RGB TIFF, 40 FOV
  GIF ve yalnızca training bölümüne ait 20 uzman GIF maskesi doğrulandı.
  Tamamı 565×584 piksel. Dosyalar `raw/DRIVE/` altına özgün baytları ve SHA-256
  kontrolleriyle aktarıldı. Resmi arşivle birebir checksum ve lisans doğrulaması
  yapılmadı; bu durum `metadata/drive_source.json` içinde açıkça kaydedildi.
  Boyut/maske kontrolü: `metadata/drive_validation.json`.

## DRIVE ayrımı ve test etiketi sınırı

Resmi DRIVE açıklaması 20 training / 20 test görüntüsünü ve tüm görüntüler için
FOV maskelerini belirtir. Güncel resmi açıklamada test damar etiketleri paylaşılmaz:
https://drive.grand-challenge.org/DRIVE/

Yerel kopyada da test uzman maskeleri yoktur. `test/mask/` damar referansı değil,
görüş alanı maskesidir. Bu 20 görüntüde yerel Dice/IoU hesaplanmayacak.
Gerektiğinde resmi değerlendirme hizmeti ayrı olarak ele alınabilir;
hiçbir görüntü veya tahmin otomatik olarak harici hizmete gönderilmez.

Performansa bakılmadan sabitlenen yerel ayrım:

- `drive_development.json`: 21–36 kimlikleri, 16 etiketli görüntü.
- `drive_validation.json`: 37–40 kimlikleri, 4 etiketli görüntü.
- `drive_test.json`: 01–20 kimlikleri, 20 referanssız test görüntüsü; özgün ayrım korunur.

Parametre seçimi yalnızca geliştirme/doğrulama bölümünde yapılır. Dış test
başarısı için etiketli CHASE_DB1 ve STARE kullanılabilir.
Yerel ayrım model eğitimi anlamına gelmez. DRIVE TIFF dosyaları arasındaki birebir
aynı piksel içerikleri de kontrol edilir; yinelenen içerik varsa import hata verir.

```bash
uv run retinalab import-drive "/tam/yol/DRIVE"
uv run retinalab validate-manifest data/manifests/drive_development.json
uv run retinalab validate-manifest data/manifests/drive_validation.json
uv run retinalab validate-manifest data/manifests/drive_test.json
```

## STARE: iki ayrı uzman referansı

```bash
uv run retinalab import-stare "/tam/yol/STARE"
uv run retinalab validate-manifest data/manifests/stare_ah.json
uv run retinalab validate-manifest data/manifests/stare_vk.json
```

`import-stare` iç içe klasörlerdeki etiketli alt kümeyi bulur; birden fazla aday,
eksik veya fazla kimlik, boyut uyuşmazlığı ve ikili olmayan maskelerde hata verir.

- `stare_ah.json`: aynı 20 görüntü, AH uzmanının maskeleri; ana referans.
- `stare_vk.json`: aynı 20 görüntü, VK uzmanının maskeleri; ayrı ikincil referans.

Bu iki liste 40 bağımsız retina görüntüsü değildir. Maskeler birleştirilmez ve
sonuçları daha iyi göstermek için sonradan uzman seçilmez. Yöntemler iki uzmana
karşı ayrı değerlendirilebilir. Tüm örnekler `test` olarak ayrıldı; parametre
ayarlamak için kullanılmayacak. Hazır FOV maskesi yoktur; damar maskeleri FOV
yerine kullanılmaz. Gerektiğinde FOV tahmini ayrıca kaydedilecek.

CHASE_DB1 hazır FOV maskesi içermez. Uzman damar maskesi FOV yerine kullanılmaz.
Gerekirse tahmini FOV ayrı kaydedilir. İki uzman ayrı manifestlerde bulunur; 28
fotoğraf 56 bağımsız örnekmiş gibi sayılmaz. Bütün CHASE_DB1 örnekleri dış test
olarak ayrıldı, parametre ayarlamada kullanılmayacak.

```bash
uv run retinalab import-chase "/tam/yol/CHASEDB1"
uv run retinalab validate-manifest data/manifests/chase_db1_observer1.json
uv run retinalab validate-manifest data/manifests/chase_db1_observer2.json
```

`import-chase` iki uzmanı da okur, ikili maske ve görüntü boyutlarını denetler;
eksik/farklı dosyada hata verir. Aynı içerikle yeniden çalıştırılabilir, farklı
mevcut dosyaların üzerine yazmaz. Birinci uzman ana referans, ikinci uzman
ayrı bir ikincil karşılaştırma olarak tutulur.

- DRIVE: https://drive.grand-challenge.org/Download/
- STARE: https://cecas.clemson.edu/~ahoover/stare/
- CHASE_DB1: https://researchinnovation.kingston.ac.uk/en/datasets/chasedb1-retinal-vessel-reference-dataset-4/

İlk kontrol görüntüsü scikit-image `data.retina()` içindeki gerçek fundus
fotoğrafıdır. Veri seti adaptörlerinin veya başarı deneylerinin yerine geçmez.
Kaynak: https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina
Bu görüntüyle referans maske verilmediğinden Dice/IoU üretilmez.

## Açık eşleştirme manifesti

JSON dosyasının yolu görüntü yolları için köktür. Maskeler isteğe bağlıdır.
Gözlemci seçimi `reference` alanında belirli bir dosyaya işaret edilerek yapılır.

```json
[
  {
    "id": "drive-21",
    "dataset": "DRIVE",
    "split": "development",
    "image": "DRIVE/training/images/21_training.tif",
    "reference": "DRIVE/training/1st_manual/21_manual1.gif",
    "fov": "DRIVE/training/mask/21_training_mask.gif"
  }
]
```

`split`: `development`, `validation`, `test` veya `unassigned`.
Henüz uyarlanabilir parametre seçimi yoktur. Dosya adı sırasına göre sessizce
eşleştirme yapılmaz. FOV ve referans maskeleri ikili 0/1 veya 0/255 olmalıdır;
gri/renkli etiketler yanlış eşiklenmek yerine hata verir.
