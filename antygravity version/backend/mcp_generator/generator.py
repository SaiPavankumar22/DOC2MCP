"""
MCP Generator — multi-file project generator for Doc2MCP.

Produces a fully self-contained, production-ready MCP server project:

    mcp_server/
    ├── server.py          # FastMCP entry point (imports all tools)
    ├── config.py          # BASE_URL, HEADERS, auth config
    ├── utils.py           # retry helper, response formatter
    ├── tools/
    │   ├── __init__.py
    │   ├── http_tools.py  # HTTP endpoint tools
    │   ├── doc_tools.py   # Doc-section / knowledge tools
    │   └── search_tool.py # RAG search_docs tool
    ├── requirements.txt
    ├── .env.example
    └── README.md          # Auto system prompt + usage guide
"""

import json
import logging
import os
import re
import textwrap
import zipfile
from io import BytesIO

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _ident(text: str) -> str:
    """Convert arbitrary text to snake_case Python identifier."""
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s or "tool"


def _py_type(raw: str) -> str:
    return {
        "string": "str", "str": "str",
        "integer": "int", "int": "int", "number": "float",
        "boolean": "bool", "bool": "bool",
        "array": "list", "list": "list",
        "object": "dict", "dict": "dict",
    }.get((raw or "string").lower().strip(), "str")


def _build_sig(parameters: list[dict]) -> tuple[str, str]:
    """Return (signature_str, docstring_args_str)."""
    if not parameters:
        return "", ""
    sig, doc = [], []
    required = [p for p in parameters if p.get("required", False)]
    optional = [p for p in parameters if not p.get("required", False)]
    for p in required + optional:
        name = _ident(p.get("name", "param"))
        py = _py_type(p.get("type", "string"))
        default = "" if p.get("required", False) else " = None"
        sig.append(f"{name}: {py}{default}")
        doc.append(f"        {name} ({py}): {p.get('description', '')}")
    return ", ".join(sig), "\n".join(doc)


def _escape(text: str) -> str:
    """Escape triple-quotes for safe embedding in triple-quoted strings."""
    return (text or "").replace('"""', r'\"\"\"').replace("\\", "\\\\").replace("\\\\\\\\", "\\\\")


def _dedupe_names(tools: list[dict]) -> list[dict]:
    seen: dict[str, int] = {}
    out = []
    for t in tools:
        name = _ident(t.get("name", "tool"))
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        t = dict(t)
        t["name"] = name
        out.append(t)
    return out


# ═══════════════════════════════════════════════════════════════════════════════
# File generators
# ═══════════════════════════════════════════════════════════════════════════════

def _gen_config(base_url: str, auth: dict, api_name: str) -> str:
    auth_type = (auth or {}).get("type", "none")
    auth_header = (auth or {}).get("header", "Authorization")
    auth_scheme = (auth or {}).get("scheme", "Bearer")

    if auth_type == "bearer":
        headers_block = textwrap.dedent(f"""\
            HEADERS: dict = {{
                "{auth_header}": f"{auth_scheme} {{API_KEY}}",
                "Content-Type": "application/json",
            }}""")
    elif auth_type == "api_key":
        headers_block = textwrap.dedent(f"""\
            HEADERS: dict = {{
                "{auth_header}": API_KEY,
                "Content-Type": "application/json",
            }}""")
    else:
        headers_block = textwrap.dedent("""\
            HEADERS: dict = {
                "Content-Type": "application/json",
            }""")

    return textwrap.dedent(f"""\
        \"\"\"
        Configuration for the {api_name} MCP server.
        Edit this file or set environment variables to configure auth.
        \"\"\"

        import os

        # ── API Configuration ──────────────────────────────────────────────────────
        BASE_URL: str = os.environ.get("BASE_URL", {base_url!r})
        API_KEY: str  = os.environ.get("API_KEY", "")

        # ── Headers ───────────────────────────────────────────────────────────────
        {headers_block}

        # ── Timeouts / Retries ────────────────────────────────────────────────────
        TIMEOUT: int   = 30   # seconds
        MAX_RETRIES: int = 3
    """)


def _gen_utils() -> str:
    return textwrap.dedent("""\
        \"\"\"
        Shared utilities for the generated MCP server.
        \"\"\"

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
            \"\"\"Make an async HTTP call with exponential-backoff retries.\"\"\"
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
            \"\"\"Standardised response envelope.\"\"\"
            return {"status": status, "data": data, "message": message}
    """)


def _gen_http_tools(http_tools: list[dict]) -> str:
    if not http_tools:
        return '"""No HTTP endpoint tools were extracted."""\n'

    lines = [
        '"""',
        "HTTP endpoint tools — auto-generated by Doc2MCP.",
        "Each function maps directly to an API endpoint.",
        '"""',
        "",
        "from fastmcp import FastMCP",
        "from config import BASE_URL",
        "from utils import call_with_retry",
        "",
        'mcp = FastMCP("http_tools")',
        "",
    ]

    for tool in http_tools:
        name = tool["name"]
        display = tool.get("display_name", name)
        desc = (tool.get("description") or display).replace('"', "'")[:200]
        method = (tool.get("method") or "GET").lower()
        endpoint = tool.get("endpoint") or "/"
        params = tool.get("parameters") or []
        source = tool.get("source_url", "")

        sig_args, doc_params = _build_sig(params)

        # Build json= body for POST/PUT/PATCH
        param_names = [_ident(p["name"]) for p in params]
        body_dict = (
            "{" + ", ".join(f'"{p["name"]}": {_ident(p["name"])}' for p in params) + "}"
            if params else "{}"
        )

        lines.append("")
        lines.append("@mcp.tool()")
        lines.append(f"async def {name}({sig_args}) -> dict:")
        lines.append(f'    """{desc}')
        if source:
            lines.append(f"    Source: {source}")
        lines.append(f"    Endpoint: {method.upper()} {endpoint}")
        if doc_params:
            lines.append("")
            lines.append("    Args:")
            lines.append(doc_params)
        lines.append('    """')

        url_expr = f'f"{{BASE_URL}}{endpoint}"'
        if method in ("get", "head", "delete"):
            if param_names:
                params_expr = "{" + ", ".join(f'"{p["name"]}": {_ident(p["name"])}' for p in params) + "}"
                lines.append(
                    f"    return await call_with_retry({method!r}, {url_expr}, params={params_expr})"
                )
            else:
                lines.append(f"    return await call_with_retry({method!r}, {url_expr})")
        else:
            lines.append(
                f"    return await call_with_retry({method!r}, {url_expr}, json={body_dict})"
            )

    return "\n".join(lines) + "\n"


def _gen_doc_tools(doc_tools: list[dict]) -> str:
    if not doc_tools:
        return '"""No documentation tools were extracted."""\n'

    lines = [
        '"""',
        "Documentation / knowledge tools — auto-generated by Doc2MCP.",
        "Each function returns the relevant documentation markdown.",
        '"""',
        "",
        "from fastmcp import FastMCP",
        "",
        'mcp = FastMCP("doc_tools")',
        "",
    ]

    for tool in doc_tools:
        name = tool["name"]
        display = tool.get("display_name", name)
        desc = (tool.get("description") or display).replace('"', "'")[:200]
        content = _escape(tool.get("content") or f"# {display}\n\nNo content available.")
        source = tool.get("source_url", "")

        lines.append("")
        lines.append("@mcp.tool()")
        lines.append(f"def {name}() -> str:")
        lines.append(f'    """{desc}')
        if source:
            lines.append(f"    Source: {source}")
        lines.append('    """')
        lines.append(f'    return """{content}"""')

    return "\n".join(lines) + "\n"


def _gen_search_tool(search_tool: dict | None, rag_info: dict) -> str:
    mode = rag_info.get("mode", "keyword")
    chunks = rag_info.get("chunks", [])
    index_b64 = rag_info.get("index_b64", "")

    lines = [
        '"""',
        "RAG search tool — auto-generated by Doc2MCP.",
        '"""',
        "",
        "import json",
        "import re",
        "from fastmcp import FastMCP",
        "",
        'mcp = FastMCP("search_tool")',
        "",
    ]

    # Embed chunks as a JSON literal
    chunks_json = json.dumps(chunks[:200], ensure_ascii=False)  # cap at 200 chunks

    if mode == "faiss" and index_b64:
        lines += [
            "import base64",
            "import io",
            "import numpy as np",
            "",
            f"_CHUNKS = {chunks_json}",
            "",
            f'_INDEX_B64 = r"""{index_b64}"""',
            "",
            "def _load_index():",
            "    import faiss",
            "    from sentence_transformers import SentenceTransformer",
            "    data = base64.b64decode(_INDEX_B64)",
            "    buf = io.BytesIO(data)",
            "    index = faiss.read_index(faiss.PyCallbackIOReader(buf.read))",
            "    model = SentenceTransformer('all-MiniLM-L6-v2')",
            "    return index, model",
            "",
            "_index, _model = None, None",
            "",
            "",
            "@mcp.tool()",
            "def search_docs(query: str, top_k: int = 5) -> dict:",
            '    """Search the documentation for relevant information.',
            "",
            "    Args:",
            "        query (str): Natural language search query",
            "        top_k (int): Number of results to return",
            '    """',
            "    global _index, _model",
            "    if _index is None:",
            "        try:",
            "            _index, _model = _load_index()",
            "        except Exception as e:",
            '            return {"status": "error", "message": str(e)}',
            "    import numpy as np",
            "    emb = _model.encode([query], normalize_embeddings=True)",
            "    D, I = _index.search(np.array(emb, dtype='float32'), top_k)",
            "    results = []",
            "    for score, idx in zip(D[0], I[0]):",
            "        if idx < len(_CHUNKS):",
            "            results.append({",
            '                "text": _CHUNKS[idx]["text"],',
            '                "url": _CHUNKS[idx]["url"],',
            '                "score": float(score),',
            "            })",
            '    return {"status": "success", "results": results}',
        ]
    else:
        # Keyword fallback
        lines += [
            f"_CHUNKS = {chunks_json}",
            "",
            "",
            "@mcp.tool()",
            "def search_docs(query: str, top_k: int = 5) -> dict:",
            '    """Search the documentation for relevant information.',
            "",
            "    Args:",
            "        query (str): Natural language search query",
            "        top_k (int): Number of results to return",
            '    """',
            "    q = query.lower()",
            "    tokens = re.split(r'\\W+', q)",
            "    scored = []",
            "    for chunk in _CHUNKS:",
            "        text_lower = chunk['text'].lower()",
            "        score = sum(text_lower.count(tok) for tok in tokens if tok)",
            "        if score > 0:",
            "            scored.append((score, chunk))",
            "    scored.sort(key=lambda x: -x[0])",
            "    results = [",
            "        {'text': c['text'], 'url': c['url'], 'score': s}",
            "        for s, c in scored[:top_k]",
            "    ]",
            '    return {"status": "success", "results": results}',
        ]

    return "\n".join(lines) + "\n"


def _gen_server(api_name: str, has_http: bool, has_doc: bool) -> str:
    lines = [
        '"""',
        f"MCP Server: {api_name}",
        "Auto-generated by Doc2MCP — production-ready FastMCP server.",
        '"""',
        "",
        "from fastmcp import FastMCP",
    ]
    if has_http:
        lines.append("from tools.http_tools import mcp as http_mcp")
    if has_doc:
        lines.append("from tools.doc_tools import mcp as doc_mcp")
    lines += [
        "from tools.search_tool import mcp as search_mcp",
        "",
        f'mcp = FastMCP("{api_name}")',
        "",
    ]
    if has_http:
        lines.append("mcp.mount(http_mcp)")
    if has_doc:
        lines.append("mcp.mount(doc_mcp)")
    lines += [
        "mcp.mount(search_mcp)",
        "",
        "",
        'if __name__ == "__main__":',
        "    mcp.run()",
        "",
    ]
    return "\n".join(lines)


def _gen_readme(api_name: str, base_url: str, auth: dict, tool_count: int, source_url: str) -> str:
    auth_type = (auth or {}).get("type", "none")
    auth_hint = {
        "bearer": "Set `API_KEY` in `.env` to your Bearer token.",
        "api_key": "Set `API_KEY` in `.env` to your API key.",
        "oauth": "OAuth detected — set `API_KEY` in `.env` to your OAuth access token.",
        "none": "No authentication required.",
    }.get(auth_type, "See config.py for auth setup.")

    system_prompt = (
        f"You are a helpful assistant with access to the {api_name} API.\n"
        f"Use the available tools to answer questions and perform actions.\n"
        f"Prefer http_endpoint tools when the user wants to perform an action.\n"
        f"Use search_docs to find documentation when you need more information.\n"
        f"Always return structured, clear responses."
    )

    return textwrap.dedent(f"""\
        # {api_name} MCP Server

        Auto-generated by [Doc2MCP](https://github.com/your-org/doc2mcp) from:
        {source_url}

        ## Stats
        - **Tools generated:** {tool_count}
        - **Base URL:** `{base_url or "see config.py"}`
        - **Auth:** {auth_type}

        ## Quick Start

        ```bash
        pip install -r requirements.txt
        cp .env.example .env
        # Edit .env with your credentials
        python server.py
        ```

        ## Authentication
        {auth_hint}

        ## System Prompt

        Use this when configuring an LLM agent with this server:

        ```
        {system_prompt}
        ```

        ## Tool Reference

        | Tool | Type | Description |
        |------|------|-------------|
        | `search_docs` | search_tool | Search the documentation semantically |

        *(See `tools/` folder for all generated tools)*

        ## Project Structure

        ```
        mcp_server/
        ├── server.py          # Entry point
        ├── config.py          # BASE_URL, API_KEY, HEADERS
        ├── utils.py           # Retry logic + response formatter
        ├── tools/
        │   ├── http_tools.py  # HTTP endpoint tools
        │   ├── doc_tools.py   # Documentation knowledge tools
        │   └── search_tool.py # Semantic search over docs
        ├── requirements.txt
        └── .env.example
        ```
    """)


def _gen_requirements() -> str:
    return textwrap.dedent("""\
        fastmcp>=2.0.0
        httpx>=0.27.0
        sentence-transformers>=2.7.0
        faiss-cpu>=1.8.0
        numpy>=1.26.0
        python-dotenv>=1.0.0
    """)


def _gen_env_example(auth: dict) -> str:
    auth_type = (auth or {}).get("type", "none")
    comment = {
        "bearer": "# Bearer token for Authorization: Bearer <token>",
        "api_key": "# API key for header authentication",
        "oauth": "# OAuth access token",
        "none": "# No auth needed — leave blank",
    }.get(auth_type, "# API credentials")
    return f"{comment}\nAPI_KEY=your_key_here\nBASE_URL=\n"


# ═══════════════════════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════════════════════

def generate_mcp_code(
    apis: list[dict],
    server_name: str = "DocMCPServer",
    base_url: str = "",
    auth: dict | None = None,
    rag_info: dict | None = None,
) -> dict[str, str]:
    """
    Generate a multi-file MCP project from tool descriptors.

    Returns:
        Dict mapping relative file path → file content string.
        e.g. {"server.py": ..., "config.py": ..., "tools/http_tools.py": ...}
    """
    auth = auth or {"type": "none"}
    rag_info = rag_info or {"mode": "keyword", "chunks": [], "index_b64": ""}

    safe_name = re.sub(r"[^a-zA-Z0-9_\- ]", "", server_name).strip()
    api_name = safe_name

    # Separate and dedup tools by type
    tools = _dedupe_names(apis)
    http_tools  = [t for t in tools if t.get("type") == "http_endpoint"]
    doc_tools   = [t for t in tools if t.get("type") in ("doc_tool", "doc_section")]
    search_tool_desc = next((t for t in tools if t.get("type") == "search_tool"), None)

    total = len(http_tools) + len(doc_tools) + 1  # +1 for search_docs

    source_url = tools[0].get("source_url", "") if tools else ""

    files: dict[str, str] = {
        "server.py":           _gen_server(api_name, bool(http_tools), bool(doc_tools)),
        "config.py":           _gen_config(base_url, auth, api_name),
        "utils.py":            _gen_utils(),
        "tools/__init__.py":   "# Auto-generated\n",
        "tools/http_tools.py": _gen_http_tools(http_tools),
        "tools/doc_tools.py":  _gen_doc_tools(doc_tools),
        "tools/search_tool.py": _gen_search_tool(search_tool_desc, rag_info),
        "requirements.txt":    _gen_requirements(),
        ".env.example":        _gen_env_example(auth),
        "README.md":           _gen_readme(api_name, base_url, auth, total, source_url),
    }

    logger.info(
        f"Generated project: {len(http_tools)} HTTP tools, "
        f"{len(doc_tools)} doc tools, RAG mode={rag_info.get('mode')}"
    )
    return files


def bundle_zip(
    files: dict[str, str],
    apis: list[dict],
    output_dir: str,
) -> str:
    """
    Write all project files under output_dir/mcp_server/ and create a ZIP.

    Also writes extracted_apis.json alongside (not in sub-folder).

    Returns absolute path to the ZIP.
    """
    os.makedirs(output_dir, exist_ok=True)

    # Write individual files to disk for inspection
    server_dir = os.path.join(output_dir, "mcp_server")
    for rel_path, content in files.items():
        full_path = os.path.join(server_dir, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

    # Also write flat server.py at output root (backwards compat)
    flat_server = os.path.join(output_dir, "mcp_server.py")
    with open(flat_server, "w", encoding="utf-8") as f:
        f.write(files.get("server.py", ""))

    # Write extracted_apis.json
    json_path = os.path.join(output_dir, "extracted_apis.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(apis, f, indent=2, ensure_ascii=False)

    # Create ZIP
    zip_path = os.path.join(output_dir, "mcp_server.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel_path, content in files.items():
            zf.writestr(f"mcp_server/{rel_path}", content)
        zf.writestr("extracted_apis.json", json.dumps(apis, indent=2, ensure_ascii=False))

    logger.info(f"Bundle ZIP written: {zip_path} ({len(files)} files)")
    return zip_path
