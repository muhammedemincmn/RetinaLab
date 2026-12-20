<div align="center">

# RetinaLab

**Retina damarlarının haritalanması ve ölçümü**<br>
Retinal vessel segmentation and measurement

**[Windows x64 ZIP indir / Download for Windows](https://github.com/muhammedemincmn/RetinaLab/releases/latest/download/RetinaLab-Windows-x64.zip)** · **[macOS ZIP indir / Download for Mac](https://github.com/muhammedemincmn/RetinaLab/releases/latest/download/RetinaLab-macOS.zip)**

[English](#english) · [Türkçe](#türkçe) · [Kullanım kılavuzu](docs/KULLANIM.md) · [Deney sonuçları](docs/results/study_summary.csv)

![RetinaLab Gabor örneği / Original fundus photograph, binary vessel mask and turquoise overlay](docs/assets/retinalab.png)

<sub>Gabor · <a href="https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina">scikit-image retina</a> · Mikael Häggström · CC0 1.0</sub>

</div>

## Türkçe

RetinaLab bir retina fotoğrafını alır, damarları arka plandan ayırır ve damar ağının uzunluğunu, tahmini kalınlığını ve kavşak sayısını ölçer. Yukarıdaki örnekte ortadaki beyaz çizgiler Gabor filtresiyle bulunan damarları, sağdaki turkuaz çizgiler aynı bölgelerin fotoğraftaki yerini gösterir.

Uygulama Türkçe arayüzle bilgisayarınızda çalışır. Python ve OpenCV ile klasik görüntü işleme kullanır. GPU veya model eğitimi gerekmez.

### İlk analizinizi yapın

**Windows 10/11 (Intel veya AMD, 64 bit)**

1. [RetinaLab Windows paketini indirin](https://github.com/muhammedemincmn/RetinaLab/releases/latest/download/RetinaLab-Windows-x64.zip). Git veya Python kurmanız gerekmez.
2. ZIP dosyasına sağ tıklayıp **Tümünü Ayıkla** seçeneğini kullanın. Klasörü yazma izniniz olan kısa bir yola çıkarın.
3. Klasörün içindeki **RetinaLab.bat** dosyasına çift tıklayın. İlk açılışta internet bağlantısı gerekir. Siyah pencereyi açık tutun.
4. Tarayıcı açıldığında **Örnek retina** ile başlayın. Sonraki açılışlarda aynı dosyaya çift tıklayın. Kapatmak için komut penceresinde **Ctrl+C** kullanın.

Başlatıcı [uv 0.14.0](https://github.com/astral-sh/uv/releases/tag/0.14.0) aracını indirir, ZIP ve uygulama dosyasının SHA-256 özetlerini doğrular. Python 3.11 ve sabitlenmiş bağımlılıklar proje içindeki `.retinalab-win` klasöründe tutulur. uv ayrıca kullanıcı önbelleğini kullanır. Windows PowerShell gerekir. Dosya imzasızdır. Güvenlik politikası çalıştırmayı engellerse korumaları kapatmayın. Aşağıdaki terminal kurulumunu kullanabilirsiniz.

**macOS 14+ (Apple Silicon ve Intel)**

1. [Mac paketini indirin](https://github.com/muhammedemincmn/RetinaLab/releases/latest/download/RetinaLab-macOS.zip) ve ZIP’i açın. Python, Git veya Homebrew kurmanız gerekmez.
2. RetinaLab klasörünü yazılabilir bir konuma taşıyın. **RetinaLab.command** dosyasına çift tıklayın.
3. İlk açılışta internet gerekir. Tarayıcı açılınca **Örnek retina** seçeneğini deneyin. Terminal’i açık tutun ve bitirince Ctrl+C ile durdurun.

Başlatıcı uv 0.14.0 arşivini ve programını SHA-256 ile doğrular. Python 3.11 ve bağımlılıklar klasör içindeki `.retinalab-mac` dizinine kurulur. Dosya imzasızdır. macOS açılmasını engellerse güvenlik ayarlarını değiştirmeden aşağıdaki terminal kurulumunu kullanın.

**Terminal** — macOS, Linux veya Windows üzerinde [uv](https://docs.astral.sh/uv/getting-started/installation/) ile çalıştırın.

```bash
git clone https://github.com/muhammedemincmn/RetinaLab.git
cd RetinaLab
uv sync --locked
uv run streamlit run app.py
```

[Uygulamayı açın](http://127.0.0.1:8501) ve **Örnek retina** seçeneğini seçin. Durdurmak için Terminal’de **Ctrl+C** tuşlarına basın.

1. **Ana Analiz** ekranında Gabor’u seçin. Ayırıcıyı sürükleyerek damar haritasını fotoğrafla karşılaştırın. Bir noktaya çift tıklayıp aynı bölgeyi sekiz işlem aşamasında inceleyin.
2. **Damar Ölçümleri** ekranında ham ve süzülmüş kavşakları karşılaştırın. Görselli PDF raporunu, ölçüm tablosunu veya PNG maskesini indirin.
3. **Algoritma Karşılaştırma** ekranında Frangi, Gabor ve Gauss eşleşmiş filtresini yan yana görün. **Akademik Deneyler** ekranında kayıtlı sonuçları inceleyin.

### Uzman çizimleriyle ne kadar örtüşüyor?

Dice katsayısı 1’e yaklaştıkça tahminle uzman maskesinin örtüşmesi artar. Aşağıda her görüntünün Dice değerinin grup ortalaması yer alır. Ayarlar yalnızca 16 DRIVE geliştirme fotoğrafında seçildi.

| Grup | Fotoğraf | Frangi | Gabor | Eşleşmiş filtre |
|---|---:|---:|---:|---:|
| DRIVE doğrulama | 4 | **0,7410** | 0,7312 | 0,7073 |
| STARE AH | 20 | **0,6006** | 0,5666 | 0,5655 |
| STARE VK | 20 | **0,6013** | 0,5717 | 0,5871 |
| CHASE_DB1 uzman 1 | 28 | 0,4095 | **0,6700** | 0,6014 |
| CHASE_DB1 uzman 2 | 28 | 0,3925 | **0,6534** | 0,5879 |

STARE ve CHASE_DB1’de iki uzman aynı fotoğrafları değerlendirdi. Dış testte toplam **48 farklı fotoğraf** var. Örnek retina fotoğrafının uzman maskesi yoktur. Ham veri setleri bu depoya dahil değildir.

> **Ölçüm sınırları**<br>
> Uzunluk ve kalınlık piksel cinsindendir. Damar kesişmeleri kavşak olarak sayılabilir. Kısa dalları süzen kural yalnızca DRIVE üzerinde Frangi ile sınandı. RetinaLab akademik bir prototiptir ve tanı koymaz.

[Kullanım ve komutlar](docs/KULLANIM.md) · [Veri setleri](data/README.md) · [Ölçüm yöntemleri](docs/MORPHOMETRY.md) · [Proje raporu](docs/RAPOR.md)

---

### Lisans

RetinaLab kodu [MIT lisansı](LICENSE) altındadır. Kodu kullanabilir, değiştirebilir ve dağıtabilirsiniz. Kopyalarda telif ve lisans bildirimini koruyun. DRIVE, STARE, CHASE_DB1, uzman çizimleri, örnek fotoğraf ve üçüncü taraf kütüphaneleri kendi kullanım koşullarına tabidir.

## English

RetinaLab traces blood vessels in a fundus photograph and measures network length, estimated vessel width and junction count. In the example above, the white mask shows the vessels detected by the Gabor filter. The turquoise overlay shows where those detections fall on the original photograph.

The app runs locally on your CPU using Python, OpenCV and classical image processing. It requires no GPU or model training. **The interface is in Turkish.** The guide below uses the labels you’ll see on screen.

### Run your first analysis

**Windows 10/11 (Intel or AMD, 64-bit)**

1. [Download RetinaLab for Windows](https://github.com/muhammedemincmn/RetinaLab/releases/latest/download/RetinaLab-Windows-x64.zip). No preinstalled Git or Python is needed.
2. Right-click the ZIP, select **Extract All** and choose a short, writable folder path.
3. Double-click **RetinaLab.bat** inside the extracted folder. Keep the console open. The first launch requires internet access.
4. When your browser opens, select **Örnek retina**. Double-click the same file for future launches. Press **Ctrl+C** in the console to stop.

The launcher downloads [uv 0.14.0](https://github.com/astral-sh/uv/releases/tag/0.14.0) and verifies SHA-256 hashes for both the ZIP and the executable. Python 3.11 and the locked dependencies live in `.retinalab-win` inside the project. uv also uses a per-user cache. Windows PowerShell is required. The launcher is unsigned. If security policy blocks it, keep your protections enabled and use the terminal instructions below.

**macOS 14+ (Apple Silicon and Intel)**

1. [Download the Mac package](https://github.com/muhammedemincmn/RetinaLab/releases/latest/download/RetinaLab-macOS.zip) and unzip it. No preinstalled Python, Git or Homebrew is required.
2. Move the RetinaLab folder to a writable location. Double-click **RetinaLab.command**.
3. The first launch needs internet access. Try **Örnek retina** in your browser. Keep Terminal open and press Ctrl+C there to stop.

The launcher verifies both the uv 0.14.0 archive and executable using SHA-256. Python 3.11 and dependencies go into `.retinalab-mac` in your folder. The launcher is unsigned. If macOS blocks it, keep your security settings and use the terminal instructions below.

**Terminal** — On macOS, Linux or Windows, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run the following commands.

```bash
git clone https://github.com/muhammedemincmn/RetinaLab.git
cd RetinaLab
uv sync --locked
uv run streamlit run app.py
```

[Open the local app](http://127.0.0.1:8501) and choose **Örnek retina** for the bundled example or **Fotoğraf yükle** to upload a photo. Press **Ctrl+C** in the terminal to stop the server.

| Screen | What to try |
|---|---|
| **Ana Analiz** | Select Gabor and drag the divider to compare the photograph with the overlay. Zoom in up to 8× and inspect the same region across eight processing stages. |
| **Damar Ölçümleri** | Compare raw and filtered junction counts. Export an illustrated PDF, a CSV of measurements or a PNG mask. |
| **Algoritma Karşılaştırma** | Compare Frangi, Gabor and Gaussian matched filter masks side by side. With an expert mask, inspect false positives and missed vessels. |
| **Akademik Deneyler** | Explore recorded results and see how removing individual processing steps affects performance. |

### Agreement with expert annotations

Higher Dice scores indicate greater overlap with the expert mask. Each value is the mean of per-image scores. We selected parameters on 16 DRIVE development images and kept them fixed for validation and external evaluation.

| Group | Images | Frangi | Gabor | Matched filter |
|---|---:|---:|---:|---:|
| DRIVE validation | 4 | **0.7410** | 0.7312 | 0.7073 |
| STARE AH | 20 | **0.6006** | 0.5666 | 0.5655 |
| STARE VK | 20 | **0.6013** | 0.5717 | 0.5871 |
| CHASE_DB1 observer 1 | 28 | 0.4095 | **0.6700** | 0.6014 |
| CHASE_DB1 observer 2 | 28 | 0.3925 | **0.6534** | 0.5879 |

Both observers annotated the same photographs within each external dataset, giving **48 distinct external images**. The demo photo has no expert mask. Raw datasets are excluded from this repository.

> **Limitations**<br>
> Length and width are measured in pixels. Crossings may appear as junctions. The short-branch filter was evaluated only with Frangi on DRIVE. This research prototype is not intended for diagnosis.

[Per-image results](docs/results/study_images.csv) · [Aggregate results](docs/results/study_summary.csv) · [Filter profiles](configs/) · [Dataset guide in Turkish](data/README.md)

### Development

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python scripts/readme_preview.py
```

The last command recreates the figure above from the [CC0 sample photograph](https://commons.wikimedia.org/wiki/File:Fundus_photograph_of_normal_left_eye.jpg) using the fixed Gabor profile.

### License

RetinaLab code is available under the [MIT License](LICENSE). You may use, modify and distribute it with the copyright and license notices included. DRIVE, STARE, CHASE_DB1, expert annotations, the sample photograph and third-party libraries remain subject to their respective terms.
