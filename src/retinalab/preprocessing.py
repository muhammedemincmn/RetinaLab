"""Damar filtreleri öncesi görüntü hazırlama; bütün aşamalar aynı boyutu korur."""

from dataclasses import asdict, dataclass

import cv2
import numpy as np
from scipy import ndimage as ndi


@dataclass(frozen=True)
class PreprocessConfig:
    """Piksel biriminde, koşu kaydına yazılabilen ön işleme parametreleri."""

    clahe: bool = True
    clip_limit: float = 2.0
    tile_grid: int = 8
    median_size: int = 3
    background_sigma: float = 15.0
    fov_threshold: int = 10
    fov_erosion: int = 3

    def __post_init__(self) -> None:
        if type(self.clahe) is not bool:
            raise ValueError("clahe true veya false olmalıdır.")
        if not np.isfinite(self.clip_limit) or self.clip_limit <= 0:
            raise ValueError("CLAHE clip_limit pozitif ve sonlu olmalıdır.")
        for name in ("tile_grid", "median_size", "fov_threshold", "fov_erosion"):
            if type(getattr(self, name)) is not int:
                raise ValueError(f"{name} tam sayı olmalıdır.")
        if not 1 <= self.tile_grid <= 64:
            raise ValueError("tile_grid 1–64 arasında olmalıdır.")
        if self.median_size not in {1, 3, 5}:
            raise ValueError("median_size 1 (kapalı), 3 veya 5 olmalıdır.")
        if not np.isfinite(self.background_sigma) or self.background_sigma < 0:
            raise ValueError("background_sigma sonlu ve negatif olmayan değer olmalıdır.")
        if not 0 <= self.fov_threshold <= 254 or not 0 <= self.fov_erosion <= 50:
            raise ValueError("FOV eşiği 0–254, erozyonu 0–50 arasında olmalıdır.")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class PreprocessResult:
    """Görselleştirme ve sonraki filtreler için ara aşamalar.

    fov: orijinal veya tahmini anatomik görüş alanı; processing_mask:
    kenar etkilerini azaltmak için aşındırılan işlem alanı. Değerlendirmede
    processing_mask yerine orijinal FOV kullanılmalıdır.
    corrected: karanlık damarların korunduğu normalize uint8 görüntü.
    """

    green: np.ndarray
    contrast: np.ndarray
    denoised: np.ndarray
    corrected: np.ndarray
    fov: np.ndarray
    processing_mask: np.ndarray
    fov_source: str


def validate_rgb(rgb: np.ndarray) -> None:
    """Renk sırası RGB, veri tipi uint8 ve kanallar tam üç olmalıdır."""
    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 8:
        raise ValueError("En az 8×8 boyutlu RGB uint8 görüntü gereklidir.")


def estimate_fov(rgb: np.ndarray, threshold: int = 10) -> np.ndarray:
    """En büyük aydınlık bileşenin içini doldurarak yaklaşık FOV çıkar.

    Bu yaklaşım bir retina doğrulayıcısı değildir; siyah kenarlı fundus
    görüntüsü varsayar. Tahminin kullanıcı tarafından kontrolü gerekir.
    """
    validate_rgb(rgb)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    candidate = (gray > threshold).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(candidate, connectivity=8)
    if count <= 1:
        raise ValueError("Görüş alanı bulunamadı; görüntüyü veya FOV eşiğini kontrol edin.")
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return ndi.binary_fill_holes(labels == largest).astype(bool)


def preprocess(
    rgb: np.ndarray,
    config: PreprocessConfig | None = None,
    fov: np.ndarray | None = None,
) -> PreprocessResult:
    """Yeşil kanal → CLAHE → medyan → maskeli aydınlatma düzeltmesi.

    Normalleştirilmiş Gaussian arka plan tahmini, siyah FOV dışının kenar
    çevresinde aydınlatma tahminini düşürmesini azaltır. Parametreler henüz
    optimize edilmemiş başlangıç değerleridir.
    """
    config = config or PreprocessConfig()
    validate_rgb(rgb)
    source = "estimated" if fov is None else "provided"
    if fov is None:
        fov = estimate_fov(rgb, config.fov_threshold)
    if fov.dtype != np.bool_ or fov.shape != rgb.shape[:2] or not fov.any():
        raise ValueError("FOV, görüntü boyutunda ve boş olmayan bool maske olmalıdır.")
    fov = fov.copy()
    processing_mask = fov.copy()
    if config.fov_erosion:
        processing_mask = ndi.binary_erosion(fov, iterations=config.fov_erosion)
    if not processing_mask.any():
        raise ValueError("FOV erozyonu bütün işlem alanını sildi; erozyonu azaltın.")
    green = rgb[..., 1].copy()
    contrast = green.copy()
    if config.clahe:
        contrast = cv2.createCLAHE(
            clipLimit=config.clip_limit,
            tileGridSize=(config.tile_grid, config.tile_grid),
        ).apply(green)
    denoised = contrast.copy()
    if config.median_size > 1:
        denoised = cv2.medianBlur(contrast, config.median_size)
    if config.background_sigma > 0:
        weights = ndi.gaussian_filter(fov.astype(np.float32), config.background_sigma)
        weighted = ndi.gaussian_filter(
            denoised.astype(np.float32) * fov,
            config.background_sigma,
        )
        background = weighted / np.maximum(weights, 1e-6)
        residual = denoised.astype(np.float32) - background
        low, high = np.percentile(residual[processing_mask], (1, 99))
        if high - low < 1e-6:
            corrected = np.zeros_like(green)
        else:
            normalized = np.clip((residual - low) / (high - low), 0, 1)
            corrected = np.rint(normalized * 255).astype(np.uint8)
    else:
        corrected = denoised.copy()
    for stage in (green, contrast, denoised, corrected):
        stage[~fov] = 0
    return PreprocessResult(
        green,
        contrast,
        denoised,
        corrected,
        fov,
        processing_mask,
        source,
    )
