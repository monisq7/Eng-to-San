from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Float, JSON, String, Text, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import (
    ConfidenceReport,
    GrammarFinding,
    GrammarReport,
    SenseEvidence,
    TranslationResult,
)
from app.infrastructure.database import Base


class TranslationORM(Base):
    __tablename__ = "translations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SqlAlchemyTranslationRepository:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions

    async def save(self, result: TranslationResult) -> None:
        row = TranslationORM(
            id=str(result.id),
            source_text=result.source_text,
            translated_text=result.translated_text,
            provider=result.provider,
            confidence=result.confidence.overall,
            warnings=list(result.warnings),
            evidence=result.evidence_json(),
            created_at=result.created_at,
        )
        async with self._sessions() as session:
            session.add(row)
            await session.commit()

    async def list_recent(self, limit: int) -> Sequence[TranslationResult]:
        statement = select(TranslationORM).order_by(TranslationORM.created_at.desc()).limit(limit)
        async with self._sessions() as session:
            rows = list((await session.scalars(statement)).all())
        return [_to_domain(row) for row in rows]


def _to_domain(row: TranslationORM) -> TranslationResult:
    evidence = row.evidence or {}
    confidence_data = evidence.get("confidence") or {}
    confidence = ConfidenceReport(
        overall=float(confidence_data.get("overall", row.confidence)),
        neural=float(confidence_data.get("neural", row.confidence)),
        semantic=float(confidence_data.get("semantic", 1.0)),
        grammar=float(confidence_data.get("grammar", 1.0)),
        strategy=str(confidence_data.get("strategy", "unknown")),
    )
    senses = tuple(SenseEvidence(**item) for item in evidence.get("senses", []))
    grammar_data = evidence.get("grammar")
    grammar = None
    if grammar_data:
        grammar = GrammarReport(
            score=float(grammar_data["score"]),
            findings=tuple(GrammarFinding(**item) for item in grammar_data.get("findings", [])),
            corrected_text=grammar_data.get("corrected_text"),
        )
    return TranslationResult(
        id=UUID(row.id),
        source_text=row.source_text,
        translated_text=row.translated_text,
        provider=row.provider,
        confidence=confidence,
        senses=senses,
        grammar=grammar,
        warnings=tuple(row.warnings),
        created_at=row.created_at,
    )
