"""Yönlü filtre bankaları için ortak doğrulama ve sınır yönetimi."""

import cv2
import numpy as np
from scipy import ndimage as ndi


def prepare_image(image: np.ndarray, fov: np.ndarray) -> np.ndarray:
    """FOV dışını en yakın iç pikselle doldur; RGB veya maskeyi yeniden boyutlama."""
    if image.ndim != 2 or image.dtype != np.uint8:
        raise ValueError("Filtre girdisi iki boyutlu uint8 görüntü olmalıdır.")
    if fov.dtype != np.bool_ or fov.shape != image.shape or not fov.any():
        raise ValueError("Filtre FOV'u dolu, bool ve görüntüyle aynı boyutta olmalıdır.")
    prepared = image.astype(np.float32) / 255.0
    if not fov.all():
        nearest = ndi.distance_transform_edt(~fov, return_distances=False, return_indices=True)
        prepared[~fov] = prepared[tuple(nearest[:, ~fov])]
    return prepared


def validate_bank(sigmas: tuple[float, ...], orientations: int) -> None:
    if not sigmas or any(not np.isfinite(s) or not 0.5 <= s <= 10 for s in sigmas):
        raise ValueError("Filtre ölçekleri 0,5–10 piksel aralığında sonlu değerler olmalıdır.")
    if type(orientations) is not int or not 4 <= orientations <= 36:
        raise ValueError("Yön sayısı 4–36 arasında tam sayı olmalıdır.")


def zero_mean_kernel(kernel: np.ndarray, support: np.ndarray | None = None) -> np.ndarray:
    """DC yanıtını kaldır; pozitif ağırlık toplamını 1, negatifini -1 yap."""
    support = np.ones(kernel.shape, bool) if support is None else support
    values = kernel.astype(np.float64).copy()
    values[~support] = 0
    values[support] -= values[support].mean()
    mass = values[values > 0].sum()
    if mass <= 1e-12:
        raise ValueError("Filtre çekirdeği normalize edilemedi.")
    return (values / mass).astype(np.float32)


def bank_response(image: np.ndarray, fov: np.ndarray, kernels: list[np.ndarray]) -> np.ndarray:
    """Yön ve ölçekler boyunca pozitif maksimum yanıtı birleştir.

    Çekirdek normu sayesinde yanıt [0,1] aralığına sınırlandırılır. Görüntü
    başına maksimuma bölme veya uzman maskesinden normalizasyon yapılmaz.
    """
    prepared = prepare_image(image, fov)
    result = np.zeros(image.shape, np.float32)
    if np.ptp(image[fov]) == 0:
        return result
    for kernel in kernels:
        response = cv2.filter2D(prepared, cv2.CV_32F, kernel, borderType=cv2.BORDER_REFLECT_101)
        np.maximum(result, response, out=result)
    np.clip(result, 0, 1, out=result)
    result[~fov] = 0
    return result
