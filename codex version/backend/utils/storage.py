from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent.parent
GENERATED_DIR = BASE_DIR / "generated"


def get_file_path(file_type: str) -> Path:
    mapping = {
        "json": GENERATED_DIR / "doc2mcp_output.json",
        "mcp_server": GENERATED_DIR / "doc2mcp_server.zip",
    }
    return mapping[file_type]

