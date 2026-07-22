from __future__ import annotations

import numpy as np

from app.domain.models import ConfidenceReport


def trimf(x: np.ndarray, abc: list[float]) -> np.ndarray:
    """Triangular membership function generator."""
    a, b, c = abc
    y = np.zeros_like(x, dtype=float)

    if a != b:
        idx1 = (x >= a) & (x <= b)
        y[idx1] = (x[idx1] - a) / (b - a)
    else:
        y[x == a] = 1.0

    if b != c:
        idx2 = (x >= b) & (x <= c)
        y[idx2] = (c - x[idx2]) / (c - b)
    else:
        y[x == b] = 1.0

    y[x == b] = 1.0
    return np.clip(y, 0.0, 1.0)


def interp_membership(universe: np.ndarray, mf: np.ndarray, x_val: float) -> float:
    """Interpolate membership degree for a given value."""
    return float(np.interp(x_val, universe, mf))


def defuzz_centroid(universe: np.ndarray, mf: np.ndarray) -> float:
    """Centroid defuzzification."""
    sum_mf = np.sum(mf)
    if sum_mf == 0:
        return 0.0
    return float(np.sum(universe * mf) / sum_mf)


class WeightedConfidenceScorer:
    """Transparent interim scorer used until fuzzy memberships are calibrated."""

    def score(
        self, neural_confidence: float, semantic_confidence: float, grammar_confidence: float
    ) -> ConfidenceReport:
        neural = _clamp(neural_confidence)
        semantic = _clamp(semantic_confidence)
        grammar = _clamp(grammar_confidence)
        return ConfidenceReport(
            overall=round(0.55 * neural + 0.25 * semantic + 0.20 * grammar, 4),
            neural=neural,
            semantic=semantic,
            grammar=grammar,
            strategy="weighted-v1",
            rule_activations={
                "weighted_neural": round(0.55 * neural, 4),
                "weighted_semantic": round(0.25 * semantic, 4),
                "weighted_grammar": round(0.20 * grammar, 4),
            },
        )


class FuzzyConfidenceScorer:
    """Mamdani-style fuzzy aggregation with explicit, inspectable membership curves."""

    _universe = np.arange(0.0, 1.01, 0.01)

    def score(
        self, neural_confidence: float, semantic_confidence: float, grammar_confidence: float
    ) -> ConfidenceReport:
        neural = _clamp(neural_confidence)
        semantic = _clamp(semantic_confidence)
        grammar = _clamp(grammar_confidence)

        low_mf = trimf(self._universe, [0.0, 0.0, 0.5])
        high_mf = trimf(self._universe, [0.55, 1.0, 1.0])

        low_degree = max(
            interp_membership(self._universe, low_mf, val)
            for val in (neural, semantic, grammar)
        )
        high_degree = min(
            interp_membership(self._universe, high_mf, val)
            for val in (neural, semantic, grammar)
        )
        medium_degree = max(0.0, 1.0 - max(low_degree, high_degree))

        confidence_low = trimf(self._universe, [0.0, 0.0, 0.5])
        confidence_medium = trimf(self._universe, [0.25, 0.55, 0.8])
        confidence_high = trimf(self._universe, [0.55, 1.0, 1.0])

        aggregate = np.fmax(
            np.fmin(low_degree, confidence_low),
            np.fmax(np.fmin(medium_degree, confidence_medium), np.fmin(high_degree, confidence_high)),
        )
        overall = defuzz_centroid(self._universe, aggregate)

        rule_activations = {
            "R1_LowSignalDominance": round(float(low_degree), 4),
            "R2_BalancedMediumConfidence": round(float(medium_degree), 4),
            "R3_AllStrongSignalsHigh": round(float(high_degree), 4),
        }

        return ConfidenceReport(
            overall=round(_clamp(overall), 4),
            neural=neural,
            semantic=semantic,
            grammar=grammar,
            strategy="fuzzy-mamdani-v1",
            rule_activations=rule_activations,
        )


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))
