"""DRIVE görüntüleri, FOV ve uzman maskeleri için açık eşleştirme."""

import hashlib
import os
import shutil
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from retinalab.dataset_storage import write_record
from retinalab.datasets import Sample, load_sample

SOURCE_URL = "https://drive.grand-challenge.org/DRIVE/"
KAGGLE_URL = (
    "https://www.kaggle.com/datasets/andrewmvd/drive-digital-retinal-images-for-vessel-extraction"
)


def index_drive(root: Path) -> list[Sample]:
    """40 fotoğrafı dosya kimliğiyle eşleştir; FOV'u damar referansı sayma.

    Orijinal training kısmı: 21–36 geliştirme, 37–40 doğrulama. Orijinal
    test kısmı: 01–20 test; uzman maskesi yoksa reference=None. Bu ayrım
    performans sonuçları görülmeden sabitlenmiştir; model eğitimi yapılmaz.
    """
    root = Path(root).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"DRIVE klasörü bulunamadı: {root}")
    samples = []
    for partition, indices in (("training", range(21, 41)), ("test", range(1, 21))):
        folder = root / partition
        expected_images = {f"{i:02}_{partition}.tif" for i in indices}
        actual_images = {p.name for p in (folder / "images").glob("*") if p.is_file()}
        actual_images = {name for name in actual_images if not name.startswith(".")}
        if expected_images != actual_images:
            raise ValueError(
                f"DRIVE {partition} görüntü eşleşmesi hatalı; "
                f"eksik: {sorted(expected_images - actual_images)}, "
                f"beklenmeyen: {sorted(actual_images - expected_images)}"
            )
        expected_fov = {f"{i:02}_{partition}_mask.gif" for i in indices}
        actual_fov = {
            p.name
            for p in (folder / "mask").glob("*")
            if p.is_file() and not p.name.startswith(".")
        }
        if expected_fov != actual_fov:
            raise ValueError(f"DRIVE {partition} FOV dosyaları eksik veya eşleşmiyor.")
        # Test etiketleri bazı dağıtımlarda yoktur; varmış gibi varsayılmaz.
        manual_folder = folder / "1st_manual"
        has_manual = partition == "training" or manual_folder.exists()
        if has_manual:
            expected_manual = {f"{i:02}_manual1.gif" for i in indices}
            actual_manual = {
                p.name
                for p in manual_folder.glob("*")
                if p.is_file() and not p.name.startswith(".")
            }
            if expected_manual != actual_manual:
                raise ValueError(f"DRIVE {partition} uzman maskeleri eksik veya eşleşmiyor.")
        for i in indices:
            split = "test" if partition == "test" else ("development" if i <= 36 else "validation")
            samples.append(
                Sample(
                    id=f"DRIVE-{i:02}",
                    dataset="DRIVE",
                    split=split,
                    image=folder / "images" / f"{i:02}_{partition}.tif",
                    reference=manual_folder / f"{i:02}_manual1.gif" if has_manual else None,
                    fov=folder / "mask" / f"{i:02}_{partition}_mask.gif",
                )
            )
    return samples


def import_drive(source: Path, data_root: Path) -> dict:
    """Kaynağı doğrula, baytlarını koruyarak kopyala ve ayrımları manifestle kaydet."""
    source, data_root = source.resolve(), data_root.resolve()
    destination = data_root / "raw" / "DRIVE"
    samples = index_drive(source)
    report = []
    pixel_hashes: dict[str, str] = {}
    for sample in samples:
        loaded = load_sample(sample)
        digest = hashlib.sha256(loaded.rgb.tobytes()).hexdigest()
        if digest in pixel_hashes:
            raise ValueError(
                f"Aynı görüntü içeriği tekrar ediyor: {sample.id}, {pixel_hashes[digest]}"
            )
        pixel_hashes[digest] = sample.id
        if loaded.reference is not None and not loaded.reference.any():
            raise ValueError(f"Uzman damar maskesi boş: {sample.id}")
        report.append(
            {
                "id": sample.id,
                "split": sample.split,
                "shape": list(loaded.rgb.shape),
                "provided_fov": True,
                "fov_pixels": int(loaded.fov.sum()),
                "reference_available": loaded.reference is not None,
                "reference_pixels": int(loaded.reference.sum())
                if loaded.reference is not None
                else None,
            }
        )
    files = sorted(
        {
            p
            for sample in samples
            for p in (
                sample.image,
                sample.reference,
                sample.fov,
            )
            if p is not None
        }
    )
    inventory = []
    for path in files:
        relative = path.relative_to(source)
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
    imported = index_drive(destination)
    manifests = []
    for split in ("development", "validation", "test"):
        manifest = data_root / "manifests" / f"drive_{split}.json"
        rows = []
        for sample in imported:
            if sample.split != split:
                continue
            row = asdict(sample)
            for key in ("image", "reference", "fov"):
                row[key] = os.path.relpath(row[key], manifest.parent) if row[key] else None
            rows.append(row)
        write_record(manifest, rows)
        manifests.append(str(manifest))
    record = {
        "dataset": "DRIVE",
        "origin": "user_supplied_kaggle_download",
        "source_directory": str(source),
        "official_landing_page": SOURCE_URL,
        "kaggle_page": KAGGLE_URL,
        "official_archive_checksum_verified": False,
        "license_verified": False,
        "citation_doi": "10.1109/TMI.2004.825627",
        "image_count": len(imported),
        "reference_count": sum(s.reference is not None for s in imported),
        "fov_count": len(imported),
        "splits": {
            split: [s.id for s in imported if s.split == split]
            for split in (
                "development",
                "validation",
                "test",
            )
        },
        "files": inventory,
    }
    write_record(data_root / "metadata/drive_source.json", record)
    write_record(
        data_root / "metadata/drive_validation.json",
        {
            "dataset": "DRIVE",
            "samples": report,
            "segmentation_metrics": None,
        },
    )
    return {
        "validated_utc": datetime.now(UTC).isoformat(),
        "images": len(imported),
        "references": record["reference_count"],
        "fov_masks": len(imported),
        "test_reference_count": sum(s.reference is not None for s in imported if s.split == "test"),
        "destination": str(destination),
        "manifests": manifests,
    }
