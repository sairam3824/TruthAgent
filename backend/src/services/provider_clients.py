from __future__ import annotations

import asyncio
import math
import re
import time
from dataclasses import dataclass

import httpx

from src.core.config import Settings


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    provider: str
    openrouter_model: str


MODEL_SPECS = [
    ModelSpec("gpt-4o", "GPT-4o", "OpenAI", "openai/gpt-4o"),
    ModelSpec("gpt-4.1", "GPT-4.1", "OpenAI", "openai/gpt-4.1"),
    ModelSpec("gpt-4.1-mini", "GPT-4.1 Mini", "OpenAI", "openai/gpt-4.1-mini"),
    ModelSpec("claude-sonnet-4", "Claude Sonnet 4", "Anthropic", "anthropic/claude-sonnet-4"),
    ModelSpec("claude-3.7-sonnet", "Claude 3.7 Sonnet", "Anthropic", "anthropic/claude-3.7-sonnet"),
    ModelSpec("gemini-2.5-pro", "Gemini 2.5 Pro", "Google", "google/gemini-2.5-pro"),
    ModelSpec("gemini-2.5-flash", "Gemini 2.5 Flash", "Google", "google/gemini-2.5-flash"),
    ModelSpec("llama-3.3", "Llama 3.3", "Groq", "meta-llama/llama-3.3-70b-instruct"),
    ModelSpec("deepseek-r1", "DeepSeek R1", "DeepSeek", "deepseek/deepseek-r1"),
    ModelSpec("qwen-2.5-72b", "Qwen 2.5 72B", "Qwen", "qwen/qwen-2.5-72b-instruct"),
    ModelSpec("mistral-large", "Mistral Large", "Mistral", "mistralai/mistral-large-2411"),
]

MODEL_SPEC_BY_KEY = {spec.key: spec for spec in MODEL_SPECS}

CLAIM_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned.replace("According to the information provided,", "").strip()


def rough_token_count(text: str) -> int:
    return max(1, math.ceil(len(text.split()) * 1.33))


def get_model_spec(model_key: str) -> ModelSpec:
    return MODEL_SPEC_BY_KEY[model_key]


def get_active_model_specs(settings: Settings) -> list[ModelSpec]:
    requested_keys = [key.strip() for key in settings.active_model_keys.split(",") if key.strip()]
    if not requested_keys:
        return list(MODEL_SPECS[:4])

    active_specs: list[ModelSpec] = []
    seen_keys: set[str] = set()
    for key in requested_keys:
        spec = MODEL_SPEC_BY_KEY.get(key)
        if spec is None or spec.key in seen_keys:
            continue
        active_specs.append(spec)
        seen_keys.add(spec.key)

    return active_specs or list(MODEL_SPECS[:4])


class OpenRouterClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def chat(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> dict:
        if not self.settings.openrouter_api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not configured.")

        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.settings.openrouter_referer,
            "X-Title": self.settings.openrouter_title,
        }
        payload = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.openrouter_base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()


class TavilyClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def search(self, query: str, *, max_results: int = 3) -> list[dict]:
        if not self.settings.tavily_api_key:
            return []

        payload = {
            "api_key": self.settings.tavily_api_key,
            "query": query,
            "search_depth": "advanced",
            "max_results": max_results,
        }
        async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
            response = await client.post("https://api.tavily.com/search", json=payload)
            response.raise_for_status()
            data = response.json()
        return data.get("results", [])


def extract_sentences(text: str) -> list[str]:
    return [segment.strip() for segment in CLAIM_SPLIT_RE.split(text) if segment.strip()]


async def sleep_briefly() -> None:
    await asyncio.sleep(0.05)


def monotonic_ms() -> int:
    return int(time.perf_counter() * 1000)
