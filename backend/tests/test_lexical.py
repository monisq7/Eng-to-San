from app.infrastructure.lexical import LexiconAmbiguityAnalyzer


def test_context_selects_river_sense_for_bank() -> None:
    result = LexiconAmbiguityAnalyzer().analyze("The river flooded the bank with water.")
    assert len(result) == 1
    assert result[0].selected_sense == "river edge"
    assert result[0].confidence >= 0.75


def test_context_selects_financial_sense_for_bank() -> None:
    result = LexiconAmbiguityAnalyzer().analyze("He deposited cash at the financial bank.")
    assert len(result) == 1
    assert result[0].selected_sense == "financial institution"
    assert result[0].confidence >= 0.75


def test_multiple_ambiguous_words() -> None:
    result = LexiconAmbiguityAnalyzer().analyze("The bat flew out of the dark cave at night while I watched the clock.")
    assert len(result) == 2
    lemmas = [r.lemma for r in result]
    assert "bat" in lemmas
    assert "watch" in lemmas
