import math

import numpy as np
import pytest

from retinalab.morphometry import _pixel_graph, _trace, measure


def blank():
    return np.zeros((64, 64), bool)


def test_empty_and_isolated():
    m = blank()
    s = measure(m).summary
    assert s["length_px"] == 0 and s["mean_width_px"] is None
    m[10, 10] = True
    s = measure(m).summary
    assert s["endpoints"] == 0 and s["components"] == 1 and s["fractal_dimension"] is None


def test_line_and_fov():
    m = blank()
    m[32] = True
    fov = blank()
    fov[:, :10] = True
    s = measure(m, fov).summary
    assert (s["length_px"], s["boundary_endpoints"], s["endpoints"]) == (9, 2, 2)
    assert s["density"] == 1 / 64 and s["mean_tortuosity"] == 1
    assert m.sum() == 64
    assert measure(m).summary["fractal_dimension"] == pytest.approx(1)


def test_strip():
    m = blank()
    m[20:25, 10:50] = True
    assert measure(m).summary["median_width_px"] == 5
    assert measure(~blank()).summary["fractal_dimension"] == pytest.approx(2)


def test_diagonal():
    assert measure(np.eye(64, dtype=bool)).summary["length_px"] == pytest.approx(63 * math.sqrt(2))


def test_t():
    m = blank()
    m[30, 10:51] = True
    m[30:51, 30] = True
    r = measure(m)
    assert r.summary["junctions"] == 1 and r.summary["endpoints"] == 3
    assert r.summary["length_px"] == 60
    assert sorted(a["degrees"] for a in r.angles) == [90, 90, 180]


def test_cluster():
    m = blank()
    m[30, 10:51] = True
    m[20:30, 30] = True
    m[31:41, 31] = True
    g = _pixel_graph(m)
    nodes, segments, internal = _trace(g)
    assert [n["degree"] for n in nodes if n["kind"] == "junction"] == [4]
    assert internal == 1
    assert sum(s["length_px"] for s in segments) + internal == 60


def test_loop():
    m = blank()
    m[10:41, [10, 40]] = True
    m[[10, 40], 10:41] = True
    r = measure(m)
    assert r.summary["cycle_rank"] == 1 and r.summary["endpoints"] == 0
    assert len(r.segments) == 1 and r.summary["mean_tortuosity"] is None


def test_invalid():
    with pytest.raises(ValueError):
        measure(blank().astype(int))
    with pytest.raises(ValueError):
        measure(blank(), blank())
    with pytest.raises(ValueError):
        measure(blank(), ~blank()[:2])
