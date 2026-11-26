---
summary: "Apply these six baseline controls before you expose a Model Context Protocol (MCP) server on Microsoft Azure."
eyebrow: "Start here"
icon: clipboard-check-outline
---

# Minimum safe baseline

Apply these defaults before you expose write, delete, or execution tools on a Model Context Protocol (MCP) server. Print this page to use it as a pre-release review checklist.

## 1. Start read-only

- [ ] Prove the server design with retrieval and reporting tools before you add write, delete, or command-execution tools.
- [ ] Separate read-only tools from mutating tools so you can assign distinct permissions and policies to each. See [[risk:MCP02]] and [[risk:MCP05]].
- [ ] Pass structured arguments instead of shell strings when a tool calls an external command or subprocess.

## 2. Enforce identity and least privilege

- [ ] Authenticate callers with [[svc:entra-id]] and use [[svc:managed-identities]] for downstream Azure access instead of shared secrets or long-lived keys.
- [ ] Validate the token audience (`aud`) claim per RFC 8707 in both [[svc:apim]] and your MCP server code.
- [ ] Store any required third-party credentials in [[svc:key-vault]] with role-based access control and never pass raw caller tokens to downstream services.
- [ ] Keep secrets out of form-mode elicitation payloads and tool arguments. See [[risk:MCP01]] and [[risk:MCP07]].

## 3. Treat tool metadata and outputs as untrusted

- [ ] Treat tool descriptions, schemas, retrieved resources, and tool outputs as untrusted data that must not override the user's goal.
- [ ] Pin canonicalized tool definitions and alert on unexpected changes between releases, because deterministic `tools/list` ordering in MCP specification 2026-07-28 is only a `SHOULD`.
- [ ] Treat server tool annotations as untrusted unless they come from a trusted server.
- [ ] Enable document attack detection in [[svc:prompt-shields]] to inspect untrusted tool outputs and retrieved documents. See [[risk:MCP03]] and [[risk:MCP06]].

## 4. Restrict servers, network paths, and egress

- [ ] Register approved MCP servers in [[svc:api-center]] and maintain an internal allowlist of approved server versions.
- [ ] Run MCP servers inside a [[svc:virtual-network]] with [[svc:private-link]] access to databases, storage, and internal APIs.
- [ ] Restrict outbound network traffic with [[svc:azure-firewall]] to known, allowlisted destinations.
- [ ] Bind each application state handle to the authenticated caller using a key pattern such as `{tenantId}:{userId}:{handleId}`. Never treat possession of a handle as authentication. See [[risk:MCP04]], [[risk:MCP09]], and [[risk:MCP10]].

## 5. Require approval for high-impact actions

- [ ] Route destructive, privileged, or externally visible tool calls through gateway policy checks and explicit human approval.
- [ ] Use Multi Round-Trip Requests (MRTR) when a server must pause a tool call for user confirmation under MCP specification 2026-07-28. See [[risk:MCP02]] and [[risk:MCP06]].

## 6. Log the full decision path

- [ ] Log authentication decisions, tool invocations, resource reads, approval outcomes, and denied requests to [[svc:app-insights]] and [[svc:log-analytics]].
- [ ] Correlate gateway and server traces with W3C `traceparent` headers and `_meta` trace context when clients send them.
- [ ] Forward security alerts and audit logs to [[svc:sentinel]] for detection and incident response. See [[risk:MCP08]].

## Next steps

Continue with the guide section that matches your task:

- Follow a role-based reading order in [Start here](index.md).
- Run the automated checks in the [MCP implementation security review skill](../tools/security-review-skill.md).
- Review every risk and Azure service mapping in the [OWASP MCP Top 10 risk matrix](../mcp/index.md).

