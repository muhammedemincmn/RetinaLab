"""Arayüzden bağımsız ilk Frangi segmentasyon hattı."""

from dataclasses import asdict, dataclass, field

import numpy as np

from retinalab.algorithms.frangi import FrangiConfig, frangi_response
from retinalab.algorithms.gabor import GaborConfig, gabor_response
from retinalab.algorithms.matched_filter import MatchedFilterConfig, matched_filter_response
from retinalab.evaluation import evaluate_segmentation
from retinalab.preprocessing import PreprocessConfig, PreprocessResult, preprocess
from retinalab.segmentation import MorphologyConfig, ThresholdConfig, clean_mask, threshold_response


@dataclass(frozen=True)
class PipelineConfig:
    preprocessing: PreprocessConfig = field(default_factory=PreprocessConfig)
    frangi: FrangiConfig = field(default_factory=FrangiConfig)
    threshold: ThresholdConfig = field(default_factory=ThresholdConfig)
    morphology: MorphologyConfig = field(default_factory=MorphologyConfig)
    gabor: GaborConfig = field(default_factory=GaborConfig)
    matched_filter: MatchedFilterConfig = field(default_factory=MatchedFilterConfig)
    algorithm: str = "frangi"

    def __post_init__(self) -> None:
        if self.algorithm not in {"frangi", "gabor", "matched_filter"}:
            raise ValueError("Algoritma frangi, gabor veya matched_filter olmalıdır.")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, values: dict) -> "PipelineConfig":
        constructors = {
            "preprocessing": PreprocessConfig,
            "frangi": FrangiConfig,
            "threshold": ThresholdConfig,
            "morphology": MorphologyConfig,
            "gabor": GaborConfig,
            "matched_filter": MatchedFilterConfig,
        }
        if not isinstance(values, dict) or set(values) - (constructors.keys() | {"algorithm"}):
            raise ValueError("Segmentasyon yapılandırmasında bilinmeyen alan var.")
        return cls(
            algorithm=values.get("algorithm", "frangi"),
            **{
                name: constructor(**values.get(name, {}))
                for name, constructor in constructors.items()
            },
        )


@dataclass(frozen=True)
class SegmentationResult:
    preprocessing: PreprocessResult
    response: np.ndarray
    thresholded: np.ndarray
    mask: np.ndarray
    threshold_used: dict


def segment(
    rgb: np.ndarray,
    config: PipelineConfig | None = None,
    fov: np.ndarray | None = None,
) -> SegmentationResult:
    """Referans maskesi almadan görüntüyü bölütle; referans yalnız ölçümde kullanılır."""
    config = config or PipelineConfig()
    prepared = preprocess(rgb, config.preprocessing, fov)
    if config.algorithm == "frangi":
        response = frangi_response(prepared.corrected, prepared.fov, config.frangi)
    elif config.algorithm == "gabor":
        response = gabor_response(prepared.corrected, prepared.fov, config.gabor)
    else:
        response = matched_filter_response(prepared.corrected, prepared.fov, config.matched_filter)
    response[~prepared.processing_mask] = 0
    thresholded, used = threshold_response(response, prepared.processing_mask, config.threshold)
    mask = clean_mask(thresholded, prepared.processing_mask, config.morphology)
    return SegmentationResult(prepared, response, thresholded, mask, used)


def evaluate(result: SegmentationResult, reference: np.ndarray | None) -> dict | None:
    """Daraltılmış işlem maskesinde değil, orijinal FOV'da başarıyı ölç."""
    return evaluate_segmentation(
        reference,
        result.mask,
        result.response,
        result.preprocessing.fov,
    )
