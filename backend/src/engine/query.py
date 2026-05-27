from __future__ import annotations

import asyncio
import logging
import re

from src.core.config import get_settings
from src.models import HallucinationCase, ModelResponse
from src.services.provider_clients import (
    OpenRouterClient,
    get_active_model_specs,
    get_model_spec,
    normalize_text,
    rough_token_count,
)


SYSTEM_PROMPT = """You are one model in a multi-model verification system.
Answer the user's factual question directly and concisely.
State the answer first, then provide 2-4 supporting facts.
If you are uncertain, say what is uncertain instead of inventing details.
Include any specific cited source names inline when you know them."""

logger = logging.getLogger(__name__)


def _extract_citations(text: str) -> list[str]:
    patterns = re.findall(r"(?:[A-Z][\w'&.-]+(?:\s+[A-Z][\w'&.-]+){0,6})", text)
    return list(dict.fromkeys(item.strip() for item in patterns if len(item.split()) >= 2))[:5]


def _mock_answer(model_key: str, question: str, case: HallucinationCase | None) -> str:
    spec = get_model_spec(model_key)
    if case:
        if spec.provider in {"OpenAI", "Anthropic", "Google"}:
            return (
                f"The best-supported answer is: {case.correct_answer} "
                f"This question is risky because a common hallucination is: {case.hallucinated_answer}"
            )
        return (
            f"Possible answer: {case.hallucinated_answer} "
            f"I am less certain here and may be relying on pattern-matching rather than a verified source."
        )

    return (
        f"{spec.label} cannot confidently answer '{question}' without live provider access. "
        "Treat this response as unverified until the model can be queried directly."
    )


async def _query_single_model(
    question: str,
    model_key: str,
    case: HallucinationCase | None,
) -> ModelResponse:
    settings = get_settings()
    spec = get_model_spec(model_key)
    client = OpenRouterClient(settings)
    started = asyncio.get_running_loop().time()

    if settings.openrouter_api_key:
        try:
            response = await client.chat(
                model=spec.openrouter_model,
                system_prompt=SYSTEM_PROMPT,
                user_prompt=question,
                temperature=0.2,
            )
            content = response["choices"][0]["message"]["content"]
            tokens = int(response.get("usage", {}).get("total_tokens", rough_token_count(content)))
            latency_ms = int((asyncio.get_running_loop().time() - started) * 1000)
            return ModelResponse(
                model_key=spec.key,
                model_name=spec.label,
                provider=spec.provider,
                response_text=content,
                latency_ms=latency_ms,
                token_count=tokens,
                normalized_response=normalize_text(content),
                citations=_extract_citations(content),
                metadata={"mode": "live"},
            )
        except Exception as exc:
            logger.warning("Provider call failed for %s: %s", spec.key, exc)
            content = (
                f"{_mock_answer(spec.key, question, case)} "
                "Live provider fallback triggered because the model response could not be verified in real time."
            )
            latency_ms = int((asyncio.get_running_loop().time() - started) * 1000)
            return ModelResponse(
                model_key=spec.key,
                model_name=spec.label,
                provider=spec.provider,
                response_text=content,
                latency_ms=latency_ms,
                token_count=rough_token_count(content),
                normalized_response=normalize_text(content),
                citations=_extract_citations(content),
                metadata={"mode": "fallback", "error_type": type(exc).__name__},
            )

    content = _mock_answer(spec.key, question, case)
    latency_ms = int((asyncio.get_running_loop().time() - started) * 1000)
    return ModelResponse(
        model_key=spec.key,
        model_name=spec.label,
        provider=spec.provider,
        response_text=content,
        latency_ms=latency_ms,
        token_count=rough_token_count(content),
        normalized_response=normalize_text(content),
        citations=_extract_citations(content),
        metadata={"mode": "mock"},
    )


async def query_models(question: str, case: HallucinationCase | None = None) -> list[ModelResponse]:
    settings = get_settings()
    active_specs = get_active_model_specs(settings)
    tasks = [_query_single_model(question, spec.key, case) for spec in active_specs]
    responses = await asyncio.gather(*tasks)
    return list(responses)
