"""Sıfır ortalamalı, döndürülmüş 2D Gaussian matched filter bankası."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from retinalab.algorithms.filterbank import bank_response, validate_bank, zero_mean_kernel


@dataclass(frozen=True)
class MatchedFilterConfig:
    sigmas: tuple[float, ...] = (1.0, 2.0, 3.0)
    orientations: int = 12
    length: float = 9.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "sigmas", tuple(self.sigmas))
        validate_bank(self.sigmas, self.orientations)
        if not np.isfinite(self.length) or not 3 <= self.length <= 41:
            raise ValueError("Matched filter uzunluğu 3–41 piksel arasında olmalıdır.")


@lru_cache(maxsize=16)
def matched_kernels(config: MatchedFilterConfig) -> tuple[np.ndarray, ...]:
    """K(u,v)=-exp(-u²/2σ²), |u|≤3σ ve |v|≤L/2; destek içinde ortalama çıkarılır.

    u damara dik, v damara paralel koordinattır. Örneklenen destek, dönüşte
    kesilmemesi için köşeleri de kapsayan tek boyutta oluşturulur.
    """
    kernels = []
    for sigma in config.sigmas:
        radius = int(np.ceil(np.hypot(3 * sigma, config.length / 2)))
        y, x = np.mgrid[-radius : radius + 1, -radius : radius + 1]
        for theta in np.linspace(0, np.pi, config.orientations, endpoint=False):
            u = x * np.cos(theta) + y * np.sin(theta)
            v = -x * np.sin(theta) + y * np.cos(theta)
            support = (np.abs(u) <= 3 * sigma) & (np.abs(v) <= config.length / 2)
            kernel = zero_mean_kernel(-np.exp(-u * u / (2 * sigma * sigma)), support)
            kernel.flags.writeable = False
            kernels.append(kernel)
    return tuple(kernels)


def matched_filter_response(
    image: np.ndarray,
    fov: np.ndarray,
    config: MatchedFilterConfig | None = None,
) -> np.ndarray:
    config = config or MatchedFilterConfig()
    return bank_response(image, fov, matched_kernels(config))
