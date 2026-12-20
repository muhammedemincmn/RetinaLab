"""Küçük yapay diziler deney verisi değil, yazılım test girdileridir."""

import json

import numpy as np
import pytest
from PIL import Image

from retinalab.datasets import Sample, load_manifest, load_sample
from retinalab.io import read_mask, read_rgb, write_png


def test_rgb_roundtrip_preserves_channel_order_and_unicode(tmp_path):
    rgb = np.zeros((12, 10, 3), np.uint8)
    rgb[..., 0], rgb[..., 1], rgb[..., 2] = 21, 82, 190
    path = tmp_path / "görüntü.png"
    write_png(path, rgb)
    np.testing.assert_array_equal(read_rgb(path), rgb)


def test_palette_gif_mask_is_read_from_palette_not_index(tmp_path):
    labels = np.array([[0, 1], [1, 0]], np.uint8)
    image = Image.fromarray(labels).convert("P")
    image.putpalette([0, 0, 0, 255, 255, 255] + [0] * 762)
    path = tmp_path / "manual.gif"
    image.save(path)
    np.testing.assert_array_equal(read_mask(path, (2, 2)), labels.astype(bool))


def test_mask_shape_and_nonbinary_values_are_rejected(tmp_path):
    path = tmp_path / "mask.png"
    write_png(path, np.array([[0, 127], [255, 0]], np.uint8))
    with pytest.raises(ValueError, match="boyutu"):
        read_mask(path, (3, 3))
    with pytest.raises(ValueError, match="0/1"):
        read_mask(path, (2, 2))


def test_missing_corrupt_and_high_bit_depth_image_fail_clearly(tmp_path):
    with pytest.raises(FileNotFoundError, match="bulunamadı"):
        read_rgb(tmp_path / "missing.png")
    bad = tmp_path / "bad.png"
    bad.write_text("not an image")
    with pytest.raises(ValueError, match="okunamadı"):
        read_rgb(bad)
    high = tmp_path / "16bit.tif"
    Image.fromarray(np.zeros((10, 10), np.uint16)).save(high)
    with pytest.raises(ValueError, match="8-bit"):
        read_rgb(high)


def test_manifest_resolves_paths_and_optional_reference(tmp_path):
    image = tmp_path / "retina.png"
    write_png(image, np.full((12, 12, 3), 100, np.uint8))
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps([{"id": "one", "image": "retina.png"}]))
    sample = load_manifest(path)[0]
    assert sample.image == image.resolve()
    loaded = load_sample(sample)
    assert loaded.reference is None and loaded.fov is None


def test_manifest_rejects_duplicate_images_across_splits(tmp_path):
    write_png(tmp_path / "retina.png", np.full((12, 12, 3), 100, np.uint8))
    path = tmp_path / "manifest.json"
    path.write_text(
        json.dumps(
            [
                {"id": "one", "image": "retina.png", "split": "development"},
                {"id": "two", "image": "retina.png", "split": "test"},
            ]
        )
    )
    with pytest.raises(ValueError, match="birden fazla"):
        load_manifest(path)


def test_empty_fov_is_rejected_but_empty_reference_is_valid(tmp_path):
    image, mask = tmp_path / "image.png", tmp_path / "mask.png"
    write_png(image, np.full((12, 12, 3), 100, np.uint8))
    write_png(mask, np.zeros((12, 12), bool))
    assert not load_sample(Sample("one", image, reference=mask)).reference.any()
    with pytest.raises(ValueError, match="FOV maskesi boş"):
        load_sample(Sample("one", image, fov=mask))
