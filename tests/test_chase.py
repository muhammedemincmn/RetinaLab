"""CHASE_DB1 eşleştirmesinde gerçek hataları önleyen küçük yazılım testleri."""

import numpy as np
import pytest
from PIL import Image

from retinalab.chase import import_chase, index_chase
from retinalab.datasets import load_manifest, load_sample
from retinalab.io import read_mask


def fixture_images(root, subjects=range(1, 2)):
    root.mkdir()
    rgb = np.full((12, 12, 3), 100, np.uint8)
    mask = np.zeros((12, 12), np.uint8)
    mask[:, 5] = 255
    for i in subjects:
        for side in "LR":
            stem = f"Image_{i:02}{side}"
            Image.fromarray(rgb).save(root / f"{stem}.jpg")
            for observer in ("1stHO", "2ndHO"):
                Image.fromarray(mask).convert("1").save(root / f"{stem}_{observer}.png")


def test_one_bit_masks_are_supported_without_changing_pixel_meaning(tmp_path):
    fixture_images(tmp_path / "source")
    path = tmp_path / "source/Image_01L_1stHO.png"
    with Image.open(path) as image:
        assert image.mode == "1"
    mask = read_mask(path, (12, 12))
    assert mask.sum() == 12 and mask[:, 5].all()


def test_index_observer_selection_and_external_test_split(tmp_path):
    source = tmp_path / "source"
    fixture_images(source)
    samples = index_chase(source, observer=2, complete=False)
    assert len(samples) == 2
    assert all(s.split == "test" and s.fov is None for s in samples)
    assert samples[0].reference.name == "Image_01L_2ndHO.png"
    with pytest.raises(ValueError, match="eksik görüntüler"):
        index_chase(source)
    (source / "Image_01L_1stHO.png").unlink()
    with pytest.raises(FileNotFoundError, match="eksik dosyalar"):
        index_chase(source, complete=False)


def test_complete_import_preserves_originals_both_observers_and_is_repeatable(tmp_path):
    source, target = tmp_path / "source", tmp_path / "data"
    fixture_images(source, range(1, 15))
    imported = import_chase(source, target)
    assert imported["images"] == 28 and imported["references"] == 56
    for path in imported["manifests"]:
        samples = load_manifest(path)
        assert len(samples) == 28
        assert load_sample(samples[0]).reference.sum() == 12
    original = source / "Image_01L.jpg"
    copied = target / "raw/CHASE_DB1/Image_01L.jpg"
    assert copied.read_bytes() == original.read_bytes()
    import_chase(source, target)
    copied.write_bytes(b"corrupt")
    with pytest.raises(FileExistsError, match="üzerine yazılmadı"):
        import_chase(source, target)
    assert copied.read_bytes() == b"corrupt"
    assert original.read_bytes() != b"corrupt"
