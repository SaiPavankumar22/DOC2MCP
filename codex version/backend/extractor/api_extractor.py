import json
import re
from collections import OrderedDict


HTTP_PATTERN = re.compile(r"\b(GET|POST|PUT|DELETE|PATCH)\s+(/[\w\-./{}:]+)", re.IGNORECASE)
FUNCTION_PATTERN = re.compile(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(([^)]*)\)")
PARAM_PATTERN = re.compile(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*([a-zA-Z_][\w\[\]]*)")
JSON_BLOCK_PATTERN = re.compile(r"```(?:json|javascript|js)?\s*(\{.*?\}|\[.*?\])\s*```", re.DOTALL)


def extract_apis(chunks: list[str]) -> list[dict]:
    collected: OrderedDict[str, dict] = OrderedDict()

    for chunk in chunks:
        endpoints = list(HTTP_PATTERN.finditer(chunk))
        functions = list(FUNCTION_PATTERN.finditer(chunk))
        examples = JSON_BLOCK_PATTERN.findall(chunk)

        for match in endpoints:
            method = match.group(1).upper()
            endpoint = match.group(2)
            name = _endpoint_to_name(method, endpoint)
            record = collected.setdefault(
                f"{method}:{endpoint}",
                {
                    "name": name,
                    "endpoint": endpoint,
                    "method": method,
                    "description": _extract_description(chunk, match.start()),
                    "parameters": {},
                    "example": _best_example(examples),
                    "source_type": "http",
                },
            )
            record["parameters"].update(_extract_parameters(chunk, endpoint))

        for match in functions:
            func_name = match.group(1)
            signature = match.group(2)
            if func_name.lower() in {"if", "for", "while", "return"}:
                continue
            key = f"function:{func_name}"
            record = collected.setdefault(
                key,
                {
                    "name": func_name,
                    "endpoint": None,
                    "method": None,
                    "description": _extract_description(chunk, match.start()),
                    "parameters": {},
                    "example": _best_example(examples),
                    "source_type": "function",
                },
            )
            record["parameters"].update(_parse_signature(signature))

    return list(collected.values())


def _endpoint_to_name(method: str, endpoint: str) -> str:
    path_parts = [part.strip("{}").replace("-", "_") for part in endpoint.split("/") if part]
    return "_".join([method.lower(), *path_parts]) or method.lower()


def _extract_description(text: str, position: int) -> str:
    window = text[max(0, position - 220): position + 220]
    lines = [line.strip("# -*` ") for line in window.splitlines() if line.strip()]
    for line in lines:
        if len(line.split()) >= 4 and not HTTP_PATTERN.search(line):
            return line[:280]
    return "Auto-extracted from documentation."


def _extract_parameters(text: str, endpoint: str) -> dict[str, str]:
    parameters: dict[str, str] = {}
    for path_param in re.findall(r"{(.*?)}", endpoint):
        parameters[path_param] = "string"

    for name, value_type in PARAM_PATTERN.findall(text):
        parameters.setdefault(name, value_type)

    return parameters


def _parse_signature(signature: str) -> dict[str, str]:
    parameters: dict[str, str] = {}
    for part in [item.strip() for item in signature.split(",") if item.strip()]:
        if ":" in part:
            name, value_type = [token.strip() for token in part.split(":", 1)]
            parameters[name] = value_type or "string"
        else:
            parameters[part] = "string"
    return parameters


def _best_example(examples: list[str]) -> str | None:
    for example in examples:
        try:
            parsed = json.loads(example)
            return json.dumps(parsed, indent=2)
        except json.JSONDecodeError:
            continue
    return examples[0].strip() if examples else None
