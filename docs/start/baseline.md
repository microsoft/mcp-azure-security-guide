---
summary: "Apply these six baseline controls before you expose a Model Context Protocol (MCP) server on Microsoft Azure."
eyebrow: "Start here"
icon: clipboard-check-outline
---

# Minimum safe baseline

Complete these six baseline controls before adding write, delete, or execution tools to a Model Context Protocol (MCP) server. Print this page to use it as a pre-release review checklist.

## 1. Start read-only

- [ ] Prove the server design with retrieval and reporting tools before you add write, delete, or command-execution tools.
- [ ] Separate read-only tools from mutating tools so you can assign distinct permissions and policies to each. See [[risk:MCP02]] and [[risk:MCP05]].
- [ ] Pass structured arguments instead of shell strings when a tool calls an external command or subprocess.

## 2. Enforce identity and least privilege

- [ ] Authenticate callers with Microsoft Entra ID and use managed identities for Azure resources for downstream Azure access instead of shared secrets or long-lived keys. Services: [[svc:entra-id]], [[svc:managed-identities]].
- [ ] Validate the token audience (`aud`) claim in both Azure API Management and your MCP server code, and require clients to send the RFC 8707 `resource` parameter. Service: [[svc:apim]].
- [ ] Store any required third-party credentials in Azure Key Vault with role-based access control. Service: [[svc:key-vault]].
- [ ] Never pass raw caller tokens to downstream services. See [[risk:MCP01]].
- [ ] Keep secrets out of form-mode elicitation payloads and tool arguments. See [[risk:MCP01]] and [[risk:MCP07]].
- [ ] Bind each opaque state handle to the authenticated caller using a key pattern such as `{tenantId}:{userId}:{handleId}`. Never treat possession of a handle as authentication. See [[risk:MCP10]].

## 3. Treat tool metadata and outputs as untrusted

- [ ] Treat tool descriptions, schemas, retrieved resources, and tool outputs as untrusted data that must not override the user's goal.
- [ ] Pin canonicalized tool definitions and alert on unexpected changes between releases, because deterministic `tools/list` ordering in MCP specification 2026-07-28 is only a `SHOULD`.
- [ ] Treat server tool annotations as untrusted unless they come from a trusted server.
- [ ] Enable document attack detection in Azure AI Content Safety Prompt Shields to inspect untrusted tool outputs and retrieved documents. Service: [[svc:prompt-shields]]. See [[risk:MCP03]] and [[risk:MCP06]].

## 4. Restrict servers, network paths, and egress

- [ ] Register approved MCP servers in Azure API Center and maintain an internal allowlist of approved server versions. Service: [[svc:api-center]]. See [[risk:MCP04]] and [[risk:MCP09]].
- [ ] Run MCP servers inside an Azure Virtual Network with Azure Private Link private endpoints to databases, storage, and internal APIs. Services: [[svc:virtual-network]], [[svc:private-link]].
- [ ] Restrict outbound network traffic with Azure Firewall to known, allowlisted destinations. Service: [[svc:azure-firewall]].

## 5. Require approval for high-impact actions

- [ ] Route destructive, privileged, or externally visible tool calls through gateway policy checks and explicit human approval.
- [ ] Use Multi Round-Trip Requests (MRTR) when a server must pause a tool call for user confirmation under MCP specification 2026-07-28. See [[risk:MCP02]] and [[risk:MCP06]].

## 6. Log the full decision path

- [ ] Log authentication decisions, tool invocations, resource reads, approval outcomes, and denied requests to Azure Monitor Application Insights and Azure Monitor Log Analytics. Services: [[svc:app-insights]], [[svc:log-analytics]].
- [ ] Correlate gateway and server traces with W3C `traceparent` headers and `_meta` trace context when clients send them.
- [ ] Forward security alerts and audit logs to Microsoft Sentinel for detection and incident response. Service: [[svc:sentinel]]. See [[risk:MCP08]].

## Next steps

Continue with the guide section that matches your task:

- Follow a role-based reading order in [Start here](index.md).
- Run the automated checks in the [MCP implementation security review skill](../tools/security-review-skill.md).
- Review every risk and Azure service mapping in the [OWASP MCP Top 10 risk matrix](../mcp/index.md).

