from app.infrastructure.confidence import FuzzyConfidenceScorer, WeightedConfidenceScorer


def test_weighted_confidence_has_traceable_components() -> None:
    report = WeightedConfidenceScorer().score(0.8, 0.5, 1.0)
    assert report.overall == 0.765
    assert report.strategy == "weighted-v1"


def test_fuzzy_confidence_penalizes_low_grammar_signal() -> None:
    scorer = FuzzyConfidenceScorer()
    strong = scorer.score(0.9, 0.9, 0.9)
    weak_grammar = scorer.score(0.9, 0.9, 0.1)
    assert strong.overall > weak_grammar.overall
    assert weak_grammar.strategy == "fuzzy-mamdani-v1"
