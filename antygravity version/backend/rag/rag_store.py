"""
RAG (Retrieval-Augmented Generation) store for Doc2MCP.

Builds a FAISS index from documentation chunks using sentence-transformers
embeddings. The index is serialised to bytes and embedded into the generated
MCP server as a base64-encoded blob so the delivered ZIP is fully self-contained.

If faiss-cpu or sentence-transformers are not installed the module degrades
gracefully and returns a minimal search_docs tool that does keyword matching.
"""

import base64
import io
import json
import logging
import re

logger = logging.getLogger(__name__)


# ── RAG index builder ─────────────────────────────────────────────────────────

def build_index(pages: list[dict]) -> dict:
    """
    Build a FAISS index from all page chunks.

    Returns:
        {
            "index_b64": "<base64 FAISS bytes or empty string>",
            "chunks":    [{"text": ..., "url": ...}, ...],
            "mode":      "faiss" | "keyword",
        }
    """
    chunks = _collect_chunks(pages)
    if not chunks:
        return {"index_b64": "", "chunks": [], "mode": "keyword"}

    try:
        return _build_faiss(chunks)
    except ImportError:
        logger.warning("faiss-cpu/sentence-transformers not available — keyword mode")
        return {"index_b64": "", "chunks": chunks, "mode": "keyword"}
    except Exception as exc:
        logger.warning(f"FAISS build failed ({exc}) — keyword mode")
        return {"index_b64": "", "chunks": chunks, "mode": "keyword"}


def _collect_chunks(pages: list[dict]) -> list[dict]:
    collected = []
    for page in pages:
        url = page.get("url", "")
        markdown = page.get("markdown", "")
        # Split on headings / blank lines into small pieces
        for para in re.split(r"\n{2,}", markdown):
            para = para.strip()
            if len(para.split()) >= 5:
                collected.append({"text": para, "url": url})
    return collected


def _build_faiss(chunks: list[dict]) -> dict:
    import faiss
    import numpy as np
    from sentence_transformers import SentenceTransformer

    texts = [c["text"] for c in chunks]
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    emb = np.array(embeddings, dtype="float32")

    dim = emb.shape[1]
    index = faiss.IndexFlatIP(dim)  # Inner product == cosine for normalised vecs
    index.add(emb)

    buf = io.BytesIO()
    faiss.write_index(index, faiss.PyCallbackIOWriter(buf.write))
    index_b64 = base64.b64encode(buf.getvalue()).decode()
    logger.info(f"FAISS index built: {len(chunks)} chunks, dim={dim}")
    return {"index_b64": index_b64, "chunks": chunks, "mode": "faiss"}


# ── search_tool descriptor ────────────────────────────────────────────────────

def make_search_tool_descriptor(rag_info: dict) -> dict:
    """
    Return a tool descriptor for the search_docs tool.
    The 'rag_info' is embedded in the tool for code generation.
    """
    return {
        "name": "search_docs",
        "display_name": "Search Documentation",
        "type": "search_tool",
        "description": "Search the documentation for information relevant to a query.",
        "parameters": [
            {"name": "query", "type": "string", "required": True,
             "description": "Natural language search query"},
            {"name": "top_k", "type": "integer", "required": False,
             "description": "Number of results to return (default 5)"},
        ],
        "endpoint": None,
        "method": None,
        "headers": {},
        "request_body": {},
        "response_schema": {},
        "example": 'search_docs("How do I configure authentication?")',
        "content": None,
        "rag_info": rag_info,
        "source_url": "",
    }
