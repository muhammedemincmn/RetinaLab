"""Sadece geliştirme verisinde sınırlı, kayıtlı Frangi parametre karşılaştırması."""

import csv
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from retinalab.algorithms.frangi import FrangiConfig
from retinalab.algorithms.gabor import GaborConfig
from retinalab.algorithms.matched_filter import MatchedFilterConfig
from retinalab.datasets import load_manifest, load_sample
from retinalab.evaluation import evaluate_segmentation
from retinalab.pipeline import PipelineConfig, segment
from retinalab.preprocessing import PreprocessConfig
from retinalab.provenance import environment, file_hash
from retinalab.segmentation import ThresholdConfig, clean_mask, threshold_response


def tune_algorithm(manifest: Path, output: Path, algorithm: str = "frangi") -> Path:
    """Önceden tanımlı 36 adayı görüntü başına ortalama Dice ile seç.

    Validation/test veya referanssız örnekleri reddeder. Seçilen ayarların
    doğrulama ve test başarısını bu fonksiyon hesaplamaz. Arama yalnızca
    arka plan düzeltmesi, ölçekler ve eşikleri kapsar; diğer ayarlar sabittir.
    """
    PipelineConfig(algorithm=algorithm)
    samples = load_manifest(manifest)
    if any(s.split != "development" or s.reference is None for s in samples):
        raise ValueError(
            "Parametre araması yalnız etiketli development görüntülerinde yapılabilir."
        )
    run = output / datetime.now(UTC).strftime(f"tuning-{algorithm}-%Y%m%dT%H%M%S-%fZ")
    run.mkdir(parents=True, exist_ok=False)
    candidates = [ThresholdConfig(method="otsu")]
    global_values = (
        (0.005, 0.01, 0.02, 0.04, 0.08)
        if algorithm == "frangi"
        else (
            0.03,
            0.05,
            0.08,
            0.12,
            0.18,
        )
    )
    hysteresis_values = (
        ((0.005, 0.02), (0.01, 0.04), (0.02, 0.08))
        if algorithm == "frangi"
        else (
            (0.03, 0.10),
            (0.05, 0.15),
            (0.08, 0.20),
        )
    )
    candidates += [ThresholdConfig(method="global", global_threshold=t) for t in global_values]
    candidates += [
        ThresholdConfig(method="hysteresis", low=low, high=high) for low, high in hysteresis_values
    ]
    record = {
        "status": "running",
        "algorithm": algorithm,
        "environment": environment(),
        "manifest_sha256": file_hash(manifest),
        "manifest": str(manifest.resolve()),
        "selection_metric": "mean_per_image_dice",
        "candidate_count": 36,
        "sample_ids": [s.id for s in samples],
        "inputs": [],
        "candidates": [],
    }

    def save():
        (run / "search.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )

    save()
    rows = []
    for background_sigma in (15.0, 0.0):
        for sigmas in ((1.0, 2.0, 3.0), (1.0, 2.0, 3.0, 4.0)):
            base = PipelineConfig(
                algorithm=algorithm,
                preprocessing=PreprocessConfig(background_sigma=background_sigma),
                frangi=FrangiConfig(sigmas=sigmas),
                gabor=GaborConfig(sigmas=sigmas),
                matched_filter=MatchedFilterConfig(sigmas=sigmas),
            )
            configurations = [replace(base, threshold=threshold) for threshold in candidates]
            totals = [[] for _ in candidates]
            offset = len(record["candidates"])
            for sample in samples:
                loaded = load_sample(sample)
                if not record["inputs"] or len(record["inputs"]) < len(samples):
                    record["inputs"].append(
                        {
                            "id": sample.id,
                            "image_sha256": file_hash(sample.image),
                            "reference_sha256": file_hash(sample.reference),
                            "fov_sha256": file_hash(sample.fov),
                        }
                    )
                filtered = segment(loaded.rgb, base, loaded.fov)
                for i, config in enumerate(configurations):
                    binary, _ = threshold_response(
                        filtered.response,
                        filtered.preprocessing.processing_mask,
                        config.threshold,
                    )
                    mask = clean_mask(
                        binary, filtered.preprocessing.processing_mask, config.morphology
                    )
                    metrics = evaluate_segmentation(
                        loaded.reference,
                        mask,
                        filtered.response,
                        filtered.preprocessing.fov,
                        include_auc=False,
                    )
                    totals[i].append(metrics["dice"])
                    rows.append(
                        {
                            "candidate": offset + i,
                            "id": sample.id,
                            "dice": metrics["dice"],
                            "sensitivity": metrics["sensitivity"],
                            "precision": metrics["precision"],
                        }
                    )
            for config, values in zip(configurations, totals, strict=True):
                record["candidates"].append(
                    {"parameters": config.to_dict(), "mean_dice": float(np.mean(values))}
                )
            save()
            print(
                f"{algorithm} geliştirme karşılaştırması: arka plan={background_sigma}, "
                f"ölçekler={sigmas}; {len(record['candidates'])}/36 aday tamamlandı.",
                flush=True,
            )
    best = max(range(len(record["candidates"])), key=lambda i: record["candidates"][i]["mean_dice"])
    record["selected_candidate"] = best
    record["status"] = "complete"
    save()
    with (run / "candidates.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["candidate", "id", "dice", "sensitivity", "precision"]
        )
        writer.writeheader()
        writer.writerows(rows)
    (run / "selected_config.json").write_text(
        json.dumps(
            record["candidates"][best]["parameters"],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return run


def tune_frangi(manifest: Path, output: Path) -> Path:
    """İlk Frangi komutu için geriye uyumlu giriş."""
    return tune_algorithm(manifest, output, "frangi")
