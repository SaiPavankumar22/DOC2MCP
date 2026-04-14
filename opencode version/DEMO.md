# Demo Screenshots Guide

This document describes what the Doc2MCP UI looks like at each stage.

## 1. Initial State

When you first open the application, you'll see:

```
┌─────────────────────────────────────────────────┐
│                  Doc2MCP                        │
│  Convert Documentation Websites into MCP Servers│
├─────────────────────────────────────────────────┤
│                                                 │
│  Documentation URL                              │
│  ┌───────────────────────────────────────────┐  │
│  │ https://docs.example.com/api              │  │
│  └───────────────────────────────────────────┘  │
│  Enter the URL of the documentation website... │
│                                                 │
│  Crawl Depth              Max Pages             │
│  ┌─────────────┐          ┌─────────────┐       │
│  │     2       │          │     20      │       │
│  └─────────────┘          └─────────────┘       │
│  How deep to crawl        Maximum pages to...   │
│                                                 │
│           [ Generate MCP Server ]               │
│                                                 │
└─────────────────────────────────────────────────┘
```

## 2. Processing State

After clicking "Generate MCP Server":

```
┌─────────────────────────────────────────────────┐
│                  Doc2MCP                        │
│  Convert Documentation Websites into MCP Servers│
├─────────────────────────────────────────────────┤
│                                                 │
│  Documentation URL                              │
│  ┌───────────────────────────────────────────┐  │
│  │ https://docs.example.com/api              │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│  Crawl Depth              Max Pages             │
│  ┌─────────────┐          ┌─────────────┐       │
│  │     2       │          │     20      │       │
│  └─────────────┘          └─────────────┘       │
│                                                 │
│           [ Generate MCP Server ] (disabled)    │
│                                                 │
│  ● Scraping documentation pages...              │
│  ████████░░░░░░░░░░░░░░░░░░░ 25%                │
│                                                 │
└─────────────────────────────────────────────────┘
```

Progress updates:
- "Scraping documentation pages..." (25%)
- "Parsing content..." (50%)
- "Extracting APIs..." (75%)
- "Generating MCP server..." (90%)

## 3. Completed State

After processing completes:

```
┌─────────────────────────────────────────────────┐
│                  Doc2MCP                        │
│  Convert Documentation Websites into MCP Servers│
├─────────────────────────────────────────────────┤
│                                                 │
│  Documentation URL                              │
│  ┌───────────────────────────────────────────┐  │
│  │ https://docs.example.com/api              │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│           [ Generate MCP Server ]               │
│                                                 │
│  ═══════════════════════════════════════════    │
│                                                 │
│  Results                                        │
│                                                 │
│  ┌─────────────────┐  ┌─────────────────┐      │
│  │       15         │  │       8         │      │
│  │  Pages Scraped   │  │  APIs Extracted │      │
│  └─────────────────┘  └─────────────────┘      │
│                                                 │
│  Download Files                                 │
│  ┌───────────────────────────────────────────┐  │
│  │          Download JSON                    │  │
│  └───────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────┐  │
│  │        Download MCP Server (ZIP)          │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
└─────────────────────────────────────────────────┘
```

## 4. Error State

If something goes wrong:

```
┌─────────────────────────────────────────────────┐
│                  Doc2MCP                        │
├─────────────────────────────────────────────────┤
│                                                 │
│  Documentation URL                              │
│  ┌───────────────────────────────────────────┐  │
│  │ https://invalid-url                       │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│           [ Generate MCP Server ]               │
│                                                 │
│  ┌───────────────────────────────────────────┐  │
│  │ ⚠ Invalid URL. Must start with http://   │  │
│  │   or https://                              │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
└─────────────────────────────────────────────────┘
```

## Color Scheme

- **Primary Gradient**: #667eea → #764ba2 (Purple to Indigo)
- **Background**: Same gradient
- **Cards**: White with shadow
- **Buttons**: Primary gradient
- **Success**: Green (#28a745)
- **Warning**: Yellow (#ffc107)
- **Error**: Red (#dc3545)

## Responsive Design

The interface adapts to different screen sizes:
- Desktop: Full width (max 900px)
- Tablet: Responsive padding
- Mobile: Stacked layout

## Next Steps After Download

1. **Download ZIP** contains:
   - `apis.json` - Structured API data
   - `mcp_server.py` - Complete MCP server code

2. **Run the generated server**:
   ```bash
   pip install fastmcp
   python mcp_server.py
   ```

3. **Customize** the generated code as needed

## Features

✅ Clean, modern UI
✅ Real-time progress tracking
✅ Step-by-step status updates
✅ Responsive design
✅ Error handling with user feedback
✅ Downloadable results in multiple formats
✅ Beautiful gradient color scheme
