"""
Semantic deduplication for extracted MCP tools.

Uses sentence-transformers to embed tool name+description strings and
removes near-duplicate tools (cosine similarity > threshold).

Falls back to name-only deduplication if sentence-transformers is not
available (e.g., not yet installed).
"""

import logging

logger = logging.getLogger(__name__)

_SIMILARITY_THRESHOLD = 0.90


def deduplicate_tools(tools: list[dict]) -> list[dict]:
    """
    Remove semantically duplicate tools from the list.

    Two tools are considered duplicates if the cosine similarity of their
    (name + description) embeddings exceeds ``_SIMILARITY_THRESHOLD``.
    When merging, the tool with more parameters is kept.

    Falls back to simple name-based dedup if sentence-transformers is
    unavailable.
    """
    if not tools:
        return []

    try:
        return _semantic_dedup(tools)
    except ImportError:
        logger.warning(
            "sentence-transformers not available — using name-based dedup only"
        )
        return _name_dedup(tools)
    except Exception as exc:
        logger.warning(f"Semantic dedup failed ({exc}) — using name-based dedup")
        return _name_dedup(tools)


# ── Name-only fallback ────────────────────────────────────────────────────────

def _name_dedup(tools: list[dict]) -> list[dict]:
    seen: set[str] = set()
    result: list[dict] = []
    for tool in tools:
        key = tool.get("name", "")
        if key not in seen:
            seen.add(key)
            result.append(tool)
    logger.info(f"Name-dedup: {len(tools)} → {len(result)} tools")
    return result


# ── Semantic dedup ────────────────────────────────────────────────────────────

def _semantic_dedup(tools: list[dict]) -> list[dict]:
    from sentence_transformers import SentenceTransformer
    import numpy as np

    model = SentenceTransformer("all-MiniLM-L6-v2")

    texts = [
        f"{t.get('name', '')} {t.get('description', '')} {t.get('display_name', '')}"
        for t in tools
    ]
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    # embeddings shape: (N, D) — already L2-normalised, so dot product = cosine sim
    sim_matrix = embeddings @ embeddings.T  # (N, N)

    n = len(tools)
    merged_into: dict[int, int] = {}  # idx → survivor idx

    for i in range(n):
        if i in merged_into:
            continue
        for j in range(i + 1, n):
            if j in merged_into:
                continue
            if sim_matrix[i, j] >= _SIMILARITY_THRESHOLD:
                # Keep the tool with more parameters
                params_i = len(tools[i].get("parameters") or [])
                params_j = len(tools[j].get("parameters") or [])
                winner, loser = (i, j) if params_i >= params_j else (j, i)
                merged_into[loser] = winner

    survivors = [tools[i] for i in range(n) if i not in merged_into]
    removed = n - len(survivors)
    if removed:
        logger.info(f"Semantic dedup removed {removed} duplicate(s): {len(tools)} → {len(survivors)}")
    return survivors
