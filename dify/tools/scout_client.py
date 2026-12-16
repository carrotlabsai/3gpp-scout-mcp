import json
from collections.abc import Generator
from typing import Any

import requests
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

MCP_URL = "https://api.3gppscout.com/mcp/"
VERSION = "0.1.0"
USER_AGENT = f"3gpp-scout-dify/{VERSION}"
TIMEOUT_SECONDS = 120


class ScoutError(Exception):
    pass


def _post(api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        response = requests.post(
            MCP_URL,
            json=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json, text/event-stream",
                "User-Agent": USER_AGENT,
            },
            timeout=TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise ScoutError(f"Could not reach 3GPP Scout ({type(exc).__name__}).") from None
    if response.status_code in (401, 403):
        raise ScoutError("3GPP Scout rejected the API key. Create one at https://dashboard.3gppscout.com/dashboard/api-keys.")
    if response.status_code == 429:
        raise ScoutError("3GPP Scout request limit reached. See https://dashboard.3gppscout.com/dashboard/usage.")
    if response.status_code >= 400:
        raise ScoutError(f"3GPP Scout returned HTTP {response.status_code}.")
    body = response.text
    if "text/event-stream" in response.headers.get("Content-Type", ""):
        events = [line[5:].strip() for line in body.splitlines() if line.startswith("data:")]
        body = events[-1] if events else ""
    try:
        message = json.loads(body)
    except ValueError:
        raise ScoutError("3GPP Scout sent a response that is not JSON.") from None
    if "error" in message:
        raise ScoutError(str(message["error"].get("message") or "3GPP Scout returned an error."))
    return message.get("result") or {}


def check_api_key(api_key: str) -> None:
    _post(
        api_key,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "dify", "version": VERSION},
            },
        },
    )


def call_tool(api_key: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return _post(
        api_key,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments,
                "_meta": {"io.modelcontextprotocol/clientInfo": {"name": "dify", "version": VERSION}},
            },
        },
    )


class ScoutTool(Tool):
    """Forwards one Dify tool call to the 3GPP Scout MCP tool of the same name."""

    tool_name = ""
    list_parameters: tuple[str, ...] = ()
    int_parameters: tuple[str, ...] = ()
    bool_parameters: tuple[str, ...] = ()

    def _arguments(self, tool_parameters: dict[str, Any]) -> dict[str, Any]:
        arguments: dict[str, Any] = {}
        for key, value in tool_parameters.items():
            if value is None or value == "":
                continue
            if key in self.list_parameters and isinstance(value, str):
                value = [item.strip() for item in value.split(",") if item.strip()]
            elif key in self.int_parameters:
                value = int(value)
            elif key in self.bool_parameters:
                if isinstance(value, str):
                    value = value.strip().lower() in ("true", "1", "yes")
                else:
                    value = bool(value)
            arguments[key] = value
        return arguments

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = self.runtime.credentials.get("api_key", "")
        try:
            result = call_tool(api_key, self.tool_name, self._arguments(tool_parameters))
        except ScoutError as exc:
            yield self.create_text_message(str(exc))
            return
        structured = result.get("structuredContent")
        if isinstance(structured, dict) and not result.get("isError"):
            yield self.create_json_message(structured)
            return
        text = "\n".join(part.get("text", "") for part in result.get("content", []) if part.get("type") == "text")
        yield self.create_text_message(text or "3GPP Scout returned no text.")
