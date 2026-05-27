from __future__ import annotations

import math
import re
from collections import defaultdict
from difflib import SequenceMatcher

from src.core.config import get_settings
from src.models import Claim, ConsensusCell, ConsensusRow
from src.services.provider_clients import MODEL_SPECS

_EMBEDDER = None
_COS_SIM = None


def _get_embedder():
    global _EMBEDDER, _COS_SIM
    if _EMBEDDER is None:
        try:
            from sentence_transformers import SentenceTransformer
            from sentence_transformers.util import cos_sim

            _EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")
            _COS_SIM = cos_sim
        except Exception:  # pragma: no cover - model load can fail offline
            _EMBEDDER = False
            _COS_SIM = None
    return _EMBEDDER


def _lexical_similarity(left: str, right: str) -> float:
    return SequenceMatcher(a=left, b=right).ratio()


def _semantic_similarity(left: str, right: str) -> float:
    embedder = _get_embedder()
    if not embedder or _COS_SIM is None:
        return _lexical_similarity(left, right)
    embeddings = embedder.encode([left, right], convert_to_tensor=True, show_progress_bar=False)
    return float(_COS_SIM(embeddings[0], embeddings[1]).item())


def _build_embedding_lookup(texts: list[str]) -> dict[str, object]:
    embedder = _get_embedder()
    if not embedder or _COS_SIM is None:
        return {}

    unique_texts = list(dict.fromkeys(texts))
    if not unique_texts:
        return {}

    embeddings = embedder.encode(unique_texts, convert_to_tensor=True, show_progress_bar=False)
    return {text: embeddings[index] for index, text in enumerate(unique_texts)}


def _semantic_similarity_from_lookup(left: str, right: str, embedding_lookup: dict[str, object]) -> float:
    if not embedding_lookup or _COS_SIM is None:
        return _lexical_similarity(left, right)
    left_embedding = embedding_lookup.get(left)
    right_embedding = embedding_lookup.get(right)
    if left_embedding is None or right_embedding is None:
        return _lexical_similarity(left, right)
    return float(_COS_SIM(left_embedding, right_embedding).item())


def _extract_numeric_signature(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def _claims_conflict(left: Claim, right: Claim) -> bool:
    if left.source_model == right.source_model:
        return False
    similarity = _lexical_similarity(left.canonical_text, right.canonical_text)
    numbers_left = _extract_numeric_signature(left.claim_text)
    numbers_right = _extract_numeric_signature(right.claim_text)
    if left.claim_type in {"date", "numerical"} and numbers_left and numbers_right and numbers_left != numbers_right:
        return True
    return similarity > 0.55 and left.canonical_text != right.canonical_text


def compare_claims(claims: list[Claim], model_keys: list[str] | None = None) -> list[ConsensusRow]:
    settings = get_settings()
    clusters: list[list[Claim]] = []
    ordered_model_keys = model_keys or [spec.key for spec in MODEL_SPECS]
    embedding_lookup = _build_embedding_lookup([claim.canonical_text for claim in claims])

    for claim in claims:
        matched_cluster: list[Claim] | None = None
        for cluster in clusters:
            anchor = cluster[0]
            score = _semantic_similarity_from_lookup(claim.canonical_text, anchor.canonical_text, embedding_lookup)
            if score >= settings.semantic_similarity_threshold:
                matched_cluster = cluster
                break
        if matched_cluster is None:
            clusters.append([claim])
        else:
            matched_cluster.append(claim)

    matrix: list[ConsensusRow] = []
    for cluster in clusters:
        supporting_models = sorted({claim.source_model for claim in cluster})
        conflict_detected = any(
            _claims_conflict(left, right)
            for index, left in enumerate(cluster)
            for right in cluster[index + 1 :]
        )
        if conflict_detected:
            label = "CONFLICT"
        elif len(supporting_models) >= 3:
            label = "AGREEMENT"
        else:
            label = "UNIQUE"

        claim_by_model = {claim.source_model: claim for claim in cluster}
        cells = []
        for model_key in ordered_model_keys:
            cluster_claim = claim_by_model.get(model_key)
            if cluster_claim:
                status = "disagree" if label == "CONFLICT" else "agree"
                cells.append(ConsensusCell(model_key=model_key, status=status, claim_id=cluster_claim.id))
            else:
                cells.append(ConsensusCell(model_key=model_key, status="absent", claim_id=None))

        text_counts = defaultdict(int)
        for claim in cluster:
            text_counts[claim.claim_text] += 1
        canonical_claim = max(text_counts.items(), key=lambda item: (item[1], len(item[0])))[0]

        matrix.append(
            ConsensusRow(
                canonical_claim=canonical_claim,
                claim_type=cluster[0].claim_type,
                label=label,
                supporting_models=supporting_models,
                cells=cells,
            )
        )

    def _sort_key(row: ConsensusRow) -> tuple[int, int, str]:
        order = {"CONFLICT": 0, "UNIQUE": 1, "AGREEMENT": 2}
        return (order[row.label], -len(row.supporting_models), row.canonical_claim[:32])

    return sorted(matrix, key=_sort_key)
