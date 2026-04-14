import re
import logging
from typing import Dict, List, Any
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class APIExtractor:
    def __init__(self):
        self.http_methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]

        self.endpoint_pattern = re.compile(
            r"(?:(?:GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\s+)?"  # Optional HTTP method
            r"(?:\[?\s*)?"  # Optional bracket
            r"(?:https?://[^\s\)]+/)?"  # Optional base URL
            r"(?:api|v\d+|rest)?"  # Optional API prefix
            r"(?:/[\w\-\{\}/:<>]+)+"  # Endpoint path
            r"(?:\??[\w\-=&{}:/\[\]]*)?"  # Optional query params
            r"(?:\s*\]?)?",
            re.IGNORECASE,
        )

        self.function_pattern = re.compile(
            r"(?:def|function|func|async\s+def)\s+(\w+)\s*\([^)]*\)\s*(?:->\s*\w+)?",
            re.IGNORECASE,
        )

        self.json_pattern = re.compile(
            r"```(?:json)?\s*(\{[\s\S]*?\})\s*```|"
            + r"```\s*(\{[\s\S]*?\})\s*```|"
            + r'\{[\s\n]*"[^"]+"\s*:',
            re.MULTILINE,
        )

        self.param_pattern = re.compile(
            r"(?:param|parameter|arg|argument)\s+(?:\{?(\w+)\}?)?\s+(\w+)\s*[:=]\s*(.+)",
            re.IGNORECASE,
        )

        self.response_pattern = re.compile(
            r"(?:response|returns?)\s*(?::|—|-)\s*(\{[\s\S]*?\}|\[[\s\S]*?\])",
            re.IGNORECASE,
        )

    def extract_endpoints(self, text: str) -> List[Dict[str, Any]]:
        endpoints = []
        lines = text.split("\n")

        for i, line in enumerate(lines):
            line = line.strip()

            method = None
            for m in self.http_methods:
                if line.upper().startswith(m):
                    method = m.upper()
                    break

            if method or "/" in line:
                endpoint = self._parse_endpoint_line(line, method, i, lines)
                if endpoint:
                    endpoints.append(endpoint)

        return self._deduplicate_endpoints(endpoints)

    def _parse_endpoint_line(
        self, line: str, method: str, line_idx: int, lines: List[str]
    ) -> Dict[str, Any]:
        clean_line = re.sub(r"\*\*|`|_", "", line)

        path_match = re.search(
            r"(?:api|v\d+|rest)?(/[\w\-\{\}/:<>]+)", clean_line, re.IGNORECASE
        )
        if not path_match:
            path_match = re.search(r"\[?/?[\w\-\{\}/:<>]+", clean_line)

        if not path_match:
            return None

        path = path_match.group(0)
        if not path.startswith("/"):
            path = "/" + path

        if method is None:
            method = "GET"

        description = ""
        if line_idx > 0:
            for j in range(max(0, line_idx - 3), line_idx):
                prev_line = lines[j].strip()
                if (
                    prev_line
                    and not prev_line.startswith("```")
                    and len(prev_line) > 20
                ):
                    description = prev_line
                    break

        if not description and line_idx < len(lines) - 1:
            for j in range(line_idx + 1, min(line_idx + 3, len(lines))):
                next_line = lines[j].strip()
                if (
                    next_line
                    and not next_line.startswith("```")
                    and len(next_line) > 20
                ):
                    description = next_line
                    break

        endpoint = {
            "name": self._generate_name(path, method),
            "endpoint": path,
            "method": method,
            "description": description.strip(".,;:"),
            "parameters": {},
        }

        context = "\n".join(
            lines[max(0, line_idx - 2) : min(len(lines), line_idx + 10)]
        )

        json_matches = self.json_pattern.findall(context)
        if json_matches:
            for match in json_matches:
                if match:
                    try:
                        import json

                        json_str = (
                            match
                            if isinstance(match, str) and match.startswith("{")
                            else match[0]
                            if match
                            else None
                        )
                        if json_str:
                            parsed = json.loads(json_str)
                            if isinstance(parsed, dict):
                                for key, value in parsed.items():
                                    endpoint["parameters"][key] = self._infer_type(
                                        value
                                    )
                    except:
                        pass

        return endpoint

    def _generate_name(self, path: str, method: str) -> str:
        parts = (
            path.strip("/")
            .replace("/", "_")
            .replace("-", "_")
            .replace("{", "")
            .replace("}", "")
        )
        parts = re.sub(r"_+", "_", parts)

        if method and method != "GET":
            parts = f"{method.lower()}_{parts}"

        return parts.strip("_") or "api_endpoint"

    def _infer_type(self, value: Any) -> str:
        if isinstance(value, bool):
            return "boolean"
        elif isinstance(value, int):
            return "integer"
        elif isinstance(value, float):
            return "number"
        elif isinstance(value, list):
            return "array"
        elif isinstance(value, dict):
            return "object"
        else:
            return "string"

    def _deduplicate_endpoints(self, endpoints: List[Dict]) -> List[Dict]:
        seen = set()
        unique = []

        for ep in endpoints:
            key = (ep["method"], ep["endpoint"])
            if key not in seen:
                seen.add(key)
                unique.append(ep)

        return unique

    def extract_functions(self, text: str) -> List[Dict[str, Any]]:
        functions = []

        function_matches = self.function_pattern.finditer(text)

        for match in function_matches:
            func_name = match.group(1)
            func_def = match.group(0)

            params = self._extract_params(func_def)

            description = ""
            start_pos = match.end()
            end_pos = min(start_pos + 200, len(text))
            context = text[start_pos:end_pos]

            desc_match = re.search(r'"""([^"]+)"""', context)
            if desc_match:
                description = desc_match.group(1).strip()

            func = {
                "name": func_name,
                "endpoint": f"function:{func_name}",
                "method": "FUNCTION",
                "description": description,
                "parameters": params,
            }
            functions.append(func)

        return functions

    def _extract_params(self, func_def: str) -> Dict[str, str]:
        params = {}

        param_match = re.search(r"\(([^)]+)\)", func_def)
        if param_match:
            param_str = param_match.group(1)
            param_list = [p.strip() for p in param_str.split(",")]

            for param in param_list:
                if ":" in param:
                    name, ptype = param.split(":", 1)
                    params[name.strip()] = ptype.strip()
                elif param:
                    params[param.strip()] = "any"

        return params

    def extract(self, markdown_text: str) -> List[Dict[str, Any]]:
        endpoints = self.extract_endpoints(markdown_text)
        functions = self.extract_functions(markdown_text)

        all_apis = endpoints + functions

        logger.info(f"Extracted {len(all_apis)} APIs/functions")

        return all_apis


def extract_apis_from_pages(pages: Dict[str, str]) -> List[Dict[str, Any]]:
    extractor = APIExtractor()
    all_apis = []
    seen_names = set()

    for url, markdown in pages.items():
        apis = extractor.extract(markdown)

        for api in apis:
            if api["name"] not in seen_names:
                seen_names.add(api["name"])
                all_apis.append(api)

    logger.info(f"Total unique APIs extracted: {len(all_apis)}")
    return all_apis
