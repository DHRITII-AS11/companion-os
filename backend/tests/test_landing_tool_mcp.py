"""Regression tests for canonical tool execution and allowlisted MCP clients."""
from types import SimpleNamespace
import pytest

from app.landing.orchestration.tools import (
    ToolDescriptor, ToolRegistry, ToolExecutionPipeline, validate_json_schema,
)
from app.landing.orchestration.mcp import (
    MCPConnectionManager, MCPServerConfig, MCPToolBinding, MCPError,
    MCPStreamableHTTPTransport,
)


INPUT = {
    "type": "object",
    "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 40}},
    "required": ["query"],
    "additionalProperties": False,
}
OUTPUT = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": {"type": "string"}, "maxItems": 5}},
    "required": ["items"],
    "additionalProperties": False,
}


def descriptor(**overrides):
    values = dict(
        tool_id="knowledge.search", version="1.0.0", description="Search approved knowledge",
        input_schema=INPUT, output_schema=OUTPUT,
        permission_requirements=("knowledge.read",), execution_environment="in_process",
        timeout_seconds=10, rate_limit_count=10, rate_limit_window_seconds=60,
        available=True, risk_classification="A0", module_owner="knowledge_hub",
    )
    values.update(overrides)
    return ToolDescriptor(**values)


class Catalogue:
    def __init__(self, rows=None):
        self.rows = rows if rows is not None else [SimpleNamespace(capability_id="knowledge.search", capability_version="1.0.0")]

    def list_available(self, actor_id):
        assert actor_id == "principal-1"
        return self.rows

    def resolve(self, tool_id, version):
        return next((row for row in self.rows
                     if row.capability_id == tool_id and row.capability_version == version), None)


class Metadata:
    def __init__(self, item=None):
        self.item = item or descriptor()

    def describe(self, capability):
        return self.item


class Access:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    def check_permissions(self, **kwargs):
        self.calls.append(kwargs)
        return self.allowed


class Limiter:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    def allow(self, **kwargs):
        self.calls.append(kwargs)
        return self.allowed


class Audit:
    def __init__(self, fail_ensure=False, fail_record=False):
        self.events = []
        self.fail_ensure = fail_ensure
        self.fail_record = fail_record

    def ensure_available(self):
        if self.fail_ensure:
            raise RuntimeError("audit unavailable")

    def record(self, event):
        if self.fail_record:
            raise RuntimeError("audit write failed")
        self.events.append(event)


class CapabilityService:
    def __init__(self, result=None, error=None):
        self.result = result or SimpleNamespace(status="succeeded", result={"items": ["one"]}, effect_digest="sha256:" + "a" * 64)
        self.error = error
        self.calls = []

    def invoke(self, db, invocation):
        self.calls.append(invocation)
        if self.error:
            raise self.error
        return self.result


def pipeline(*, item=None, access=None, limiter=None, audit=None, capability=None):
    registry = ToolRegistry(catalogue=Catalogue(), metadata=Metadata(item))
    access = access or Access()
    limiter = limiter or Limiter()
    audit = audit or Audit()
    capability = capability or CapabilityService()
    return ToolExecutionPipeline(
        registry=registry, access_policy=access, rate_limiter=limiter,
        capability_service=capability, audit=audit,
    ), access, limiter, audit, capability


def execute(target, **overrides):
    args = dict(
        actor_id="principal-1", task_id="task-1", step_id="step-1",
        plan_revision=1, tool_id="knowledge.search", version="1.0.0",
        arguments={"query": "hello"}, target_effect_digest="sha256:" + "b" * 64,
    )
    args.update(overrides)
    return target.execute(object(), **args)


def test_registry_is_actor_filtered_facade_and_validates_metadata():
    registry = ToolRegistry(catalogue=Catalogue(), metadata=Metadata())
    assert registry.resolve("principal-1", "knowledge.search", "1.0.0").module_owner == "knowledge_hub"
    with pytest.raises(PermissionError):
        registry.list_available("")


def test_registry_rejects_invalid_metadata_and_duplicate_identities():
    with pytest.raises(ValueError, match="metadata"):
        ToolRegistry._validate_descriptor(descriptor(execution_environment="shell"))
    class Duplicates(Catalogue):
        def list_available(self, actor_id):
            return [self.rows[0], self.rows[0]]
    with pytest.raises(ValueError, match="duplicate"):
        ToolRegistry(catalogue=Duplicates(), metadata=Metadata()).list_available("principal-1")


def test_schema_validation_rejects_wrong_type_missing_and_extra_fields():
    validate_json_schema({"query": "x"}, INPUT)
    for value in ({}, {"query": 2}, {"query": "x", "unexpected": True}):
        with pytest.raises(ValueError):
            validate_json_schema(value, INPUT)


def test_schema_registration_rejects_unbounded_unsupported_schema():
    with pytest.raises(ValueError):
        ToolRegistry._validate_descriptor(descriptor(input_schema={"type": "object", "$ref": "https://evil"}))


def test_execution_runs_in_policy_order_and_emits_metadata_only_audit():
    target, access, limiter, audit, capability = pipeline()
    result = execute(target)
    assert result["status"] == "succeeded"
    assert access.calls[0]["required_permissions"] == ("knowledge.read",)
    assert limiter.calls[0]["tool_id"] == "knowledge.search"
    assert len(capability.calls) == 1
    assert audit.events[0]["status"] == "succeeded"
    assert "arguments" not in audit.events[0]
    assert "hello" not in str(audit.events[0])


def test_permission_denial_and_rate_limit_prevent_execution():
    target, _, _, _, capability = pipeline(access=Access(False))
    with pytest.raises(PermissionError, match="permission"):
        execute(target)
    assert capability.calls == []
    target, _, _, _, capability = pipeline(limiter=Limiter(False))
    with pytest.raises(PermissionError, match="rate"):
        execute(target)
    assert capability.calls == []


def test_a4_and_unavailable_tools_fail_closed():
    target, _, _, _, capability = pipeline(item=descriptor(risk_classification="A4"))
    with pytest.raises(PermissionError, match="A4"):
        execute(target)
    assert capability.calls == []
    target, _, _, _, capability = pipeline(item=descriptor(available=False))
    with pytest.raises(PermissionError):
        execute(target)
    assert capability.calls == []


def test_audit_must_be_available_before_side_effect():
    target, _, _, _, capability = pipeline(audit=Audit(fail_ensure=True))
    with pytest.raises(RuntimeError, match="audit unavailable"):
        execute(target)
    assert capability.calls == []


def test_execution_errors_are_audited_without_exception_payload():
    target, _, _, audit, capability = pipeline(capability=CapabilityService(error=RuntimeError("secret-token")))
    with pytest.raises(RuntimeError):
        execute(target)
    assert audit.events[0]["status"] == "failed_or_unknown"
    assert "secret-token" not in str(audit.events)


def test_audit_append_failure_after_execution_has_distinct_non_retry_signal():
    from app.landing.orchestration.tools import ToolAuditFailureAfterExecution
    target, _, _, _, capability = pipeline(audit=Audit(fail_record=True))
    with pytest.raises(ToolAuditFailureAfterExecution):
        execute(target)
    assert len(capability.calls) == 1


def test_result_schema_is_checked_after_execution():
    target, _, _, audit, _ = pipeline(capability=CapabilityService(
        result=SimpleNamespace(status="succeeded", result={"wrong": "shape"}, effect_digest=None)
    ))
    with pytest.raises(ValueError, match="required"):
        execute(target)
    assert audit.events[0]["status"] == "failed_or_unknown"


class FakeTransport:
    def __init__(self, **kwargs):
        self.calls = []
        self.closed = False

    def request(self, method, params):
        self.calls.append((method, params))
        if method == "initialize":
            return {"protocolVersion": "2025-03-26", "serverInfo": {"name": "approved-mcp"}, "capabilities": {"tools": {}, "resources": {}, "prompts": {}}}
        if method == "tools/list":
            return {"tools": [
                {"name": "safe_search", "description": "Search", "inputSchema": INPUT},
                {"name": "not_allowlisted", "inputSchema": INPUT},
            ]}
        if method == "resources/list":
            return {"resources": [{"uri": "knowledge://public/a"}, {"uri": "file:///etc/passwd"}]}
        if method == "resources/read":
            return {"contents": [{"text": "public"}]}
        if method == "prompts/list":
            return {"prompts": [{"name": "summary"}, {"name": "system_override"}]}
        if method == "prompts/get":
            return {"messages": [{"role": "user", "content": "summarize"}]}
        if method == "tools/call":
            return {"content": [{"type": "text", "text": "found"}], "isError": False}
        raise AssertionError(method)

    def notify(self, method, params):
        self.calls.append((method, params))

    def close(self):
        self.closed = True


class Auth:
    def bearer_token(self, **kwargs):
        return "opaque-secret"


class ReadPolicy:
    def may_read_resource(self, **kwargs):
        return True

    def may_get_prompt(self, **kwargs):
        return True


def manager():
    made = []
    def factory(**kwargs):
        transport = FakeTransport(**kwargs)
        made.append(transport)
        return transport
    config = MCPServerConfig(
        server_id="knowledge-mcp", endpoint="https://mcp.example.test/mcp",
        allowed_tools=(MCPToolBinding("safe_search", "knowledge.search", "1.0.0"),),
        allowed_resource_prefixes=("knowledge://public/",),
        allowed_prompts=("summary",),
    )
    return MCPConnectionManager(servers=(config,), auth=Auth(), transport_factory=factory), made


def test_mcp_connect_discovers_only_allowlisted_tools_resources_and_prompts():
    client, made = manager()
    status = client.connect(server_id="knowledge-mcp", actor_id="principal-1", actor_kind="principal")
    assert status["status"] == "connected"
    assert [x["name"] for x in client.list_tools(server_id="knowledge-mcp", actor_id="principal-1")] == ["safe_search"]
    assert [x["uri"] for x in client.list_resources(server_id="knowledge-mcp", actor_id="principal-1")] == ["knowledge://public/a"]
    assert [x["name"] for x in client.list_prompts(server_id="knowledge-mcp", actor_id="principal-1")] == ["summary"]
    assert made[0].calls[0][0] == "initialize"
    assert made[0].calls[1][0] == "notifications/initialized"


def test_mcp_guest_unknown_server_and_unconnected_calls_are_denied():
    client, _ = manager()
    with pytest.raises(PermissionError):
        client.connect(server_id="knowledge-mcp", actor_id="guest-1", actor_kind="guest")
    with pytest.raises(PermissionError):
        client.connect(server_id="untrusted", actor_id="principal-1", actor_kind="principal")
    with pytest.raises(MCPError):
        client.list_tools(server_id="knowledge-mcp", actor_id="principal-1")


def test_mcp_resource_and_prompt_reads_require_allowlist_and_policy():
    client, _ = manager()
    client.connect(server_id="knowledge-mcp", actor_id="principal-1", actor_kind="principal")
    assert client.read_resource(
        server_id="knowledge-mcp", actor_id="principal-1",
        uri="knowledge://public/a", policy=ReadPolicy(),
    )["contents"]
    with pytest.raises(PermissionError):
        client.read_resource(
            server_id="knowledge-mcp", actor_id="principal-1",
            uri="file:///etc/passwd", policy=ReadPolicy(),
        )
    assert client.get_prompt(
        server_id="knowledge-mcp", actor_id="principal-1",
        name="summary", arguments={}, policy=ReadPolicy(),
    )["messages"]
    with pytest.raises(PermissionError):
        client.get_prompt(
            server_id="knowledge-mcp", actor_id="principal-1",
            name="system_override", arguments={}, policy=ReadPolicy(),
        )


def test_mcp_tool_invocation_routes_through_canonical_pipeline():
    client, _ = manager()
    client.connect(server_id="knowledge-mcp", actor_id="principal-1", actor_kind="principal")
    class Pipeline:
        def __init__(self):
            self.calls = []
        def execute(self, db, **kwargs):
            self.calls.append(kwargs)
            return {"status": "succeeded", "result": {"items": ["ok"]}}
    pipeline = Pipeline()
    result = client.invoke_tool(
        db=object(), pipeline=pipeline, server_id="knowledge-mcp",
        actor_id="principal-1", task_id="task-1", step_id="step-1",
        plan_revision=1, server_tool_name="safe_search", arguments={"query": "x"},
        target_effect_digest="sha256:" + "c" * 64,
    )
    assert result["status"] == "succeeded"
    assert pipeline.calls[0]["tool_id"] == "knowledge.search"
    assert pipeline.calls[0]["version"] == "1.0.0"
    with pytest.raises(PermissionError):
        client.invoke_tool(
            db=object(), pipeline=pipeline, server_id="knowledge-mcp",
            actor_id="principal-1", task_id="task-1", step_id="step-1",
            plan_revision=1, server_tool_name="not_allowlisted", arguments={"query": "x"},
            target_effect_digest="sha256:" + "c" * 64,
        )


def test_mcp_dispatch_is_restricted_to_exact_canonical_binding():
    client, made = manager()
    client.connect(server_id="knowledge-mcp", actor_id="principal-1", actor_kind="principal")
    result = client.dispatch_from_canonical_executor(
        server_id="knowledge-mcp", actor_id="principal-1",
        canonical_tool_id="knowledge.search", canonical_tool_version="1.0.0",
        server_tool_name="safe_search", arguments={"query": "x"},
    )
    assert result["isError"] is False
    assert made[0].calls[-1][0] == "tools/call"
    with pytest.raises(PermissionError):
        client.dispatch_from_canonical_executor(
            server_id="knowledge-mcp", actor_id="principal-1",
            canonical_tool_id="other.tool", canonical_tool_version="1.0.0",
            server_tool_name="safe_search", arguments={"query": "x"},
        )


def test_mcp_disconnect_closes_transport_and_actor_cleanup_closes_all():
    client, made = manager()
    client.connect(server_id="knowledge-mcp", actor_id="principal-1", actor_kind="principal")
    client.disconnect_actor("principal-1")
    assert made[0].closed is True


def test_mcp_transport_rejects_non_https_and_bad_auth():
    with pytest.raises(ValueError, match="HTTPS"):
        MCPStreamableHTTPTransport(endpoint="http://127.0.0.1:8000/mcp", bearer_token="token")
    with pytest.raises(ValueError, match="credential"):
        MCPStreamableHTTPTransport(endpoint="https://mcp.example.test/mcp", bearer_token="")
