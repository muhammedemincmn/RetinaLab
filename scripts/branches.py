"""Kavşak filtresini sadece DRIVE geliştirme grubunda seç."""

import numpy as np
import pandas as pd
from PIL import Image
from study_inputs import drive_run

from retinalab.junctions import candidates, match
from retinalab.morphometry import measure

rows = []
best = 0
for split in ["dev", "validation"]:
    folder = next(drive_run("development" if split == "dev" else split).glob("frangi-*"))
    for d in sorted(folder.glob("sample-*")):

        def read(name, d=d):
            return np.array(Image.open(d / f"{name}.png")) > 0

        ref = candidates(measure(read("reference"), read("fov")))
        pred = measure(read("mask"), read("fov"))
        for limit in [0, 2, 3, 4, 5, 6, 8, 10] if split == "dev" else sorted({0, best}):
            nodes = candidates(pred, limit)
            hits = match(nodes, ref)
            rows.append(
                dict(
                    split=split,
                    sample=d.name,
                    limit=limit,
                    pred=len(nodes),
                    ref=len(ref),
                    matched=hits,
                    f1=2 * hits / (len(nodes) + len(ref)),
                    mae=abs(len(nodes) - len(ref)),
                )
            )
    df = pd.DataFrame(rows)
    means = df[df.split == split].groupby("limit").mean(numeric_only=True)
    print(split, means, flush=True)
    if split == "dev":
        best = int(means.f1.idxmax())
df.to_csv("docs/results/branches.csv", index=False)
