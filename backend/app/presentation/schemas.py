from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.models import TranslationResult


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2_000, description="English source text")
    reference_text: str | None = Field(default=None, serialization_alias="referenceText", description="Optional Sanskrit reference text for evaluation")

    @field_validator("text")
    @classmethod
    def text_must_contain_content(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Text must contain non-whitespace characters")
        return stripped


class SenseResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    token: str
    lemma: str
    selected_sense: str = Field(serialization_alias="selectedSense")
    confidence: float
    candidates: list[str]
    rationale: str


class SandhiStepResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    rule_id: str = Field(serialization_alias="ruleId")
    rule_name: str = Field(serialization_alias="ruleName")
    rule_citation: str = Field(serialization_alias="ruleCitation")
    before: str
    after: str


class GrammarFindingResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    rule_id: str = Field(serialization_alias="ruleId")
    severity: str
    message: str
    category: str = "general"
    rule_citation: str | None = Field(default=None, serialization_alias="ruleCitation")
    span: str | None = None


class WordAnalysisResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    sanskrit_word: str = Field(serialization_alias="sanskritWord")
    english_meaning: str = Field(serialization_alias="englishMeaning")
    root_or_stem: str = Field(serialization_alias="rootOrStem")
    part_of_speech: str = Field(serialization_alias="partOfSpeech")
    vibhakti_or_lakara: str = Field(serialization_alias="vibhaktiOrLakara")
    explanation: str


class SentenceGrammarExplanationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    word_breakdown: list[WordAnalysisResponse] = Field(serialization_alias="wordBreakdown")
    word_order_note: str = Field(serialization_alias="wordOrderNote")
    vibhakti_summary: str = Field(serialization_alias="vibhaktiSummary")
    agreement_summary: str = Field(serialization_alias="agreementSummary")
    sandhi_summary: str = Field(serialization_alias="sandhiSummary")


class GrammarResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    score: float
    findings: list[GrammarFindingResponse]
    corrected_text: str | None = Field(serialization_alias="correctedText")
    sandhi_steps: list[SandhiStepResponse] = Field(default_factory=list, serialization_alias="sandhiSteps")
    category_scores: dict[str, float] = Field(default_factory=dict, serialization_alias="categoryScores")
    explanation: SentenceGrammarExplanationResponse | None = Field(default=None, serialization_alias="explanation")


class ConfidenceResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    overall: float
    neural: float
    semantic: float
    grammar: float
    strategy: str
    rule_activations: dict[str, float] = Field(default_factory=dict, serialization_alias="ruleActivations")


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    bleu_score: float = Field(serialization_alias="bleuScore")
    chrf_score: float = Field(serialization_alias="chrfScore")
    length_ratio: float = Field(serialization_alias="lengthRatio")
    exact_match: bool = Field(serialization_alias="exactMatch")
    details: dict[str, Any] = Field(default_factory=dict)


class RegenerationStepResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    attempt: int
    strategy: str
    confidence_score: float = Field(serialization_alias="confidenceScore")
    translated_text: str = Field(serialization_alias="translatedText")
    improved: bool


class TranslationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    source_text: str = Field(serialization_alias="sourceText")
    translated_text: str = Field(serialization_alias="translatedText")
    provider: str
    confidence: ConfidenceResponse
    senses: list[SenseResponse]
    grammar: GrammarResponse | None
    evaluation: EvaluationResponse | None = None
    regeneration_trace: list[RegenerationStepResponse] = Field(default_factory=list, serialization_alias="regenerationTrace")
    warnings: list[str]
    created_at: datetime = Field(serialization_alias="createdAt")

    @classmethod
    def from_domain(cls, result: TranslationResult) -> "TranslationResponse":
        grammar = None
        if result.grammar:
            explanation_resp = None
            if result.grammar.explanation:
                explanation_resp = SentenceGrammarExplanationResponse(
                    word_breakdown=[
                        WordAnalysisResponse(
                            sanskrit_word=wb.sanskrit_word,
                            english_meaning=wb.english_meaning,
                            root_or_stem=wb.root_or_stem,
                            part_of_speech=wb.part_of_speech,
                            vibhakti_or_lakara=wb.vibhakti_or_lakara,
                            explanation=wb.explanation,
                        )
                        for wb in result.grammar.explanation.word_breakdown
                    ],
                    word_order_note=result.grammar.explanation.word_order_note,
                    vibhakti_summary=result.grammar.explanation.vibhakti_summary,
                    agreement_summary=result.grammar.explanation.agreement_summary,
                    sandhi_summary=result.grammar.explanation.sandhi_summary,
                )

            grammar = GrammarResponse(
                score=result.grammar.score,
                findings=[
                    GrammarFindingResponse(
                        rule_id=finding.rule_id,
                        severity=finding.severity,
                        message=finding.message,
                        category=finding.category,
                        rule_citation=finding.rule_citation,
                        span=finding.span,
                    )
                    for finding in result.grammar.findings
                ],
                corrected_text=result.grammar.corrected_text,
                sandhi_steps=[
                    SandhiStepResponse(
                        rule_id=step.rule_id,
                        rule_name=step.rule_name,
                        rule_citation=step.rule_citation,
                        before=step.before,
                        after=step.after,
                    )
                    for step in result.grammar.sandhi_steps
                ],
                category_scores=result.grammar.category_scores,
                explanation=explanation_resp,
            )

        evaluation = None
        if result.evaluation:
            evaluation = EvaluationResponse(
                bleu_score=result.evaluation.bleu_score,
                chrf_score=result.evaluation.chrf_score,
                length_ratio=result.evaluation.length_ratio,
                exact_match=result.evaluation.exact_match,
                details=result.evaluation.details,
            )

        return cls(
            id=result.id,
            source_text=result.source_text,
            translated_text=result.translated_text,
            provider=result.provider,
            confidence=ConfidenceResponse(
                overall=result.confidence.overall,
                neural=result.confidence.neural,
                semantic=result.confidence.semantic,
                grammar=result.confidence.grammar,
                strategy=result.confidence.strategy,
                rule_activations=result.confidence.rule_activations,
            ),
            senses=[
                SenseResponse(
                    token=sense.token,
                    lemma=sense.lemma,
                    selected_sense=sense.selected_sense,
                    confidence=sense.confidence,
                    candidates=list(sense.candidates),
                    rationale=sense.rationale,
                )
                for sense in result.senses
            ],
            grammar=grammar,
            evaluation=evaluation,
            regeneration_trace=[
                RegenerationStepResponse(
                    attempt=step.attempt,
                    strategy=step.strategy,
                    confidence_score=step.confidence_score,
                    translated_text=step.translated_text,
                    improved=step.improved,
                )
                for step in result.regeneration_trace
            ],
            warnings=list(result.warnings),
            created_at=result.created_at,
        )


class EvaluateRequest(BaseModel):
    candidate: str = Field(min_length=1, description="Generated Sanskrit translation candidate")
    reference: str = Field(min_length=1, description="Ground truth Sanskrit reference translation")


class ReadinessResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: str
    database: str
    translator_backend: str = Field(serialization_alias="translatorBackend")
