import numpy as np
import pandas as pd

from retinalab.junctions import candidates, match
from retinalab.morphometry import measure


def test_short_terminal_spur():
    mask = np.zeros((40, 40), bool)
    mask[15, 4:36] = True
    mask[15:21, 20] = True
    m = measure(mask)
    assert len(candidates(m, 5)) == 1
    assert candidates(m, 6) == []
    assert m.summary["junctions"] == 1


def test_matching_one_to_one():
    points = [{"center_yx": (0, 0)}, {"center_yx": (2, 1)}]
    assert match(points, [{"center_yx": (3, 4)}]) == 1
    assert match(points, []) == 0
    assert match(points, [{"center_yx": (20, 20)}]) == 0


def test_frozen_results():
    frame = pd.read_csv("docs/results/study_images.csv")
    base = frame[frame.variant == "base"]
    assert len(base) == 300
    assert base.image.nunique() == 52
    assert (base.groupby("image").image_sha.nunique() == 1).all()
    assert not frame.duplicated(["observer", "image", "method", "variant"]).any()
    assert (frame.tp + frame.tn + frame.fp + frame.fn == frame.fov_pixels).all()
    np.testing.assert_allclose(2 * frame.tp / (2 * frame.tp + frame.fp + frame.fn), frame.dice)
    old = pd.read_csv("docs/results/methods_drive_v1_validation.csv")
    drive = base[base.observer == "drive_validation"].groupby("method").dice.mean()
    np.testing.assert_allclose(drive, old.set_index("algorithm").dice.sort_index())
