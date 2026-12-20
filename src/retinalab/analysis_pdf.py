"""Görüntü bazında, disk üzerinde geçici dosya oluşturmadan analiz raporu."""

from io import BytesIO
from threading import Lock

from matplotlib import rc_context
from matplotlib.figure import Figure

from retinalab.experiments import LABELS
from retinalab.junctions import candidates
from retinalab.viewer import overlay

_RENDER_LOCK = Lock()
INK = "#112c41"
TEAL = "#006f69"
MUTED = "#435c6e"


def _number(value, digits=2):
    if value is None:
        return "—"
    return f"{value:,.{digits}f}".translate(str.maketrans(".,", ",."))


def analysis_pdf(rgb, result, m, cfg, scores, source, identifier):
    with (
        _RENDER_LOCK,
        rc_context(
            {
                "pdf.fonttype": 42,
                "font.family": "DejaVu Sans",
                "text.parse_math": False,
                "text.usetex": False,
            }
        ),
    ):
        fig = Figure(figsize=(8.27, 11.69), facecolor="white")

        def text(x, y, value, size=10, bold=False, color=INK, align="left"):
            fig.text(
                x,
                1 - y,
                str(value),
                fontsize=size,
                color=color,
                weight="bold" if bold else "normal",
                ha=align,
                va="top",
            )

        def photo(x, array, title):
            ax = fig.add_axes([x, 0.529, 0.423, 0.291])
            ax.set_facecolor("#061421")
            ax.imshow(array, interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            text(x + 0.2115, 0.482, title, 10, True, align="center")

        text(0.065, 0.045, "RetinaLab", 23, True, TEAL)
        text(0.935, 0.055, "Damar analizi", 16, True, align="right")
        text(0.065, 0.098, f"{source}   /   {identifier}", 11, True)
        text(0.935, 0.098, f"{rgb.shape[1]} × {rgb.shape[0]} px", 10, align="right")
        t = result.threshold_used
        threshold = {"hysteresis": "Histerezis", "otsu": "Otsu", "global": "Sabit eşik"}[
            t["method"]
        ]
        limits = (
            _number(t["low"]) + " – " + _number(t["high"])
            if "low" in t
            else _number(t.get("threshold"), 4)
        )
        text(
            0.065, 0.13, f"{LABELS[cfg.algorithm]}     /     {threshold}  {limits}", 10, color=MUTED
        )
        fov = "Verilen" if result.preprocessing.fov_source == "provided" else "Tahmini"
        text(0.935, 0.13, fov + " görüş alanı", 10, color=MUTED, align="right")
        photo(0.065, rgb, "Orijinal retina")
        photo(0.512, overlay(rgb, result.mask), "Turkuaz damar haritası")
        s = m.summary
        filtered = len(candidates(m, 6))
        text(0.065, 0.532, "Damar ölçümleri", 14, True, TEAL)
        rows = [
            (
                "Toplam uzunluk",
                _number(s["length_px"], 1) + " px",
                "Yoğunluk",
                "%" + _number(s["density"] * 100),
            ),
            (
                "Ortalama kalınlık",
                _number(s["mean_width_px"]) + (" px" if m.skeleton.any() else ""),
                "Uç noktası",
                s["endpoints"],
            ),
            ("Ham kavşak", s["junctions"], "Süzülmüş kavşak", filtered),
            ("Bağlı bileşen", s["components"], "Kıvrımlılık", _number(s["mean_tortuosity"], 3)),
        ]
        for i, (left, a, right, b) in enumerate(rows):
            y = 0.577 + i * 0.031
            for x, label, v in [(0.065, left, a), (0.512, right, b)]:
                text(x, y, label, 10, color=MUTED)
                text(x + 0.42, y, v, 11, True, align="right")
        text(
            0.065,
            0.716,
            "6 px altındaki uç dalları süzülmüş sayımda dışarıda kalır. Maske ve uzunluk değişmez.",
            9,
        )
        text(
            0.065,
            0.739,
            "Bu kural yalnız DRIVE’da Frangi ile sınandı. Kesişmeler de kavşak olarak sayılabilir.",
            9,
        )
        text(0.065, 0.782, "Uzman maskesiyle karşılaştırma", 13, True, TEAL)
        if scores is not None:
            for i, (label, key) in enumerate(
                [
                    ("Dice", "dice"),
                    ("IoU", "iou"),
                    ("Duyarlılık", "sensitivity"),
                    ("Kesinlik", "precision"),
                    ("ROC-AUC", "roc_auc"),
                ]
            ):
                text(0.065 + i * 0.18, 0.822, label, 9, color=MUTED)
                text(0.065 + i * 0.18, 0.843, _number(scores[key], 4), 11, True)
        else:
            text(0.065, 0.828, "Uzman maskesi bulunmadığı için başarı skorları hesaplanmadı.", 10)
        pre = cfg.preprocessing
        contrast = _number(pre.clip_limit, 1) if pre.clahe else "kapalı"
        text(
            0.065,
            0.892,
            f"CLAHE {contrast}     /     Arka plan σ {_number(pre.background_sigma, 1)} px"
            f"     /     En küçük bileşen {cfg.morphology.min_component_size} px",
            9,
            color=MUTED,
        )
        text(
            0.065,
            0.942,
            "Akademik prototip. Fiziksel kalibrasyon yoktur. Bu rapor tanı amacıyla kullanılamaz.",
            9,
            True,
        )
        buf = BytesIO()
        fig.savefig(buf, format="pdf", dpi=180, metadata={"Title": "RetinaLab damar analizi"})
        return buf.getvalue()
