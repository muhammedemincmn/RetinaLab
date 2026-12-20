"""Build the README figure from the CC0 example using the shipped Gabor profile."""

import json
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from skimage.data import retina

from retinalab.pipeline import PipelineConfig, segment
from retinalab.viewer import overlay


def main():
    root = Path(__file__).resolve().parents[1]
    cfg = PipelineConfig.from_dict(json.loads((root / "configs/gabor_drive_v1.json").read_text()))
    image = retina()
    result = segment(image, cfg)
    panels = [image, result.mask, overlay(image, result.mask)]
    fig = Figure(figsize=(15, 5.7), facecolor="#0b1926")
    for i, (panel, title) in enumerate(
        zip(panels, ["Retina", "Maske   /   Mask", "Damar haritası   /   Overlay"], strict=True)
    ):
        x = 0.018 + i * 0.326
        ax = fig.add_axes([x, 0.055, 0.312, 0.821])
        ax.imshow(panel, cmap="gray", interpolation="antialiased")
        ax.set_axis_off()
        fig.text(x, 0.92, f"0{i + 1}", fontsize=13, weight="bold", color="#58dfc8")
        fig.text(x + 0.031, 0.92, title, fontsize=14, weight="bold", color="#edf6fc")
    path = root / "docs/assets/retinalab.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, metadata={"Software": "RetinaLab"})
    print(path.name, np.count_nonzero(result.mask))


if __name__ == "__main__":
    main()
