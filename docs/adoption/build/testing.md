---
summary: "Validate MCP servers across unit, protocol, and agent test layers to verify logic, 2026-07-28 compliance, and tool selection."
eyebrow: "Adoption · Build"
icon: test-tube
journey: build
---

# Testing MCP servers

<!-- guide:journey -->

**Who this is for.** This page is for developers building automated test suites for MCP servers. By the end of it, you can structure tests across three layers, verify Model Context Protocol (MCP) specification 2026-07-28 compliance, and debug failures in real agent workflows.

Testing MCP servers differs from testing traditional REST APIs. Beyond verifying that endpoints return expected payloads, you must verify that language models can discover your tools, extract the right parameters, and recover from errors. A tool that works in isolation can still fail if its description is ambiguous or its schema is unclear.

## Three layers of testing {#three-layers-of-testing}

Structure your MCP test suite in three layers, where each layer builds on the one below it.

| Layer | Focus | Speed | What it catches |
| --- | --- | --- | --- |
| 1. Unit tests | Tool logic and business rules | Fast, deterministic | Validation bugs, rule errors, unhandled exceptions |
| 2. Protocol tests | MCP specification compliance | Moderate | Invalid schemas, header mismatches, auth gaps |
| 3. Agent tests | End-to-end language-model behavior | Slowest, highest signal | Wrong tool selection, bad parameter extraction, broken workflows |

Skip unit tests and you spend time debugging agent failures caused by basic logic errors. Skip agent tests and you ship tools that pass protocol checks but fail in real user conversations.

## Unit tests: tool logic {#unit-tests-tool-logic}

Test each tool implementation as a pure function with mocked external dependencies such as databases and downstream APIs.

Cover four areas in unit tests:

- **Input validation.** Enforce required fields, reject invalid values, and handle edge cases.
- **Business logic.** Verify refund limits, permission checks, and data transformations.
- **Output structure.** Confirm results match your schema and include every required field.
- **Error conditions.** Confirm network errors, missing resources, and rate limits return sanitized tool errors.

Unit tests are fast and deterministic. Run them on every commit to catch logic bugs before starting the MCP server.

??? example "Unit test examples"

    ```python
    from unittest import mock
    import pytest


    def test_file_support_request_creates_ticket():
        """Test basic ticket creation flow."""
        result = file_support_request(
            customer_email="test@example.com",
            issue_type="billing",
            description="Charged twice",
        )
        assert result["ticket_id"] is not None
        assert result["assigned_team"] == "Finance"
        assert result["status"] == "open"


    def test_file_support_request_validates_email():
        """Test input validation."""
        with pytest.raises(ValueError, match="Invalid email format"):
            file_support_request(
                customer_email="not-an-email",
                issue_type="billing",
                description="Issue",
            )


    def test_file_support_request_handles_api_timeout():
        """Test error handling."""
        with mock.patch("ticketing_api.create", side_effect=TimeoutError):
            result = file_support_request(
                customer_email="test@example.com",
                issue_type="technical",
                description="Cannot sign in",
            )
            assert result["isError"] is True
            assert "retry" in result["content"][0]["text"].lower()
    ```

## Protocol tests: MCP compliance {#protocol-tests-mcp-compliance}

Test that your MCP server conforms to MCP specification 2026-07-28, including stateless request handling, JSON-RPC formatting, and authentication enforcement.

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes `initialize` and protocol sessions. Servers must implement `server/discover`. Every request carries the `MCP-Protocol-Version` and `Mcp-Method` headers, and `tools/call`, `resources/read`, and `prompts/get` also carry `Mcp-Name`. Every request also includes `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]`. See [What's new](../../whats-new.md).

Cover six areas in protocol tests:

- **Server discovery and versioning.** Confirm `server/discover` returns supported versions and capabilities, and unsupported versions fail with HTTP 400 and error `-32022` (`UnsupportedProtocolVersion`).
- **Required request metadata.** Confirm a request missing `_meta["io.modelcontextprotocol/protocolVersion"]` or `_meta["io.modelcontextprotocol/clientCapabilities"]` fails with HTTP 400 and error `-32602`.
- **Tool discovery.** Confirm `tools/list` returns valid tool definitions with JSON Schema 2020-12 `inputSchema` objects.
- **Tool invocation.** Confirm `tools/call` accepts requests with required `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` headers and returns valid response structures with `resultType`.
- **Error and header validation.** Confirm header-body mismatches return HTTP 400 and error `-32020` (`HeaderMismatch`), and HTTP `GET` and `DELETE` requests return `405 Method Not Allowed`.
- **Authentication.** Confirm requests without a valid token or with the wrong audience (`aud`) claim fail with HTTP 401, and a token without the required scope fails with HTTP 403.

The examples below use hypothetical test-harness helpers (`MCPClient`, `ProtocolError`, `create_test_agent`, and `mock_rate_limiting`). Substitute your official MCP SDK client and HTTP test client when writing real tests.

??? example "Protocol test examples"

    ```python
    import httpx
    import pytest


    def test_tools_list_returns_valid_schemas():
        """Verify tool definitions conform to the MCP specification."""
        response = client.request("tools/list")
        assert "tools" in response

        for tool in response["tools"]:
            assert "name" in tool
            assert "description" in tool
            assert "inputSchema" in tool
            validate_json_schema(tool["inputSchema"])


    def test_tools_call_returns_correct_format():
        """Verify tool invocation returns the expected structure."""
        response = client.call_tool(
            "file_support_request",
            {
                "customer_email": "test@example.com",
                "issue_type": "billing",
                "description": "Issue",
            },
        )

        assert response["resultType"] == "complete"
        assert "content" in response
        assert isinstance(response["content"], list)
        assert all("type" in item for item in response["content"])


    def test_header_mismatch_rejected():
        """Verify mismatched Mcp-Name headers return HTTP 400 and -32020."""
        response = httpx.post(
            server_url,
            headers={
                "Accept": "application/json, text/event-stream",
                "Authorization": f"Bearer {valid_token}",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "other_tool",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "file_support_request",
                    "arguments": {},
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    },
                },
            },
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] == -32020


    def test_unauthorized_request_rejected():
        """Verify authentication is enforced."""
        client_no_auth = MCPClient(server_url, auth_token=None)

        with pytest.raises(ProtocolError, match="401"):
            client_no_auth.call_tool(
                "file_support_request",
                {
                    "customer_email": "test@example.com",
                    "issue_type": "billing",
                    "description": "Issue",
                },
            )
    ```

Useful tools for protocol testing include MCP Inspector for interactive inspection, MCP SDK test utilities for protocol conformance, and standard JSON Schema 2020-12 validators.

## Agent tests: real-world usage {#agent-tests-real-world-usage}

Test with real language-model agents to confirm that your tools work in practice. Agent tests verify four behaviors:

- **Tool selection.** Given a user request, the agent chooses the right tool.
- **Parameter extraction.** The agent extracts valid arguments from user input.
- **Multi-step workflows.** The agent chains tool calls to complete multi-step tasks.
- **Error recovery.** When a tool returns `isError: true`, the agent retries appropriately or informs the user.

??? example "Agent test examples"

    ```python
    def test_agent_files_billing_complaint():
        """Test end-to-end ticket creation from a user request."""
        agent = create_test_agent(tools=["file_support_request"])

        response = agent.process(
            "Customer jane@example.com was charged twice for order #5678"
        )

        calls = [c for c in response.tool_calls if c["name"] == "file_support_request"]
        assert len(calls) == 1
        args = calls[0]["arguments"]
        assert args["customer_email"] == "jane@example.com"
        assert args["issue_type"] == "billing"
        assert "charged twice" in args["description"]


    def test_agent_handles_ambiguous_request():
        """Test how the agent handles unclear user input."""
        agent = create_test_agent(tools=["file_support_request"])

        response = agent.process("I need help")

        assert any(
            keyword in response.text.lower()
            for keyword in ["what", "which", "tell me more"]
        )


    def test_agent_recovers_from_rate_limit():
        """Test that the agent retries after a rate-limit error (first call succeeds, second hits limit, third retries)."""
        agent = create_test_agent(tools=["lookup_order"])

        with mock_rate_limiting(limit=1):
            response = agent.process(
                "Look up order #1234, then order #5678"
            )

        assert response.success
        assert [c["name"] for c in response.tool_calls] == [
            "lookup_order",
            "lookup_order",
            "lookup_order",
        ]
    ```

Include five scenario types in your agent test suite: happy path requests, ambiguous input, multi-step tasks, validation error recovery, and high-priority edge cases.

## Testing strategy {#testing-strategy}

Build test coverage layer by layer:

1. **Run unit tests on every commit** to verify business rules, input validation, and error handling quickly.
2. **Run protocol tests on every commit** to verify `server/discover`, tool schemas, header validation, and authentication rejection.
3. **Run agent tests on pull requests or nightly builds** to catch description ambiguity, parameter extraction errors, and workflow regressions.

When an agent test fails, check unit and protocol tests first. If lower layers pass, inspect tool descriptions, schema clarity, and total tool count.

## Testing checklist

Verify these items before promoting an MCP server to production:

- [ ] Unit tests cover input validation, business guardrails, and sanitized error paths on every commit.
- [ ] Protocol tests verify `server/discover`, `_meta` requirements, `-32020`, `-32022`, HTTP 405 on `GET` and `DELETE`, HTTP 401 on missing or wrong-audience tokens, and HTTP 403 on insufficient scope (MCP-01, MCP-02, MCP-06).
- [ ] Agent tests validate tool selection, parameter extraction, and error recovery on representative prompts.

## Related risks and next steps

Related OWASP MCP Top 10, 2025 edition risks: [[risk:MCP03]] [[risk:MCP05]] [[risk:MCP06]]

- Return to the [Development best practices overview](../development-best-practices.md).
- Continue to the next adoption stage: [Deployment architecture](../deployment-architecture.md).
