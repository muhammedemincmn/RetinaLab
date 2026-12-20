"""Aynı görüntü ve referanslarla üç sabit profilin gerçek sonuçlarını karşılaştır."""

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from retinalab.dataset_storage import write_record
from retinalab.experiments import LABELS, create_preview, run_manifest
from retinalab.pipeline import PipelineConfig
from retinalab.provenance import file_hash


def compare_methods(manifest: Path, profiles: dict[str, PipelineConfig], output: Path) -> Path:
    """Profil seçimi yapmadan, aynı manifestte sıralı koşular ve karşılaştırma üret.

    Ortak ön işleme/segmentasyon/değerlendirme kodu kullanılır. Profillerin önceden
    seçilmiş parametreleri farklı olabilir ve karşılaştırma kaydında aynen korunur.
    """
    required = {"frangi", "gabor", "matched_filter"}
    if set(profiles) != required or any(name != c.algorithm for name, c in profiles.items()):
        raise ValueError(
            "Karşılaştırmada üç yöntemin doğru algoritma adlarıyla profilleri gereklidir."
        )
    root = output / datetime.now(UTC).strftime("comparison-%Y%m%dT%H%M%S-%fZ")
    root.mkdir(parents=True, exist_ok=False)
    write_record(
        root / "request.json",
        {
            "manifest": str(manifest.resolve()),
            "manifest_sha256": file_hash(manifest),
            "profiles": {name: c.to_dict() for name, c in profiles.items()},
            "parameter_search": False,
        },
    )
    rows = []
    runs = {}
    previous = None
    for algorithm in ("frangi", "gabor", "matched_filter"):
        run = run_manifest(manifest, root, profiles[algorithm])
        record = json.loads((run / "run.json").read_text(encoding="utf-8"))
        signature = [
            (r["id"], r["image_sha256"], r["reference_sha256"], r["fov_sha256"])
            for r in record["samples"]
        ]
        if previous is not None and signature != previous:
            raise ValueError("Yöntemler arasında görüntü/referans/FOV girdileri değişti.")
        previous = signature
        create_preview(run)
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        row = {
            "algorithm": algorithm,
            "image_count": len(record["samples"]),
            "evaluated_image_count": summary["evaluated_image_count"],
        }
        row.update({key: value["mean"] for key, value in summary["metrics"].items()})
        row["mean_segmentation_seconds"] = float(
            np.mean([r["segmentation_seconds"] for r in record["samples"]])
        )
        rows.append(row)
        runs[algorithm] = run.name
        print(f"{LABELS[algorithm]} tamamlandı: {len(record['samples'])} görüntü.", flush=True)
    result = {
        "status": "complete",
        "manifest_sha256": file_hash(manifest),
        "runs": runs,
        "summary": rows,
        "aggregation": "arithmetic_mean_per_image",
        "parameter_search": False,
    }
    write_record(root / "comparison.json", result)
    with (root / "comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    _comparison_preview(root, result)
    return root


def _comparison_preview(root: Path, comparison: dict) -> Path:
    """Her yöntemin aynı ilk görüntüdeki maskesini ve hatalarını göster."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image

    fig, axes = plt.subplots(2, 4, figsize=(17, 11.5), facecolor="#f2f5f7")
    first_id = None
    for column, algorithm in enumerate(("frangi", "gabor", "matched_filter"), start=1):
        run = root / comparison["runs"][algorithm]
        sample = json.loads((run / "run.json").read_text(encoding="utf-8"))["samples"][0]
        first_id = sample["id"]
        folder = run / sample["folder"]
        panels = [
            (axes[0, column], folder / "mask.png", LABELS[algorithm]),
            (axes[1, column], folder / "errors.png", "Hata haritası"),
        ]
        if column == 1:
            panels += [
                (axes[0, 0], folder / "original.png", "Orijinal retina"),
                (axes[1, 0], folder / "reference.png", "Uzman referansı"),
            ]
        for axis, path, title in panels:
            if path.exists():
                with Image.open(path) as image:
                    axis.imshow(np.asarray(image), cmap="gray", vmin=0, vmax=255)
            else:
                axis.text(0.5, 0.5, "Referans sağlanmadı", ha="center")
            axis.set_title(title, fontsize=12, pad=10)
            axis.axis("off")
        metrics = sample["metrics"]
        if metrics:
            axes[0, column].set_title(
                f"{LABELS[algorithm]}\nDice {metrics['dice']:.3f} · IoU {metrics['iou']:.3f}",
                fontsize=12,
                pad=10,
            )
    fig.suptitle(f"RetinaLab · Üç klasik yöntem · {first_id}", fontsize=19)
    fig.text(
        0.5,
        0.025,
        (
            "Gerçek hesaplamalar · Hatalar: beyaz doğru damar / "
            "kırmızı yanlış pozitif / mavi kaçırılan damar"
        ),
        ha="center",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.94), h_pad=6, w_pad=2)
    path = root / "comparison.png"
    fig.savefig(path, dpi=125)
    plt.close(fig)
    return path
