from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from app.application.translate import TranslateCommand, TranslateText
from app.infrastructure.evaluation import TranslationEvaluator
from app.infrastructure.grammar import PaninianGrammarEngine
from app.infrastructure.translation import ModelUnavailableError
from app.presentation.schemas import (
    EvaluateRequest,
    EvaluationResponse,
    ReadinessResponse,
    TranslateRequest,
    TranslationResponse,
)

router = APIRouter(prefix="/api/v1", tags=["translation"])


def _service(request: Request) -> TranslateText:
    return request.app.state.translation_service


@router.post("/translate", response_model=TranslationResponse, response_model_by_alias=True)
async def translate(payload: TranslateRequest, request: Request) -> TranslationResponse:
    try:
        result = await _service(request).execute(
            TranslateCommand(text=payload.text, reference_text=payload.reference_text)
        )
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Translation model is unavailable. Check deployment model access and logs.",
        ) from exc
    return TranslationResponse.from_domain(result)


@router.get("/translations", response_model=list[TranslationResponse], response_model_by_alias=True)
async def recent_translations(request: Request, limit: int = 20) -> list[TranslationResponse]:
    safe_limit = min(max(limit, 1), 100)
    records = await _service(request).recent(safe_limit)
    return [TranslationResponse.from_domain(record) for record in records]


@router.post("/evaluate", response_model=EvaluationResponse, response_model_by_alias=True)
async def evaluate_translation(payload: EvaluateRequest) -> EvaluationResponse:
    evaluator = TranslationEvaluator()
    res = evaluator.evaluate(payload.candidate, payload.reference)
    return EvaluationResponse(
        bleu_score=res.bleu_score,
        chrf_score=res.chrf_score,
        length_ratio=res.length_ratio,
        exact_match=res.exact_match,
        details=res.details,
    )


@router.get("/rules")
async def list_grammar_rules() -> dict[str, list[dict[str, str]]]:
    rules = PaninianGrammarEngine._SANDHI_RULES
    return {
        "rules": [
            {
                "id": rule["id"],
                "name": rule["name"],
                "citation": rule["citation"],
            }
            for rule in rules
        ]
    }


@router.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready", response_model=ReadinessResponse, response_model_by_alias=True, tags=["health"])
async def readiness(request: Request) -> ReadinessResponse:
    try:
        await request.app.state.database.ping()
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable") from exc
    return ReadinessResponse(
        status="ready",
        database="connected",
        translator_backend=request.app.state.settings.translator_backend,
    )
