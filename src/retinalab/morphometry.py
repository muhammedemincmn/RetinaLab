"""İkili maskeden piksel biriminde damar ölçümleri."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import acos, degrees, dist

import networkx as nx
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize


@dataclass
class Measurements:
    summary: dict
    skeleton: np.ndarray
    widths: np.ndarray
    nodes: list[dict]
    segments: list[dict]
    angles: list[dict]
    boxes: dict


def _pixel_graph(skeleton):
    graph = nx.Graph()
    graph.add_nodes_from(map(tuple, np.argwhere(skeleton).tolist()))
    for y, x in graph:
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            target = y + dy, x + dx
            if target not in graph:
                continue
            # Dik köşelerde kısa devre yapan çapraz kenarı atla.
            if dy and dx and ((y + dy, x) in graph or (y, x + dx) in graph):
                continue
            graph.add_edge((y, x), target, weight=dist((y, x), target))
    return graph


def _trace(graph):
    clusters = nx.connected_components(graph.subgraph([p for p, d in graph.degree if d >= 3]))
    groups = [sorted(c) for c in clusters]
    groups.extend([p] for p, d in graph.degree if d < 2)
    # Tamamen kapalı halkalar için tek bir başlangıç pikseli seç.
    for component in nx.connected_components(graph):
        if all(graph.degree[p] == 2 for p in component):
            groups.append([min(component)])
    groups.sort()
    owner = {p: i for i, g in enumerate(groups) for p in g}
    visited = set()
    internal = 0.0
    segments = []
    network = nx.MultiGraph()
    network.add_nodes_from(range(len(groups)))
    for start, i in owner.items():
        for neighbor in graph[start]:
            if (start, neighbor) in visited:
                continue
            path = [start]
            prev, p = start, neighbor
            length = 0.0
            while True:
                visited.update(((prev, p), (p, prev)))
                length += dist(prev, p)
                path.append(p)
                if p in owner:
                    break
                prev, p = p, next(q for q in graph[p] if q != prev)
            j = owner[p]
            if i == j and len(path) == 2:
                internal += length
                continue
            network.add_edge(i, j)
            segments.append(
                dict(
                    id=len(segments),
                    source=i,
                    target=j,
                    length_px=length,
                    tortuosity=length / dist(start, p) if i != j else None,
                    path_yx=path,
                )
            )
    nodes = []
    for i, pixels in enumerate(groups):
        degree = network.degree[i]
        kind = (
            "junction"
            if degree >= 3
            else "cycle"
            if graph.degree[pixels[0]] == 2
            else "cluster"
            if graph.degree[pixels[0]] >= 3
            else "end"
            if degree
            else "isolated"
        )
        nodes.append(
            dict(
                id=i,
                kind=kind,
                degree=degree,
                pixels_yx=pixels,
                center_yx=np.mean(pixels, axis=0).tolist(),
            )
        )
    return nodes, segments, internal


def _direction(path):
    length = 0
    for a, b in zip(path, path[1:], strict=False):
        length += dist(a, b)
        if length >= 5:
            break
    vector = np.subtract(b, path[0])
    norm = np.linalg.norm(vector)
    return vector / norm if norm else None


def _angles(nodes, segments):
    arms = defaultdict(list)
    for s in segments:
        for key, step in (("source", 1), ("target", -1)):
            i = s[key]
            if nodes[i]["kind"] == "junction":
                vector = _direction(s["path_yx"][::step])
                if vector is not None:
                    arms[i].append((s["id"], vector))
    return [
        dict(node=i, segment_a=a, segment_b=b, degrees=degrees(acos(float(np.clip(u @ v, -1, 1)))))
        for i, local in arms.items()
        for (a, u), (b, v) in combinations(local, 2)
    ]


def _boxes(mask):
    sizes, counts = [], []
    size = 2
    while size * 4 <= min(mask.shape):
        rows = np.logical_or.reduceat(mask, np.arange(0, mask.shape[0], size), axis=0)
        counts.append(
            int(np.logical_or.reduceat(rows, np.arange(0, mask.shape[1], size), axis=1).sum())
        )
        sizes.append(size)
        size *= 2
    dimension = r2 = None
    if len(set(counts)) > 1 and len(counts) >= 3:
        x, y = -np.log(sizes), np.log(counts)
        dimension = float(np.polyfit(x, y, 1)[0])
        r2 = float(np.corrcoef(x, y)[0, 1] ** 2)
    return dict(sizes_px=sizes, counts=counts, dimension=dimension, r2=r2)


def _distance(mask):
    return ndi.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]


def measure(mask: np.ndarray, fov: np.ndarray | None = None) -> Measurements:
    if mask.ndim != 2 or mask.dtype != bool or not mask.size:
        raise ValueError("İki boyutlu bool damar maskesi gerekli.")
    if fov is None:
        fov = np.ones_like(mask)
    if fov.shape != mask.shape or fov.dtype != bool or not fov.any():
        raise ValueError("Görüş alanı aynı boyutta, dolu bir bool maske olmalı.")
    vessels = mask & fov
    skeleton = skeletonize(vessels)
    graph = _pixel_graph(skeleton)
    nodes, segments, internal = _trace(graph)
    angles = _angles(nodes, segments)
    boxes = _boxes(vessels)
    widths = np.zeros(mask.shape, dtype=np.float32)
    widths[skeleton] = 2 * _distance(vessels)[skeleton] - 1
    values = widths[skeleton]
    boundary = _distance(fov) <= 3
    for n in nodes:
        if n["kind"] == "end":
            n["near_boundary"] = bool(boundary[n["pixels_yx"][0]])
    tort = [s["tortuosity"] for s in segments if s["tortuosity"] is not None]
    components = nx.number_connected_components(graph)
    summary = dict(
        vessel_pixels=int(vessels.sum()),
        fov_pixels=int(fov.sum()),
        density=float(vessels.sum() / fov.sum()),
        length_px=float(graph.size(weight="weight")),
        junction_internal_length_px=internal,
        endpoints=sum(n["kind"] == "end" for n in nodes),
        boundary_endpoints=sum(n.get("near_boundary", False) for n in nodes),
        junctions=sum(n["kind"] == "junction" for n in nodes),
        degree3=sum(n["degree"] == 3 for n in nodes),
        degree4_plus=sum(n["degree"] >= 4 for n in nodes),
        components=ndi.label(vessels, np.ones((3, 3)))[1],
        skeleton_components=components,
        segments=len(segments),
        cycle_rank=len(segments) - len(nodes) + components,
        mean_tortuosity=float(np.mean(tort)) if tort else None,
        mean_angle_deg=float(np.mean([a["degrees"] for a in angles])) if angles else None,
        fractal_dimension=boxes["dimension"],
        box_r2=boxes["r2"],
    )
    for name, fn in (("min", np.min), ("max", np.max), ("mean", np.mean), ("median", np.median)):
        summary[f"{name}_width_px"] = float(fn(values)) if values.size else None
    return Measurements(summary, skeleton, widths, nodes, segments, angles, boxes)
