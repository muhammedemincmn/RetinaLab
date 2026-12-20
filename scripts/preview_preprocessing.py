"""Kaydedilmiş gerçek ön işleme aşamalarını bir kontrol görselinde birleştir."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Ön işleme çıktılarından kontrol görseli üret")
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    names = [
        ("original", "Orijinal retina"),
        ("green", "Yeşil kanal (gri tonlu)"),
        ("contrast", "CLAHE"),
        ("denoised", "Medyan filtre"),
        ("corrected", "Aydınlatma düzeltmesi"),
        ("fov", "Tahmini görüş alanı"),
    ]
    with plt.rc_context({"font.family": "DejaVu Sans"}):
        fig, axes = plt.subplots(2, 3, figsize=(13, 9), facecolor="#f2f5f7")
        for axis, (name, title) in zip(axes.flat, names, strict=True):
            with Image.open(args.run / f"{name}.png") as image:
                axis.imshow(image, cmap="gray", vmin=0, vmax=255)
            axis.set_title(title, fontsize=12, color="#12343b")
            axis.axis("off")
        fig.suptitle("RetinaLab · İlk gerçek ön işleme kontrolü", fontsize=19)
        fig.text(
            0.5,
            0.025,
            "Gerçek örnek: scikit-image data.retina (CC0) · Henüz damar maskesi / başarı skoru yok",
            ha="center",
            fontsize=10,
        )
        fig.tight_layout(rect=(0, 0.05, 1, 0.95), h_pad=3.0, w_pad=2.0)
        output = args.run / "preview.png"
        fig.savefig(output, dpi=120)
        plt.close(fig)
        print(output.resolve())


if __name__ == "__main__":
    main()
