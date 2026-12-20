"""DRIVE FOV/referans ayrımı ve test sızıntısı kontrolleri."""

import numpy as np
import pytest
from PIL import Image

from retinalab.datasets import load_manifest
from retinalab.drive import import_drive, index_drive


def make_drive(root):
    for partition, indices in (("training", range(21, 41)), ("test", range(1, 21))):
        for name in ("images", "mask"):
            (root / partition / name).mkdir(parents=True)
        if partition == "training":
            (root / partition / "1st_manual").mkdir()
        for i in indices:
            Image.fromarray(np.full((16, 16, 3), i * 5, np.uint8)).save(
                root / partition / "images" / f"{i:02}_{partition}.tif",
            )
            mask = np.zeros((16, 16), np.uint8)
            mask[1:15, 1:15] = 255
            Image.fromarray(mask).save(root / partition / "mask" / f"{i:02}_{partition}_mask.gif")
            if partition == "training":
                mask[:, :] = 0
                mask[2:14, 7] = 255
                Image.fromarray(mask).save(root / partition / "1st_manual" / f"{i:02}_manual1.gif")


def test_splits_are_disjoint_and_unlabeled_test_never_uses_fov_as_reference(tmp_path):
    make_drive(tmp_path)
    samples = index_drive(tmp_path)
    dev = {s.id for s in samples if s.split == "development"}
    val = {s.id for s in samples if s.split == "validation"}
    test = [s for s in samples if s.split == "test"]
    assert len(dev) == 16 and len(val) == 4 and len(test) == 20
    assert not dev & val
    assert all(s.reference is None and s.fov.is_file() for s in test)
    assert dev.isdisjoint(s.id for s in test)


def test_missing_reference_is_an_error_for_training(tmp_path):
    make_drive(tmp_path)
    (tmp_path / "training/1st_manual/21_manual1.gif").unlink()
    with pytest.raises(ValueError, match="uzman maskeleri"):
        index_drive(tmp_path)


def test_import_with_fov_and_missing_test_labels_is_repeatable(tmp_path):
    source, target = tmp_path / "source", tmp_path / "data"
    make_drive(source)
    result = import_drive(source, target)
    assert result["images"] == 40 and result["references"] == 20
    assert result["fov_masks"] == 40 and result["test_reference_count"] == 0
    test = load_manifest(target / "manifests/drive_test.json")
    assert all(s.reference is None for s in test)
    assert len(load_manifest(target / "manifests/drive_validation.json")) == 4
    import_drive(source, target)
    copied = target / "raw/DRIVE/test/images/01_test.tif"
    assert copied.read_bytes() == (source / "test/images/01_test.tif").read_bytes()


def test_same_pixels_under_different_ids_are_rejected(tmp_path):
    source = tmp_path / "source"
    make_drive(source)
    image = source / "training/images/21_training.tif"
    (source / "test/images/01_test.tif").write_bytes(image.read_bytes())
    with pytest.raises(ValueError, match="görüntü içeriği tekrar"):
        import_drive(source, tmp_path / "data")
