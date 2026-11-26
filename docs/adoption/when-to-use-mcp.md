---
summary: "Decide when to expose an API or tool through MCP, when to keep a traditional API, and when to use Agent-to-Agent delegation."
eyebrow: "Adoption · When"
icon: "sign-direction"
journey: when
---

# When to use MCP

<!-- guide:journey -->

**Who this is for.** This page is for architects and platform leads deciding whether an API belongs behind a Model Context Protocol (MCP) server. You will evaluate an API against four criteria, choose between MCP, traditional APIs, and Agent-to-Agent (A2A) delegation, and pick Azure services for a pilot.

## Overview

MCP standardizes how AI systems discover and call tools and data sources, but it is not the right fit for every API. Exposing an endpoint through MCP adds protocol translation, authorization design, and governance work.

Before you build an MCP server, answer one question. Does the AI system need to discover and reason about this capability at runtime, or is a fixed integration simpler and safer?

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and the `initialize` handshake in favor of stateless Streamable HTTP requests and `server/discover`. Stateless servers scale out without session affinity. See [What's new](../whats-new.md) for all specification changes.

## Decision framework

Before you expose an API or tool through MCP, answer four questions:

1. Does an AI agent need to discover and call this capability without hardcoded integration?
2. Does the operation have clear semantic meaning that a language model can interpret reliably?
3. Is the capability part of a broader workflow that combines multiple tools?
4. Do you need interoperability across multiple AI clients and frameworks?

If you answer yes to most of these questions, MCP is a good fit. If you answer no to most of them, keep a traditional REST or gRPC API.

!!! tip "Safe starting point"

    Start with a single read-only workflow. Validate tool descriptions, telemetry, and access controls before you expose write actions or a broader tool catalog.

### MCP versus Agent-to-Agent and traditional APIs

MCP and Agent-to-Agent (A2A) solve different integration problems. MCP connects a model or agent to tools and data sources. A2A delegates tasks from one autonomous agent to another. Traditional REST or gRPC APIs handle deterministic, low-latency, or service-to-service traffic without model reasoning.

| Pattern | Integration boundary | When to choose | Azure options | Primary security frameworks |
|---|---|---|---|---|
| MCP | Model-to-tool and data | An agent needs to discover and invoke tools dynamically across AI clients | [[svc:apim]], [[svc:ai-gateway]], [[svc:foundry]] | [[risk:MCP02]], [[risk:MCP03]], [[risk:MCP07]], [[risk:MCP09]] |
| Agent-to-Agent (A2A) | Agent-to-agent delegation | One specialized agent delegates a goal or multi-step task to another agent | [[svc:foundry]] A2A protocol 1.0 ([[status:foundry-a2a-v1]]) | [ASI07:2026 Insecure Inter-Agent Communication](https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/) |
| REST or gRPC | Application-to-service | Callers need deterministic contracts, low latency, or internal backend automation | [[svc:apim]] and standard Azure compute | Standard API authentication and network controls |

Microsoft Foundry supports A2A through [[cap:foundry-a2a-v1]]. Use the `a2a` tool type for new integrations. The `a2a_preview` tool type, protocol 0.3, and A2A endpoints on hosted agents remain in preview.

Inter-agent delegation introduces risks when agent channels lack authentication, message integrity, or semantic validation. These risks map to [ASI07:2026 Insecure Inter-Agent Communication](https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/) in the OWASP Top 10 for Agentic Applications 2026. For how the OWASP MCP Top 10, 2025 edition maps to the OWASP Agentic Top 10 2026, see the [framework crosswalk](../mcp/crosswalk.md). That crosswalk is a maintainer mapping, not an official OWASP publication.

!!! warning "Platform limits to factor in"

    Account for these limits when choosing a gateway or protocol:

    - In [[svc:foundry]], A2A agent targets are text-only with no streaming, and `AgentOnBehalfOfUser` authentication is in preview.
    - In [[svc:apim]], MCP policies apply to all tools on a server rather than per tool, and workspaces are not supported. When you need per-server tool allowlists and blocklists, use [[cap:ai-gateway-tool-controls]].

## When to expose APIs and tools through MCP

Use MCP when your scenario matches one or more of these patterns:

??? success "1. Discoverable by AI agents and copilots"

    Use MCP when an AI model should discover, understand, and call your API at runtime without custom connector code for each AI client.

    For example, an MCP server for support tickets lets an agent query and summarize tickets based on user intent without a hardcoded client integration.

    This pattern gives you three benefits:

    - AI clients discover tools and read descriptions at runtime.
    - Teams avoid maintaining separate connectors for each AI client.
    - New tools join an agent's capability set without client code changes.

    On Azure, expose APIs with these options:

    - [[cap:functions-mcp-tool-trigger]]
    - [[cap:apim-rest-to-mcp]]
    - [[cap:ai-gateway-mcp]]

??? success "2. Standardized interoperability"

    Use MCP when multiple AI clients and frameworks must call the same backend capability.

    For example, if your organization uses GitHub Copilot, Microsoft Copilot Studio, and custom agents, one MCP server can serve all three instead of three custom connectors.

    This pattern gives you three benefits:

    - One server implementation serves multiple AI clients.
    - New AI clients adopt the server without custom glue code.
    - Security teams enforce authentication and monitoring in one place.

    On Azure, place MCP servers behind [[svc:apim]] or [[svc:ai-gateway]] with [[svc:entra-id]] authentication, rate limiting, and [[svc:azure-monitor]] logging.

??? success "3. Multi-tool agent workflows"

    Use MCP when a capability works alongside other tools such as search, calendar, tickets, or policy checks.

    For example, an expense approval workflow can combine three MCP servers:

    1. Retrieve expense records from a finance MCP server.
    2. Check rules through a policy MCP server.
    3. Send an approval notice through a messaging MCP server.

    This pattern gives you three benefits:

    - Agents compose capabilities across systems through one protocol.
    - Teams add new tools to a workflow without rewriting orchestration glue.
    - Separating read-only and write-only servers limits the impact of a compromised tool.

    On Azure, deploy domain-specific MCP servers and govern access through [[svc:apim]] or [[svc:ai-gateway]].

??? success "4. Shared internal catalog"

    Use MCP when multiple teams need to publish and discover approved tools under central governance.

    For example, business units can register approved MCP servers in a private catalog so developers and agents only discover vetted endpoints.

    This pattern gives you three benefits:

    - Teams reuse vetted tools instead of building duplicate wrappers.
    - Security reviewers enforce approval workflows before discovery.
    - Inventory stays visible in one place.

    On Azure, manage an internal catalog with these options:

    - [[cap:api-center-mcp-registry]]
    - [[cap:foundry-private-tool-catalog]]

??? success "5. Dynamic multi-step orchestration"

    Use MCP when an agent must decide which tools to call in sequence and adapt based on intermediate results.

    For example, when a user asks an agent to analyze customer feedback and open a follow-up task if sentiment is negative, the agent calls a sentiment tool, evaluates the result, and conditionally calls a task tool.

    This pattern gives you two benefits:

    - Workflows adapt to intermediate outputs without hardcoded branches.
    - Small, discrete tools stay easier to authorize and audit.

    On Azure, deploy focused MCP servers for discrete operations and track tool chains in [[svc:azure-monitor]] and [[svc:app-insights]].

## When not to expose APIs and tools through MCP

Keep a traditional API or extend an existing server in these situations:

??? warning "1. Unclear schemas or descriptions"

    Avoid MCP when your API has inconsistent schemas, missing parameter descriptions, or ambiguous input and output contracts.

    Language models rely on tool names, descriptions, and JSON Schemas to choose and populate tool calls. Poorly documented APIs cause invalid parameters and failed tool calls.

    Instead, clean up the API contract, standardize naming, and write clear parameter descriptions before exposing it through MCP.

??? warning "2. Already available in an existing MCP server"

    Avoid creating a new MCP server when an approved server already provides the capability.

    Duplicate servers create version drift, extra review burden, and tool-selection conflicts when agents see overlapping descriptions.

    Instead, extend or federate the existing server. For example, add a new document source to an approved document-summary server rather than deploying a second server.

??? warning "3. No validated AI use case"

    Avoid building an MCP server without a confirmed agent or copilot consumer.

    Every MCP server adds authentication, policy, and monitoring overhead and expands the set of actions an agent can trigger.

    Instead, publish a standard OpenAPI or REST endpoint first and add MCP only when an AI workflow requires dynamic discovery.

??? warning "4. Tight latency or deterministic control requirements"

    Avoid MCP on critical paths that require millisecond latency, high throughput, or strict determinism.

    MCP workflows involve model reasoning, token limits, and protocol overhead that do not fit real-time transaction paths such as trading engines or telemetry ingestion.

    Instead, keep critical transactions on direct REST or gRPC calls. If operators need AI-assisted diagnostics, expose a separate read-only MCP tool for observability.

??? warning "5. Backend or internal service-to-service traffic"

    Avoid MCP for internal microservices, infrastructure controllers, or batch jobs with no AI agent in the loop.

    MCP solves model-to-tool integration, not general service-to-service messaging. Operational pipelines such as log shippers, Kubernetes controllers, and database backups belong on REST, gRPC, or message queues.

## Decision tree

Use this flow to choose between a traditional API, Agent-to-Agent delegation, and MCP:

```text
Does an AI agent need to invoke this capability?
├── NO  -> Use REST, gRPC, or a message queue.
└── YES -> Is it delegating a task to another autonomous agent?
    ├── YES -> Use Agent-to-Agent (A2A) and review OWASP ASI07:2026.
    └── NO  -> Does the API have clear schemas and semantic descriptions?
        ├── NO  -> Fix the API contract first, then revisit.
        └── YES -> Is it part of a multi-tool workflow or multi-client ecosystem?
            ├── NO  -> Keep a direct API until dynamic discovery is needed.
            └── YES -> Expose through MCP, starting with a read-only pilot.
```

## Summary

| Use MCP when | Avoid MCP when |
|---|---|
| AI agents need dynamic tool discovery and invocation | Traffic is strictly internal or operational |
| Multiple AI clients need one standard integration | Schemas and descriptions are unclear |
| Capabilities combine in multi-tool workflows | An approved MCP server already covers the need |
| Teams publish vetted tools to an internal catalog | No validated AI use case exists yet |
| Agents adapt across multi-step tool chains | Critical paths require tight latency or determinism |

### Pre-adoption checklist

Complete these checks before you build your first MCP server:

- [ ] Confirm that an AI agent needs dynamic discovery rather than a fixed REST or gRPC call.
- [ ] Decide whether the boundary is model-to-tool (MCP) or agent-to-agent delegation (A2A).
- [ ] Check [[svc:api-center]] to confirm no approved MCP server already provides the capability.
- [ ] Verify that every planned tool has a clear description and strict input schema.
- [ ] Scope your first pilot to a single read-only workflow behind [[svc:apim]] or [[svc:ai-gateway]] with [[svc:entra-id]] authentication.

## Next steps

Review these OWASP risks before you start building: [[risk:MCP02]], [[risk:MCP03]], [[risk:MCP07]], and [[risk:MCP09]].

Continue through the adoption journey:

- [Migration guidance](migration-guidance.md) for patterns that expose existing APIs as MCP servers.
- [Development best practices](development-best-practices.md) for tool, schema, and testing design.
- [Deployment architecture](deployment-architecture.md) for hosting remote MCP servers on Azure.
- [Enterprise patterns](enterprise-patterns.md) for scaling identity, governance, and operations.
- [OWASP MCP Top 10](../mcp/index.md) for risk-by-risk Azure security controls.

