"""Çok yönlü ve çok ölçekli, koyu damar merkezine duyarlı Gabor bankası."""

from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

from retinalab.algorithms.filterbank import bank_response, validate_bank, zero_mean_kernel


@dataclass(frozen=True)
class GaborConfig:
    sigmas: tuple[float, ...] = (1.0, 2.0, 3.0)
    orientations: int = 12
    wavelength_ratio: float = 4.0
    aspect_ratio: float = 0.5

    def __post_init__(self) -> None:
        object.__setattr__(self, "sigmas", tuple(self.sigmas))
        validate_bank(self.sigmas, self.orientations)
        if not np.isfinite(self.wavelength_ratio) or not 2 <= self.wavelength_ratio <= 8:
            raise ValueError("Gabor dalga boyu/ölçek oranı 2–8 arasında olmalıdır.")
        if not np.isfinite(self.aspect_ratio) or not 0.3 <= self.aspect_ratio <= 1:
            raise ValueError("Gabor en/boy oranı 0,3–1 arasında olmalıdır.")


@lru_cache(maxsize=16)
def gabor_kernels(config: GaborConfig) -> tuple[np.ndarray, ...]:
    """Faz π: koyu damar merkezinde negatif, yanlarında pozitif ağırlıklar."""
    kernels = []
    for sigma in config.sigmas:
        radius = int(np.ceil(3 * sigma / config.aspect_ratio))
        for theta in np.linspace(0, np.pi, config.orientations, endpoint=False):
            kernel = cv2.getGaborKernel(
                (2 * radius + 1, 2 * radius + 1),
                sigma,
                float(theta),
                sigma * config.wavelength_ratio,
                config.aspect_ratio,
                np.pi,
                cv2.CV_32F,
            )
            kernel = zero_mean_kernel(kernel)
            kernel.flags.writeable = False
            kernels.append(kernel)
    return tuple(kernels)


def gabor_response(
    image: np.ndarray,
    fov: np.ndarray,
    config: GaborConfig | None = None,
) -> np.ndarray:
    config = config or GaborConfig()
    return bank_response(image, fov, gabor_kernels(config))
