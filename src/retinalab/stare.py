"""STARE'nin etiketli 20 görüntüsünü iki ayrı uzman referansıyla yükle."""

import hashlib
import os
import shutil
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from retinalab.dataset_storage import write_record
from retinalab.datasets import Sample, load_sample

CANONICAL_IDS = {
    "im0001",
    "im0002",
    "im0003",
    "im0004",
    "im0005",
    "im0044",
    "im0077",
    "im0081",
    "im0082",
    "im0139",
    "im0162",
    "im0163",
    "im0235",
    "im0236",
    "im0239",
    "im0240",
    "im0255",
    "im0291",
    "im0319",
    "im0324",
}


def find_stare_subset(root: Path) -> Path:
    """Üç kardeş klasörü bul; birden çok adayda sessizce seçim yapma."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"STARE klasörü bulunamadı: {root}")
    candidates = {
        folder.parent
        for folder in root.rglob("stare-images")
        if folder.is_dir()
        and (folder.parent / "labels-ah").is_dir()
        and (folder.parent / "labels-vk").is_dir()
    }
    if not candidates:
        raise ValueError("STARE için stare-images, labels-ah ve labels-vk klasörleri gerekli.")
    if len(candidates) > 1:
        raise ValueError("Birden fazla STARE alt kümesi var; klasörü açıkça belirtin.")
    return candidates.pop()


def index_stare(root: Path, observer: str = "ah", *, complete: bool = True) -> list[Sample]:
    """AH/VK maskelerini kimlikle eşleştir; geniş ham koleksiyonu örnek sayma."""
    if observer not in {"ah", "vk"}:
        raise ValueError("STARE uzmanı ah veya vk olmalıdır.")
    root = find_stare_subset(root)
    images = {p.stem: p for p in (root / "stare-images").glob("*.ppm")}
    found = set(images)
    if not found or found - CANONICAL_IDS:
        raise ValueError("STARE alt kümesinde beklenmeyen görüntü kimlikleri var.")
    if complete and found != CANONICAL_IDS:
        raise ValueError(f"STARE eksik görüntü kimlikleri: {sorted(CANONICAL_IDS - found)}")
    for folder, suffix in (("stare-images", ""), ("labels-ah", ".ah"), ("labels-vk", ".vk")):
        expected = {f"{stem}{suffix}.ppm" for stem in found}
        actual = {
            p.name for p in (root / folder).iterdir() if p.is_file() and not p.name.startswith(".")
        }
        if actual != expected:
            raise ValueError(
                f"STARE {folder} eşleşmesi hatalı; eksik: {sorted(expected - actual)}, "
                f"beklenmeyen: {sorted(actual - expected)}"
            )
    return [
        Sample(
            id=f"STARE-{stem}",
            image=images[stem],
            dataset="STARE",
            split="test",
            reference=root / f"labels-{observer}" / f"{stem}.{observer}.ppm",
        )
        for stem in sorted(found)
    ]


def import_stare(source: Path, data_root: Path) -> dict:
    """20 fotoğraf/40 maskeyi kayıpsız aktar; uzmanları iki manifestte koru.

    Uzman maskeleri birleştirilmez; resmi FOV varmış gibi sunulmaz. Veri dış
    test için ayrılır; complete=False yalnızca küçük yazılım testleri içindir.
    """
    source, data_root = source.resolve(), data_root.resolve()
    subset = find_stare_subset(source)
    destination = data_root / "raw" / "STARE"
    groups = {observer: index_stare(subset, observer) for observer in ("ah", "vk")}
    report = []
    for ah, vk in zip(groups["ah"], groups["vk"], strict=True):
        row = {"id": ah.id, "observers": {}}
        for observer, sample in (("ah", ah), ("vk", vk)):
            loaded = load_sample(sample)
            if not loaded.reference.any():
                raise ValueError(f"STARE uzman maskesi boş: {sample.reference}")
            row["shape"] = list(loaded.rgb.shape)
            row["observers"][observer] = {"vessel_pixels": int(loaded.reference.sum())}
        report.append(row)
    files = sorted(
        {
            p
            for group in groups.values()
            for sample in group
            for p in (sample.image, sample.reference)
        }
    )
    inventory = []
    for path in files:
        relative = path.relative_to(subset)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        target = destination / relative
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise FileExistsError(f"Hedefte farklı dosya var, üzerine yazılmadı: {target}")
        inventory.append(
            {"name": relative.as_posix(), "bytes": path.stat().st_size, "sha256": digest}
        )
    for path, record in zip(files, inventory, strict=True):
        target = destination / record["name"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(path, target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != record["sha256"]:
            raise OSError(f"Kopyalama doğrulaması başarısız: {target}")
    manifests = []
    for observer in ("ah", "vk"):
        manifest = data_root / "manifests" / f"stare_{observer}.json"
        rows = []
        for sample in index_stare(destination, observer):
            row = asdict(sample)
            for key in ("image", "reference", "fov"):
                row[key] = os.path.relpath(row[key], manifest.parent) if row[key] else None
            rows.append(row)
        write_record(manifest, rows)
        manifests.append(str(manifest))
    write_record(
        data_root / "metadata/stare_source.json",
        {
            "dataset": "STARE",
            "origin": "user_supplied_local_directory",
            "source_directory": str(source),
            "selected_subset": str(subset),
            "official_landing_page": "https://cecas.clemson.edu/~ahoover/stare/",
            "citation_doi": "10.1109/42.845178",
            "official_archive_checksum_verified": False,
            "license_verified": False,
            "image_count": 20,
            "reference_mask_count": 40,
            "provided_fov": False,
            "split_policy": "external_test_only; no parameter optimization",
            "observer_policy": "AH primary, VK separate secondary comparison; never merged",
            "files": inventory,
        },
    )
    write_record(
        data_root / "metadata/stare_validation.json",
        {
            "dataset": "STARE",
            "image_count": 20,
            "reference_mask_count": 40,
            "samples": report,
            "segmentation_metrics": None,
        },
    )
    return {
        "validated_utc": datetime.now(UTC).isoformat(),
        "images": 20,
        "references": 40,
        "destination": str(destination),
        "manifests": manifests,
    }
