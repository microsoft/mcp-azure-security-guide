---
summary: "Choose Model Context Protocol (MCP), REST or gRPC, or Agent-to-Agent delegation."
eyebrow: "Adoption · When"
icon: "sign-direction"
journey: when
---

# When to use MCP

<!-- guide:journey -->

**Who this is for.** Architects and platform leads. Score an API, pick MCP, REST or gRPC, or Agent-to-Agent (A2A), and choose Azure services for a pilot.

## Overview

MCP lets AI systems discover and call tools and data, but it does not fit every API. Each MCP server adds protocol translation, authorization, and governance work.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions, `Mcp-Session-Id`, and the `initialize` handshake. Every request carries protocol version and client capabilities in `_meta`. Servers implement `server/discover`. Stateless servers scale without session affinity. See [What's new](../whats-new.md).

## Decision framework

Answer four questions first:

1. Does an AI agent need to discover and call this capability without hardcoded integration?
2. Does the operation have clear semantics that a language model can reliably understand?
3. Is the capability part of a multi-tool workflow?
4. Do you need interoperability across multiple AI clients and frameworks?

Use MCP for yes on 1 and 2, plus 3 or 4. If 1 is yes and 2 is no, fix the contract first. Otherwise, keep REST or gRPC.

!!! tip "Safe starting point"

    Start with one read-only workflow. Validate tool descriptions, telemetry, and access controls before you expose write actions or a broader tool catalog.

### MCP versus Agent-to-Agent and traditional APIs

Compare three boundaries:

| Pattern | Integration boundary | When to choose | Azure options | Primary risks |
|---|---|---|---|---|
| MCP | Model-to-tool and data | Dynamic tool discovery across AI clients | [[svc:apim]], [[svc:ai-gateway]], [[svc:foundry]] | [[risk:MCP02]], [[risk:MCP03]], [[risk:MCP07]], [[risk:MCP09]] |
| Agent-to-Agent (A2A) | Agent-to-agent delegation | One agent delegates a goal to another autonomous agent | [[svc:foundry]] A2A protocol 1.0 [[status:foundry-a2a-v1]] | [ASI07:2026 Insecure Inter-Agent Communication](https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/) |
| REST or gRPC | Application-to-service | Deterministic, low-latency, or internal calls without a model | [[svc:apim]] and standard Azure compute | Standard API authentication and network controls |

Microsoft Foundry supports A2A:

- [[cap:foundry-a2a-v1]]. Use the `a2a` tool type for new integrations.
- [[cap:foundry-a2a-preview]]. Test them outside production first.

Agent-to-agent channels without authentication, message integrity, or semantic validation map to [ASI07:2026 Insecure Inter-Agent Communication](https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/) in the OWASP Top 10 for Agentic Applications 2026. Compare OWASP MCP Top 10, 2025 edition and OWASP Agentic Top 10 2026 in the [framework crosswalk](../mcp/crosswalk.md). This crosswalk is maintainer-authored, not an official OWASP publication.

!!! warning "API Management MCP limits"

    [[svc:apim]] applies MCP policies to all tools on a server and does not support MCP servers in workspaces. Filter individual tools with:

    - [[cap:ai-gateway-tool-controls]]

## When to expose APIs and tools through MCP

Use MCP for these patterns:

### 1. Discoverable by AI agents and copilots

Use MCP for runtime API discovery without per-client connectors. A support-ticket server lets agents query and summarize tickets while you add tools without client updates. Pick an Azure option:

- [[cap:functions-mcp-tool-trigger]]
- [[cap:apim-rest-to-mcp]]
- [[cap:app-service-built-in-mcp]]

### 2. Standardized interoperability

One MCP server replaces custom connectors across AI clients and custom agents. Put it behind [[svc:apim]] or [[svc:ai-gateway]] for central [[svc:entra-id]] authentication, rate limits, and [[svc:azure-monitor]] logging.

### 3. Multi-tool agent workflows

Combine search, calendar, tickets, or policy checks on one protocol without integration rewrites. An expense workflow chains three servers:

1. Finance reads expenses.
2. Policy checks rules.
3. Notifications sends approval notices.

Deploy domain servers behind [[svc:apim]] or [[svc:ai-gateway]]. Split read-only from write servers to limit compromise impact.

### 4. Shared internal catalog

Publish vetted MCP servers in a private catalog instead of duplicate wrappers. Security reviewers approve servers before discovery. Pick an Azure option:

- [[cap:api-center-mcp-registry]]
- [[cap:foundry-private-tool-catalog]]

### 5. Dynamic multi-step orchestration

Use MCP when agents adapt tool order from intermediate results without hardcoded branches. An agent calls a sentiment tool and opens a task only on negative sentiment. Keep each MCP server to discrete operations for authorization and audit. Track chains in [[svc:azure-monitor]] and [[svc:app-insights]].

## When not to expose APIs and tools through MCP

Keep REST, gRPC, or a current server here:

### 1. Unclear schemas or descriptions

Avoid MCP when your API has inconsistent schemas, undocumented parameters, or ambiguous contracts. Models read tool names, descriptions, and JSON Schemas to pick tools and set arguments. Weak docs cause invalid parameters and failed calls. Standardize the contract and naming. Write clear parameter descriptions first.

### 2. Already available in an existing MCP server

Extend an approved MCP server instead of a duplicate. Duplicates cause version drift, extra reviews, and tool-selection conflicts. Add a source to a document-summary server instead.

### 3. No validated AI use case

Wait for a confirmed agent or copilot consumer. Each server adds authentication, policy, and monitoring work and expands agent actions. Publish OpenAPI or REST first. Add MCP only when an AI workflow needs dynamic discovery.

### 4. Tight latency or deterministic control requirements

Keep critical millisecond-latency, high-throughput, and strictly deterministic paths on REST or gRPC. Model inference, token limits, and protocol overhead do not fit trading engines or telemetry ingestion. Add a separate read-only MCP tool if operators need AI-assisted diagnostics.

### 5. Backend or internal service-to-service traffic

Skip MCP for internal microservices, controllers, or batch jobs without an AI agent. Put log shippers, Kubernetes controllers, and database backups on REST, gRPC, or queues.

## Decision tree

Answer in order:

1. **Does an AI agent need to invoke this capability?** If no, use REST, gRPC, or a queue. If yes, continue.
2. **Does one autonomous agent delegate to another?** If yes, use A2A and check [ASI07:2026 Insecure Inter-Agent Communication](https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/). If no, continue.
3. **Are schemas and semantic descriptions clear?** If no, fix the contract first. If yes, continue.
4. **Is it part of a multi-tool workflow, or do multiple AI clients use it?** If no, keep a direct API until agents need dynamic discovery. If yes, start a read-only MCP pilot.

## Summary

| Use MCP when | Avoid MCP when |
|---|---|
| AI agents need dynamic discovery | Traffic is strictly internal or operational |
| Multiple AI clients share one integration | Schemas or descriptions are unclear |
| Tools combine in multi-tool workflows | An approved MCP server already covers the need |
| Teams share vetted tools in an internal catalog | No validated AI use case exists yet |
| Agents adapt across multi-step chains | Critical paths need low latency or determinism |

### Pre-adoption checklist

Check before you build:

- [ ] Confirm an agent needs dynamic discovery, not a fixed REST or gRPC call.
- [ ] Pick model-to-tool (MCP) or agent-to-agent (A2A).
- [ ] Check [[svc:api-center]] for an approved MCP server with this capability.
- [ ] Verify clear descriptions and strict input schemas on every tool.
- [ ] Pilot one read-only workflow behind [[svc:apim]] or [[svc:ai-gateway]] with [[svc:entra-id]] authentication.

## Next steps

Review these OWASP MCP Top 10, 2025 edition risks:

- [[risk:MCP02]]
- [[risk:MCP03]]
- [[risk:MCP07]]
- [[risk:MCP09]]

Continue the journey:

- [Migration guidance](migration-guidance.md) to expose current APIs as MCP servers.
- [Development best practices](development-best-practices.md) for tool, schema, and testing design.
- [Deployment architecture](deployment-architecture.md) for remote MCP servers on Azure.
- [Enterprise patterns](enterprise-patterns.md) for scale, identity, and governance.
- [Extensions governance](extensions-governance.md) for extension stages and deprecations.
- [OWASP MCP Top 10](../mcp/index.md) for risk-by-risk Azure security controls.

