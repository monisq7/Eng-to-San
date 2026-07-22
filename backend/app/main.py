from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.application.translate import TranslateText
from app.core.config import Settings, get_settings
from app.infrastructure.confidence import FuzzyConfidenceScorer, WeightedConfidenceScorer
from app.infrastructure.database import Database
from app.infrastructure.evaluation import TranslationEvaluator
from app.infrastructure.grammar import PaninianGrammarEngine
from app.infrastructure.lexical import LexiconAmbiguityAnalyzer
from app.infrastructure.persistence import SqlAlchemyTranslationRepository
from app.infrastructure.translation import build_translator
from app.presentation.routes import router


def create_app(settings: Settings | None = None) -> FastAPI:
    runtime_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        database = Database(runtime_settings.database_url)
        if runtime_settings.auto_create_schema:
            await database.create_schema()
        repository = SqlAlchemyTranslationRepository(database.sessions)
        confidence = (
            FuzzyConfidenceScorer()
            if runtime_settings.enable_fuzzy_confidence
            else WeightedConfidenceScorer()
        )
        app.state.settings = runtime_settings
        app.state.database = database
        app.state.translation_service = TranslateText(
            translator=build_translator(runtime_settings),
            repository=repository,
            ambiguity_analyzer=LexiconAmbiguityAnalyzer(),
            grammar_validator=PaninianGrammarEngine(),
            confidence_scorer=confidence,
            evaluator=TranslationEvaluator(),
            wsd_enabled=runtime_settings.enable_wsd,
            grammar_enabled=runtime_settings.enable_grammar_validation,
            sandhi_correction_enabled=runtime_settings.enable_sandhi_correction,
            auto_regeneration_enabled=runtime_settings.enable_auto_regeneration,
        )
        try:
            yield
        finally:
            await database.dispose()

    app = FastAPI(
        title="Sanskrita API",
        version="1.0.0",
        description="English-to-Sanskrit Neuro-Symbolic Translation System with Paninian Grammar & Mamdani Fuzzy Confidence.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=runtime_settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )
    app.include_router(router)
    return app


app = create_app()
