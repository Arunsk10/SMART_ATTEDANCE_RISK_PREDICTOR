"""Risk-model interface.

Sprint 4 ships a transparent rule-based baseline (:mod:`app.ml.baseline`).
A trained model (e.g. scikit-learn) can replace it later by implementing
:class:`BaseRiskModel` — the service layer (:mod:`app.services.risk_service`)
only depends on this interface, never on a concrete model class.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RiskContribution:
    """Points contributed by a single feature, with a human-readable reason."""

    feature: str
    points: float
    detail: str


@dataclass(frozen=True)
class RiskResult:
    """Output of a risk model for one (student, scope) pair."""

    score: float  # 0 (safest) .. 100 (riskiest)
    category: str  # "low" | "medium" | "high"
    contributions: tuple[RiskContribution, ...] = field(default_factory=tuple)


class BaseRiskModel(ABC):
    """Interface every risk model must implement.

    A future trained model would look like::

        class SklearnRiskModel(BaseRiskModel):
            model_version = "sklearn-v1"
            def __init__(self, bundle_path: str): ...
            def predict(self, features: RiskFeatures) -> RiskResult: ...
    """

    model_version: str = "base"

    @abstractmethod
    def predict(self, features: "RiskFeatures") -> RiskResult:
        """Score pre-computed :class:`RiskFeatures`. Must be deterministic."""
        raise NotImplementedError
