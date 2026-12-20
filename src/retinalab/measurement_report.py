"""Önceki bir segmentasyon veya karşılaştırma kaydını değiştirmeden ölç."""

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from scipy.ndimage import maximum_filter

from retinalab.experiments import LABELS, _json
from retinalab.io import read_mask, read_rgb, write_png
from retinalab.morphometry import Measurements, measure
from retinalab.provenance import environment, file_hash


def _csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def preview(rgb, r: Measurements, title):
    fig = Figure(figsize=(13, 9), layout="constrained", facecolor="#f3f7f9")
    left, right = fig.subplots(1, 2)
    s = r.summary
    fig.suptitle(
        f"{title}    /    Damar ağı\n"
        f"{s['length_px']:,.1f} px uzunluk     •     %{100 * s['density']:.2f} yoğunluk"
        f"     •     {s['junctions']} kavşak     •     {s['endpoints']} uç",
        color="#14304b",
        fontsize=17,
        fontweight="bold",
        linespacing=1.7,
    )
    image = (rgb * 0.55).astype(np.uint8)
    image[r.skeleton] = [35, 240, 206]
    left.imshow(image)
    for kind, color in (("end", "#ff755e"), ("junction", "#ffda46")):
        points = [n["center_yx"] for n in r.nodes if n["kind"] == kind]
        if points:
            y, x = zip(*points, strict=True)
            left.scatter(x, y, c=color, s=9, linewidths=0.25, edgecolors="#142c3d")
    left.set_title("Turkuaz iskelet   •   Sarı kavşak   •   Mercan uç", pad=12)
    right.imshow(rgb * 0.001)
    if r.skeleton.any():
        expanded = maximum_filter(r.widths, size=3)
        layer = right.imshow(
            np.ma.masked_equal(expanded, 0),
            cmap="viridis",
            vmin=0,
            vmax=max(1, float(np.percentile(r.widths[r.skeleton], 99))),
        )
        fig.colorbar(
            layer,
            ax=right,
            orientation="horizontal",
            shrink=0.78,
            pad=0.02,
            label="Tahmini kalınlık (px)  •  Renk sınırı %99 persentil",
            extend="max",
        )
        right.set_title(
            f"Ortalama {s['mean_width_px']:.2f} px   •   Medyan {s['median_width_px']:.2f} px",
            pad=12,
        )
    else:
        right.set_title("Kalınlık için yeterli piksel yok")
    for ax in (left, right):
        ax.set_axis_off()
    return fig


def _save(folder, r):
    folder.mkdir(parents=True)
    write_png(folder / "skeleton.png", r.skeleton)
    np.save(folder / "width_px.npy", r.widths, allow_pickle=False)
    _json(folder / "summary.json", r.summary)
    _json(folder / "boxes.json", r.boxes)
    _json(folder / "network.json", dict(nodes=r.nodes, segments=r.segments))
    _csv(folder / "segments.csv", r.segments, ["id", "source", "target", "length_px", "tortuosity"])
    _csv(folder / "angles.csv", r.angles, ["node", "segment_a", "segment_b", "degrees"])


def _load(path):
    record = json.loads(path.read_text(encoding="utf-8"))
    if record.get("status") != "complete":
        raise ValueError(f"Tamamlanmamış kayıt: {path}")
    return record


def analyze(source: Path, output: Path) -> Path:
    comparison = source / "comparison.json"
    runs = list(_load(comparison)["runs"].values()) if comparison.exists() else ["."]
    root = output / datetime.now(UTC).strftime("morphometry-%Y%m%dT%H%M%S-%fZ")
    root.mkdir(parents=True)
    metadata = dict(
        version=1, source=str(source.resolve()), status="running", environment=environment()
    )
    _json(root / "analysis.json", metadata)
    rows = []
    references = set()
    for run in runs:
        base = source / run
        record = _load(base / "run.json")
        method = record["algorithm"]
        if method not in LABELS:
            raise ValueError("Bilinmeyen yöntem")
        for i, sample in enumerate(record["samples"], 1):
            folder = base / sample["folder"]
            rgb = read_rgb(folder / "original.png")
            fov = read_mask(folder / "fov.png", rgb.shape[:2])
            for kind, name in ((method, "mask"), ("reference", "reference")):
                if kind == "reference" and not sample["reference_sha256"]:
                    continue
                path = folder / f"{name}.png"
                info = dict(
                    id=sample["id"],
                    method=kind,
                    image_sha256=sample["image_sha256"],
                    mask_sha256=file_hash(path),
                    fov_sha256=file_hash(folder / "fov.png"),
                )
                if kind == "reference":
                    key = tuple(info.values())
                    if key in references:
                        continue
                    references.add(key)
                result = measure(read_mask(path, fov.shape), fov)
                dest = root / kind / f"sample-{i:03}"
                _save(dest, result)
                rows.append({**info, "folder": str(dest.relative_to(root)), **result.summary})
                if i == 1:
                    title = f"{sample['id']}   /   {LABELS.get(kind, 'Referans')}"
                    preview(rgb, result, title).savefig(dest / "preview.png", dpi=135)
    if not rows:
        raise ValueError("Ölçülecek görüntü yok.")
    _csv(root / "measurements.csv", rows, list(rows[0]))
    metadata.update(status="complete", rows=len(rows))
    _json(root / "analysis.json", metadata)
    return root
