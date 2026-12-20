"""RGB ve ikili maske sözleşmesi; sessiz dönüştürme veya yeniden boyutlama yok."""

from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError


def read_rgb(path: str | Path) -> np.ndarray:
    """Tek kareli 8-bit RGB/gri görüntüyü RGB uint8 olarak oku.

    GIF maskeleri Pillow ile okunur. 16-bit/float retina girdileri, şeffaf
    görüntüler ve çok kareli dosyalar açık bir dönüştürme kararı gerektirir.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Görüntü dosyası bulunamadı: {path}")
    try:
        with Image.open(path) as image:
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError(f"Çok kareli görüntü desteklenmiyor: {path}")
            if image.mode not in {"1", "RGB", "L", "P"} or "transparency" in image.info:
                raise ValueError(f"8-bit opak RGB/gri görüntü gerekli: {path} ({image.mode})")
            return np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"Görüntü okunamadı: {path}") from exc


def read_mask(path: str | Path, shape: tuple[int, int]) -> np.ndarray:
    """0/1 veya 0/255 kodlu ikili maskeyi bool oku; boyutları değiştirme."""
    rgb = read_rgb(path)
    if not (np.array_equal(rgb[..., 0], rgb[..., 1]) and np.array_equal(rgb[..., 0], rgb[..., 2])):
        raise ValueError(f"Maske gri/ikili olmalıdır: {path}")
    gray = rgb[..., 0]
    if gray.shape != shape:
        raise ValueError(f"Maske boyutu {gray.shape}, görüntü boyutu {shape}: {path}")
    levels = set(np.unique(gray).tolist())
    if not (levels <= {0, 1} or levels <= {0, 255}):
        raise ValueError(f"Maske yalnızca 0/1 veya 0/255 içermelidir: {path}")
    return gray > 0


def write_png(path: str | Path, array: np.ndarray) -> None:
    """Bool veya uint8 gri/RGB diziyi kayıpsız PNG olarak kaydet."""
    if array.dtype == np.bool_:
        array = array.astype(np.uint8) * 255
    valid_shape = array.ndim == 2 or (array.ndim == 3 and array.shape[2] == 3)
    if array.dtype != np.uint8 or not valid_shape or array.size == 0:
        raise ValueError("PNG çıktısı dolu bir uint8 gri/RGB veya bool dizi olmalıdır.")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).save(path, format="PNG")
