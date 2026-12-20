"""Gerçek dosya sözleşmesi ve referanssız/saklanan koşu davranışı."""

import json

import numpy as np
import pytest

from retinalab.datasets import load_manifest, load_sample
from retinalab.experiments import run_manifest
from retinalab.io import write_png
from retinalab.pipeline import PipelineConfig, evaluate, segment
from retinalab.tuning import tune_algorithm, tune_frangi


def test_pipeline_evaluates_full_fov_including_eroded_boundary():
    rgb = np.full((32, 32, 3), 100, np.uint8)
    fov = np.ones((32, 32), bool)
    reference = np.zeros((32, 32), bool)
    reference[0, :] = True
    result = segment(rgb, fov=fov)
    assert result.preprocessing.processing_mask.sum() < fov.sum()
    metrics = evaluate(result, reference)
    assert metrics["fov_pixels"] == 1024 and metrics["fn"] == 32


def test_saved_manifest_run_preserves_scores_and_has_no_reference_metrics(tmp_path):
    rgb = np.full((32, 32, 3), 160, np.uint8)
    rgb[:, 14:17] = 40
    write_png(tmp_path / "retina.png", rgb)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([{"id": "example", "image": "retina.png"}]))
    run = run_manifest(manifest, tmp_path / "outputs")
    record = json.loads((run / "run.json").read_text())
    assert record["status"] == "complete" and record["parameter_search"] is False
    assert record["samples"][0]["metrics"] is None
    assert record["samples"][0]["fov_source"] == "estimated"
    score = np.load(run / "sample-001/response.npy", allow_pickle=False)
    sample = load_sample(load_manifest(manifest)[0])
    np.testing.assert_array_equal(score, segment(sample.rgb).response)
    summary = json.loads((run / "summary.json").read_text())
    assert summary["evaluated_image_count"] == 0
    assert summary["metrics"]["dice"]["mean"] is None
    assert not (run / "sample-001/reference.png").exists()


def test_unknown_config_and_missing_sample_id_rejected(tmp_path):
    with pytest.raises(ValueError):
        PipelineConfig.from_dict({"unknown": 1})
    with pytest.raises(ValueError):
        PipelineConfig.from_dict({"threshold": {"low": 0.8, "high": 0.1}})
    write_png(tmp_path / "image.png", np.full((32, 32, 3), 90, np.uint8))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([{"id": "one", "image": "image.png"}]))
    with pytest.raises(ValueError, match="bulunamadı"):
        run_manifest(manifest, tmp_path / "output", sample_id="absent")


@pytest.mark.parametrize("split", ["validation", "test", "unassigned"])
def test_parameter_search_refuses_non_development_data(tmp_path, split):
    write_png(tmp_path / "image.png", np.full((16, 16, 3), 90, np.uint8))
    write_png(tmp_path / "reference.png", np.ones((16, 16), bool))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            [
                {
                    "id": "one",
                    "image": "image.png",
                    "reference": "reference.png",
                    "split": split,
                }
            ]
        )
    )
    with pytest.raises(ValueError, match="development"):
        tune_frangi(manifest, tmp_path / "outputs")
    assert not (tmp_path / "outputs").exists()


@pytest.mark.parametrize("algorithm", ["gabor", "matched_filter"])
def test_other_algorithms_also_refuse_test_data_for_tuning(tmp_path, algorithm):
    write_png(tmp_path / "image.png", np.full((16, 16, 3), 90, np.uint8))
    write_png(tmp_path / "reference.png", np.ones((16, 16), bool))
    manifest = tmp_path / "test.json"
    manifest.write_text(
        json.dumps(
            [
                {
                    "id": "one",
                    "image": "image.png",
                    "reference": "reference.png",
                    "split": "test",
                }
            ]
        )
    )
    with pytest.raises(ValueError, match="development"):
        tune_algorithm(manifest, tmp_path / "outputs", algorithm)
