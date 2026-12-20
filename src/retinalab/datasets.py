"""Görüntü, referans ve FOV dosyalarını açık kimliklerle eşleştir."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from retinalab.io import read_mask, read_rgb


@dataclass(frozen=True)
class Sample:
    """Bir görüntüye ait kaynak yolları; referans ile FOV ayrı tutulur."""

    id: str
    image: Path
    dataset: str = "user"
    split: str = "unassigned"
    reference: Path | None = None
    fov: Path | None = None


@dataclass(frozen=True)
class LoadedSample:
    """Doğrulanmış RGB görüntü ve aynı boyutlu isteğe bağlı bool maskeler."""

    sample: Sample
    rgb: np.ndarray
    reference: np.ndarray | None
    fov: np.ndarray | None


def load_manifest(path: str | Path) -> list[Sample]:
    """JSON listesi oku; eksik dosya, yinelenen kimlik ve bozuk kayıtları reddet."""
    path = Path(path).resolve()
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Manifest boş olmayan bir JSON listesi olmalıdır.")
    samples = []
    ids: set[str] = set()
    images: set[Path] = set()
    allowed = {"id", "image", "dataset", "split", "reference", "fov"}
    for row in rows:
        if not isinstance(row, dict) or set(row) - allowed:
            raise ValueError("Manifest kaydı geçersiz veya bilinmeyen alan içeriyor.")
        if not all(isinstance(row.get(key), str) and row[key].strip() for key in ("id", "image")):
            raise ValueError("Her kayıtta dolu id ve image metinleri bulunmalıdır.")
        if row["id"] in ids:
            raise ValueError(f"Yinelenen görüntü kimliği: {row['id']}")
        dataset = row.get("dataset", "user")
        split = row.get("split", "unassigned")
        if not isinstance(dataset, str) or not dataset.strip():
            raise ValueError("dataset dolu bir metin olmalıdır.")
        if not isinstance(split, str) or split not in {
            "development",
            "validation",
            "test",
            "unassigned",
        }:
            raise ValueError(f"Geçersiz veri ayrımı: {split}")
        paths = {}
        for key in ("image", "reference", "fov"):
            value = row.get(key)
            if value is None:
                paths[key] = None
                continue
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} bir dosya yolu veya null olmalıdır.")
            resolved = (path.parent / value).resolve()
            if not resolved.is_file():
                raise FileNotFoundError(f"{row['id']} / {key} bulunamadı: {resolved}")
            paths[key] = resolved
        if paths["image"] in images:
            raise ValueError("Aynı görüntü birden fazla kayıtta/ayrımda kullanılamaz.")
        images.add(paths["image"])
        ids.add(row["id"])
        samples.append(Sample(id=row["id"], dataset=dataset, split=split, **paths))
    return samples


def load_sample(sample: Sample) -> LoadedSample:
    """Örneği oku; referanssız girdi geçerlidir, boş verilen FOV geçersizdir."""
    rgb = read_rgb(sample.image)
    shape = rgb.shape[:2]
    reference = read_mask(sample.reference, shape) if sample.reference else None
    fov = read_mask(sample.fov, shape) if sample.fov else None
    if fov is not None and not fov.any():
        raise ValueError(f"FOV maskesi boş: {sample.id}")
    return LoadedSample(sample, rgb, reference, fov)
