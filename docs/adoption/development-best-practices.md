---
summary: "Build Model Context Protocol (MCP) servers on Azure with task-oriented tools, 2026-07-28 schemas, and three-layer tests."
eyebrow: "Adoption · Build"
icon: code-braces
journey: build
---

# Development best practices for MCP servers {#development-best-practices-for-mcp-servers}

<!-- guide:journey -->

**Who this is for.** Developers and architects use this page once MCP fits to design tools, enforce 2026-07-28 schemas and Tasks controls, and run three-layer tests.

## Overview {#overview}

Pick an Azure host or gateway for your MCP server:

- [[cap:functions-mcp-tool-trigger]]
- [[cap:functions-mcp-self-hosted]]
- [[cap:apim-mcp-passthrough]]
- [[cap:ai-gateway-mcp]]

Only Azure AI Gateway documents MCP specification 2026-07-28 support. Azure API Management and the Azure Functions MCP extension do not. Track current status in [[cap:functions-mcp-2026-07-28]]. Check [Stateless MCP 2026-07-28 impact on gateways and hosts](deployment-architecture.md#stateless-mcp-2026-07-28-impact-on-gateways-and-hosts) before you pick a host.

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol sessions and `initialize`, and servers must implement `server/discover`. Every request sends the `MCP-Protocol-Version` and `Mcp-Method` headers, plus `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`. Specification Enhancement Proposal (SEP) SEP-2106 adds JSON Schema 2020-12 `$ref` and composition security rules. SEP-2663 moves Tasks to `io.modelcontextprotocol/tasks`. See [What's new](../whats-new.md).

!!! tip "Quick-start checklist"

    Apply six defaults:

    - Keep tool sets small and focused, at most 15 tools per server.
    - Use task-oriented names and clear descriptions.
    - Define JSON Schema 2020-12 contracts for tool inputs and outputs.
    - Return structured, decision-ready JSON data.
    - Enforce business rules and authorization server-side, not in the model.
    - Test at the unit, protocol, and agent levels.

## Tool design principles {#tool-design-principles}

Expose user goals, not raw REST endpoints. See [Tool design principles](build/tool-design.md):

- [Experience-oriented versus system APIs](build/tool-design.md#experience-oriented-vs-system-apis){#experience-oriented-vs-system-apis}. Compare composite task-oriented tools with API wrappers.
- [Key design guidelines](build/tool-design.md#key-design-guidelines){#key-design-guidelines}. Apply five rules: tool count, names, decision-ready data, server-side guardrails, and descriptions.
- [Common anti-patterns](build/tool-design.md#common-anti-patterns){#common-anti-patterns}. Avoid raw SQL tools, redundant variants, unstructured text, and tools without rate limits.

## Schema design {#schema-design}

Your schemas set the contract with calling agents. See [Schema design and error handling](build/schema-and-errors.md):

- [Input schema (required)](build/schema-and-errors.md#input-schema-required){#input-schema-required}. Enforce `inputSchema`, naming rules, and 2026-07-28 `$ref` and composition bounds.
- [Output schema (optional)](build/schema-and-errors.md#output-schema-optional){#output-schema-optional}. Validate `structuredContent` with `outputSchema`.
- [Output content guidelines](build/schema-and-errors.md#output-content-guidelines){#output-content-guidelines}. Return structured JSON, not HTML or prose.

## Error handling {#error-handling}

Return clear, sanitized errors so agents recover without internal leaks. See [Schema design and error handling](build/schema-and-errors.md#two-types-of-errors):

- [Two types of errors](build/schema-and-errors.md#two-types-of-errors){#two-types-of-errors}. Separate tool errors (`isError: true`) from JSON-RPC and 2026-07-28 reserved errors.
- [Writing effective error messages](build/schema-and-errors.md#writing-effective-error-messages){#writing-effective-error-messages}. State what failed, why, and what to do next.
- [Security considerations](build/schema-and-errors.md#security-considerations){#security-considerations}. Omit stack traces, connection strings, and user enumeration from agent responses.
- [Include tracing information](build/schema-and-errors.md#include-tracing-information){#include-tracing-information}. Return sanitized request IDs and propagate W3C `_meta` trace keys (`traceparent`, `tracestate`, `baggage`).

## Tasks extension security {#tasks-extension-security}

The Beta `io.modelcontextprotocol/tasks` extension (SEP-2663) covers long-running operations. Microsoft Foundry toolboxes use [[cap:foundry-mcp-tasks]]. Enforce the two required protocol controls, unguessable task IDs and per-request authentication and authorization. [Tasks extension security](build/tasks-security.md) also covers recommended time-to-live (TTL) limits, polling rate limits, and governance.

## Testing MCP servers {#testing-mcp-servers}

Verify protocol compliance and model behavior before release. See [Testing MCP servers](build/testing.md):

- [Three layers of testing](build/testing.md#three-layers-of-testing){#three-layers-of-testing}. Stack unit, protocol, and agent tests.
- [Unit tests: tool logic](build/testing.md#unit-tests-tool-logic){#unit-tests-tool-logic}. Test validation, business rules, and error handling as pure functions.
- [Protocol tests: MCP compliance](build/testing.md#protocol-tests-mcp-compliance){#protocol-tests-mcp-compliance}. Verify `server/discover`, schemas, headers, error codes, and auth rejection.
- [Agent tests: real-world usage](build/testing.md#agent-tests-real-world-usage){#agent-tests-real-world-usage}. Test tool selection, parameter extraction, and error recovery on live models.
- [Testing strategy](build/testing.md#testing-strategy){#testing-strategy}. Sequence suites across commits, pull requests, and nightly builds.

## Reference documentation {#reference-documentation}

### MCP specification {#mcp-specification}

- [Schema Reference](https://modelcontextprotocol.io/specification/2026-07-28/schema). TypeScript and JSON message schemas.
- [Tools Specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools). Complete reference for tool definitions, schemas, and error handling.
- [Server Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover). Discovery endpoint, versions, and capabilities.
- [Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources). Resource links and embedded resources.
- [MCP Tasks Extension Overview](https://modelcontextprotocol.io/extensions/tasks/overview). Beta `io.modelcontextprotocol/tasks` overview.

!!! note "JSON Schema 2020-12 and 2026-07-28 schema rules"

    MCP specification 2025-11-25 made JSON Schema 2020-12 the default (SEP-1613). Specification 2026-07-28 bans `$ref` network dereferences and bounds composition (SEP-2106). See [Input schema (required)](build/schema-and-errors.md#input-schema-required).

### Tool design best practices {#tool-design-best-practices}

- [Anthropic: Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents). Patterns for agent tools.

## Related security topics {#related-security-topics}

Pair with these OWASP MCP Top 10, 2025 edition risks:

- [[risk:MCP03]]. Block malicious tool definitions and descriptions.
- [[risk:MCP05]]. Block command injection via structured, validated parameters.
- [[risk:MCP06]]. Guard workflows from untrusted context payloads.
- [[risk:MCP08]]. Implement audit logging and OpenTelemetry tracing.
- [[risk:MCP10]]. Prevent sensitive information disclosure in tool outputs and shared state.

## Next steps {#next-steps}

Pass these gates before deployment:

- [ ] Keep tools task-oriented, bounded in count, with server-side guardrails.
- [ ] Enforce JSON Schema 2020-12 with `$ref` and composition bounds on all input and output schemas.
- [ ] Sanitize errors and return correlation IDs for server-side troubleshooting.
- [ ] Enforce unguessable task IDs and per-request principal checks for any use of `io.modelcontextprotocol/tasks`.
- [ ] Pass unit, protocol, and agent tests for 2026-07-28.

Next, pick hosting and gateway controls in [Deployment architecture](deployment-architecture.md).

See also [When to use MCP](when-to-use-mcp.md), [Migration guidance](migration-guidance.md), [Enterprise patterns](enterprise-patterns.md), [Extensions governance](extensions-governance.md), and [OWASP MCP Top 10](../index.md#owasp-mcp-top-10).
