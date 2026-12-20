"""Boyut, maske, deterministik çalışma ve sınır durumları testleri."""

import json

import numpy as np
import pytest

from retinalab.cli import main, save_preprocessing
from retinalab.io import write_png
from retinalab.preprocessing import PreprocessConfig, estimate_fov, preprocess


def test_green_channel_and_disabled_stages_are_identity_inside_fov():
    rgb = np.full((32, 32, 3), (140, 80, 10), dtype=np.uint8)
    fov = np.zeros((32, 32), bool)
    fov[4:28, 4:28] = True
    config = PreprocessConfig(clahe=False, median_size=1, background_sigma=0, fov_erosion=0)
    result = preprocess(rgb, config, fov)
    assert result.fov_source == "provided"
    for stage in (result.green, result.contrast, result.denoised, result.corrected):
        assert (stage[fov] == 80).all()
        assert (stage[~fov] == 0).all()
    np.testing.assert_array_equal(result.fov, fov)
    assert (rgb[..., 1] == 80).all(), "Girdi değiştirilmemeli."


def test_fov_keeps_largest_component_fills_holes_and_excludes_noise():
    rgb = np.zeros((64, 64, 3), np.uint8)
    rgb[10:54, 10:54] = 100
    rgb[25:30, 25:30] = 0
    rgb[1:3, 1:3] = 100
    fov = estimate_fov(rgb)
    assert fov.sum() == 44 * 44
    assert fov[27, 27] and not fov[1, 1]


def test_background_correction_retains_dark_vessel_and_is_deterministic():
    rgb = np.full((96, 96, 3), 140, np.uint8)
    rgb[:, 46:50] = 40
    fov = np.ones((96, 96), bool)
    cfg = PreprocessConfig(clahe=False, median_size=1, background_sigma=8)
    first, second = preprocess(rgb, cfg, fov), preprocess(rgb, cfg, fov)
    assert first.corrected[48, 48] < first.corrected[48, 40]
    np.testing.assert_array_equal(first.corrected, second.corrected)
    assert first.fov.sum() > first.processing_mask.sum()


def test_constant_image_no_nan_and_empty_image_rejected():
    rgb = np.full((32, 32, 3), 90, np.uint8)
    result = preprocess(rgb, fov=np.ones((32, 32), bool))
    assert result.corrected.dtype == np.uint8
    assert not result.corrected.any()
    with pytest.raises(ValueError, match="Görüş alanı"):
        preprocess(np.zeros_like(rgb))
    with pytest.raises(ValueError, match="FOV"):
        preprocess(rgb, fov=np.ones((16, 16), bool))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"median_size": 4},
        {"clip_limit": float("nan")},
        {"tile_grid": 0},
        {"background_sigma": -1},
        {"fov_erosion": 1.5},
        {"fov_threshold": 300},
        {"clahe": "false"},
    ],
)
def test_invalid_parameters_rejected(kwargs):
    with pytest.raises(ValueError):
        PreprocessConfig(**kwargs)


def test_cli_outputs_provenance_without_fabricated_metrics(tmp_path):
    path = tmp_path / "retina.png"
    write_png(path, np.full((32, 32, 3), 90, np.uint8))
    run = save_preprocessing(path, None, tmp_path / "outputs", PreprocessConfig())
    record = json.loads((run / "run.json").read_text())
    assert record["evaluation"] is None
    assert record["fov_source"] == "estimated"
    assert len(record["input_sha256"]) == 64
    assert len(list(run.glob("*.png"))) == 7
    with pytest.raises(SystemExit) as error:
        main(["preprocess", str(tmp_path / "missing.png")])
    assert error.value.code == 2
