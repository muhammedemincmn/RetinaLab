import io
import json

import numpy as np
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from retinalab import dashboard as ui
from retinalab.io import write_png


def test_upload():
    buf = io.BytesIO()
    Image.new("L", (15, 12)).save(buf, "PNG")
    assert ui.read_upload(buf.getvalue()).shape == (12, 15, 3)
    buf = io.BytesIO()
    Image.new("RGBA", (15, 12)).save(buf, "PNG")
    with pytest.raises(ValueError):
        ui.read_upload(buf.getvalue())


def test_navigation_and_missing_reference(tmp_path, monkeypatch):
    rgb = np.full((64, 64, 3), 160, np.uint8)
    rgb[:, 30:34] = 25
    write_png(tmp_path / "rgb.png", rgb)
    write_png(tmp_path / "other.png", np.roll(rgb, 10, axis=1))
    write_png(tmp_path / "ref.png", rgb[:, :, 0] < 100)
    manifest = tmp_path / "items.json"
    manifest.write_text(
        json.dumps(
            [
                dict(id="one", image="rgb.png", reference="ref.png"),
                dict(id="two", image="other.png"),
            ]
        )
    )
    monkeypatch.setattr(ui, "SETS", {"Test": str(manifest.with_suffix(""))})
    app = AppTest.from_file(str(ui.ROOT / "app.py"), default_timeout=30).run()
    assert len(app.metric) == 5, ([e.value for e in app.error], [e.value for e in app.info])
    app.slider(key="size").set_value(40).run()
    values = [v.value for v in app.metric]
    for page in range(1, 4):
        app.sidebar.button[page].click().run()
        assert not app.exception and not app.error
        assert app.title[0].value == ui.TITLES[page]
        if page == 1:
            assert [v.value for v in app.metric] == values
        if page == 2:
            assert "Dice" in app.dataframe[0].value
    next(b for b in app.button if b.label == "Deneyi çalıştır").click().run()
    assert not app.exception and len(app.dataframe[-1].value) == 4
    app.sidebar.button[0].click().run()
    assert app.slider(key="size").value == 40
    app.selectbox(key="image_Test").select("two").run()
    app.sidebar.button[2].click().run()
    assert not app.exception and not app.error
    assert "Dice" not in app.dataframe[0].value and app.info


def test_comparison_view_is_lossless_and_rejects_misaligned_layers():
    import base64

    from retinalab.viewer import viewer_html

    original = np.arange(144, dtype=np.uint8).reshape(8, 6, 3)
    stages = [("Orijinal", original, ""), ("Maske", original[:, :, 1], "</script>")]
    html = viewer_html(original, stages, 1)
    assert html.count("</script>") == 1
    data = json.JSONDecoder().raw_decode(html.split("const data=", 1)[1])[0]
    assert data["active"] == 1
    png = base64.b64decode(data["steps"][1]["src"].split(",")[1])
    np.testing.assert_array_equal(np.asarray(Image.open(io.BytesIO(png))), original[:, :, 1])
    with pytest.raises(ValueError):
        viewer_html(original, [("Hatalı boyut", original[:-1], "")], 0)


def test_pdf_without_reference_or_vessels():
    from retinalab.analysis_pdf import analysis_pdf
    from retinalab.morphometry import measure
    from retinalab.pipeline import segment

    rgb = np.full((48, 48, 3), 128, dtype=np.uint8)
    cfg = ui.profile("frangi")
    result = segment(rgb, cfg, np.ones((48, 48), bool))
    m = measure(result.mask, result.preprocessing.fov)
    assert not m.skeleton.any()
    pdf = analysis_pdf(rgb, result, m, cfg, None, "Yerel görüntü", "test")
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")


def test_clean_checkout_without_datasets(monkeypatch):
    monkeypatch.setattr(ui, "SETS", {})
    app = AppTest.from_file(str(ui.ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception and not app.error
    assert app.selectbox(key="source").value == "Örnek retina"
    assert len(app.metric) == 5
    assert all(scores is None for _, scores, _ in app.session_state["runs"].values())
