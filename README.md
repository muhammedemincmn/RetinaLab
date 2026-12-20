# RetinaLab

Retina fotoğraflarında klasik görüntü işleme ile kan damarı segmentasyonu ve
morfolojik damar analizi. Türkçe, yerel ve GPU gerektirmeyen bir akademik prototip.
Yapay zekâ modeli, model eğitimi ve epoch yoktur. Tanı veya hastalık risk skoru üretmez.

[Proje raporu](docs/RAPOR.md) · [Toplu deney tablosu](docs/results/study_summary.csv)

## Hızlı başlangıç

Python 3.11 ve [uv](https://docs.astral.sh/uv/getting-started/installation/) ile kurulum

```bash
git clone https://github.com/muhammedemincmn/RetinaLab.git
cd RetinaLab
uv sync --locked
uv run streamlit run app.py
```

[Uygulamayı açın](http://127.0.0.1:8501). Veri seti kurmadan **Örnek retina**
seçeneğiyle başlayabilirsiniz. Bu fotoğraf [scikit-image](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina)
paketinden gelir ve uzman maskesi içermez. Kapatmak için terminalde Ctrl+C kullanın.

Ham görüntüler ve uzman maskeleri depoya dahil değildir.
[Veri hazırlama kılavuzu](data/README.md) ile kendi yerel kopyalarınızı ekleyebilirsiniz.

## Deney sonuçları

16 DRIVE görüntüsünde seçilen sabit ayarlarla ölçülen ortalama Dice katsayıları

| Grup | Fotoğraf | Frangi | Gabor | Eşleşmiş filtre |
|---|---:|---:|---:|---:|
| DRIVE doğrulama | 4 | **0,7410** | 0,7312 | 0,7073 |
| STARE AH | 20 | **0,6006** | 0,5666 | 0,5655 |
| STARE VK | 20 | **0,6013** | 0,5717 | 0,5871 |
| CHASE_DB1 uzman 1 | 28 | 0,4095 | **0,6700** | 0,6014 |
| CHASE_DB1 uzman 2 | 28 | 0,3925 | **0,6534** | 0,5879 |

İki uzman aynı görüntüleri ayrı ayrı değerlendirdi. Dış testte 48 özgün fotoğraf var.
[Ölçüm tanımları](docs/MORPHOMETRY.md) ve [yöntemler](docs/FILTER_BANKS.md)
kavşak sayımı, uzunluk ve kalınlık tahminlerinin sınırlarını açıklar.

## Yerel arayüz

Proje klasöründe `uv run streamlit run app.py` komutuyla başlatın.
[RetinaLab](http://127.0.0.1:8501) yalnızca yerel bilgisayarda açılır.

- Ana Analiz ekranında seçimler otomatik uygulanır. Fotoğraf yüklemek için
  veri seti listesinin son seçeneğini kullanın. Görüntü sınırı 4 megapikseldir.
- Damar Ölçümleri ekranında kavşakları ve uçları açıp kapatabilir,
  ölçümleri CSV, maskeyi ve iskeleti PNG olarak indirebilirsiniz.
- Algoritma Karşılaştırma ve Akademik Deneyler sabit DRIVE v1 profillerini
  kullanır. Uzman maskesi yoksa referans gerektiren sonuçlar gösterilmez.
- Veri setleri sekmesindeki DRIVE, STARE ve CHASE_DB1 ortalamaları kayıtlı CSV dosyalarından gelir.
  ROC, hata analizi ve bileşen deneyi seçili tek görüntüyü kullanır.
  STARE ve CHASE_DB1 uzmanları ayrı seçimlerdir.

### Görüntü inceleme ve rapor

- Ana Analiz ekranında sürgünün solunda orijinal, sağında seçili aşama bulunur.
  Küçük resimlerden birini seçince yakınlaştırma ve konum korunur. Dar ekranlarda
  aşamalar yatay kaydırılır. Tek görüntü düğmesi seçilen aşamayı tüm alana yayar.
- Çift tıklayarak bir noktayı büyütün veya + ve − düğmeleriyle 1–8 kat arasında
  geçiş yapın. Yakınlaşınca sürükleyin. Klavyeyle görüntüye odaklanıp yön
  tuşlarını kullanın. Sürgüde sol ve sağ oklar ayırıcıyı taşır.
- Ham ve süzülmüş kavşaklar ayrı gösterilir. Damar Ölçümleri ekranındaki
  işaretleme seçimi yalnız gösterilen kavşakları değiştirir.
- Her iki ekrandan **Görselli PDF raporunu indir** ile geçerli ayarların
  raporunu alın. PDF tam görüntüyü içerir. Yüklemelerde dosya adı yerine
  piksel verisinden türetilen kısa kimlik kullanılır. Uzman maskesi yoksa
  başarı skoru verilmez. PDF retina fotoğrafı içerdiği için paylaşmadan önce
  içeriği kontrol edin.
- Sağ üst ⋮ menüsünden System, Light veya Dark seçilebilir.
  Streamlit 1.68 veya üzeri gerekir.

## Deneyleri yeniden çalıştırma

Yerel veriler ve manifestler hazır olduğunda proje kökünde çalıştırın.
Bu komutlar sonuç CSV dosyalarını yeniden yazar. Çalışma süreleri değişebilir.

```bash
PYTHONPATH=src uv run python scripts/study.py
PYTHONPATH=src uv run python scripts/branches.py
PYTHONPATH=src uv run python scripts/disk_region.py
```

Kavşak ve disk deneyleri eski DRIVE çıktıları yoksa sabit profillerle yeniden
karşılaştırma yapar. Kavşak filtresi yalnız Frangi için DRIVE üzerinde sınandı.

## İlk damar segmentasyonu

```bash
uv run retinalab segment data/manifests/drive_development.json --config configs/frangi_baseline.json
```

Çıktı gerçek filtre yanıtı, damar maskesi, overlay, hata haritası ve görüntü başına
Dice/IoU/duyarlılık/ROC-AUC gibi metrikleri içerir. Referans yoksa başarı skoru
hesaplanmaz. Ayrıntılar ve geliştirme verisine sınırlı parametre seçimi:
[docs/FRANGI.md](docs/FRANGI.md). Başlangıç profili optimize edilmiş sonuç değildir.

Geliştirme verisinde seçilip sabitlenen ilk profil:

```bash
uv run retinalab segment data/manifests/drive_validation.json --config configs/frangi_drive_v1.json
```

İlk 4 görüntülük doğrulamada ortalama Dice 0,741 ve IoU 0,589 ölçüldü;
bu değerler dış test veya klinik başarı olarak yorumlanmaz.
Gerçek sonuçlar ve seçim protokolü: [docs/results/frangi_drive_v1.md](docs/results/frangi_drive_v1.md).

## Üç yöntemi karşılaştırma

```bash
uv run retinalab compare data/manifests/drive_validation.json \
  --frangi configs/frangi_drive_v1.json \
  --gabor configs/gabor_drive_v1.json \
  --matched-filter configs/matched_filter_drive_v1.json
```

Geliştirme bölümünde seçilmiş ve doğrulamadan önce sabitlenmiş üç profil kullanılır.
Komut parametre araması yapmaz; aynı görüntülerde yöntem başına metrikler,
gerçek maske/hata karşılaştırması ve CSV üretir. Yöntemler:
[docs/FILTER_BANKS.md](docs/FILTER_BANKS.md). Ölçülen sonuçlar:
[docs/results/methods_drive_v1.md](docs/results/methods_drive_v1.md).

## Kurulum — macOS Apple Silicon

`uv` yüklü olmalıdır: https://docs.astral.sh/uv/getting-started/installation/

Proje klasöründe:

```bash
uv python install 3.11
uv sync --locked
uv run retinalab doctor
```

`uv.lock` kesin bağımlılık sürümlerini kaydeder; `.venv` sistem Python'undan ayrıdır.
OpenCV'nin headless paketi kullanılır; masaüstü pencere bağımlılığı gerekmez.

macOS'ta bu ortamın ilk kurulumunda paket yolunu tanıtan `.pth` dosyasının
gizli dosya bayrağı nedeniyle Python tarafından atlandığı görüldü ve düzeltildi.
Yeniden kurulumdan sonra `ModuleNotFoundError: retinalab` görülürse:

```bash
chflags nohidden .venv/lib/python3.11/site-packages/_editable_impl_retinalab.pth
uv run retinalab doctor
```

Alternatif, Python 3.11 ile pip kurulumu:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
```

## Gerçek görüntüyle ilk kontrol

```bash
uv run python scripts/prepare_sample.py
uv run retinalab preprocess data/sample/retina.png
```

Örnek, scikit-image'ın gerçek insan retinası fotoğrafıdır; yapay görüntü değildir.
Kaynak/CC0 lisans bilgisi `data/sample/source.json` dosyasında saklanır.
Bu örnek DRIVE/STARE/CHASE_DB1 deneylerinin yerine geçmez; referans maskesi yoktur.

Kendi görüntünüz için:

```bash
uv run retinalab preprocess "/tam/yol/retina.tif" --fov "/tam/yol/fov.gif"
```

FOV verilmezse yaklaşık FOV çıkarılır ve `fov_source: estimated` olarak işaretlenir.
Bu tahmin retina doğrulaması değildir; görüntü üzerinde kontrol edilmelidir.
Destek: tek kareli opak 8-bit RGB/gri PNG, JPEG, TIFF, BMP, PPM ve paletli GIF;
ayrıca 1-bit ikili PNG maskeler.
16-bit, şeffaf veya çok kareli girdiler sessizce dönüştürülmeden reddedilir.

`outputs/preprocess-…/` içinde:

- `original.png`: RGB kaynak.
- `green.png`: yeşil kanalın gri tonlu gösterimi.
- `contrast.png`: CLAHE sonucu.
- `denoised.png`: medyan filtre sonucu.
- `corrected.png`: aydınlatması düzeltilmiş görüntü; damarlar koyu kalır.
- `fov.png`: verilen veya tahmini görüş alanı.
- `processing_mask.png`: yalnızca işlem için daraltılan alan, değerlendirme FOV'u değil.
- `run.json`: parametreler, kaynak özeti (SHA-256), sürümler ve ölçülen işlem süresi.

Her çalıştırma yeni bir klasör oluşturur. Başarı oranı uydurulmaz; bu aşamada
`evaluation` alanı null'dır. Varsayılan parametreler optimize edilmiş değildir.

Bir koşunun ara görüntülerini yan yana incelemek için:

```bash
uv run python scripts/preview_preprocessing.py outputs/preprocess-KOSU_KIMLIGI
```

Bu komut ilgili klasöre `preview.png` kaydeder. Henüz uygulama arayüzü değildir.

Parametreler JSON ile verilebilir:

```json
{
  "clahe": true,
  "clip_limit": 2.0,
  "tile_grid": 8,
  "median_size": 3,
  "background_sigma": 15.0,
  "fov_threshold": 10,
  "fov_erosion": 3
}
```

```bash
uv run retinalab preprocess data/sample/retina.png --config ayarlar.json
uv run retinalab validate-manifest data/manifest.json
```

Veri eşleştirme biçimi: [data/README.md](data/README.md).

## Kontroller

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Testlerdeki küçük yapay diziler hata durumları, renk sırası ve maske davranışı
içindir; gerçek veri veya deney sonucu olarak kullanılmaz.
