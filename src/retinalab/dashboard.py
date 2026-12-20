"""Dört ekran için ortak görüntü seçimi ve oturum içi analiz."""

import io
import json
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image
from sklearn.metrics import roc_curve

from retinalab.analysis_pdf import analysis_pdf
from retinalab.datasets import load_manifest, load_sample
from retinalab.experiments import LABELS
from retinalab.junctions import candidates
from retinalab.morphometry import measure
from retinalab.pipeline import PipelineConfig, evaluate, segment
from retinalab.segmentation import MorphologyConfig
from retinalab.viewer import overlay, viewer

ROOT = Path(__file__).resolve().parents[2]
SETS = {
    "DRIVE · Doğrulama": "drive_validation",
    "DRIVE · Geliştirme": "drive_development",
    "DRIVE · Test": "drive_test",
    "STARE · AH": "stare_ah",
    "STARE · VK": "stare_vk",
    "CHASE_DB1 · Uzman 1": "chase_db1_observer1",
    "CHASE_DB1 · Uzman 2": "chase_db1_observer2",
}
PAGES = ["Ana Analiz", "Damar Ölçümleri", "Algoritma Karşılaştırma", "Akademik Deneyler"]
TITLES = [
    "Retina görüntüsünü adım adım inceleyin",
    "Damar ağının yapısal analizi",
    "Üç yöntemi aynı görüntüde karşılaştırın",
    "Deneyler ve performans değerlendirmesi",
]
COLORS = ["#00847d", "#3468ce", "#e7a325"]
THRESHOLDS = {"hysteresis": "Histerezis", "global": "Sabit eşik", "otsu": "Otsu"}
BRAND = """<div class="brand"><span class="eye"></span><div><strong>RetinaLab</strong>
<small>Retina Damar Analizi</small></div></div>"""


def profile(method):
    file = ROOT / "configs" / f"{method}_drive_v1.json"
    return PipelineConfig.from_dict(json.loads(file.read_text(encoding="utf-8")))


def navigate(page):
    st.session_state.page = page


def sidebar():
    with st.sidebar:
        st.html(BRAND)
        st.session_state.setdefault("page", 0)
        page = st.session_state.page
        for i, icon in enumerate(["home", "monitoring", "balance", "science"]):
            st.button(
                PAGES[i],
                icon=f":material/{icon}:",
                width="stretch",
                type="primary" if i == page else "secondary",
                on_click=navigate,
                args=(i,),
            )
        st.divider()
        st.caption("Sağ üstteki ⋮ menüsünden açık (Light), koyu (Dark) veya sistem temasını seçin.")
        st.caption("Klasik görüntü işleme · Yerel CPU")
        st.caption("Akademik prototip. Tanı veya hastalık risk skoru üretmez.")
    return page


def read_upload(data):
    with Image.open(io.BytesIO(data)) as im:
        if (
            im.mode not in {"RGB", "L", "P", "1"}
            or "transparency" in im.info
            or getattr(im, "n_frames", 1) != 1
        ):
            raise ValueError("Tek kareli, opak 8 bit RGB veya gri bir görüntü seçin.")
        if im.width * im.height > 4_000_000 or min(im.size) < 8:
            raise ValueError("Her kenar en az 8 piksel, toplam alan en fazla 4 megapiksel olmalı.")
        return np.asarray(im.convert("RGB")).copy()


def controls(page):
    # Streamlit görünmeyen ayarların widget durumunu sayfa geçişinde siler.
    for key in list(st.session_state) if page >= 2 else []:
        if key in {"clahe", "clip", "sigma", "size"} or key.startswith(
            ("threshold_", "cut_", "hys_")
        ):
            st.session_state[key] = st.session_state[key]
    available = {label: ROOT / "data/manifests" / f"{name}.json" for label, name in SETS.items()}
    with st.container(border=True, key="controls"):
        a, b, c, d = st.columns([1.45, 1.2, 1.1, 1.1], vertical_alignment="bottom")
        source = a.selectbox(
            "Veri seti",
            [k for k, v in available.items() if v.exists()] + ["Örnek retina", "Fotoğraf yükle"],
            key="source",
        )
        if source in available:
            samples = {s.id: s for s in load_manifest(available[source])}
            name = b.selectbox("Görüntü", list(samples), key=f"image_{source}")
            item = load_sample(samples[name])
            rgb, ref, fov = item.rgb, item.reference, item.fov
            identity = (source, name)
        elif source == "Örnek retina":
            from skimage.data import retina

            b.caption("Görüntü")
            b.markdown("**scikit-image**")
            rgb, ref, fov = retina(), None, None
            identity = (source, "retina")
        else:
            upload = b.file_uploader(
                "Retina fotoğrafı", type=["png", "jpg", "jpeg", "tif", "tiff", "ppm"]
            )
            if not upload:
                st.info("Analiz için bir retina fotoğrafı seçin.")
                st.stop()
            rgb = read_upload(upload.getvalue())
            ref = fov = None
            identity = (source, upload.file_id)
        method = c.selectbox(
            "Algoritma" if page < 2 else "İncelenen yöntem",
            list(LABELS),
            format_func=LABELS.get,
            key="algorithm",
        )
        cfg = profile(method)
        if page < 2:
            choices = list(THRESHOLDS)
            mode = d.selectbox(
                "Eşikleme",
                choices,
                index=choices.index(cfg.threshold.method),
                format_func=THRESHOLDS.get,
                key=f"threshold_{method}",
            )
        else:
            d.caption("Profil")
            d.markdown("**DRIVE v1 · Sabit**")
    if page < 2:
        with st.expander("İşlem ayarları"):
            a, b, c, d = st.columns(4)
            clahe = a.checkbox("CLAHE", True, key="clahe")
            clip = a.slider("Kontrast sınırı", 0.5, 5.0, 2.0, 0.1, key="clip")
            sigma = b.slider("Arka plan σ (px)", 0, 40, 15, key="sigma")
            size = c.slider("En küçük bileşen (px)", 0, 200, 30, key="size")
            t = cfg.threshold
            if mode == "global":
                t = replace(
                    t,
                    global_threshold=d.slider(
                        "Sabit eşik", 0.0, 1.0, t.global_threshold, 0.01, key=f"cut_{method}"
                    ),
                )
            elif mode == "hysteresis":
                low, high = d.slider(
                    "Alt ve üst eşik", 0.0, 1.0, (t.low, t.high), 0.01, key=f"hys_{method}"
                )
                t = replace(t, low=low, high=high)
            cfg = replace(
                cfg,
                threshold=replace(t, method=mode),
                preprocessing=replace(
                    cfg.preprocessing, clahe=clahe, clip_limit=clip, background_sigma=sigma
                ),
                morphology=replace(cfg.morphology, min_component_size=size),
            )
            st.download_button(
                "Ayarları indir",
                json.dumps(cfg.to_dict(), indent=2),
                "ayarlar.json",
                "application/json",
            )
    if st.session_state.get("identity") != identity:
        st.session_state.update(identity=identity, runs={}, measurement=None, ablations={})
    st.caption(
        f"{rgb.shape[1]} × {rgb.shape[0]} px   ·   "
        + ("Verilen görüş alanı" if fov is not None else "Tahmini görüş alanı")
        + ("   ·   Uzman maskesi mevcut" if ref is not None else "   ·   Uzman maskesi yok")
    )
    return rgb, ref, fov, cfg


def run(rgb, ref, fov, cfg):
    cache = st.session_state.runs
    key = json.dumps(cfg.to_dict(), sort_keys=True)
    if key not in cache:
        start = perf_counter()
        result = segment(rgb, cfg, fov)
        elapsed = perf_counter() - start
        if len(cache) >= 7:
            cache.pop(next(iter(cache)))
        cache[key] = result, evaluate(result, ref), elapsed
    return cache[key]


def fmt(value, digits=2):
    if value is None:
        return "—"
    return f"{value:,.{digits}f}".translate(str.maketrans(".,", ",."))


def gray(mask):
    return mask.astype(np.uint8) * 255


def picture(title, array):
    st.markdown(f"**{title}**")
    st.image(array, width="stretch", output_format="PNG")


def png(label, array, filename):
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, format="PNG")
    st.download_button(
        label, buffer.getvalue(), filename, "image/png", icon=":material/download:", width="stretch"
    )


def csv_button(frame, filename):
    st.download_button(
        "CSV indir",
        frame.to_csv(index=False).encode("utf-8-sig"),
        filename,
        "text/csv",
        icon=":material/download:",
        width="stretch",
    )


def metrics(m):
    s = m.summary
    width = fmt(s["mean_width_px"]) + " px" if s["mean_width_px"] is not None else "—"
    values = [
        ("Toplam uzunluk", fmt(s["length_px"], 0) + " px"),
        ("Ham kavşak", s["junctions"]),
        ("Süzülmüş kavşak", len(candidates(m, 6))),
        ("Ortalama kalınlık", width),
        ("Damar yoğunluğu", "%" + fmt(100 * s["density"])),
    ]
    with st.container(key="measures"):
        for col, (label, value) in zip(st.columns(len(values)), values, strict=True):
            col.metric(
                label,
                value,
                help="6 px altındaki uç dalları sayılmaz. Yalnız DRIVE Frangi üzerinde sınandı."
                if label == "Süzülmüş kavşak"
                else None,
            )


def analysis(rgb, result, m, cfg):
    p = result.preprocessing
    colored = overlay(rgb, result.mask)
    stages = [
        ("Yeşil kanal", p.green, "Yeşil kanal, damarları çevre dokudan ayırmak için kullanılır."),
        (
            "Kontrast",
            p.contrast,
            "CLAHE küçük bölgelerdeki ton farklarını belirginleştirir."
            if cfg.preprocessing.clahe
            else "CLAHE kapalı. Yeşil kanal korunur.",
        ),
        (
            "Arka plan",
            p.corrected,
            "Medyan filtresinin ardından aydınlatma farkları azaltılır."
            if cfg.preprocessing.background_sigma
            else "Arka plan düzeltmesi kapalı. Medyan filtresi uygulanır.",
        ),
        (
            "Filtre yanıtı",
            np.rint(result.response * 255).astype(np.uint8),
            LABELS[cfg.algorithm] + " yanıtı parlak bölgelerde daha güçlüdür.",
        ),
        (
            "Eşikleme",
            gray(result.thresholded),
            THRESHOLDS[cfg.threshold.method] + " ile damar adayları beyaz renkte gösterilir.",
        ),
        ("Maske", gray(result.mask), "Kapama işleminden sonra küçük bileşenler temizlenir."),
        (
            "İskelet",
            gray(m.skeleton),
            "Merkez çizgileri uzunluk ve kavşak ölçümlerinde kullanılır.",
        ),
        (
            "Damar haritası",
            colored,
            "Turkuaz bölgeler son maskede damar olarak işaretlenen piksellerdir.",
        ),
    ]
    viewer(rgb, stages, len(stages) - 1)
    metrics(m)
    a, b = st.columns(2)
    with a:
        png("Renkli damar haritasını indir", colored, "renkli.png")
    b.button(
        "Damar ölçümlerini aç",
        type="primary",
        on_click=navigate,
        args=(1,),
        icon=":material/monitoring:",
        width="stretch",
    )


def pdf_button(rgb, result, m, cfg, scores):
    source, identifier = st.session_state.identity
    if source == "Fotoğraf yükle":
        import hashlib

        source = "Yerel görüntü"
        identifier = hashlib.sha256(rgb.tobytes()).hexdigest()[:12]
    st.download_button(
        "Görselli PDF raporunu indir",
        lambda: analysis_pdf(rgb, result, m, cfg, scores, source, identifier),
        "RetinaLab_" + identifier + "_" + cfg.algorithm + ".pdf",
        "application/pdf",
        icon=":material/picture_as_pdf:",
        width="stretch",
        on_click="ignore",
    )


def chart(fig, height=280):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=15, b=10),
        legend=dict(orientation="h"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, theme="streamlit", width="stretch")


def morphology(result, m):
    s = m.summary
    metrics(m)
    left, right = st.columns([1.55, 1])
    with left.container(border=True, key="sheetGraph"):
        st.subheader("İskelet ve bağlantı noktaları")
        a, b = st.columns(2)
        junction = a.checkbox("Sarı kavşaklar", True)
        ends = b.checkbox("Mercan uç noktaları", True)
        canvas = np.zeros((*m.skeleton.shape, 3), np.uint8)
        canvas[m.skeleton] = [0, 222, 201]
        filtered = candidates(m, 6)
        use_filter = st.checkbox(
            "6 px altındaki uç dallarını kavşak sayımından çıkar",
            value=st.session_state.algorithm == "frangi",
        )
        visible = {n["id"] for n in filtered} if use_filter else None
        st.caption(
            f"Ham {s['junctions']} · Süzülmüş {len(filtered)} kavşak. "
            "Filtreyi yalnız DRIVE Frangi sonuçlarında sınadık. İskelet değişmez."
        )
        for node in m.nodes:
            if node["kind"] == "junction" and visible is not None and node["id"] not in visible:
                continue
            if (junction and node["kind"] == "junction") or (ends and node["kind"] == "end"):
                y, x = node["center_yx"]
                color = (255, 215, 38) if node["kind"] == "junction" else (255, 103, 85)
                cv2.circle(canvas, (round(x), round(y)), 3, color, -1)
        mode = ("Süzülmüş" if use_filter else "Ham") if junction else "İskelet"
        count = len(filtered) if use_filter else s["junctions"]
        label = f"{mode} · {count} kavşak" if junction else "Kavşaklar gizli"
        viewer(canvas, [(label, canvas, "")])
        st.caption("Kavşaklar kesişmeleri de içerebilir. Kopuk damarlar fazladan uç oluşturur.")
    with right.container(border=True, key="sheetWidth"):
        st.subheader("Tahmini kalınlık")
        values = m.widths[m.skeleton]
        if values.size:
            maximum = float(values.max())
            layer = cv2.applyColorMap(
                np.rint(m.widths * 255 / maximum).astype(np.uint8), cv2.COLORMAP_TURBO
            )[:, :, ::-1].copy()
            layer[~m.skeleton] = 0
            viewer(layer, [("Kalınlık (px)", layer, "")])
            st.html(
                '<div style="height:7px;background:linear-gradient(90deg,#30123b,'
                '#448aff,#18e3bb,#a4fc3c,#f9ba38,#e9460a,#7a0403)"></div>'
            )
            st.caption(f"0 px — {fmt(maximum)} px")
            chart(
                px.histogram(
                    x=values,
                    nbins=30,
                    labels={"x": "Kalınlık (px)"},
                    color_discrete_sequence=COLORS,
                ).update_yaxes(title="Piksel sayısı"),
                210,
            )
        else:
            st.info("Seçili ayarlarda damar bulunamadı.")
    with left:
        st.subheader("Diğer ölçümler")
        labels = {
            "endpoints": "Uç noktası",
            "components": "Bağlı bileşen",
            "degree3": "Üç kollu kavşak",
            "degree4_plus": "Dört ve üzeri kollu kavşak",
            "vessel_pixels": "Damar alanı (px²)",
            "mean_tortuosity": "Ortalama kıvrımlılık",
            "mean_angle_deg": "Ortalama kol açısı (°)",
            "fractal_dimension": "Fraktal boyut",
            "min_width_px": "En düşük kalınlık (px)",
            "max_width_px": "En yüksek kalınlık (px)",
        }
        st.dataframe(
            [
                {"Ölçüm": v, "Değer": fmt(s[k], 0 if isinstance(s[k], int) else 3)}
                for k, v in labels.items()
            ],
            hide_index=True,
        )
    with right:
        st.subheader("Sonuçları dışa aktar")
        csv_button(
            pd.DataFrame(
                [
                    dict(
                        source=st.session_state.identity[0],
                        image=st.session_state.identity[1],
                        algorithm=st.session_state.algorithm,
                        filtered_junctions_6px=len(filtered),
                        **s,
                    )
                ]
            ),
            "olcumler.csv",
        )
        png("Damar maskesi", gray(result.mask), "maske.png")
        png("İskelet", gray(m.skeleton), "iskelet.png")
        png("İşaretli ağ", canvas, "ag.png")
        st.caption("Fiziksel kalibrasyon bulunmadığından uzunluk ve kalınlık piksel cinsindedir.")


def errors(result, ref):
    mask = result.mask
    out = np.zeros((*mask.shape, 3), np.uint8)
    out[mask & ref] = 255
    out[mask & ~ref] = [247, 62, 71]
    out[~mask & ref] = [56, 132, 255]
    out[~result.preprocessing.fov] = 0
    return out


def comparison(rgb, ref, runs, method):
    cols = st.columns(4)
    with cols[0].container(border=True, key="sheetInput"):
        picture("Giriş görüntüsü", rgb)
    rows = []
    for col, (key, (result, scores, seconds)) in zip(cols[1:], runs.items(), strict=True):
        with col.container(border=True, key="sheet" + key):
            picture(LABELS[key], gray(result.mask))
            if scores:
                st.caption(f"Dice {fmt(scores['dice'], 3)}  ·  IoU {fmt(scores['iou'], 3)}")
        row = {"Yöntem": LABELS[key], "Süre (sn)": seconds}
        if scores:
            row.update(
                {
                    label: scores[k]
                    for k, label in [
                        ("dice", "Dice"),
                        ("iou", "IoU"),
                        ("accuracy", "Doğruluk"),
                        ("sensitivity", "Duyarlılık"),
                        ("specificity", "Özgüllük"),
                        ("precision", "Kesinlik"),
                        ("roc_auc", "ROC-AUC"),
                    ]
                }
            )
        rows.append(row)
    left, right = st.columns([1, 1.85])
    with left:
        if ref is not None:
            err = errors(runs[method][0], ref)
            picture(LABELS[method] + " · Hata haritası", err)
            st.caption("Beyaz doğru damar · Kırmızı yanlış pozitif · Mavi kaçırılan damar")
            png("Hata haritası", err, "hatalar.png")
        else:
            st.info("Uzman maskesi olmadığı için başarı skorları ve hata haritası hesaplanmadı.")
    with right:
        st.subheader("Tek görüntüde performans")
        frame = pd.DataFrame(rows)
        st.dataframe(frame.round(4), hide_index=True)
        st.caption("Süre ön işleme ve segmentasyonu kapsar. Ölçümler ilk çalıştırmadan alınır.")
        csv_button(frame, "karsilastirma.csv")
        png(
            "Üç maskeyi yan yana indir",
            np.hstack([gray(v[0].mask) for v in runs.values()]),
            "karsilastirma.png",
        )


def experiments(rgb, ref, fov, runs, method):
    aggregate, ablation, roc, err = st.tabs(
        ["Veri setleri", "Bileşen etkisi", "ROC eğrileri", "Hata analizi"]
    )
    with aggregate:
        st.subheader("Sabit profillerle toplu sonuçlar")
        table = pd.read_csv(ROOT / "docs/results/study_summary.csv")
        labels = {v: k for k, v in SETS.items()}
        frame = table[table.variant == "base"].copy()
        frame["Grup"] = frame.observer.map(labels)
        frame["Yöntem"] = frame.method.map(LABELS)
        st.caption(
            "DRIVE doğrulama 4, STARE 20 ve CHASE_DB1 28 görüntü. "
            "İki uzman aynı fotoğrafları değerlendirdi. Üstteki seçim tek görüntü içindir."
        )
        chart(
            px.bar(
                frame,
                x="Grup",
                y="dice",
                color="Yöntem",
                barmode="group",
                range_y=[0, 1],
                labels={"dice": "Ortalama Dice"},
                color_discrete_sequence=COLORS,
            ),
            380,
        )
        st.dataframe(
            frame[
                [
                    "Grup",
                    "Yöntem",
                    "dice",
                    "iou",
                    "sensitivity",
                    "precision",
                    "roc_auc",
                    "thin",
                    "thick",
                    "seconds",
                ]
            ]
            .round(4)
            .rename(
                columns={
                    "sensitivity": "Duyarlılık",
                    "precision": "Kesinlik",
                    "thin": "İnce",
                    "thick": "Kalın",
                    "seconds": "Süre (sn)",
                }
            ),
            hide_index=True,
        )
        st.caption("İnce ve kalın sütunları uzman iskeletinin tespit oranıdır. Sınır 3 pikseldir.")
        csv_button(table, "toplu_sonuclar.csv")
        st.download_button(
            "Proje raporunu indir",
            (ROOT / "docs/RAPOR.md").read_bytes(),
            "RetinaLab.md",
            "text/markdown",
            width="stretch",
        )
        with st.expander("Optik disk çevresi ve kontrast"):
            disk = pd.read_csv(ROOT / "docs/results/disk_region.csv")
            st.caption(
                "Yaklaşık disk merkezinden 50 px yarıçapta ve dışında ortalama "
                "hatalı piksel oranı. Dört DRIVE görüntüsünde görsel merkez seçimi."
            )
            st.dataframe(
                disk.groupby(["method", "region"])
                .error.mean()
                .unstack()
                .rename(index=LABELS, columns={"near": "İç bölge", "other": "Dış bölge"})
                .round(4)
            )
            images = pd.read_csv(ROOT / "docs/results/study_images.csv")
            st.caption(
                "Yeşil kanal standart sapmasına göre her grubu medyandan böldük. "
                "Tablo ortalama Dice skorlarını gösterir."
            )
            contrast = (
                images[images.variant == "base"]
                .groupby(["observer", "method", "low_contrast"])
                .dice.mean()
                .unstack()
            )
            st.dataframe(
                contrast.rename(
                    index={**labels, **LABELS}, columns={False: "Üst grup", True: "Düşük kontrast"}
                ).round(4)
            )
        with st.expander("DRIVE geliştirme grubu ve bileşen deneyleri"):
            st.write("16 geliştirme görüntüsünde profil seçimi")
            st.dataframe(
                pd.read_csv(ROOT / "docs/results/methods_drive_v1_development.csv"), hide_index=True
            )
            st.write("4 doğrulama görüntüsünde ortalama Dice")
            st.dataframe(
                table[table.observer == "drive_validation"]
                .pivot(index="variant", columns="method", values="dice")
                .rename(
                    index={
                        "base": "Tam işlem",
                        "no_clahe": "CLAHE kapalı",
                        "no_background": "Arka plan kapalı",
                        "no_cleanup": "Temizleme kapalı",
                        "high_only": "Yalnız üst eşik",
                        "hysteresis": "Histerezis",
                        "global": "Sabit eşik",
                        "otsu": "Otsu",
                    }
                )
                .rename(columns=LABELS)
                .round(4)
            )
            st.caption("Boş hücrelerde ilgili eşik zaten tam işlemde kullanılıyor.")
    if ref is None:
        for tab in (ablation, roc, err):
            tab.info("Bu deney için uzman maskesi olan bir görüntü seçin.")
        return
    with ablation:
        st.subheader(LABELS[method] + " · Seçilen görüntüde bileşen etkisi")
        cfg = profile(method)
        variants = {
            "Tam işlem hattı": cfg,
            "CLAHE olmadan": replace(cfg, preprocessing=replace(cfg.preprocessing, clahe=False)),
            "Arka plan düzeltmeden": replace(
                cfg, preprocessing=replace(cfg.preprocessing, background_sigma=0)
            ),
            "Temizleme olmadan": replace(
                cfg, morphology=MorphologyConfig(closing_radius=0, min_component_size=0)
            ),
        }
        if st.button("Deneyi çalıştır", type="primary"):
            base = runs[method][1]["dice"]
            rows = []
            for title, variant in variants.items():
                scores = run(rgb, ref, fov, variant)[1]
                rows.append(
                    {
                        "Yapılandırma": title,
                        "Dice": scores["dice"],
                        "Dice farkı": scores["dice"] - base,
                        "IoU": scores["iou"],
                    }
                )
            st.session_state.ablations[method] = rows
        if method in st.session_state.ablations:
            rows = st.session_state.ablations[method]
            st.dataframe(pd.DataFrame(rows).round(4), hide_index=True)
            csv_button(pd.DataFrame(rows), "bilesenler.csv")
    with roc:
        lines = []
        for key, (res, scores, _) in runs.items():
            area = res.preprocessing.fov
            if scores["roc_auc"] is None:
                continue
            x, y, _ = roc_curve(ref[area], res.response[area])
            lines.append(
                pd.DataFrame(
                    {
                        "Yanlış pozitif oranı": x,
                        "Duyarlılık": y,
                        "Yöntem": f"{LABELS[key]} · AUC {fmt(scores['roc_auc'], 3)}",
                    }
                )
            )
        if lines:
            chart(
                px.line(
                    pd.concat(lines),
                    x="Yanlış pozitif oranı",
                    y="Duyarlılık",
                    color="Yöntem",
                    color_discrete_sequence=COLORS,
                ),
                430,
            )
        else:
            st.info("ROC için iki referans sınıfı gerekli.")
    with err:
        a, b = st.columns(2)
        with a:
            picture("Uzman maskesi", gray(ref))
        with b:
            picture(LABELS[method] + " · Hata haritası", errors(runs[method][0], ref))
            st.caption("Beyaz doğru damar · Kırmızı yanlış pozitif · Mavi kaçırılan damar")


def main():
    css = Path(__file__).with_suffix(".css").read_text()
    st.html("<style>" + css + "</style>")
    page = sidebar()
    st.title(TITLES[page])
    try:
        rgb, ref, fov, cfg = controls(page)
        with st.spinner("Damar ağı hesaplanıyor…"):
            if page < 2:
                result, scores, _ = run(rgb, ref, fov, cfg)
                pair = st.session_state.measurement
                if pair is None or pair[0] != cfg:
                    pair = (cfg, measure(result.mask, result.preprocessing.fov))
                    st.session_state.measurement = pair
                if page == 0:
                    analysis(rgb, result, pair[1], cfg)
                else:
                    morphology(result, pair[1])
                pdf_button(rgb, result, pair[1], cfg, scores)
            else:
                runs = {key: run(rgb, ref, fov, profile(key)) for key in LABELS}
                if page == 2:
                    comparison(rgb, ref, runs, cfg.algorithm)
                else:
                    experiments(rgb, ref, fov, runs, cfg.algorithm)
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        st.error(f"Analiz tamamlanamadı. {exc}")
