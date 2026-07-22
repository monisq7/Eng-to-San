from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from app.domain.models import (
    ConfidenceReport,
    GrammarReport,
    SenseEvidence,
    TranslationResult,
)


@dataclass(frozen=True, slots=True)
class NeuralTranslation:
    text: str
    provider: str
    estimated_confidence: float
    warnings: tuple[str, ...] = ()


class Translator(Protocol):
    async def translate(self, text: str, sense_hints: Sequence[SenseEvidence]) -> NeuralTranslation: ...


class AmbiguityAnalyzer(Protocol):
    def analyze(self, text: str) -> Sequence[SenseEvidence]: ...


class GrammarValidator(Protocol):
    def validate(self, text: str, correct_sandhi: bool = False) -> GrammarReport: ...


class ConfidenceScorer(Protocol):
    def score(
        self, neural_confidence: float, semantic_confidence: float, grammar_confidence: float
    ) -> ConfidenceReport: ...


class TranslationRepository(Protocol):
    async def save(self, result: TranslationResult) -> None: ...

    async def list_recent(self, limit: int) -> Sequence[TranslationResult]: ...
