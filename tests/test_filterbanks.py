"""Gabor/matched filter matematiği ve ortak sözleşmeyi doğrula."""

import numpy as np
import pytest

from retinalab.algorithms.gabor import GaborConfig, gabor_kernels, gabor_response
from retinalab.algorithms.matched_filter import (
    MatchedFilterConfig,
    matched_filter_response,
    matched_kernels,
)
from retinalab.pipeline import PipelineConfig, segment


@pytest.mark.parametrize(
    "kernels", [gabor_kernels(GaborConfig()), matched_kernels(MatchedFilterConfig())]
)
def test_kernels_are_zero_mean_and_have_unit_positive_mass(kernels):
    assert len(kernels) == 36
    for kernel in kernels:
        assert abs(float(kernel.sum())) < 1e-6
        assert kernel[kernel > 0].sum() == pytest.approx(1, abs=1e-6)
        assert not kernel.flags.writeable


@pytest.mark.parametrize("method", [gabor_response, matched_filter_response])
@pytest.mark.parametrize("angle", [0, np.pi / 4, np.pi / 2])
def test_dark_vessels_at_multiple_angles_are_high_response(method, angle):
    y, x = np.mgrid[-40:41, -40:41]
    normal = x * np.cos(angle) + y * np.sin(angle)
    image = np.rint(210 - 160 * np.exp(-(normal**2) / 8)).astype(np.uint8)
    score = method(image, np.ones(image.shape, bool))
    assert score.dtype == np.float32 and np.isfinite(score).all()
    assert 0 <= score.min() <= score.max() <= 1
    assert score[40, 40] > 0.2
    assert score[40, 40] > score[np.abs(normal) > 20].mean() + 0.15


@pytest.mark.parametrize("method", [gabor_response, matched_filter_response])
def test_constant_fov_and_outside_fov_do_not_generate_vessels(method):
    image = np.zeros((64, 64), np.uint8)
    image[10:54, 10:54] = 120
    fov = image > 0
    score = method(image, fov)
    assert not score.any()
    image[20:45, 30:33] = 30
    score = method(image, fov)
    assert not score[~fov].any() and score[fov].max() > 0


@pytest.mark.parametrize(
    "config",
    [
        lambda: GaborConfig(orientations=0),
        lambda: GaborConfig(aspect_ratio=0),
        lambda: GaborConfig(sigmas=[float("nan")]),
        lambda: MatchedFilterConfig(length=0),
        lambda: MatchedFilterConfig(sigmas=[]),
        lambda: PipelineConfig(algorithm="unet"),
    ],
)
def test_invalid_filter_configuration_rejected(config):
    with pytest.raises(ValueError):
        config()


@pytest.mark.parametrize("algorithm", ["gabor", "matched_filter"])
def test_json_profile_dispatch_roundtrip_and_no_reference_needed(algorithm):
    config = PipelineConfig.from_dict({"algorithm": algorithm})
    assert PipelineConfig.from_dict(config.to_dict()) == config
    rgb = np.full((48, 48, 3), 140, np.uint8)
    rgb[:, 22:25] = 30
    result = segment(rgb, config, fov=np.ones((48, 48), bool))
    assert result.response.dtype == np.float32
    assert result.mask.dtype == bool
    assert result.response.max() > 0
