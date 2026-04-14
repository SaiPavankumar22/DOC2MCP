        """
        Configuration for the docs_coderabbit_ai_MCPServer MCP server.
        Edit this file or set environment variables to configure auth.
        """

        import os

        # ── API Configuration ──────────────────────────────────────────────────────
        BASE_URL: str = os.environ.get("BASE_URL", 'https://api.coderabbit.ai')
        API_KEY: str  = os.environ.get("API_KEY", "")

        # ── Headers ───────────────────────────────────────────────────────────────
        HEADERS: dict = {
    "x-coderabbitai-api-key": API_KEY,
    "Content-Type": "application/json",
}

        # ── Timeouts / Retries ────────────────────────────────────────────────────
        TIMEOUT: int   = 30   # seconds
        MAX_RETRIES: int = 3
