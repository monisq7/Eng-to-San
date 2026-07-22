from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

import anyio

from app.application.ports import NeuralTranslation
from app.core.config import Settings
from app.domain.models import SenseEvidence


class ModelUnavailableError(RuntimeError):
    """Raised when the configured neural model cannot be loaded or invoked."""


class DemoTranslator:
    """Offline deterministic adapter for tests and API smoke checks only."""

    _EXAMPLES = {
        "knowledge is power.": "ज्ञानं बलम् अस्ति।",
        "the boy reads a book.": "बालकः पुस्तकं पठति।",
        "she goes to the forest.": "सा वनं गच्छति।",
        "the teacher teaches the student.": "गुरुः शिष्यं शिक्षयति।",
    }

    async def translate(self, text: str, sense_hints: Sequence[SenseEvidence]) -> NeuralTranslation:
        del sense_hints
        translated = self._EXAMPLES.get(text.strip().lower())
        if translated is None:
            translated = "[प्रदर्शन-अनुवादः] " + text
        return NeuralTranslation(
            text=translated,
            provider="demo",
            estimated_confidence=0.15,
            warnings=(
                "Demo translator is active. Configure IndicTrans2 for real translations.",
            ),
        )


class IndicTrans2Translator:
    """Lazy, concurrency-safe adapter for AI4Bharat IndicTrans2 English → Sanskrit."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: Any | None = None
        self._tokenizer: Any | None = None
        self._load_lock = asyncio.Lock()

    async def translate(self, text: str, sense_hints: Sequence[SenseEvidence]) -> NeuralTranslation:
        del sense_hints
        model, tokenizer = await self._get_model_and_tokenizer()
        try:
            prompt = f"eng_Latn san_Deva {text.strip()}"
            translated = await anyio.to_thread.run_sync(
                lambda: self._generate(model, tokenizer, prompt)
            )
        except Exception as exc:
            raise ModelUnavailableError("IndicTrans2 inference failed") from exc

        if not translated:
            raise ModelUnavailableError("IndicTrans2 produced an empty translation")
        return NeuralTranslation(
            text=translated,
            provider=self._settings.indictrans2_model_id,
            estimated_confidence=0.85,
            warnings=(),
        )

    def _generate(self, model: Any, tokenizer: Any, prompt: str) -> str:
        inputs = tokenizer([prompt], return_tensors="pt", padding=True)
        device = getattr(model, "device", None)
        if device and str(device) != "cpu":
            inputs = {k: v.to(device) for k, v in inputs.items()}
        generated = model.generate(**inputs, max_new_tokens=self._settings.max_new_tokens)
        decoded = tokenizer.batch_decode(generated, skip_special_tokens=True)
        return decoded[0].strip() if decoded else ""

    async def _get_model_and_tokenizer(self) -> tuple[Any, Any]:
        if self._model is not None and self._tokenizer is not None:
            return self._model, self._tokenizer
        async with self._load_lock:
            if self._model is not None and self._tokenizer is not None:
                return self._model, self._tokenizer
            try:
                self._model, self._tokenizer = await anyio.to_thread.run_sync(self._load)
            except Exception as exc:
                hint = " Ensure you accepted the Hugging Face model conditions and set HF_TOKEN."
                raise ModelUnavailableError("Unable to load IndicTrans2." + hint) from exc
            return self._model, self._tokenizer

    def _load(self) -> tuple[Any, Any]:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        kwargs: dict[str, Any] = {
            "trust_remote_code": True,
        }
        if self._settings.hf_token:
            kwargs["token"] = self._settings.hf_token

        model_kwargs = dict(kwargs)
        if torch.cuda.is_available() and self._settings.model_device == "auto":
            model_kwargs["device_map"] = "auto"
        elif self._settings.model_device.startswith("cuda"):
            model_kwargs["device"] = self._settings.model_device

        model = AutoModelForSeq2SeqLM.from_pretrained(
            self._settings.indictrans2_model_id, **model_kwargs
        )
        tokenizer = AutoTokenizer.from_pretrained(
            self._settings.indictrans2_model_id, **kwargs
        )
        return model, tokenizer


def build_translator(settings: Settings) -> DemoTranslator | IndicTrans2Translator:
    if settings.translator_backend == "demo":
        return DemoTranslator()
    return IndicTrans2Translator(settings)
