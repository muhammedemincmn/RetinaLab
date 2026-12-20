"""Yerel karşılaştırıcı. HTML içine yalnız yeniden kodlanmış görüntü ve sabit metin girer."""

import base64
import io
import json
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image


def _uri(array):
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, "PNG", compress_level=2)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def viewer_html(rgb, stages, active):
    if any(a.shape[:2] != rgb.shape[:2] for _, a, _ in stages):
        raise ValueError("Karşılaştırılan katmanların boyutları aynı olmalı.")
    data = dict(
        original=_uri(rgb) if len(stages) > 1 else "",
        steps=[dict(name=n, src=_uri(a), info=i) for n, a, i in stages],
        width=rgb.shape[1],
        height=rgb.shape[0],
        active=active,
    )
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    return template.replace("VIEW_DATA", payload)


def viewer(rgb, stages, active=0):
    st.iframe(
        viewer_html(rgb, stages, active),
        height=540 if len(stages) > 1 else 440,
        alt="Retina görüntüsü inceleme alanı",
    )


def overlay(rgb, mask):
    out = rgb.copy()
    out[mask] = (0.25 * rgb[mask] + [0, 178, 158]).astype(np.uint8)
    return out
