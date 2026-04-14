"""
Shared Nebius LLM client for Doc2MCP.

All modules that need LLM access import from here to ensure
a single, consistently configured client instance.
"""

import os
from openai import AsyncOpenAI

# ── Client ────────────────────────────────────────────────────────────────────

def get_client() -> AsyncOpenAI:
    """Return an AsyncOpenAI client pointed at the Nebius endpoint."""
    api_key = os.environ.get("NEBIUS_API_KEY", "")
    if not api_key:
        raise ValueError(
            "NEBIUS_API_KEY environment variable is not set. "
            "Add it to your .env file."
        )
    return AsyncOpenAI(
        base_url="https://api.tokenfactory.us-central1.nebius.com/v1/",
        api_key=api_key,
    )


MODEL = "openai/gpt-oss-120b-fast"

# Convenience: True when the key is present (used for graceful fallback)
def llm_available() -> bool:
    return bool(os.environ.get("NEBIUS_API_KEY", "").strip())
