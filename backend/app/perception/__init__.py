"""P3 perception services (pure functions; orchestrated by P1)."""

from app.perception.config import (
    CrispConfig,
    FeatureConfig,
    FuzzyConfig,
    QualityConfig,
    default_crisp_config,
    default_feature_config,
    default_fuzzy_config,
    default_quality_config,
)
from app.perception.evidence import FrameEvidence, QualityEvidence, slot_evidence, validate_with_evidence
from app.perception.features import SpatialFeatures, angle_series, extract_spatial_features
from app.perception.handoff import PreparedPair, prepare_pair
from app.perception.projection import EDGES, JOINT_IDS, ProjectionProfile, project_sequence
from app.perception.quality import validate_compatible_pair, validate_sequence
from app.perception.reasoning import infer_crisp, infer_m07_crisp, infer_m07_fuzzy, infer_priority

__all__ = [
    "CrispConfig",
    "FeatureConfig",
    "FuzzyConfig",
    "QualityConfig",
    "default_crisp_config",
    "default_feature_config",
    "default_fuzzy_config",
    "default_quality_config",
    "SpatialFeatures",
    "angle_series",
    "PreparedPair",
    "FrameEvidence",
    "QualityEvidence",
    "slot_evidence",
    "validate_with_evidence",
    "prepare_pair",
    "EDGES",
    "JOINT_IDS",
    "ProjectionProfile",
    "project_sequence",
    "extract_spatial_features",
    "infer_crisp",
    "infer_m07_crisp",
    "infer_m07_fuzzy",
    "infer_priority",
    "validate_compatible_pair",
    "validate_sequence",
]
