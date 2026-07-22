from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4


@dataclass(frozen=True, slots=True)
class SenseEvidence:
    token: str
    lemma: str
    selected_sense: str
    confidence: float
    candidates: tuple[str, ...]
    rationale: str


@dataclass(frozen=True, slots=True)
class SandhiStep:
    rule_id: str
    rule_name: str
    rule_citation: str
    before: str
    after: str


@dataclass(frozen=True, slots=True)
class GrammarFinding:
    rule_id: str
    severity: str
    message: str
    category: str = "general"
    rule_citation: str | None = None
    span: str | None = None


@dataclass(frozen=True, slots=True)
class WordAnalysis:
    sanskrit_word: str
    english_meaning: str
    root_or_stem: str
    part_of_speech: str
    vibhakti_or_lakara: str
    explanation: str


@dataclass(frozen=True, slots=True)
class SentenceGrammarExplanation:
    word_breakdown: tuple[WordAnalysis, ...]
    word_order_note: str
    vibhakti_summary: str
    agreement_summary: str
    sandhi_summary: str


@dataclass(frozen=True, slots=True)
class GrammarReport:
    score: float
    findings: tuple[GrammarFinding, ...] = ()
    corrected_text: str | None = None
    sandhi_steps: tuple[SandhiStep, ...] = ()
    category_scores: dict[str, float] = field(default_factory=dict)
    explanation: SentenceGrammarExplanation | None = None


@dataclass(frozen=True, slots=True)
class ConfidenceReport:
    overall: float
    neural: float
    semantic: float
    grammar: float
    strategy: str
    rule_activations: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    bleu_score: float
    chrf_score: float
    length_ratio: float
    exact_match: bool
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RegenerationStep:
    attempt: int
    strategy: str
    confidence_score: float
    translated_text: str
    improved: bool


@dataclass(frozen=True, slots=True)
class TranslationResult:
    source_text: str
    translated_text: str
    provider: str
    confidence: ConfidenceReport
    senses: tuple[SenseEvidence, ...] = ()
    grammar: GrammarReport | None = None
    evaluation: EvaluationResult | None = None
    regeneration_trace: tuple[RegenerationStep, ...] = ()
    warnings: tuple[str, ...] = ()
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def evidence_json(self) -> dict[str, Any]:
        return {
            "senses": [asdict(sense) for sense in self.senses],
            "grammar": (
                {
                    "score": self.grammar.score,
                    "findings": [asdict(finding) for finding in self.grammar.findings],
                    "corrected_text": self.grammar.corrected_text,
                    "sandhi_steps": [asdict(step) for step in self.grammar.sandhi_steps],
                    "category_scores": self.grammar.category_scores,
                    "explanation": asdict(self.grammar.explanation) if self.grammar.explanation else None,
                }
                if self.grammar
                else None
            ),
            "confidence": asdict(self.confidence),
            "evaluation": asdict(self.evaluation) if self.evaluation else None,
            "regeneration_trace": [asdict(step) for step in self.regeneration_trace],
        }
