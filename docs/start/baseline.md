---
summary: "Apply six controls before a Model Context Protocol (MCP) server on Microsoft Azure exposes write, delete, or execution tools."
eyebrow: "Start here"
icon: clipboard-check-outline
---

# Minimum safe baseline

Print this page as a pre-release checklist.

## 1. Start read-only

- [ ] Prove your MCP server design with retrieval and reporting tools before you add write, delete, or command-execution tools.
- [ ] Separate read-only tools from tools that modify state to assign distinct permissions and policies. See [[risk:MCP02]] and [[risk:MCP05]].
- [ ] Pass structured arguments, not shell strings, to external commands or subprocesses.

## 2. Enforce identity and least privilege

- [ ] Authenticate callers with Microsoft Entra ID. Call downstream Azure services with managed identities for Azure resources, not shared secrets or long-lived keys. Services: [[svc:entra-id]], [[svc:managed-identities]].
- [ ] Validate the token audience (`aud`) claim in Azure API Management and your MCP server. Require MCP clients to send the RFC 8707 `resource` parameter. Service: [[svc:apim]].
- [ ] Store required third-party credentials in Azure Key Vault with role-based access control. Service: [[svc:key-vault]].
- [ ] Never pass raw caller tokens to downstream services. See [[risk:MCP01]].
- [ ] Keep secrets out of form-mode elicitation payloads and tool arguments. See [[risk:MCP01]].
- [ ] Bind each opaque state handle to the authenticated caller with a key pattern such as `{tenantId}:{userId}:{handleId}`. Never treat handle possession as authentication. See [[risk:MCP10]].

## 3. Treat tool metadata and outputs as untrusted

- [ ] Treat tool descriptions, schemas, retrieved resources, and outputs as untrusted data that must not override the user's goal.
- [ ] Canonicalize and pin tool definitions. Alert on unexpected changes between releases. MCP specification 2026-07-28 makes deterministic `tools/list` order only a `SHOULD`.
- [ ] Treat tool annotations as untrusted unless they come from a trusted MCP server.
- [ ] Enable document attack detection in Azure AI Content Safety Prompt Shields for untrusted tool outputs and retrieved documents. Service: [[svc:prompt-shields]]. See [[risk:MCP03]] and [[risk:MCP06]].

## 4. Restrict servers, network paths, and egress

- [ ] Register approved MCP servers in Azure API Center. Keep an internal allowlist of approved versions. Service: [[svc:api-center]]. See [[risk:MCP04]] and [[risk:MCP09]].
- [ ] Run MCP servers in an Azure Virtual Network with Azure Private Link private endpoints to databases, storage, and internal APIs. Services: [[svc:virtual-network]], [[svc:private-link]].
- [ ] Restrict egress with Azure Firewall to known, allowlisted destinations. Service: [[svc:azure-firewall]].

## 5. Require approval for high-impact actions

- [ ] Route destructive, privileged, or externally visible tool calls through gateway policy checks and explicit human approval.
- [ ] Use Multi Round-Trip Requests (MRTR) to pause a tool call for user confirmation under MCP specification 2026-07-28. See [[risk:MCP02]] and [[risk:MCP06]].

## 6. Log the full decision path

- [ ] Log authentication, tool calls, resource reads, approval outcomes, and denials to Azure Monitor Application Insights and Azure Monitor Log Analytics. Services: [[svc:app-insights]], [[svc:log-analytics]].
- [ ] Correlate gateway and MCP server traces with W3C `traceparent` headers and `_meta` trace context when MCP clients send them.
- [ ] Forward security alerts and audit logs to Microsoft Sentinel for detection and incident response. Service: [[svc:sentinel]]. See [[risk:MCP08]].

## Next steps

Pick your next step:

- Follow a role path in [Start here](index.md).
- Run automated checks with the [MCP implementation security review skill](../tools/security-review-skill.md).
- Check every risk and Azure service in the [OWASP MCP Top 10 risk matrix](../mcp/index.md).

