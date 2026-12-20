"""Çok ölçekli Frangi damar yanıtı; koyu retina damarları için yapılandırılır."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi
from skimage.filters import frangi


@dataclass(frozen=True)
class FrangiConfig:
    sigmas: tuple[float, ...] = (1.0, 2.0, 3.0)
    beta: float = 0.5
    gamma: float | None = None

    def __post_init__(self) -> None:
        if not self.sigmas or any(not np.isfinite(s) or s <= 0 for s in self.sigmas):
            raise ValueError("Frangi ölçekleri sonlu, pozitif ve boş olmayan bir liste olmalıdır.")
        if not np.isfinite(self.beta) or self.beta <= 0:
            raise ValueError("Frangi beta pozitif ve sonlu olmalıdır.")
        if self.gamma is not None and (not np.isfinite(self.gamma) or self.gamma <= 0):
            raise ValueError("Frangi gamma null veya pozitif sonlu değer olmalıdır.")


def frangi_response(
    image: np.ndarray,
    fov: np.ndarray,
    config: FrangiConfig | None = None,
) -> np.ndarray:
    """Karanlık çizgilerde yüksek sürekli yanıt üret; çıktı olasılık değildir.

    Siyah görüntü dışının damar gibi algılanmasını azaltmak için FOV dışı,
    en yakın FOV pikseliyle doldurulur. FOV içi veri değiştirilmez. Sigmalar
    kaynak görüntünün piksel birimindedir; yeniden boyutlama yapılmaz.
    """
    config = config or FrangiConfig()
    if image.ndim != 2 or image.dtype != np.uint8:
        raise ValueError("Frangi girdisi 2 boyutlu uint8 olmalıdır.")
    if fov.dtype != np.bool_ or fov.shape != image.shape or not fov.any():
        raise ValueError("Frangi FOV maskesi dolu, bool ve görüntüyle aynı boyutta olmalıdır.")
    if np.ptp(image[fov]) == 0:
        return np.zeros(image.shape, np.float32)
    prepared = image.astype(np.float32) / 255.0
    if not fov.all():
        nearest = ndi.distance_transform_edt(~fov, return_distances=False, return_indices=True)
        prepared[~fov] = prepared[tuple(nearest[:, ~fov])]
    response = frangi(
        prepared,
        sigmas=config.sigmas,
        beta=config.beta,
        gamma=config.gamma,
        black_ridges=True,
        mode="reflect",
    )
    if not np.isfinite(response).all():
        raise ValueError("Frangi sonlu olmayan yanıt üretti.")
    result = np.clip(response, 0, 1).astype(np.float32)
    result[~fov] = 0
    return result
