"""
File manager utility: ensure output directory exists and provide helpers
for saving JSON and ZIP files.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "output")


def ensure_output_dir() -> str:
    """Create the output directory if it doesn't exist. Returns the path."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return OUTPUT_DIR


def save_json(data: list | dict, filename: str = "extracted_apis.json") -> str:
    """Serialize `data` to JSON in the output directory. Returns file path."""
    ensure_output_dir()
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved JSON: {path}")
    return path


def get_output_path(filename: str) -> str:
    """Return the absolute path for a file in the output directory."""
    return os.path.join(OUTPUT_DIR, filename)
