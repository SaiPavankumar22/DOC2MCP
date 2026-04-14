"""
Shared utilities for the generated MCP server.
"""

import asyncio
import httpx
from config import HEADERS, TIMEOUT, MAX_RETRIES


async def call_with_retry(
    method: str,
    url: str,
    *,
    retries: int = MAX_RETRIES,
    **kwargs,
) -> dict:
    """Make an async HTTP call with exponential-backoff retries."""
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                response = await getattr(client, method)(
                    url,
                    headers=HEADERS,
                    **kwargs,
                )
                response.raise_for_status()
                try:
                    data = response.json()
                except Exception:
                    data = response.text
                return {"status": "success", "data": data}
        except httpx.HTTPStatusError as exc:
            last_error = exc
            if exc.response.status_code < 500:
                break  # Don't retry client errors
        except Exception as exc:
            last_error = exc

        if attempt < retries - 1:
            await asyncio.sleep(2 ** attempt)  # exponential backoff

    return {
        "status": "error",
        "message": str(last_error),
        "tip": "Check BASE_URL and API_KEY in config.py",
    }


def format_response(status: str, data=None, message: str = "") -> dict:
    """Standardised response envelope."""
    return {"status": status, "data": data, "message": message}
