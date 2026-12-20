"""Kısa uç dalları yok sayarak kavşak adaylarını süz."""

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching
from scipy.spatial.distance import cdist


def candidates(m, minimum=0):
    if minimum < 0:
        raise ValueError("En küçük kol uzunluğu negatif olamaz.")
    counts = [n["degree"] for n in m.nodes]
    for s in m.segments:
        if s["length_px"] >= minimum:
            continue
        a, b = s["source"], s["target"]
        if m.nodes[a]["kind"] == "end":
            counts[b] -= 1
        if m.nodes[b]["kind"] == "end":
            counts[a] -= 1
    return [n for n in m.nodes if n["kind"] == "junction" and counts[n["id"]] >= 3]


def match(pred, ref, radius=5):
    if not pred or not ref:
        return 0
    distances = cdist([n["center_yx"] for n in pred], [n["center_yx"] for n in ref])
    matches = maximum_bipartite_matching(csr_matrix(distances <= radius), perm_type="column")
    return int(np.sum(matches >= 0))
