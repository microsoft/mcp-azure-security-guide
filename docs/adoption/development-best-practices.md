---
summary: "Design, secure, and test Model Context Protocol (MCP) servers on Azure with task-oriented tools, safe schemas, Tasks extension controls, and three-layer testing."
eyebrow: "Adoption · Build"
icon: code-braces
journey: build
---

# Development best practices for MCP servers {#development-best-practices-for-mcp-servers}

<!-- guide:journey -->

## Overview {#overview}

This section is for developers and architects building MCP servers on Azure after deciding MCP fits the workload. By working through these guides, you can design focused, task-oriented tools, enforce Model Context Protocol (MCP) specification 2026-07-28 schema and Tasks security rules, and test servers across unit, protocol, and agent layers.

Azure offers multiple hosting and gateway paths for custom MCP servers, including [[cap:functions-mcp-tool-trigger]], [[cap:functions-mcp-self-hosted]], [[cap:apim-mcp-passthrough]], and [[cap:ai-gateway-tool-controls]].

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol sessions and `initialize`, requires `server/discover` and request headers (`MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` on tool, resource, and prompt calls), adds `$ref` and composition security rules for JSON Schema 2020-12 (SEP-2106), and moves Tasks into the `io.modelcontextprotocol/tasks` Beta extension (SEP-2663). Review [What's new](../whats-new.md) for the full list of changes.

!!! tip "Quick-start checklist"

    Read this section before you write your first MCP server:

    - Keep tool sets small and focused (10 to 15 tools per server at most).
    - Use task-oriented names and clear descriptions.
    - Define valid JSON Schema 2020-12 contracts for tool inputs and outputs.
    - Return structured, decision-ready JSON data.
    - Validate business rules and authorization server-side rather than relying on the model.
    - Test at the unit, protocol, and agent levels.

## Tool design principles {#tool-design-principles}

Expose tasks that complete a user goal rather than wrapping every backend REST endpoint as a separate tool. Read [Tool design principles](build/tool-design.md) for the full guidance:

- [Experience-oriented versus system APIs](build/tool-design.md#experience-oriented-vs-system-apis){#experience-oriented-vs-system-apis}: Why composite, task-oriented tools outperform raw API wrappers.
- [Key design guidelines](build/tool-design.md#key-design-guidelines){#key-design-guidelines}: Five concrete rules covering tool counts, naming, decision-ready data, server-side guardrails, and descriptions.
- [Common anti-patterns](build/tool-design.md#common-anti-patterns){#common-anti-patterns}: Four pitfalls to avoid, including raw SQL tools, redundant variants, unstructured text, and missing rate limits.

## Schema design {#schema-design}

Schemas form the contract between your MCP server and calling agents. Read [Schema design and error handling](build/schema-and-errors.md) for JSON Schema 2020-12 rules and output formatting:

- [Input schema (required)](build/schema-and-errors.md#input-schema-required){#input-schema-required}: Required `inputSchema` rules, naming constraints, and 2026-07-28 `$ref` and composition bounds.
- [Output schema (optional)](build/schema-and-errors.md#output-schema-optional){#output-schema-optional}: How `outputSchema` and `structuredContent` validate tool responses.
- [Output content guidelines](build/schema-and-errors.md#output-content-guidelines){#output-content-guidelines}: Why structured JSON beats HTML and prose for agent reasoning.

## Error handling {#error-handling}

Clear, sanitized error responses help agents recover without exposing internal system details. Read [Schema design and error handling](build/schema-and-errors.md#two-types-of-errors) for full patterns:

- [Two types of errors](build/schema-and-errors.md#two-types-of-errors){#two-types-of-errors}: Tool execution errors (`isError: true`) versus JSON-RPC protocol errors and 2026-07-28 reserved error codes.
- [Writing effective error messages](build/schema-and-errors.md#writing-effective-error-messages){#writing-effective-error-messages}: Structuring errors around what happened, why, and what to do next.
- [Security considerations](build/schema-and-errors.md#security-considerations){#security-considerations}: Preventing stack traces, connection strings, and user enumeration from leaking to agents.
- [Include tracing information](build/schema-and-errors.md#include-tracing-information){#include-tracing-information}: Using sanitized request IDs and W3C `_meta` trace context keys (`traceparent`, `tracestate`, `baggage`).

## Tasks extension security {#tasks-extension-security}

Long-running operations now live in the Beta `io.modelcontextprotocol/tasks` MCP extension (SEP-2663), with [[cap:foundry-mcp-tasks]] available in Microsoft Foundry. Read [Tasks extension security](build/tasks-security.md) for the two required protocol controls (unguessable task IDs and per-request authentication and authorization), recommended TTL and polling rate-limit controls, and governance considerations.

## Testing MCP servers {#testing-mcp-servers}

Verify both protocol conformance and real language-model behavior before shipping an MCP server. Read [Testing MCP servers](build/testing.md) for test code and rollout strategy:

- [Three layers of testing](build/testing.md#three-layers-of-testing){#three-layers-of-testing}: How unit, protocol, and agent tests fit together.
- [Unit tests: tool logic](build/testing.md#unit-tests-tool-logic){#unit-tests-tool-logic}: Testing validation, business rules, and error handling as pure functions.
- [Protocol tests: MCP compliance](build/testing.md#protocol-tests-mcp-compliance){#protocol-tests-mcp-compliance}: Checking `server/discover`, schemas, headers, error codes, and auth rejection.
- [Agent tests: real-world usage](build/testing.md#agent-tests-real-world-usage){#agent-tests-real-world-usage}: Validating tool selection, parameter extraction, and error recovery with live models.
- [Testing strategy](build/testing.md#testing-strategy){#testing-strategy}: Sequencing test runs across commits, pull requests, and nightly builds.

## Reference documentation {#reference-documentation}

### MCP specification {#mcp-specification}

- [MCP Schema Design](https://modelcontextprotocol.io/specification/2026-07-28/schema): Official JSON Schema usage guidelines for tools
- [Tools Specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): Complete reference for tool definitions, schemas, and error handling
- [Server Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover): Core server discovery endpoint, supported versions, and capabilities
- [Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources): How to return resource links and embedded resources from tools
- [MCP Tasks Extension Overview](https://modelcontextprotocol.io/extensions/tasks/overview): Official overview for the `io.modelcontextprotocol/tasks` Beta extension

!!! note "JSON Schema 2020-12 and 2026-07-28 schema rules"

    JSON Schema 2020-12 became the default dialect for MCP tool schemas in MCP specification 2025-11-25 under Specification Enhancement Proposal SEP-1613. MCP specification 2026-07-28 (SEP-2106) allows any JSON Schema 2020-12 keyword and adds two security rules. Implementations must not automatically dereference a `$ref` that resolves to a network URI, and any opt-in mode must default to off. Implementations should bound composition keywords by depth, subschema count, and time budget to prevent denial of service.

### Tool design best practices {#tool-design-best-practices}

- [Anthropic: Writing Tools for Agents](https://www.anthropic.com/engineering/writing-tools-for-agents): Practical guidance on designing effective tools for language-model agents

## Related security topics {#related-security-topics}

Apply these OWASP MCP Top 10 risk pages alongside this build guidance:

- [[risk:MCP03]]: Defending against malicious tool definitions and descriptions.
- [[risk:MCP05]]: Preventing command injection through structured, validated tool parameters.
- [[risk:MCP06]]: Protecting agent workflows from untrusted context payloads.
- [[risk:MCP08]]: Implementing audit logging and OpenTelemetry tracing.
- [[risk:MCP10]]: Preventing sensitive information disclosure in tool outputs and shared state.

## Next steps {#next-steps}

Confirm these build gates before moving to deployment:

- [ ] Tool definitions are task-oriented, bounded in count, and backed by server-side guardrails.
- [ ] All input and output schemas follow JSON Schema 2020-12 with `$ref` and composition bounds enforced.
- [ ] Error messages are sanitized and include correlation IDs for server-side troubleshooting.
- [ ] Any use of `io.modelcontextprotocol/tasks` enforces unguessable task IDs and per-request principal checks.
- [ ] Unit, protocol, and agent tests pass against MCP specification 2026-07-28.

Continue across the adoption journey:

- Deciding what to build: [When to use MCP](when-to-use-mcp.md)
- Wrapping existing APIs: [Migration guidance](migration-guidance.md)
- Ready to deploy: [Deployment architecture](deployment-architecture.md)
- Scaling across teams: [Enterprise patterns](enterprise-patterns.md)
- Managing extensions: [Extensions governance](extensions-governance.md)
- Securing your implementation: [OWASP MCP Top 10](../index.md#owasp-mcp-top-10)
