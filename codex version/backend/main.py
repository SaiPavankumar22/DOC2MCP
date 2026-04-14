from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.utils.logging_config import configure_logging
from backend.utils.models import ProcessRequest, ProcessResponse
from backend.utils.pipeline import run_pipeline
from backend.utils.storage import GENERATED_DIR, get_file_path


configure_logging()

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Doc2MCP", version="1.0.0")
templates = Jinja2Templates(directory=str(FRONTEND_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/process", response_model=ProcessResponse)
async def process_docs(payload: ProcessRequest) -> ProcessResponse:
    try:
        result = await run_pipeline(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=f"Processing failed: {exc}") from exc

    return result


@app.get("/download/{file_type}")
async def download_file(file_type: str) -> FileResponse:
    if file_type not in {"json", "mcp_server"}:
        raise HTTPException(status_code=404, detail="Unsupported file type.")

    file_path = get_file_path(file_type)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Requested file is not available yet.")

    media_type = "application/json" if file_type == "json" else "application/zip"
    return FileResponse(path=file_path, media_type=media_type, filename=file_path.name)


@app.get("/health")
async def healthcheck() -> dict[str, str]:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    return {"status": "ok"}
