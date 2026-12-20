"""Küçük yapay diziler yalnızca algoritma davranışı ve sınır durumlarını test eder."""

import numpy as np
import pytest

from retinalab.algorithms.frangi import FrangiConfig, frangi_response
from retinalab.segmentation import (
    MorphologyConfig,
    ThresholdConfig,
    clean_mask,
    threshold_response,
)


def test_frangi_detects_dark_ridge_in_correct_polarity():
    x = np.arange(65) - 32
    profile = 210 - 150 * np.exp(-(x * x) / 8)
    image = np.tile(profile.astype(np.uint8), (65, 1))
    response = frangi_response(image, np.ones(image.shape, bool))
    assert response.dtype == np.float32
    assert response[10:55, 32].mean() > response[10:55, 10].mean() + 0.1
    assert np.isfinite(response).all()


def test_frangi_constant_image_has_no_false_response():
    image = np.full((32, 32), 90, np.uint8)
    assert not frangi_response(image, np.ones(image.shape, bool)).any()
    with pytest.raises(ValueError):
        FrangiConfig(sigmas=(0,))
    with pytest.raises(ValueError):
        FrangiConfig(gamma=float("nan"))


def test_otsu_uses_only_processing_mask():
    response = np.zeros((32, 32), np.float32)
    mask = np.zeros((32, 32), bool)
    mask[10:20, 10:20] = True
    response[10:15, 10:20] = 0.2
    response[15:20, 10:20] = 0.7
    _, first = threshold_response(response, mask)
    response[~mask] = 1.0
    binary, second = threshold_response(response, mask)
    assert first == second
    assert not binary[~mask].any()
    assert binary[15:20, 10:20].all()
    assert not binary[10:15, 10:20].any()


def test_hysteresis_keeps_connected_weak_vessel_but_discards_isolated_response():
    response = np.zeros((10, 10), np.float32)
    response[3, 2] = 0.8
    response[3, 3:7] = 0.3
    response[7, 2:7] = 0.3
    result, _ = threshold_response(
        response,
        np.ones(response.shape, bool),
        ThresholdConfig(method="hysteresis", low=0.2, high=0.6),
    )
    assert result[3, 2:7].all() and not result[7].any()


def test_morphology_preserves_diagonal_connectivity_and_does_not_escape_fov():
    binary = np.eye(10, dtype=bool)
    binary[0, 9] = True
    mask = np.ones(binary.shape, bool)
    config = MorphologyConfig(closing_radius=0, min_component_size=3)
    result = clean_mask(binary, mask, config)
    assert result.sum() == 10 and not result[0, 9]
    mask[5:, :] = False
    result = clean_mask(binary, mask, MorphologyConfig(closing_radius=1))
    assert not result[~mask].any()


@pytest.mark.parametrize("bad", [float("nan"), -1, 1.1])
def test_invalid_scores_rejected(bad):
    response = np.full((8, 8), bad, np.float32)
    with pytest.raises(ValueError):
        threshold_response(response, np.ones((8, 8), bool))


def test_empty_response_does_not_create_vessels():
    mask = np.ones((8, 8), bool)
    result, used = threshold_response(np.zeros(mask.shape, np.float32), mask)
    assert not result.any() and used["threshold"] is None
