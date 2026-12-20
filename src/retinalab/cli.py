"""Ön işleme ve ortam denetimi için Türkçe komut satırı arayüzü."""

import argparse
import hashlib
import json
from dataclasses import fields
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from retinalab.chase import import_chase
from retinalab.comparison import compare_methods
from retinalab.datasets import load_manifest, load_sample
from retinalab.drive import import_drive
from retinalab.experiments import create_preview, run_manifest
from retinalab.io import read_mask, read_rgb, write_png
from retinalab.pipeline import PipelineConfig
from retinalab.preprocessing import PreprocessConfig, preprocess
from retinalab.provenance import environment
from retinalab.stare import import_stare
from retinalab.tuning import tune_algorithm, tune_frangi


def save_preprocessing(
    image: Path,
    fov_path: Path | None,
    output: Path,
    config: PreprocessConfig,
) -> Path:
    """Ara PNG'leri ve parametreleri yeni koşu klasörüne yaz; üzerine yazma."""
    rgb = read_rgb(image)
    fov = read_mask(fov_path, rgb.shape[:2]) if fov_path else None
    start = perf_counter()
    result = preprocess(rgb, config, fov)
    elapsed = perf_counter() - start
    run = output / datetime.now(UTC).strftime("preprocess-%Y%m%dT%H%M%S-%fZ")
    run.mkdir(parents=True, exist_ok=False)
    write_png(run / "original.png", rgb)
    for name in ("green", "contrast", "denoised", "corrected", "fov", "processing_mask"):
        write_png(run / f"{name}.png", getattr(result, name))
    metadata = {
        "created_utc": datetime.now(UTC).isoformat(),
        "stage": "preprocessing_only",
        "input": str(image.resolve()),
        "input_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
        "fov_input": str(fov_path.resolve()) if fov_path else None,
        "fov_sha256": hashlib.sha256(fov_path.read_bytes()).hexdigest() if fov_path else None,
        "image_shape": list(rgb.shape),
        "fov_source": result.fov_source,
        "fov_pixels": int(result.fov.sum()),
        "parameters": config.to_dict(),
        "preprocessing_seconds": elapsed,
        "environment": environment(),
        "evaluation": None,
        "note": "Yalnızca ön işleme; damar segmentasyonu/ölçümü veya başarı skoru yoktur.",
    }
    (run / "run.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return run


def main(argv: list[str] | None = None) -> int:
    """Beklenen veri/ayar hatalarını okunabilir mesaj ve sıfır dışı kodla sun."""
    parser = argparse.ArgumentParser(description="RetinaLab — klasik görüntü işleme")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Python ve paket sürümlerini göster")
    prepare = sub.add_parser("preprocess", help="Görüntüyü ön işle ve aşamaları kaydet")
    prepare.add_argument("image", type=Path)
    prepare.add_argument("--fov", type=Path)
    prepare.add_argument("--output", type=Path, default=Path("outputs"))
    prepare.add_argument("--config", type=Path, help="JSON ön işleme parametreleri")
    validate = sub.add_parser("validate-manifest", help="Tüm görüntü/maske eşleşmelerini doğrula")
    validate.add_argument("manifest", type=Path)
    chase = sub.add_parser("import-chase", help="Yerel CHASE_DB1 klasörünü doğrula ve kopyala")
    chase.add_argument("source", type=Path)
    chase.add_argument("--data-root", type=Path, default=Path("data"))
    drive = sub.add_parser("import-drive", help="Yerel DRIVE klasörünü doğrula ve kopyala")
    drive.add_argument("source", type=Path)
    drive.add_argument("--data-root", type=Path, default=Path("data"))
    stare = sub.add_parser("import-stare", help="STARE alt kümesini iki uzmanın maskeleriyle aktar")
    stare.add_argument("source", type=Path)
    stare.add_argument("--data-root", type=Path, default=Path("data"))
    segment_parser = sub.add_parser(
        "segment", help="Manifestte seçilen yöntemle segmentasyon ve değerlendirme"
    )
    segment_parser.add_argument("manifest", type=Path)
    segment_parser.add_argument("--sample", help="Tek görüntü kimliği; verilmezse tüm manifest")
    segment_parser.add_argument("--config", type=Path)
    segment_parser.add_argument("--output", type=Path, default=Path("outputs"))
    tune = sub.add_parser(
        "tune-frangi", help="Sadece geliştirme verisinde Frangi ayarlarını karşılaştır"
    )
    tune.add_argument("manifest", type=Path)
    tune.add_argument("--output", type=Path, default=Path("outputs"))
    tune_generic = sub.add_parser(
        "tune", help="Sadece geliştirme verisinde yöntem ayarlarını karşılaştır"
    )
    tune_generic.add_argument("algorithm", choices=["frangi", "gabor", "matched_filter"])
    tune_generic.add_argument("manifest", type=Path)
    tune_generic.add_argument("--output", type=Path, default=Path("outputs"))
    compare = sub.add_parser("compare", help="Üç sabit profili aynı manifestte karşılaştır")
    compare.add_argument("manifest", type=Path)
    compare.add_argument("--frangi", type=Path, required=True)
    compare.add_argument("--gabor", type=Path, required=True)
    compare.add_argument("--matched-filter", type=Path, required=True)
    compare.add_argument("--output", type=Path, default=Path("outputs"))
    analyze = sub.add_parser("measure", help="Kayıtlı damar maskelerini ölç")
    analyze.add_argument("source", type=Path)
    analyze.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            print(json.dumps(environment(), ensure_ascii=False, indent=2))
        elif args.command == "import-chase":
            print(
                json.dumps(import_chase(args.source, args.data_root), ensure_ascii=False, indent=2)
            )
        elif args.command == "import-drive":
            print(
                json.dumps(import_drive(args.source, args.data_root), ensure_ascii=False, indent=2)
            )
        elif args.command == "import-stare":
            print(
                json.dumps(import_stare(args.source, args.data_root), ensure_ascii=False, indent=2)
            )
        elif args.command == "measure":
            from retinalab.measurement_report import analyze as analyze_masks

            print(f"Ölçümler {analyze_masks(args.source, args.output).resolve()}")
        elif args.command == "compare":
            profiles = {
                name: PipelineConfig.from_dict(
                    json.loads(getattr(args, name).read_text(encoding="utf-8"))
                )
                for name in ("frangi", "gabor", "matched_filter")
            }
            run = compare_methods(args.manifest, profiles, args.output)
            print(f"Karşılaştırma tamamlandı: {run.resolve()}")
        elif args.command == "tune":
            run = tune_algorithm(args.manifest, args.output, args.algorithm)
            print(f"Geliştirme araması tamamlandı: {run.resolve()}")
        elif args.command == "tune-frangi":
            run = tune_frangi(args.manifest, args.output)
            print(f"Geliştirme araması tamamlandı: {run.resolve()}")
        elif args.command == "segment":
            values = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
            config = PipelineConfig.from_dict(values)
            run = run_manifest(args.manifest, args.output, config, args.sample)
            preview = create_preview(run)
            print(f"{config.algorithm} koşusu tamamlandı: {run.resolve()}")
            print(f"İlk görüntünün önizlemesi: {preview.resolve()}")
        elif args.command == "validate-manifest":
            samples = load_manifest(args.manifest)
            for sample in samples:
                load_sample(sample)
            print(f"Doğrulandı: {len(samples)} görüntü ve ilişkili maskeler.")
        else:
            values = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
            allowed = {field.name for field in fields(PreprocessConfig)}
            if not isinstance(values, dict) or set(values) - allowed:
                raise ValueError("Ön işleme yapılandırması bilinmeyen alan içeriyor.")
            run = save_preprocessing(args.image, args.fov, args.output, PreprocessConfig(**values))
            print(f"Ön işleme tamamlandı: {run.resolve()}")
            print("Bu aşama damar maskesi veya başarı skoru üretmez.")
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Hata: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
