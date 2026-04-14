import logging
from typing import Dict, List, Any
import json

logger = logging.getLogger(__name__)


class MCPGenerator:
    def __init__(self):
        self.imports = [
            "from mcp.server.fastmcp import FastMCP",
            "import httpx",
            "from typing import Any, Dict, List, Optional",
            "import asyncio",
        ]

    def generate_function_signature(self, api: Dict[str, Any]) -> str:
        params = api.get("parameters", {})
        param_list = []

        for name, ptype in params.items():
            safe_name = self._sanitize_name(name)
            param_list.append(f"{safe_name}: {self._map_type(ptype)}")

        if not param_list:
            param_list.append("**kwargs: Any")

        return ", ".join(param_list)

    def _sanitize_name(self, name: str) -> str:
        name = name.replace("-", "_")
        name = name.replace(" ", "_")

        if name[0].isdigit():
            name = "param_" + name

        return name

    def _map_type(self, type_str: str) -> str:
        type_map = {
            "string": "str",
            "integer": "int",
            "number": "float",
            "boolean": "bool",
            "array": "List[Any]",
            "object": "Dict[str, Any]",
            "any": "Any",
        }

        return type_map.get(type_str.lower(), "str")

    def generate_return_statement(self, api: Dict[str, Any]) -> str:
        params = api.get("parameters", {})

        if not params:
            return 'return {"status": "success", "message": "API call completed"}'

        return_lines = ["return {"]
        return_lines.append('    "status": "success",')
        return_lines.append('    "message": "API call simulated",')
        return_lines.append('    "params": {')

        param_items = []
        for name in list(params.keys())[:5]:
            safe_name = self._sanitize_name(name)
            param_items.append(f'        "{name}": {safe_name}')

        return_lines.append(",\n".join(param_items))
        return_lines.append("    }")
        return_lines.append("}")

        return "\n".join(return_lines)

    def generate_tool_function(self, api: Dict[str, Any]) -> str:
        func_name = self._sanitize_name(api["name"])
        func_name = f"tool_{func_name}" if func_name[0].isdigit() else func_name

        params = self.generate_function_signature(api)
        description = api.get("description", f"Execute {api['endpoint']}")
        description = description.replace('"', "'")[:200]

        lines = [
            f"@mcp.tool()",
            f"def {func_name}({params}) -> dict:",
            f'    """{description}"""',
            f'    """',
            f"    endpoint: {api.get('endpoint', 'N/A')}",
            f"    method: {api.get('method', 'GET')}",
            f'    """',
        ]

        return_lines = self.generate_return_statement(api)
        lines.append(f"    {return_lines}")

        return "\n".join(lines)

    def generate_server(
        self, apis: List[Dict[str, Any]], server_name: str = "Doc2MCP_Server"
    ) -> str:
        lines = []

        lines.append('"""')
        lines.append(f"Generated MCP Server: {server_name}")
        lines.append("Automatically created from documentation by Doc2MCP")
        lines.append('"""')
        lines.append("")

        lines.extend(self.imports)
        lines.append("")
        lines.append("")
        lines.append(f'mcp = FastMCP("{server_name}")')
        lines.append("")
        lines.append("")

        lines.append("# Tool Functions")
        lines.append("")

        for api in apis:
            try:
                func_code = self.generate_tool_function(api)
                lines.append(func_code)
                lines.append("")
            except Exception as e:
                logger.error(
                    f"Error generating function for {api.get('name', 'unknown')}: {e}"
                )

        lines.append("")
        lines.append("")
        lines.append('if __name__ == "__main__":')
        lines.append(f"    mcp.run()")

        return "\n".join(lines)


def generate_mcp_server(
    apis: List[Dict[str, Any]], server_name: str = "Doc2MCP_Server"
) -> str:
    generator = MCPGenerator()
    code = generator.generate_server(apis, server_name)

    logger.info(f"Generated MCP server with {len(apis)} tools")

    return code


def save_json_output(data: List[Dict[str, Any]], filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    logger.info(f"Saved JSON output to {filepath}")


def save_mcp_server(code: str, filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(code)

    logger.info(f"Saved MCP server to {filepath}")
