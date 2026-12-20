"""Üç yöntemin aynı girdileri ve referans durumunu koruduğunu doğrula."""

import csv
import json
from dataclasses import replace

import numpy as np
import pytest

from retinalab.comparison import compare_methods
from retinalab.io import write_png
from retinalab.measurement_report import analyze
from retinalab.pipeline import PipelineConfig


@pytest.mark.parametrize("has_reference", [True, False])
def test_comparison_runs_all_methods_on_same_image_and_exports_real_metrics(
    tmp_path, has_reference
):
    rgb = np.full((48, 48, 3), 160, np.uint8)
    rgb[:, 23:26] = 30
    write_png(tmp_path / "retina.png", rgb)
    row = {"id": "one", "image": "retina.png", "split": "validation"}
    if has_reference:
        reference = np.zeros((48, 48), bool)
        reference[:, 23:26] = True
        write_png(tmp_path / "reference.png", reference)
        row["reference"] = "reference.png"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([row]))
    profiles = {
        name: replace(PipelineConfig(), algorithm=name)
        for name in ("frangi", "gabor", "matched_filter")
    }
    root = compare_methods(manifest, profiles, tmp_path / "outputs")
    record = json.loads((root / "comparison.json").read_text())
    assert record["status"] == "complete"
    assert set(record["runs"]) == set(profiles)
    assert all(r["image_count"] == 1 for r in record["summary"])
    assert all(r["evaluated_image_count"] == int(has_reference) for r in record["summary"])
    assert all((r["dice"] is not None) == has_reference for r in record["summary"])
    assert (root / "comparison.png").is_file() and (root / "comparison.csv").is_file()
    hashes = []
    for name, folder in record["runs"].items():
        result = json.loads((root / folder / "run.json").read_text())
        assert result["algorithm"] == name
        hashes.append(result["samples"][0]["image_sha256"])
    assert len(set(hashes)) == 1

    report = analyze(root, tmp_path / "outputs")
    with (report / "measurements.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 3 + int(has_reference)
    assert sum(r["method"] == "reference" for r in rows) == int(has_reference)
    for row in rows:
        folder = report / row["folder"]
        assert (folder / "preview.png").is_file()
        assert np.load(folder / "width_px.npy").shape == rgb.shape[:2]
        network = json.loads((folder / "network.json").read_text())
        length = sum(s["length_px"] for s in network["segments"])
        length += float(row["junction_internal_length_px"])
        assert length == pytest.approx(float(row["length_px"]))


def test_missing_or_incorrect_profile_is_rejected_before_writing(tmp_path):
    with pytest.raises(ValueError, match="profilleri"):
        compare_methods(tmp_path / "unused", {"gabor": PipelineConfig()}, tmp_path / "outputs")
    assert not (tmp_path / "outputs").exists()
