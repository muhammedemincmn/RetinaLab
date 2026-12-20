"""Uzman referansına karşı, orijinal FOV içinde piksel bazlı değerlendirme."""

import numpy as np
from sklearn.metrics import roc_auc_score

from retinalab.segmentation import validate_response


def evaluate_segmentation(
    reference: np.ndarray | None,
    prediction: np.ndarray,
    response: np.ndarray,
    fov: np.ndarray,
    *,
    include_auc: bool = True,
) -> dict | None:
    """ROC-AUC sürekli yanıttan, diğer metrikler ikili maskelerden hesaplanır.

    Paydası sıfır precision/sensitivity/specificity için null kullanılır.
    İki maske de boşsa Dice ve IoU=1 kabul edilir; ROC-AUC tek sınıfta null'dır.
    Referans yoksa hiçbir doğruluk metriği üretilmez.
    """
    validate_response(response, fov)
    if prediction.dtype != np.bool_ or prediction.shape != fov.shape:
        raise ValueError("Tahmin görüntüyle aynı boyutlu bool maske olmalıdır.")
    if reference is None:
        return None
    if reference.dtype != np.bool_ or reference.shape != fov.shape:
        raise ValueError("Referans görüntüyle aynı boyutlu bool maske olmalıdır.")
    truth, pred = reference[fov], prediction[fov]
    tp = int(np.count_nonzero(truth & pred))
    tn = int(np.count_nonzero(~truth & ~pred))
    fp = int(np.count_nonzero(~truth & pred))
    fn = int(np.count_nonzero(truth & ~pred))

    def ratio(a, b):
        return a / b if b else None

    dice = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 1.0
    return {
        "fov_pixels": int(fov.sum()),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": (tp + tn) / truth.size,
        "sensitivity": ratio(tp, tp + fn),
        "recall": ratio(tp, tp + fn),
        "specificity": ratio(tn, tn + fp),
        "precision": ratio(tp, tp + fp),
        "dice": dice,
        "f1": dice,
        "iou": tp / (tp + fp + fn) if (tp + fp + fn) else 1.0,
        "roc_auc": float(roc_auc_score(truth, response[fov]))
        if include_auc and np.unique(truth).size == 2
        else None,
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "confusion_matrix_order": [["TN", "FP"], ["FN", "TP"]],
    }
