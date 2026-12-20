"""Frozen DRIVE profiles, macro averages by observer. Run from project root."""

import json
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.ndimage import distance_transform_edt
from skimage.morphology import skeletonize

from retinalab.datasets import load_manifest, load_sample
from retinalab.experiments import LABELS
from retinalab.pipeline import PipelineConfig, evaluate, segment
from retinalab.provenance import environment, file_hash
from retinalab.segmentation import MorphologyConfig

OUT = Path("docs/results")
DATA = Path("data/manifests")
CONFIG = {k: Path(f"configs/{k}_drive_v1.json") for k in LABELS}


def variants(cfg):
    yield "base", cfg
    yield "no_clahe", replace(cfg, preprocessing=replace(cfg.preprocessing, clahe=False))
    yield (
        "no_background",
        replace(cfg, preprocessing=replace(cfg.preprocessing, background_sigma=0)),
    )
    yield (
        "no_cleanup",
        replace(cfg, morphology=MorphologyConfig(closing_radius=0, min_component_size=0)),
    )
    for mode in ("otsu", "global", "hysteresis"):
        if cfg.threshold.method != mode:
            yield mode, replace(cfg, threshold=replace(cfg.threshold, method=mode))
    if cfg.threshold.method == "hysteresis":
        yield (
            "high_only",
            replace(
                cfg,
                threshold=replace(
                    cfg.threshold, method="global", global_threshold=cfg.threshold.high
                ),
            ),
        )


def regional(ref, fov, mask):
    ref = ref & fov
    axis = skeletonize(ref)
    width = 2 * distance_transform_edt(np.pad(ref, 1))[1:-1, 1:-1] - 1
    return {
        k: float(mask[v].mean()) if v.any() else None
        for k, v in (("thin", axis & (width <= 3)), ("thick", axis & (width > 3)))
    }


def study(names, profiles):
    sets = {n: {s.id: s for s in load_manifest(DATA / f"{n}.json")} for n in names}
    first = sets[names[0]]
    if not all(d.keys() == first.keys() for d in sets.values()):
        raise ValueError("Görüntü kimlikleri uyuşmuyor")
    for key in first:
        samples = {n: load_sample(d[key]) for n, d in sets.items()}
        item = samples[names[0]]
        if not all(
            np.array_equal(s.rgb, item.rgb)
            and np.array_equal(s.fov, item.fov)
            and s.reference is not None
            for s in samples.values()
        ):
            raise ValueError(key)
        print(key, flush=True)
        for method, cfg in profiles.items():
            cases = variants(cfg) if names[0] == "drive_validation" else [("base", cfg)]
            for variant, c in cases:
                start = perf_counter()
                result = segment(item.rgb, c, item.fov)
                seconds = perf_counter() - start
                fov = result.preprocessing.fov
                for name, s in samples.items():
                    metrics = evaluate(result, s.reference)
                    yield dict(
                        observer=name,
                        image=key,
                        method=method,
                        variant=variant,
                        seconds=seconds,
                        green_sd=float(s.rgb[:, :, 1][fov].std()),
                        image_sha=file_hash(s.sample.image),
                        ref_sha=file_hash(s.sample.reference),
                        **{k: v for k, v in metrics.items() if not isinstance(v, list)},
                        **regional(s.reference, fov, result.mask),
                    )


if __name__ == "__main__":
    profiles = {k: PipelineConfig.from_dict(json.loads(p.read_text())) for k, p in CONFIG.items()}
    groups = [
        ["drive_validation"],
        ["stare_ah", "stare_vk"],
        ["chase_db1_observer1", "chase_db1_observer2"],
    ]
    frames = []
    for group in groups:
        df = pd.DataFrame(study(group, profiles))
        frames.append(df)
        df.to_csv(f"outputs/{group[0]}_study.csv", index=False)
    df = pd.concat(frames, ignore_index=True)
    df["low_contrast"] = df.green_sd <= df.groupby("observer").green_sd.transform("median")
    df.to_csv(OUT / "study_images.csv", index=False)
    by = df.groupby(["observer", "method", "variant"])
    summary = by.mean(numeric_only=True)
    summary["n"] = by.image.nunique()
    summary.to_csv(OUT / "study_summary.csv")
    (OUT / "study.json").write_text(
        json.dumps(
            dict(
                environment=environment(),
                profiles={k: file_hash(p) for k, p in CONFIG.items()},
                manifests={n: file_hash(DATA / f"{n}.json") for g in groups for n in g},
            ),
            indent=2,
        )
    )
