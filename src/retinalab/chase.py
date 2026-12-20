"""Yerel CHASE_DB1 verisini değiştirmeden doğrula ve projeye aktar."""

import hashlib
import os
import shutil
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from retinalab.dataset_storage import write_record
from retinalab.datasets import Sample, load_sample

SOURCE_URL = (
    "https://researchinnovation.kingston.ac.uk/en/datasets/"
    "chasedb1-retinal-vessel-reference-dataset-4/"
)


def index_chase(root: Path, observer: int = 1, *, complete: bool = True) -> list[Sample]:
    """Kimlikle eşleştir; iki göz ve iki uzman dosyalarının eksikliğini reddet.

    CHASE_DB1 bu projede dış test verisidir. Uzmanlar ayrı manifestlerde tutulur;
    aynı fotoğraf iki bağımsız görüntüymüş gibi sayılmaz. complete=False yalnızca
    küçük yazılım testleri için tam 28 görüntü koşulunu kaldırır.
    """
    root = Path(root).resolve()
    if type(observer) is not int or observer not in {1, 2}:
        raise ValueError("Uzman 1 veya 2 olmalıdır.")
    if not root.is_dir():
        raise FileNotFoundError(f"CHASE_DB1 klasörü bulunamadı: {root}")
    paths = sorted(root.glob("Image_*.jpg"))
    canonical = {f"Image_{i:02}{side}" for i in range(1, 15) for side in "LR"}
    found = {p.stem for p in paths}
    if not found or found - canonical:
        raise ValueError("Geçerli CHASE_DB1 görüntü kimlikleri bulunamadı.")
    if complete and found != canonical:
        raise ValueError(f"CHASE_DB1 eksik görüntüler: {sorted(canonical - found)}")
    expected = {
        f"{stem}{suffix}" for stem in found for suffix in (".jpg", "_1stHO.png", "_2ndHO.png")
    }
    actual = {p.name for p in root.iterdir() if p.is_file() and not p.name.startswith(".")}
    if expected - actual:
        raise FileNotFoundError(f"CHASE_DB1 eksik dosyalar: {sorted(expected - actual)}")
    if actual - expected:
        raise ValueError(
            f"Beklenmeyen dosyalar (eşleşmeyi kontrol edin): {sorted(actual - expected)}"
        )
    suffix = "1stHO" if observer == 1 else "2ndHO"
    return [
        Sample(
            id=f"CHASE_DB1-{image.stem}",
            image=image,
            dataset="CHASE_DB1",
            split="test",
            reference=root / f"{image.stem}_{suffix}.png",
        )
        for image in paths
    ]


def import_chase(source: Path, data_root: Path) -> dict:
    """84 dosyayı doğrula, SHA-256 kontrolüyle kopyala, iki test manifesti yaz.

    Kaynaklar dönüştürülmez; hazır FOV uydurulmaz. Resmi arşive ait bağımsız
    checksum bulunmadığından veri kökeni kullanıcı tarafından sağlanan kopyadır.
    """
    source = source.resolve()
    data_root = data_root.resolve()
    destination = data_root / "raw" / "CHASE_DB1"
    samples = index_chase(source)
    report = []
    for sample in samples:
        row = {"id": sample.id, "subject": sample.image.stem[6:8], "observers": {}}
        for observer in (1, 2):
            ref = source / f"{sample.image.stem}_{'1stHO' if observer == 1 else '2ndHO'}.png"
            loaded = load_sample(Sample(sample.id, sample.image, reference=ref))
            if not loaded.reference.any():
                raise ValueError(f"Boş uzman damar maskesi: {ref.name}")
            row["shape"] = list(loaded.rgb.shape)
            row["observers"][str(observer)] = {
                "reference": ref.name,
                "vessel_pixels": int(loaded.reference.sum()),
            }
        report.append(row)
    inventory = []
    files = sorted(p for p in source.iterdir() if p.is_file() and not p.name.startswith("."))
    for path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        target = destination / path.name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise FileExistsError(f"Hedefte farklı dosya var, üzerine yazılmadı: {target}")
        inventory.append({"name": path.name, "bytes": path.stat().st_size, "sha256": digest})
    destination.mkdir(parents=True, exist_ok=True)
    for path, record in zip(files, inventory, strict=True):
        target = destination / path.name
        if not target.exists():
            shutil.copy2(path, target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != record["sha256"]:
            raise OSError(f"Kopyalama doğrulaması başarısız: {target}")
    manifests = []
    for observer in (1, 2):
        manifest = data_root / "manifests" / f"chase_db1_observer{observer}.json"
        rows = []
        for sample in index_chase(destination, observer):
            row = asdict(sample)
            for key in ("image", "reference", "fov"):
                row[key] = os.path.relpath(row[key], manifest.parent) if row[key] else None
            rows.append(row)
        write_record(manifest, rows)
        manifests.append(str(manifest))
    record = {
        "dataset": "CHASE_DB1",
        "origin": "user_supplied_local_directory",
        "source_directory": str(source),
        "official_landing_page": SOURCE_URL,
        "official_landing_page_license": "Creative Commons Attribution 4.0",
        "citation_doi": "10.1109/TBME.2012.2205687",
        "official_archive_checksum_verified": False,
        "image_count": len(samples),
        "reference_mask_count": len(samples) * 2,
        "subject_count": len({row["subject"] for row in report}),
        "provided_fov": False,
        "split_policy": "external_test_only; no parameter optimization",
        "observer_policy": "observer1 primary, observer2 separate secondary comparison",
        "files": inventory,
    }
    write_record(data_root / "metadata" / "chase_db1_source.json", record)
    validation = {
        "dataset": "CHASE_DB1",
        "image_count": len(samples),
        "reference_mask_count": len(samples) * 2,
        "samples": report,
        "segmentation_metrics": None,
    }
    write_record(data_root / "metadata" / "chase_db1_validation.json", validation)
    return {
        "validated_utc": datetime.now(UTC).isoformat(),
        "images": len(samples),
        "references": len(samples) * 2,
        "destination": str(destination),
        "manifests": manifests,
    }
