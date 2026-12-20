"""Sabit ayarlı Frangi koşuları; gerçek PNG/NPY/JSON/CSV çıktıları."""

import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np

from retinalab.datasets import LoadedSample, load_manifest, load_sample
from retinalab.io import write_png
from retinalab.pipeline import PipelineConfig, SegmentationResult, evaluate, segment
from retinalab.provenance import environment, file_hash

METRICS = (
    "accuracy",
    "sensitivity",
    "specificity",
    "precision",
    "recall",
    "dice",
    "f1",
    "iou",
    "roc_auc",
    "tp",
    "tn",
    "fp",
    "fn",
    "fov_pixels",
)
LABELS = {"frangi": "Frangi", "gabor": "Gabor", "matched_filter": "Matched Filter"}


def _json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def _save_sample(folder: Path, loaded: LoadedSample, result: SegmentationResult) -> None:
    folder.mkdir()
    write_png(folder / "original.png", loaded.rgb)
    for name in ("green", "contrast", "denoised", "corrected", "fov", "processing_mask"):
        write_png(folder / f"{name}.png", getattr(result.preprocessing, name))
    np.save(folder / "response.npy", result.response, allow_pickle=False)
    write_png(folder / "response.png", np.rint(result.response * 255).astype(np.uint8))
    write_png(folder / "thresholded.png", result.thresholded)
    write_png(folder / "mask.png", result.mask)
    overlay = loaded.rgb.copy()
    overlay[result.mask] = np.rint(
        0.45 * overlay[result.mask] + 0.55 * np.array([0, 220, 180])
    ).astype(np.uint8)
    write_png(folder / "overlay.png", overlay)
    if loaded.reference is not None:
        write_png(folder / "reference.png", loaded.reference)
        fov = result.preprocessing.fov
        errors = np.zeros_like(loaded.rgb)
        errors[loaded.reference & result.mask & fov] = [240, 240, 240]
        errors[~loaded.reference & result.mask & fov] = [245, 70, 70]
        errors[loaded.reference & ~result.mask & fov] = [60, 140, 255]
        write_png(folder / "errors.png", errors)


def run_manifest(
    manifest: Path,
    output: Path,
    config: PipelineConfig | None = None,
    sample_id: str | None = None,
) -> Path:
    """Manifesti değiştirmeden sabit ayarlarla çalıştır; parametre araması yapma.

    Her örnek aynı parametreleri kullanır. Görüş alanı kaynağı ve etiket
    mevcudiyeti kayda girer; referans olmayan görüntülerin metrikleri null kalır.
    Özet, etiketli görüntülerin görüntü başına metriklerinin aritmetik ortalamasıdır.
    """
    config = config or PipelineConfig()
    samples = load_manifest(manifest)
    if sample_id:
        samples = [s for s in samples if s.id == sample_id]
        if not samples:
            raise ValueError(f"Manifestte görüntü bulunamadı: {sample_id}")
    run = output / datetime.now(UTC).strftime(f"{config.algorithm}-%Y%m%dT%H%M%S-%fZ")
    run.mkdir(parents=True, exist_ok=False)
    record = {
        "created_utc": datetime.now(UTC).isoformat(),
        "status": "running",
        "algorithm": config.algorithm,
        "parameters": config.to_dict(),
        "manifest": str(manifest.resolve()),
        "manifest_sha256": file_hash(manifest),
        "environment": environment(),
        "sample_count": len(samples),
        "samples": [],
        "parameter_search": False,
        "evaluation_scope": "original_fov",
        "score_kind": "continuous_vessel_response_not_calibrated_probability",
    }
    _json(run / "run.json", record)
    try:
        for i, sample in enumerate(samples):
            loaded = load_sample(sample)
            start = perf_counter()
            result = segment(loaded.rgb, config, loaded.fov)
            segmentation_seconds = perf_counter() - start
            metrics = evaluate(result, loaded.reference)
            # Kullanıcı kimliğini dosya yolu olarak kullanma.
            folder = run / f"sample-{i + 1:03}"
            _save_sample(folder, loaded, result)
            row = {
                "id": sample.id,
                "dataset": sample.dataset,
                "split": sample.split,
                "folder": folder.name,
                "fov_source": result.preprocessing.fov_source,
                "image_sha256": file_hash(sample.image),
                "reference_path": str(sample.reference) if sample.reference else None,
                "reference_sha256": file_hash(sample.reference),
                "fov_sha256": file_hash(sample.fov),
                "segmentation_seconds": segmentation_seconds,
                "threshold_used": result.threshold_used,
                "metrics": metrics,
            }
            _json(folder / "result.json", row)
            record["samples"].append(row)
            _json(run / "run.json", record)
        with (run / "metrics.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=[
                    "id",
                    "dataset",
                    "split",
                    "fov_source",
                    "segmentation_seconds",
                    *METRICS,
                ],
            )
            writer.writeheader()
            for row in record["samples"]:
                values = {
                    key: row[key]
                    for key in (
                        "id",
                        "dataset",
                        "split",
                        "fov_source",
                        "segmentation_seconds",
                    )
                }
                values.update({key: (row["metrics"] or {}).get(key) for key in METRICS})
                writer.writerow(values)
        summary = {
            "image_count": len(samples),
            "evaluated_image_count": sum(row["metrics"] is not None for row in record["samples"]),
            "aggregation": "arithmetic_mean_per_image",
            "metrics": {},
        }
        for key in METRICS[:9]:
            values = [(row["metrics"] or {}).get(key) for row in record["samples"]]
            values = [v for v in values if v is not None]
            summary["metrics"][key] = {
                "mean": float(np.mean(values)) if values else None,
                "valid_images": len(values),
            }
        _json(run / "summary.json", summary)
        record["status"] = "complete"
        _json(run / "run.json", record)
    except Exception as exc:
        record["status"] = "failed"
        record["error"] = f"{type(exc).__name__}: {exc}"
        _json(run / "run.json", record)
        raise
    return run


def create_preview(run: Path, index: int = 0) -> Path:
    """Gerçek koşu çıktılarını referans ve hata haritasıyla yan yana göster."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image

    record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    row = record["samples"][index]
    label = LABELS[record["algorithm"]]
    folder = run / row["folder"]
    panels = [
        ("original.png", "Orijinal retina"),
        ("response.png", "Frangi sürekli yanıtı"),
        ("mask.png", "Çıkarılan damar maskesi"),
        ("reference.png", "Uzman referansı"),
        ("overlay.png", "Fotoğraf üzerinde damarlar"),
        ("errors.png", "Referansa göre hatalar"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(13, 11.5), facecolor="#f2f5f7")
    for axis, (name, title) in zip(axes.flat, panels, strict=True):
        path = folder / name
        if name == "response.png":
            response = np.load(folder / "response.npy", allow_pickle=False)
            axis.imshow(response, cmap="gray", vmin=0, vmax=max(float(response.max()), 1e-6))
            title = f"{label} yanıtı (görsel ölçekli)"
        elif path.exists():
            with Image.open(path) as image:
                axis.imshow(np.asarray(image), cmap="gray", vmin=0, vmax=255)
        else:
            axis.text(0.5, 0.5, "Referans sağlanmadı", ha="center")
        axis.set_title(title, fontsize=12, pad=12)
        axis.axis("off")
    fig.suptitle(f"RetinaLab · Gerçek {label} sonucu · {row['id']}", fontsize=17)
    metrics = row["metrics"]
    caption = "Referans bulunmadığından doğruluk metriği hesaplanmadı."
    if metrics:
        caption = (
            f"Dice {metrics['dice']:.3f} · IoU {metrics['iou']:.3f} · "
            f"FOV: {row['fov_source']} · {row['segmentation_seconds']:.2f} sn\n"
            "Hata haritası: beyaz doğru damar · kırmızı yanlış pozitif · mavi kaçırılan damar"
        )
    fig.text(0.5, 0.025, caption, ha="center", fontsize=10)
    fig.tight_layout(rect=(0, 0.07, 1, 0.95), h_pad=5, w_pad=2)
    path = folder / "preview.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path
