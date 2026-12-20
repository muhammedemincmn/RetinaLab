"""Veri kaynaklarını değiştirmeyen ortak kayıt yardımcıları."""

import json
from pathlib import Path


def write_record(path: Path, value: dict | list) -> None:
    """Aynı içerikle yeniden çalıştırılabilir; farklı kaydın üzerine yazmaz."""
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") == text:
            return
        raise FileExistsError(f"Farklı içerikli kayıt zaten var: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
