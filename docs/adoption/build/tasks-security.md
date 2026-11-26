---
summary: "Secure long-running MCP Tasks operations with unguessable task IDs, per-request authorization, and operational bounds."
eyebrow: "Adoption · Build"
icon: timer-sand
journey: build
---

# Tasks extension security

<!-- guide:journey -->

**Who this is for.** This page is for developers implementing long-running operations with the MCP Tasks extension (`io.modelcontextprotocol/tasks`). By the end of it, you can separate protocol requirements from operational guidance, enforce per-request authorization on task handles, and decide when Tasks fits your Azure deployment policy.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 moves Tasks out of the core specification into the `io.modelcontextprotocol/tasks` MCP extension under SEP-2663, a Specification Enhancement Proposal (SEP). The extension replaces blocking `tasks/result` calls with `tasks/get` polling, adds `tasks/update`, keeps `tasks/cancel`, and removes `tasks/list`. Task responses use `resultType: "task"`. See [What's new](../../whats-new.md) and the [MCP Tasks extension overview](https://modelcontextprotocol.io/extensions/tasks/overview).

## Extension stage and opt-in rules

The MCP Tasks extension is at the Beta stage (`Beta, to Core`). Like every MCP extension, it is disabled by default and requires explicit opt-in through the `extensions` capability field in `server/discover` and per-request client capabilities.

An MCP server must return a task result only to an MCP client that declared support for `io.modelcontextprotocol/tasks`.

## Required protocol controls

The [Tasks extension specification (2026-07-28)](https://github.com/modelcontextprotocol/ext-tasks/blob/main/specification/2026-07-28/tasks.md) and core transport rules establish three security requirements that every implementation must enforce:

1. **Generate unguessable task IDs.** Task IDs must carry enough entropy that a third party cannot guess or enumerate them. Because `tasks/list` was removed, an attacker who cannot guess a `taskId` cannot discover another caller's tasks.
2. **Authenticate and authorize every task request.** Servers must perform authentication and authorization checks on every `tasks/get`, `tasks/update`, and `tasks/cancel` request. Bind each `taskId` to the authenticated principal (for example, keying task state by `{tenantId}:{userId}:{taskId}`) and reject calls from any other identity.
3. **Validate header and body agreement.** On `tasks/get`, `tasks/update`, and `tasks/cancel`, validate that the `Mcp-Name` HTTP header matches the `taskId` in the JSON-RPC body and reject mismatches with HTTP 400 and error `-32020` (SEP-2243, MCP-06).

The extension tells hosts to treat task input requests like elicitation and sampling requests, because a task is not a higher-trust channel. Treat task inputs, updates, and cancellations under the same authorization and input-validation boundaries as synchronous `tools/call` requests.

## Recommended operational controls

The following controls are guide recommendations rather than protocol requirements. Add them in production servers to limit resource abuse:

- **Enforce a maximum time-to-live (`ttlMs`).** In the specification, `ttlMs` is nullable and `null` permits an unlimited lifetime. Cap `ttlMs` on the server and expire completed or abandoned task state automatically.
- **Rate-limit polling frequency.** The specification allows servers to rate-limit clients that poll `tasks/get` faster than `pollIntervalMs`. Enforce per-principal rate limits so stuck or malicious clients cannot exhaust server capacity.
- **Route task calls by `Mcp-Name`.** On `tasks/get`, `tasks/update`, and `tasks/cancel`, the `Mcp-Name` HTTP header carries the `taskId` so stateless gateways can route stateful task calls to the owning backend when required.

## Azure hosting considerations

Microsoft Foundry supports [[cap:foundry-mcp-tasks]]. Because the `io.modelcontextprotocol/tasks` extension is at the Beta stage, review your organization's extension policy before enabling Tasks in production.

Task state must be durable and shared across replicas, or routed to the owning replica by `Mcp-Name`. See [Stateless MCP 2026-07-28 impact on gateways and hosts](../deployment-architecture.md#stateless-mcp-2026-07-28-impact-on-gateways-and-hosts) for Azure host readiness.

!!! warning "Beta extensions and production governance"

    If your organization follows a Stable-only production policy for MCP extensions, `io.modelcontextprotocol/tasks` requires a documented exception until it reaches Stable. See [Extensions governance](../extensions-governance.md) for approval and inventory practices.

## Tasks security checklist

Verify these controls before enabling `io.modelcontextprotocol/tasks`:

- [ ] Task IDs are generated with a cryptographically secure random generator and never use sequential counters (MCP-10).
- [ ] Every `tasks/get`, `tasks/update`, and `tasks/cancel` request validates the caller's token and confirms principal ownership of the `taskId` (MCP-10).
- [ ] The server rejects `Mcp-Name` header and body mismatches with HTTP 400 and error `-32020` (MCP-06).
- [ ] The server returns `resultType: "task"` only when the client declared the `io.modelcontextprotocol/tasks` capability.
- [ ] Server configuration caps `ttlMs` and rate-limits clients that poll faster than `pollIntervalMs`.
- [ ] Production use of the Beta extension is recorded as an approved exception in your governance inventory.

## Related risks and next steps

Related OWASP MCP Top 10, 2025 edition risks: [[risk:MCP01]] [[risk:MCP02]] [[risk:MCP07]] [[risk:MCP10]]

- Return to [Schema design and error handling](schema-and-errors.md).
- Continue to [Testing MCP servers](testing.md).
- Review [Extensions governance](../extensions-governance.md) for extension lifecycle policy.
