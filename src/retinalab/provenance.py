"""Tekrar üretim için ortam ve girdi bütünlüğü bilgileri."""

import hashlib
import importlib.metadata
import platform
from pathlib import Path

from retinalab import __version__


def file_hash(path: Path | None) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path else None


def environment() -> dict:
    packages = (
        "numpy",
        "opencv-python-headless",
        "scipy",
        "scikit-image",
        "scikit-learn",
        "streamlit",
    )
    return {
        "retinalab": __version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": {name: importlib.metadata.version(name) for name in packages},
    }
