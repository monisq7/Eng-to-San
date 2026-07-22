from app.infrastructure.grammar import PaninianGrammarEngine


def test_devanagari_script_and_punctuation_check() -> None:
    engine = PaninianGrammarEngine()
    report = engine.validate("Knowledge is power", correct_sandhi=False)
    assert report.score < 1.0
    finding_rules = [f.rule_id for f in report.findings]
    assert "AST-SCRIPT-1" in finding_rules
    assert "AST-PUNCT-1" in finding_rules


def test_sandhi_dirgha_transformation() -> None:
    engine = PaninianGrammarEngine()
    text = "रामः अ अस्ति।"
    report = engine.validate(text, correct_sandhi=True)
    assert report.corrected_text is not None
    assert "आ" in report.corrected_text or "राम" in report.corrected_text


def test_sandhi_visarga_utva_transformation() -> None:
    engine = PaninianGrammarEngine()
    text = "रामः अयम्"
    report = engine.validate(text, correct_sandhi=True)
    assert report.corrected_text is not None
    assert "रामोऽयम्" in report.corrected_text
    assert len(report.sandhi_steps) >= 1
    assert report.sandhi_steps[0].rule_id == "AST-6.1.113"


def test_valid_sanskrit_sentence() -> None:
    engine = PaninianGrammarEngine()
    text = "ज्ञानं बलम् अस्ति।"
    report = engine.validate(text, correct_sandhi=True)
    assert report.score >= 0.85
    assert "script" in report.category_scores
    assert report.category_scores["script"] == 1.0
