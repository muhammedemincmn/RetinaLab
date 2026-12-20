"""scikit-image içindeki gerçek retina fotoğrafını kaynak kaydıyla yerelde sakla."""

import hashlib
import json
from pathlib import Path

from skimage import data

from retinalab.io import write_png


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output = root / "data" / "sample"
    image = output / "retina.png"
    source = output / "source.json"
    if image.exists() or source.exists():
        raise SystemExit("Örnek zaten mevcut; kaynak dosyalarının üzerine yazılmadı.")
    rgb = data.retina()
    write_png(image, rgb)
    source.write_text(
        json.dumps(
            {
                "name": "scikit-image data.retina",
                "source": "https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina",
                "license": "CC0 1.0 (scikit-image veri belgesine göre)",
                "synthetic": False,
                "reference_mask": None,
                "dataset_role": (
                    "Yalnızca gerçek görüntüyle ön işleme kontrolü; başarı deneyi değil."
                ),
                "shape": list(rgb.shape),
                "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Gerçek örnek kaydedildi: {image}")


if __name__ == "__main__":
    main()
