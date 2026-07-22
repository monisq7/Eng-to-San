from app.infrastructure.evaluation import TranslationEvaluator


def test_exact_match_evaluation() -> None:
    evaluator = TranslationEvaluator()
    res = evaluator.evaluate("ज्ञानं बलम् अस्ति।", "ज्ञानं बलम् अस्ति।")
    assert res.exact_match is True
    assert res.bleu_score > 90.0
    assert res.chrf_score > 90.0
    assert res.length_ratio == 1.0


def test_partial_match_evaluation() -> None:
    evaluator = TranslationEvaluator()
    res = evaluator.evaluate("ज्ञानं बलम्", "ज्ञानं बलम् अस्ति।")
    assert res.exact_match is False
    assert res.length_ratio < 1.0
    assert res.bleu_score > 0.0
    assert res.chrf_score > 0.0
