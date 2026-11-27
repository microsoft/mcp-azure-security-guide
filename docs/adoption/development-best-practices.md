---
summary: "Design, secure, and test Model Context Protocol (MCP) servers on Azure with task-oriented tools, safe schemas, Tasks extension controls, and three-layer testing."
eyebrow: "Adoption · Build"
icon: code-braces
journey: build
---

# Development best practices for MCP servers {#development-best-practices-for-mcp-servers}

<!-- guide:journey -->

**Who this is for.** Developers and architects use this section to build Model Context Protocol (MCP) servers on Azure after deciding MCP fits the workload. You design focused, task-oriented tools, enforce MCP specification 2026-07-28 schema and Tasks security rules, and test servers across unit, protocol, and agent layers.

## Overview {#overview}

Azure offers multiple hosting and gateway paths for custom MCP servers:

- [[cap:functions-mcp-tool-trigger]]
- [[cap:functions-mcp-self-hosted]]
- [[cap:apim-mcp-passthrough]]
- [[cap:ai-gateway-mcp]]

Of these paths, only Azure AI Gateway documents MCP specification 2026-07-28 support. Azure API Management does not document it. Neither does the Azure Functions MCP extension, tracked in [[cap:functions-mcp-2026-07-28]]. Review the readiness table in [Stateless MCP 2026-07-28 impact on gateways and hosts](deployment-architecture.md#stateless-mcp-2026-07-28-impact-on-gateways-and-hosts) before choosing a host.

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol sessions and `initialize`. Servers must implement `server/discover`. Every request carries the `MCP-Protocol-Version` and `Mcp-Method` headers, and `tools/call`, `resources/read`, and `prompts/get` also carry `Mcp-Name`. Specification 2026-07-28 also adds `$ref` and composition security rules for JSON Schema 2020-12 under Specification Enhancement Proposal (SEP) SEP-2106, and moves Tasks into the `io.modelcontextprotocol/tasks` extension under SEP-2663. Review [What's new](../whats-new.md) for the full list of changes.

!!! tip "Quick-start checklist"

    Apply six defaults when you write your first MCP server:

    - Keep tool sets small and focused, at most 15 tools per server.
    - Use task-oriented names and clear descriptions.
    - Define valid JSON Schema 2020-12 contracts for tool inputs and outputs.
    - Return structured, decision-ready JSON data.
    - Validate business rules and authorization server-side rather than relying on the model.
    - Test at the unit, protocol, and agent levels.

## Tool design principles {#tool-design-principles}

Expose tasks that complete a user goal rather than wrapping every backend REST endpoint as a separate tool. Read [Tool design principles](build/tool-design.md) for the full guidance:

- [Experience-oriented versus system APIs](build/tool-design.md#experience-oriented-vs-system-apis){#experience-oriented-vs-system-apis}. Compare composite, task-oriented tools with raw API wrappers.
- [Key design guidelines](build/tool-design.md#key-design-guidelines){#key-design-guidelines}. Apply five rules covering tool counts, naming, decision-ready data, server-side guardrails, and descriptions.
- [Common anti-patterns](build/tool-design.md#common-anti-patterns){#common-anti-patterns}. Avoid raw SQL tools, redundant variants, unstructured text, and missing rate limits.

## Schema design {#schema-design}

Schemas define the contract between your MCP server and calling agents. Read [Schema design and error handling](build/schema-and-errors.md) for JSON Schema 2020-12 rules and output formats:

- [Input schema (required)](build/schema-and-errors.md#input-schema-required){#input-schema-required}. Follow required `inputSchema` rules, naming constraints, and 2026-07-28 `$ref` and composition bounds.
- [Output schema (optional)](build/schema-and-errors.md#output-schema-optional){#output-schema-optional}. Use `outputSchema` to validate `structuredContent`.
- [Output content guidelines](build/schema-and-errors.md#output-content-guidelines){#output-content-guidelines}. Return structured JSON instead of HTML or prose for reliable agent reasoning.

## Error handling {#error-handling}

Clear, sanitized error responses help agents recover without exposing internal system details. Read [Schema design and error handling](build/schema-and-errors.md#two-types-of-errors) for full patterns:

- [Two types of errors](build/schema-and-errors.md#two-types-of-errors){#two-types-of-errors}. Separate tool execution errors (`isError: true`) from JSON-RPC protocol errors and 2026-07-28 reserved error codes.
- [Writing effective error messages](build/schema-and-errors.md#writing-effective-error-messages){#writing-effective-error-messages}. State what happened, why it failed, and what to do next.
- [Security considerations](build/schema-and-errors.md#security-considerations){#security-considerations}. Keep stack traces, connection strings, and user enumeration out of agent responses.
- [Include tracing information](build/schema-and-errors.md#include-tracing-information){#include-tracing-information}. Return sanitized request IDs and propagate W3C `_meta` trace context keys (`traceparent`, `tracestate`, `baggage`).

## Tasks extension security {#tasks-extension-security}

Long-running operations live in the `io.modelcontextprotocol/tasks` MCP extension (SEP-2663), which is at the Beta stage. Microsoft Foundry toolbox endpoints return long-running results as tasks through [[cap:foundry-mcp-tasks]]. Read [Tasks extension security](build/tasks-security.md) for the two required protocol controls: unguessable task IDs and per-request authentication and authorization. That guide also covers recommended time-to-live (TTL) limits, recommended polling rate limits, and governance.

## Testing MCP servers {#testing-mcp-servers}

Verify both protocol conformance and language-model behavior before shipping an MCP server. Read [Testing MCP servers](build/testing.md) for test code and rollout cadence:

- [Three layers of testing](build/testing.md#three-layers-of-testing){#three-layers-of-testing}. Structure unit, protocol, and agent tests in three layers that build on each other.
- [Unit tests: tool logic](build/testing.md#unit-tests-tool-logic){#unit-tests-tool-logic}. Test validation, business rules, and error handling as pure functions.
- [Protocol tests: MCP compliance](build/testing.md#protocol-tests-mcp-compliance){#protocol-tests-mcp-compliance}. Verify `server/discover`, schemas, headers, error codes, and auth rejection.
- [Agent tests: real-world usage](build/testing.md#agent-tests-real-world-usage){#agent-tests-real-world-usage}. Validate tool selection, parameter extraction, and error recovery with live models.
- [Testing strategy](build/testing.md#testing-strategy){#testing-strategy}. Sequence test runs across commits, pull requests, and nightly builds.

## Reference documentation {#reference-documentation}

### MCP specification {#mcp-specification}

- [Schema Reference](https://modelcontextprotocol.io/specification/2026-07-28/schema). TypeScript and JSON schema for every protocol message.
- [Tools Specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools). Complete reference for tool definitions, schemas, and error handling.
- [Server Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover). Core server discovery endpoint, supported versions, and capabilities.
- [Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources). Guidance for returning resource links and embedded resources from tools.
- [MCP Tasks Extension Overview](https://modelcontextprotocol.io/extensions/tasks/overview). Official overview for the `io.modelcontextprotocol/tasks` Beta extension.

!!! note "JSON Schema 2020-12 and 2026-07-28 schema rules"

    JSON Schema 2020-12 became the default dialect in MCP specification 2025-11-25 under SEP-1613. Specification 2026-07-28 adds `$ref` network-dereference bans and composition bounds under SEP-2106. See [Input schema (required)](build/schema-and-errors.md#input-schema-required) for the full rules.

### Tool design best practices {#tool-design-best-practices}

- [Anthropic: Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents). Practical guidance on designing effective tools for language-model agents.

## Related security topics {#related-security-topics}

Apply these OWASP MCP Top 10, 2025 edition risk pages alongside this build guidance:

- [[risk:MCP03]]. Defend against malicious tool definitions and descriptions.
- [[risk:MCP05]]. Prevent command injection with structured, validated tool parameters.
- [[risk:MCP06]]. Protect agent workflows from untrusted context payloads.
- [[risk:MCP08]]. Implement audit logging and OpenTelemetry tracing.
- [[risk:MCP10]]. Prevent sensitive information disclosure in tool outputs and shared state.

## Next steps {#next-steps}

Confirm these build gates before moving to deployment:

- [ ] Keep tool definitions task-oriented, bounded in count, and backed by server-side guardrails.
- [ ] Enforce JSON Schema 2020-12 with `$ref` and composition bounds on all input and output schemas.
- [ ] Sanitize error messages and include correlation IDs for server-side troubleshooting.
- [ ] Enforce unguessable task IDs and per-request principal checks for any use of `io.modelcontextprotocol/tasks`.
- [ ] Pass unit, protocol, and agent tests against MCP specification 2026-07-28.

Continue across the adoption journey:

- Evaluate whether MCP fits your workload in [When to use MCP](when-to-use-mcp.md).
- Wrap existing APIs with [Migration guidance](migration-guidance.md).
- Choose hosting and gateway controls in [Deployment architecture](deployment-architecture.md).
- Scale governance across teams in [Enterprise patterns](enterprise-patterns.md).
- Manage extension stages and deprecation windows in [Extensions governance](extensions-governance.md).
- Review all ten threats in the [OWASP MCP Top 10](../index.md#owasp-mcp-top-10).
