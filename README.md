# doc2mcp (DOCMCP)

**doc2mcp** is a “documentation → MCP server” generator. You give it a **documentation URL (or a product / software docs entry point)**, it pulls relevant docs content, then produces an **MCP server** that exposes those docs to **MCP clients**. The goal is to make documentation directly accessible in tooling and IDE agents for **better, more accurate code generation**.

## What it does

- **Input**: a documentation link (or a software name that can be resolved to docs)
- **Process**: fetch/scrape and normalize documentation content
- **Output**: an MCP server that serves the documentation to MCP clients
- **Result**: connect from an MCP client and query the docs while coding

## Why this exists

When an assistant can query the *real* docs for a library/framework/tool, you get:

- more correct API usage and configuration
- fewer hallucinated flags/options
- better upgrade/migration guidance

## Repo contents (multiple experiments)

This repository includes multiple developed/experimental versions created while iterating on the idea using **four different tools**:

- **antigravity**
- **codex**
- **goose**
- **opencode**

Each tool-driven implementation lives in its corresponding version directory in this repo (for example, `goose-version/` contains a docs server implementation, including a documentation scraper at `goose-version/docs_server/doc_scraper.py`).

## How you’ll use it (high level)

1. Provide the documentation entry link (or target software).
2. Generate/build the MCP server from the docs.
3. Run the MCP server locally.
4. Connect with any MCP-compatible client to access documentation during development.

## Status

This is an active playground/iteration repo. The different versions capture different approaches and trade-offs while experimenting with doc ingestion and MCP server generation.
