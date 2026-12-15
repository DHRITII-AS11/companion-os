"""Allowlisted MCP client support for WS-03.

MCP servers are server-side configured dependencies. Discovery is read-only;
tool invocation is routed through the canonical ToolExecutionPipeline and its
existing registry/policy/approval/executor. No guest access or arbitrary server
URL, command, process, or tool selection is accepted from a request.
"""
from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
import copy
from typing import Any, Protocol
from urllib.parse import urlparse
import json
import re
import uuid

from app.landing.orchestration.tools import (
    ToolExecutionPipeline, ToolDescriptor, validate_json_schema,
)

MCP_PROTOCOL_VERSION = "2025-03-26"
MAX_DISCOVERY_ITEMS = 100
MAX_MCP_PAYLOAD_CHARS = 32_000
_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,99}$")


class MCPError(RuntimeError):
    pass


class MCPTransport(Protocol):
    def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]: ...
    def notify(self, method: str, params: dict[str, Any]) -> None: ...
    def close(self) -> None: ...


class MCPAuthProvider(Protocol):
    def bearer_token(self, *, server_id: str, actor_id: str, scope: str) -> str: ...


class MCPReadPolicy(Protocol):
    def may_read_resource(self, *, actor_id: str, server_id: str, uri: str) -> bool: ...
    def may_get_prompt(self, *, actor_id: str, server_id: str, prompt_name: str) -> bool: ...


class MCPToolPipeline(Protocol):
    def execute(self, db: Any, **kwargs: Any) -> dict[str, Any]: ...


@dataclass(frozen=True)
class MCPToolBinding:
    server_tool_name: str
    canonical_tool_id: str
    canonical_tool_version: str


@dataclass(frozen=True)
class MCPServerConfig:
    server_id: str
    endpoint: str
    allowed_tools: tuple[MCPToolBinding, ...]
    allowed_resource_prefixes: tuple[str, ...] = ()
    allowed_prompts: tuple[str, ...] = ()
    auth_scope: str = "mcp.invoke"
    timeout_seconds: int = 20
    enabled: bool = True
    # This flag is deliberately non-configurable from client input.
    guest_access: bool = False


@dataclass
class _Connection:
    transport: MCPTransport
    server_info: dict[str, Any]
    capabilities: dict[str, Any]
    tools: dict[str, dict[str, Any]]


class MCPStreamableHTTPTransport:
    """Minimal MCP Streamable HTTP JSON-RPC transport (TLS, session and errors).

    The endpoint must come from trusted server configuration. HTTP is not
    accepted. SSE response bodies are decoded as JSON-RPC data events.
    """
    def __init__(self, *, endpoint: str, bearer_token: str,
                 timeout_seconds: int = 20, client: Any | None = None):
        parsed = urlparse(endpoint)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username
                or parsed.password or parsed.fragment or parsed.query):
            raise ValueError("MCP endpoint must be a configured HTTPS URL without userinfo/query/fragment")
        if not isinstance(bearer_token, str) or not bearer_token or len(bearer_token) > 8192:
            raise ValueError("MCP bearer credential is invalid")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= 120:
            raise ValueError("MCP transport timeout is invalid")
        if client is None:
            import httpx
            client = httpx.Client(timeout=timeout_seconds, follow_redirects=False, verify=True)
        self._client = client
        self._endpoint = endpoint
        self._token = bearer_token
        self._timeout = timeout_seconds
        self._session_id: str | None = None
        self._request_id = 0
        self._closed = False
        self._lock = RLock()

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
        }
        if self._session_id:
            headers["MCP-Session-Id"] = self._session_id
        return headers

    def _decode_response(self, response: Any, expected_id: int) -> dict[str, Any]:
        if response.status_code == 202:
            raise MCPError("MCP server returned an empty accepted response to a request")
        if response.status_code in {401, 403}:
            raise MCPError("MCP server authentication or authorization failed")
        if response.status_code == 404 and self._session_id:
            raise MCPError("MCP server session expired")
        if response.status_code < 200 or response.status_code >= 300:
            raise MCPError(f"MCP server returned HTTP {response.status_code}")
        session_id = response.headers.get("MCP-Session-Id")
        if session_id:
            if len(session_id) > 200 or any(ord(c) < 33 for c in session_id):
                raise MCPError("MCP server returned an invalid session identifier")
            self._session_id = session_id
        raw = response.text
        if len(raw) > MAX_MCP_PAYLOAD_CHARS:
            raise MCPError("MCP response exceeded size limit")
        messages: list[Any] = []
        try:
            messages.append(json.loads(raw))
        except (TypeError, ValueError):
            for line in raw.splitlines():
                if line.startswith("data:"):
                    data = line[5:].strip()
                    if data:
                        try:
                            messages.append(json.loads(data))
                        except ValueError:
                            continue
        for message in messages:
            if not isinstance(message, dict) or message.get("id") != expected_id:
                continue
            if "error" in message:
                error = message["error"]
                code = error.get("code") if isinstance(error, dict) else None
                raise MCPError(f"MCP JSON-RPC request failed (code={code})")
            result = message.get("result")
            if not isinstance(result, dict):
                raise MCPError("MCP server returned an invalid JSON-RPC result")
            return result
        raise MCPError("MCP response did not contain the matching JSON-RPC response")

    def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if self._closed:
                raise MCPError("MCP connection is closed")
            self._request_id += 1
            request_id = self._request_id
            body = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
            response = self._client.post(
                self._endpoint, headers=self._headers(), json=body, timeout=self._timeout,
            )
            return self._decode_response(response, request_id)

    def notify(self, method: str, params: dict[str, Any]) -> None:
        with self._lock:
            if self._closed:
                raise MCPError("MCP connection is closed")
            body = {"jsonrpc": "2.0", "method": method, "params": params}
            response = self._client.post(
                self._endpoint, headers=self._headers(), json=body, timeout=self._timeout,
            )
            if response.status_code not in {200, 202, 204}:
                raise MCPError(f"MCP notification failed (HTTP {response.status_code})")

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            try:
                if self._session_id:
                    try:
                        self._client.delete(
                            self._endpoint, headers=self._headers(), timeout=self._timeout,
                        )
                    except Exception:
                        # Session cleanup is best effort; credentials are still cleared.
                        pass
                self._client.close()
            finally:
                self._token = ""


class MCPConnectionManager:
    """Owns allowlisted client connections and bounded MCP discovery."""
    def __init__(self, *, servers: tuple[MCPServerConfig, ...],
                 auth: MCPAuthProvider, transport_factory: Any):
        if not isinstance(servers, tuple) or len(servers) > 30:
            raise ValueError("MCP server configuration is invalid")
        self._servers: dict[str, MCPServerConfig] = {}
        for server in servers:
            if (not isinstance(server, MCPServerConfig) or not _ID.fullmatch(server.server_id)
                    or server.server_id in self._servers
                    or not isinstance(server.endpoint, str)
                    or not isinstance(server.allowed_tools, tuple)
                    or len(server.allowed_tools) > MAX_DISCOVERY_ITEMS
                    or not isinstance(server.allowed_resource_prefixes, tuple)
                    or len(server.allowed_resource_prefixes) > MAX_DISCOVERY_ITEMS
                    or any(not isinstance(x, str) or not x or len(x) > 500 for x in server.allowed_resource_prefixes)
                    or not isinstance(server.allowed_prompts, tuple)
                    or len(server.allowed_prompts) > MAX_DISCOVERY_ITEMS
                    or any(not isinstance(x, str) or not _ID.fullmatch(x) for x in server.allowed_prompts)
                    or not isinstance(server.enabled, bool)
                    or not isinstance(server.auth_scope, str) or not server.auth_scope
                    or server.guest_access is not False
                    or isinstance(server.timeout_seconds, bool)
                    or not isinstance(server.timeout_seconds, int)
                    or not 1 <= server.timeout_seconds <= 120):
                raise ValueError("MCP server allowlist entry is invalid")
            parsed = urlparse(server.endpoint)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                    or parsed.query or parsed.fragment):
                raise ValueError("MCP server endpoints must be trusted HTTPS URLs")
            if any(not isinstance(binding, MCPToolBinding) for binding in server.allowed_tools):
                raise ValueError("MCP tool bindings are invalid")
            tool_names = [binding.server_tool_name for binding in server.allowed_tools]
            if (len(set(tool_names)) != len(tool_names)
                    or any(not _ID.fullmatch(binding.server_tool_name)
                           or not _ID.fullmatch(binding.canonical_tool_id)
                           or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", binding.canonical_tool_version)
                           for binding in server.allowed_tools)):
                raise ValueError("MCP tool bindings are invalid or duplicated")
            self._servers[server.server_id] = server
        self._auth = auth
        self._transport_factory = transport_factory
        self._connections: dict[tuple[str, str], _Connection] = {}
        self._lock = RLock()

    def connect(self, *, server_id: str, actor_id: str, actor_kind: str = "principal") -> dict[str, Any]:
        if actor_kind != "principal" or not isinstance(actor_id, str) or not actor_id:
            raise PermissionError("MCP is unavailable to guest or untrusted actors")
        config = self._servers.get(server_id)
        if config is None or not config.enabled:
            raise PermissionError("MCP server is not allowlisted or enabled")
        key = (actor_id, server_id)
        with self._lock:
            existing = self._connections.get(key)
            if existing:
                return {"server_id": server_id, "status": "connected",
                        "server_info": existing.server_info}
            token = self._auth.bearer_token(
                server_id=server_id, actor_id=actor_id, scope=config.auth_scope,
            )
            transport = self._transport_factory(
                endpoint=config.endpoint, bearer_token=token,
                timeout_seconds=config.timeout_seconds,
            )
            try:
                initialized = transport.request("initialize", {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": "companion-os", "version": "1.0.0"},
                })
                if initialized.get("protocolVersion") != MCP_PROTOCOL_VERSION:
                    raise MCPError("MCP server negotiated an unsupported protocol version")
                server_info = initialized.get("serverInfo", {})
                capabilities = initialized.get("capabilities", {})
                if not isinstance(server_info, dict) or not isinstance(capabilities, dict):
                    raise MCPError("MCP initialization response is invalid")
                transport.notify("notifications/initialized", {})
                tool_response = transport.request("tools/list", {}) if "tools" in capabilities else {"tools": []}
                _bounded_payload(tool_response)
                tools = tool_response.get("tools", [])
                if not isinstance(tools, list) or len(tools) > MAX_DISCOVERY_ITEMS:
                    raise MCPError("MCP tool discovery response is invalid or oversized")
                discovered: dict[str, dict[str, Any]] = {}
                allowed_names = {item.server_tool_name for item in config.allowed_tools}
                for tool in tools:
                    if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
                        raise MCPError("MCP server returned an invalid tool descriptor")
                    name = tool["name"]
                    if name in allowed_names:
                        if name in discovered:
                            raise MCPError("MCP server returned a duplicate tool name")
                        schema = tool.get("inputSchema", {"type": "object", "properties": {}})
                        if not isinstance(schema, dict):
                            raise MCPError("MCP tool input schema is invalid")
                        # MCP schema may contain richer JSON Schema. Only the safe subset is accepted.
                        from app.landing.orchestration.tools import _validate_schema_definition
                        _validate_schema_definition(schema)
                        discovered[name] = {
                            "name": name,
                            "description": str(tool.get("description", ""))[:1000],
                            "input_schema": schema,
                        }
                connection = _Connection(transport, server_info, capabilities, discovered)
                self._connections[key] = connection
                return {"server_id": server_id, "status": "connected",
                        "server_info": server_info, "tool_count": len(discovered)}
            except Exception:
                transport.close()
                raise

    def list_tools(self, *, server_id: str, actor_id: str) -> list[dict[str, Any]]:
        connection = self._get(server_id, actor_id)
        return copy.deepcopy(list(connection.tools.values()))

    def list_resources(self, *, server_id: str, actor_id: str) -> list[dict[str, Any]]:
        connection = self._get(server_id, actor_id)
        if "resources" not in connection.capabilities:
            return []
        result = connection.transport.request("resources/list", {})
        _bounded_payload(result)
        items = result.get("resources", [])
        if not isinstance(items, list) or len(items) > MAX_DISCOVERY_ITEMS:
            raise MCPError("MCP resource discovery response is invalid or oversized")
        config = self._servers[server_id]
        prefixes = config.allowed_resource_prefixes
        return [item for item in items if isinstance(item, dict)
                and isinstance(item.get("uri"), str)
                and any(item["uri"].startswith(prefix) for prefix in prefixes)]

    def read_resource(self, *, server_id: str, actor_id: str, uri: str,
                      policy: MCPReadPolicy) -> dict[str, Any]:
        connection = self._get(server_id, actor_id)
        config = self._servers[server_id]
        if (not isinstance(uri, str) or not any(uri.startswith(prefix)
                for prefix in config.allowed_resource_prefixes)
                or policy.may_read_resource(actor_id=actor_id, server_id=server_id, uri=uri) is not True):
            raise PermissionError("MCP resource access denied")
        result = connection.transport.request("resources/read", {"uri": uri})
        _bounded_payload(result)
        return result

    def list_prompts(self, *, server_id: str, actor_id: str) -> list[dict[str, Any]]:
        connection = self._get(server_id, actor_id)
        if "prompts" not in connection.capabilities:
            return []
        result = connection.transport.request("prompts/list", {})
        _bounded_payload(result)
        items = result.get("prompts", [])
        if not isinstance(items, list) or len(items) > MAX_DISCOVERY_ITEMS:
            raise MCPError("MCP prompt discovery response is invalid or oversized")
        allowed = set(self._servers[server_id].allowed_prompts)
        return [item for item in items if isinstance(item, dict)
                and isinstance(item.get("name"), str) and item["name"] in allowed]

    def get_prompt(self, *, server_id: str, actor_id: str, name: str,
                   arguments: dict[str, Any], policy: MCPReadPolicy) -> dict[str, Any]:
        connection = self._get(server_id, actor_id)
        if (name not in self._servers[server_id].allowed_prompts
                or policy.may_get_prompt(actor_id=actor_id, server_id=server_id, prompt_name=name) is not True
                or not isinstance(arguments, dict) or len(arguments) > 30):
            raise PermissionError("MCP prompt access denied")
        _bounded_payload(arguments)
        result = connection.transport.request("prompts/get", {"name": name, "arguments": arguments})
        _bounded_payload(result)
        return result

    def invoke_tool(self, *, db: Any, pipeline: MCPToolPipeline, server_id: str,
                    actor_id: str, task_id: str, step_id: str, plan_revision: int,
                    server_tool_name: str, arguments: dict[str, Any],
                    target_effect_digest: str) -> dict[str, Any]:
        connection = self._get(server_id, actor_id)
        config = self._servers[server_id]
        if server_tool_name not in connection.tools:
            raise PermissionError("MCP tool is not discovered or allowlisted")
        binding = next((item for item in config.allowed_tools
                        if item.server_tool_name == server_tool_name), None)
        if binding is None:
            raise PermissionError("MCP tool has no canonical capability binding")
        validate_json_schema(arguments, connection.tools[server_tool_name]["input_schema"])
        # All execution controls remain in the canonical registry/policy/approval/audit pipeline.
        return pipeline.execute(
            db, actor_id=actor_id, task_id=task_id, step_id=step_id,
            plan_revision=plan_revision, tool_id=binding.canonical_tool_id,
            version=binding.canonical_tool_version, arguments=arguments,
            target_effect_digest=target_effect_digest,
        )

    def dispatch_from_canonical_executor(self, *, server_id: str, actor_id: str,
                                         canonical_tool_id: str, canonical_tool_version: str,
                                         server_tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Dispatch only after the canonical pipeline has authorized this invocation.

        This is an internal executor hook, not an API. The caller must be the
        canonical capability executor reached after policy and approval checks.
        """
        connection = self._get(server_id, actor_id)
        config = self._servers[server_id]
        binding = next((item for item in config.allowed_tools
                        if item.server_tool_name == server_tool_name
                        and item.canonical_tool_id == canonical_tool_id
                        and item.canonical_tool_version == canonical_tool_version), None)
        discovered = connection.tools.get(server_tool_name)
        if binding is None or discovered is None:
            raise PermissionError("MCP tool has no matching canonical binding")
        validate_json_schema(arguments, discovered["input_schema"])
        result = connection.transport.request("tools/call", {
            "name": server_tool_name, "arguments": arguments,
        })
        _bounded_payload(result)
        if result.get("isError") is True:
            raise MCPError("MCP server reported a tool execution error")
        return result

    def disconnect(self, *, server_id: str, actor_id: str) -> None:
        with self._lock:
            connection = self._connections.pop((actor_id, server_id), None)
        if connection:
            connection.transport.close()

    def disconnect_actor(self, actor_id: str) -> None:
        with self._lock:
            keys = [key for key in self._connections if key[0] == actor_id]
            connections = [self._connections.pop(key) for key in keys]
        for connection in connections:
            connection.transport.close()

    def _get(self, server_id: str, actor_id: str) -> _Connection:
        if not isinstance(actor_id, str) or not actor_id:
            raise PermissionError("A trusted principal is required")
        with self._lock:
            connection = self._connections.get((actor_id, server_id))
        if connection is None:
            raise MCPError("MCP server connection is not established")
        return connection


def _bounded_payload(value: Any) -> None:
    try:
        encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise MCPError("MCP payload is not valid JSON") from exc
    if len(encoded) > MAX_MCP_PAYLOAD_CHARS:
        raise MCPError("MCP payload exceeds size limit")
