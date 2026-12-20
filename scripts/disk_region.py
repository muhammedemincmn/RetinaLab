"""Exploratory, manually located DRIVE validation regions. Coordinates are x,y."""

import numpy as np
import pandas as pd
from PIL import Image
from study_inputs import drive_run

from retinalab.experiments import LABELS

CENTERS = [(473, 288), (483, 271), (100, 261), (493, 271)]
rows = []
base = drive_run("validation")
for method in LABELS:
    run = next(base.glob(method + "-*"))
    for i, (x, y) in enumerate(CENTERS, 1):
        folder = run / f"sample-{i:03}"
        fov, mask, ref = [
            np.array(Image.open(folder / f"{n}.png")) > 0 for n in ("fov", "mask", "reference")
        ]
        yy, xx = np.indices(fov.shape)
        disk = (xx - x) ** 2 + (yy - y) ** 2 <= 50**2
        for label, region in [("near", disk), ("other", ~disk)]:
            area = fov & region
            fp = int((area & mask & ~ref).sum())
            fn = int((area & ~mask & ref).sum())
            rows.append(
                dict(
                    image=f"DRIVE-{36 + i}",
                    method=method,
                    x=x,
                    y=y,
                    radius=50,
                    region=label,
                    fp=fp,
                    fn=fn,
                    error=(fp + fn) / int(area.sum()),
                )
            )
pd.DataFrame(rows).to_csv("docs/results/disk_region.csv", index=False)
