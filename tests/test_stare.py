"""STARE uzmanlarının ve etiketli alt kümenin ayrı tutulması testleri."""

import numpy as np
import pytest
from PIL import Image

from retinalab.datasets import load_manifest, load_sample
from retinalab.stare import CANONICAL_IDS, find_stare_subset, import_stare, index_stare


def make_stare(root, ids=("im0001",)):
    for folder in ("stare-images", "labels-ah", "labels-vk"):
        (root / folder).mkdir(parents=True)
    for i, stem in enumerate(sorted(ids)):
        Image.fromarray(np.full((16, 16, 3), 80 + i, np.uint8)).save(
            root / "stare-images" / f"{stem}.ppm",
        )
        for observer, column in (("ah", 5), ("vk", 9)):
            mask = np.zeros((16, 16), np.uint8)
            mask[:, column] = 255
            Image.fromarray(mask).save(root / f"labels-{observer}" / f"{stem}.{observer}.ppm")


def test_nested_subset_is_selected_instead_of_unlabeled_collection(tmp_path):
    subset = tmp_path / "nested"
    make_stare(subset)
    Image.fromarray(np.full((16, 16, 3), 10, np.uint8)).save(tmp_path / "im0001.ppm")
    assert find_stare_subset(tmp_path) == subset
    sample = index_stare(tmp_path, complete=False)[0]
    assert sample.image.parent == subset / "stare-images"
    assert sample.split == "test" and sample.fov is None
    assert load_sample(sample).reference[:, 5].all()
    vk = load_sample(index_stare(tmp_path, "vk", complete=False)[0])
    assert vk.reference[:, 9].all() and not vk.reference[:, 5].any()


def test_missing_observer_mask_and_incomplete_subset_rejected(tmp_path):
    make_stare(tmp_path)
    with pytest.raises(ValueError, match="eksik görüntü"):
        index_stare(tmp_path)
    (tmp_path / "labels-vk/im0001.vk.ppm").unlink()
    with pytest.raises(ValueError, match="labels-vk"):
        index_stare(tmp_path, complete=False)


def test_ambiguous_nested_subsets_rejected(tmp_path):
    make_stare(tmp_path / "first")
    make_stare(tmp_path / "second")
    with pytest.raises(ValueError, match="Birden fazla"):
        find_stare_subset(tmp_path)


def test_import_preserves_20_images_two_observers_and_can_repeat(tmp_path):
    source, target = tmp_path / "source", tmp_path / "data"
    make_stare(source, CANONICAL_IDS)
    result = import_stare(source, target)
    assert result["images"] == 20 and result["references"] == 40
    ah = load_manifest(target / "manifests/stare_ah.json")
    vk = load_manifest(target / "manifests/stare_vk.json")
    assert len(ah) == len(vk) == 20
    assert [s.image for s in ah] == [s.image for s in vk]
    assert not np.array_equal(load_sample(ah[0]).reference, load_sample(vk[0]).reference)
    import_stare(source, target)
    copied = target / "raw/STARE/labels-ah/im0001.ah.ppm"
    assert copied.read_bytes() == (source / "labels-ah/im0001.ah.ppm").read_bytes()
    copied.write_bytes(b"damaged")
    with pytest.raises(FileExistsError, match="üzerine yazılmadı"):
        import_stare(source, target)
