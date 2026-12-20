"""Sürekli damar yanıtından FOV içi eşikleme ve morfolojik temizleme."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi
from skimage.filters import apply_hysteresis_threshold, threshold_otsu


@dataclass(frozen=True)
class ThresholdConfig:
    method: str = "otsu"
    global_threshold: float = 0.1
    low: float = 0.05
    high: float = 0.15

    def __post_init__(self) -> None:
        if self.method not in {"global", "otsu", "hysteresis"}:
            raise ValueError("Eşikleme yöntemi global, otsu veya hysteresis olmalıdır.")
        for value in (self.global_threshold, self.low, self.high):
            if not np.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Eşikler 0–1 aralığında ve sonlu olmalıdır.")
        if self.low >= self.high:
            raise ValueError("Histerezis düşük eşiği yüksek eşikten küçük olmalıdır.")


@dataclass(frozen=True)
class MorphologyConfig:
    opening_radius: int = 0
    closing_radius: int = 1
    min_component_size: int = 30

    def __post_init__(self) -> None:
        for value in (self.opening_radius, self.closing_radius, self.min_component_size):
            if type(value) is not int or value < 0:
                raise ValueError("Morfoloji boyutları negatif olmayan tam sayılar olmalıdır.")
        if max(self.opening_radius, self.closing_radius) > 20:
            raise ValueError("Morfoloji yarıçapları en fazla 20 piksel olabilir.")


def validate_response(response: np.ndarray, mask: np.ndarray) -> None:
    """Yanıt ve işlem/değerlendirme alanı için ortak boyut ve aralık kontrolü."""
    if response.ndim != 2 or not np.issubdtype(response.dtype, np.floating):
        raise ValueError("Damar yanıtı iki boyutlu sürekli float dizi olmalıdır.")
    if mask.shape != response.shape or mask.dtype != np.bool_ or not mask.any():
        raise ValueError("Alan maskesi dolu, bool ve yanıtla aynı boyutta olmalıdır.")
    if not np.isfinite(response).all() or response.min() < 0 or response.max() > 1:
        raise ValueError("Damar yanıtı sonlu ve 0–1 aralığında olmalıdır.")


def threshold_response(
    response: np.ndarray,
    mask: np.ndarray,
    config: ThresholdConfig | None = None,
) -> tuple[np.ndarray, dict]:
    """Otsu histogramını yalnız işlem alanından kur; uzman referansını kullanma."""
    config = config or ThresholdConfig()
    validate_response(response, mask)
    values = response[mask]
    if values.max() <= 0:
        return np.zeros(mask.shape, bool), {"method": config.method, "threshold": None}
    if config.method == "otsu":
        value = float(threshold_otsu(values))
        binary = (response > value) & mask
        used = {"method": "otsu", "threshold": value}
    elif config.method == "global":
        binary = (response > config.global_threshold) & mask
        used = {"method": "global", "threshold": config.global_threshold}
    else:
        # Maske dışı bağlantılar zayıf damarları yanlışlıkla birbirine bağlamaz.
        masked = np.where(mask, response, 0)
        binary = apply_hysteresis_threshold(masked, config.low, config.high) & mask
        used = {"method": "hysteresis", "low": config.low, "high": config.high}
    return binary.astype(bool), used


def clean_mask(
    binary: np.ndarray,
    mask: np.ndarray,
    config: MorphologyConfig | None = None,
) -> np.ndarray:
    """Açma/kapama ve 8-komşulukla küçük bileşen temizliği; sonuç alanı aşmaz."""
    config = config or MorphologyConfig()
    if binary.dtype != np.bool_ or mask.dtype != np.bool_ or binary.shape != mask.shape:
        raise ValueError("Morfoloji girdileri aynı boyutlu bool maskeler olmalıdır.")
    result = binary & mask
    for radius, operation in (
        (config.opening_radius, ndi.binary_opening),
        (config.closing_radius, ndi.binary_closing),
    ):
        if radius:
            y, x = np.ogrid[-radius : radius + 1, -radius : radius + 1]
            result = operation(result, structure=x * x + y * y <= radius * radius) & mask
    if config.min_component_size:
        labels, _ = ndi.label(result, structure=np.ones((3, 3), bool))
        counts = np.bincount(labels.ravel())
        keep = counts >= config.min_component_size
        keep[0] = False
        result = keep[labels] & mask
    return result.astype(bool)
