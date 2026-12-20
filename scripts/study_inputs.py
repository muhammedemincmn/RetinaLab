"""Find the original DRIVE comparison or regenerate it with the frozen profiles."""

import json
from pathlib import Path

from retinalab.comparison import compare_methods
from retinalab.experiments import LABELS
from retinalab.pipeline import PipelineConfig


def drive_run(split):
    stamp = {"development": "144250", "validation": "144323"}[split]
    output = Path("outputs")
    for folder in output.glob(f"comparison-20261202T{stamp}-*"):
        if (folder / "comparison.json").exists():
            return folder
    profiles = {
        k: PipelineConfig.from_dict(json.loads(Path(f"configs/{k}_drive_v1.json").read_text()))
        for k in LABELS
    }
    return compare_methods(Path(f"data/manifests/drive_{split}.json"), profiles, output)
