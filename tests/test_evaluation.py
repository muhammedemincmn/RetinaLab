"""Bilinen karışıklık sayıları ve sürekli AUC ile metrik doğruluğunu sına."""

import numpy as np
import pytest

from retinalab.evaluation import evaluate_segmentation


def test_confusion_and_auc_use_only_original_fov_and_continuous_scores():
    reference = np.ones((3, 3), bool)
    reference[:2, :2] = [[True, True], [False, False]]
    prediction = np.zeros((3, 3), bool)
    prediction[:2, :2] = [[True, False], [True, False]]
    response = np.ones((3, 3), np.float32)
    response[:2, :2] = [[0.9, 0.8], [0.2, 0.1]]
    fov = np.zeros((3, 3), bool)
    fov[:2, :2] = True
    metrics = evaluate_segmentation(reference, prediction, response, fov)
    assert metrics["confusion_matrix"] == [[1, 1], [1, 1]]
    assert metrics["fov_pixels"] == 4
    assert metrics["dice"] == metrics["f1"] == 0.5
    assert metrics["iou"] == pytest.approx(1 / 3)
    assert metrics["precision"] == metrics["sensitivity"] == metrics["specificity"] == 0.5
    assert metrics["roc_auc"] == 1.0  # İkili tahminden hesaplansaydı 0,5 olurdu.


def test_reference_absence_and_undefined_metrics_are_not_fabricated():
    empty, fov = np.zeros((4, 4), bool), np.ones((4, 4), bool)
    score = np.zeros((4, 4), np.float32)
    assert evaluate_segmentation(None, empty, score, fov) is None
    metrics = evaluate_segmentation(empty, empty, score, fov)
    assert metrics["sensitivity"] is None and metrics["precision"] is None
    assert metrics["roc_auc"] is None
    assert metrics["dice"] == metrics["iou"] == 1.0
    with pytest.raises(ValueError):
        evaluate_segmentation(empty, empty, empty, fov)  # Bool AUC girdisi kabul edilmez.
