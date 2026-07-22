from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.application.ports import (
    AmbiguityAnalyzer,
    ConfidenceScorer,
    GrammarValidator,
    TranslationRepository,
    Translator,
)
from app.domain.models import (
    EvaluationResult,
    GrammarReport,
    RegenerationStep,
    TranslationResult,
)


class EvaluatorPort(Protocol):
    def evaluate(self, candidate: str, reference: str) -> EvaluationResult: ...


@dataclass(frozen=True, slots=True)
class TranslateCommand:
    text: str
    reference_text: str | None = None


class TranslateText:
    """Orchestrates English-to-Sanskrit translation with neuro-symbolic reasoning & optional auto-regeneration."""

    def __init__(
        self,
        translator: Translator,
        repository: TranslationRepository,
        ambiguity_analyzer: AmbiguityAnalyzer,
        grammar_validator: GrammarValidator,
        confidence_scorer: ConfidenceScorer,
        evaluator: EvaluatorPort | None = None,
        *,
        wsd_enabled: bool,
        grammar_enabled: bool,
        sandhi_correction_enabled: bool,
        auto_regeneration_enabled: bool = False,
        confidence_threshold: float = 0.60,
    ) -> None:
        self._translator = translator
        self._repository = repository
        self._ambiguity_analyzer = ambiguity_analyzer
        self._grammar_validator = grammar_validator
        self._confidence_scorer = confidence_scorer
        self._evaluator = evaluator
        self._wsd_enabled = wsd_enabled
        self._grammar_enabled = grammar_enabled
        self._sandhi_correction_enabled = sandhi_correction_enabled
        self._auto_regeneration_enabled = auto_regeneration_enabled
        self._confidence_threshold = confidence_threshold

    async def execute(self, command: TranslateCommand) -> TranslationResult:
        senses = tuple(self._ambiguity_analyzer.analyze(command.text)) if self._wsd_enabled else ()
        neural = await self._translator.translate(command.text, senses)
        grammar = (
            self._grammar_validator.validate(neural.text, self._sandhi_correction_enabled)
            if self._grammar_enabled
            else None
        )
        semantic_score = min((sense.confidence for sense in senses), default=1.0)
        grammar_score = grammar.score if grammar else 1.0
        confidence = self._confidence_scorer.score(
            neural.estimated_confidence, semantic_score, grammar_score
        )

        regeneration_trace: list[RegenerationStep] = []
        translated_text = (grammar.corrected_text or neural.text) if grammar else neural.text

        # Version 4: Auto-regeneration loop if confidence is below threshold
        if self._auto_regeneration_enabled and confidence.overall < self._confidence_threshold:
            regeneration_trace.append(
                RegenerationStep(
                    attempt=1,
                    strategy="initial_pass",
                    confidence_score=confidence.overall,
                    translated_text=translated_text,
                    improved=False,
                )
            )
            # Strategy: Prompt hint / sense constraint refinement
            refined_senses = [
                s for s in senses if s.confidence >= 0.70
            ]
            retry_neural = await self._translator.translate(command.text, tuple(refined_senses))
            retry_grammar = (
                self._grammar_validator.validate(retry_neural.text, self._sandhi_correction_enabled)
                if self._grammar_enabled
                else None
            )
            retry_grammar_score = retry_grammar.score if retry_grammar else 1.0
            retry_confidence = self._confidence_scorer.score(
                retry_neural.estimated_confidence, semantic_score, retry_grammar_score
            )
            improved = retry_confidence.overall > confidence.overall
            if improved:
                translated_text = (retry_grammar.corrected_text or retry_neural.text) if retry_grammar else retry_neural.text
                confidence = retry_confidence
                grammar = retry_grammar
            regeneration_trace.append(
                RegenerationStep(
                    attempt=2,
                    strategy="sense_filtered_regeneration",
                    confidence_score=retry_confidence.overall,
                    translated_text=translated_text,
                    improved=improved,
                )
            )

        warnings = list(neural.warnings)
        if grammar:
            warnings.extend(finding.message for finding in grammar.findings if finding.severity == "warning")

        evaluation = None
        if command.reference_text and self._evaluator:
            evaluation = self._evaluator.evaluate(translated_text, command.reference_text)

        result = TranslationResult(
            source_text=command.text,
            translated_text=translated_text,
            provider=neural.provider,
            confidence=confidence,
            senses=senses,
            grammar=grammar,
            evaluation=evaluation,
            regeneration_trace=tuple(regeneration_trace),
            warnings=tuple(dict.fromkeys(warnings)),
        )
        await self._repository.save(result)
        return result

    async def recent(self, limit: int) -> list[TranslationResult]:
        return list(await self._repository.list_recent(limit))

