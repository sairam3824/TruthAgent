from __future__ import annotations

import hashlib
import re

from src.models import Claim, ModelResponse
from src.services.provider_clients import extract_sentences


DATE_RE = re.compile(r"\b(1[5-9]\d{2}|20\d{2}|21\d{2})\b")
NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
ATTRIBUTION_HINTS = ("said", "wrote", "according to", "reported", "argued", "held")
EXISTENCE_HINTS = ("exists", "there is", "there are", "published", "filed", "decided")


def classify_claim(sentence: str) -> str:
    lowered = sentence.lower()
    if DATE_RE.search(sentence):
        return "date"
    if NUMBER_RE.search(sentence):
        return "numerical"
    if any(hint in lowered for hint in ATTRIBUTION_HINTS):
        return "attribution"
    if any(hint in lowered for hint in EXISTENCE_HINTS):
        return "existence"
    return "factual"


def canonicalize_claim(sentence: str) -> str:
    lowered = sentence.lower()
    lowered = re.sub(r"\s+", " ", lowered)
    lowered = re.sub(r"[^\w\s.:/-]", "", lowered)
    return lowered.strip()


def extract_claims(responses: list[ModelResponse]) -> list[Claim]:
    claims: list[Claim] = []
    for response in responses:
        for sentence in extract_sentences(response.normalized_response)[:8]:
            if len(sentence.split()) < 4:
                continue
            canonical = canonicalize_claim(sentence)
            claim_id = hashlib.md5(f"{response.model_key}:{canonical}".encode("utf-8")).hexdigest()[:12]
            claims.append(
                Claim(
                    id=claim_id,
                    source_model=response.model_key,
                    claim_text=sentence.strip(),
                    claim_type=classify_claim(sentence),
                    canonical_text=canonical,
                )
            )
    return claims
