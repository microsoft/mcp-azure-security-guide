---
summary: "Install and run the MCP implementation security review skill to audit MCP servers and clients against 12 baseline controls, 7 RCE categories, and the OWASP MCP Top 10."
eyebrow: "Security tools"
icon: "clipboard-check-outline"
---

# MCP implementation security review skill

The MCP implementation security review skill audits Model Context Protocol (MCP) server, MCP client, and tool handler source code inside your AI coding agent. It checks repositories against 12 baseline controls aligned with [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28), 7 remote code execution (RCE) categories, and all 10 risks in the [OWASP MCP Top 10, 2025 edition](../mcp/index.md). The report cites file and line evidence for each finding and separates code findings from manual follow-up checks.

Read the full rule set in the [MCP implementation security review skill definition](https://github.com/microsoft/mcp-azure-security-guide/blob/main/skills/mcp-implementation-security-review/SKILL.md).

## Install the skill

Install the skill from this repository with the `skills` CLI through `npx`:

```bash
npx skills add microsoft/mcp-azure-security-guide --skill mcp-implementation-security-review
```

## Run a security review

Follow these steps to audit an MCP repository:

1. Open your MCP server or MCP client repository in an AI coding agent that supports Agent Skills.
2. Ask the agent to review the codebase, for example: "Review this MCP server for security against MCP-01 through MCP-12 and the OWASP MCP Top 10."
3. Review the protocol and transport, control, RCE, and OWASP tables in the generated report. Check every item marked `NEEDS INVESTIGATION` against your deployment configuration and identity provider.

The skill classifies the target before scoring controls:

- **Network-exposed HTTP servers.** The skill scores `MCP-01` through `MCP-07`, applicable `MCP-09` through `MCP-12`, all 7 RCE categories, and all 10 OWASP risks, and marks `MCP-08` as `N/A`.
- **Localhost HTTP servers.** The skill scores `Origin` validation under `MCP-01`, `MCP-06`, `MCP-07`, applicable `MCP-09`, `MCP-11`, and `MCP-12`, all 7 RCE categories, and OWASP checks. It adds best-practice notes for the remaining network controls.
- **Local stdio servers.** The skill marks `MCP-01` through `MCP-07` as `N/A` with best-practice notes, marks `MCP-08` as `N/A`, and marks `MCP-10` as `N/A` unless the server implements tasks. It evaluates `MCP-09`, `MCP-11`, `MCP-12`, and all 7 RCE categories, and marks network-dependent OWASP risks (`MCP07:2025` and `MCP09:2025`) as `N/A`.
- **MCP clients.** The skill evaluates `MCP-08`, `MCP-09`, `MCP-11`, `MCP-12`, received-token handling, refusal to trust server-provided legacy session IDs, and `MCP-07` cache isolation when the client caches results.
- **Gateways or proxies.** The skill evaluates `MCP-01` for audience validation and the token passthrough ban, `MCP-06` for intermediary header validation, `MCP-07` for cache rules, `MCP-11`, and `MCP-12`.
- **Older protocol revisions.** MCP servers that target only MCP specification 2025-11-25 or earlier receive a Low finding, and those using HTTP plus Server-Sent Events receive a Medium finding. The skill reviews servers that accept both revisions under both branches. When a server targets only 2025-11-25 or earlier, the review continues under the legacy branch of `MCP-02` and marks 2026-07-28-only controls (`MCP-06` and `MCP-07`) as `N/A`. See [What's new](../whats-new.md) for the specification changes.

## Baseline controls

The skill evaluates each repository against 12 baseline controls:

| Control | Name | What the skill checks |
|---|---|---|
| `MCP-01` | Identity isolation | Authenticates every inbound request, validates the audience (`aud`) claim, rejects invalid `Origin` headers with HTTP 403, and blocks token passthrough. |
| `MCP-02` | State handles and legacy sessions | Mints random opaque state handles bound to the verified principal, returns HTTP 405 on `GET` and `DELETE`, and ignores incoming `Mcp-Session-Id` headers. |
| `MCP-03` | Rate limits | Enforces per-identity and per-handle rate limits inside the server runtime on discovery and invocation, and returns HTTP 429 with `Retry-After`. |
| `MCP-04` | Schema validation | Validates all tool arguments server-side against strict JSON Schema 2020-12 definitions that reject unspecified properties. |
| `MCP-05` | SDK-first | Builds remote MCP servers on an official MCP SDK rather than a custom transport stack, and keeps the SDK patched. |
| `MCP-06` | Request header and body consistency | Verifies `MCP-Protocol-Version`, `Mcp-Method`, applicable `Mcp-Name`, and `Mcp-Param-*` headers against the JSON-RPC body, and returns HTTP 400 with `-32020` on mismatch. |
| `MCP-07` | Cache scope on cacheable results | Emits `ttlMs` and `cacheScope` on the 6 cacheable methods, sets `cacheScope: "private"` on user-scoped or tenant-scoped results, and never caches Multi Round-Trip Requests (MRTR) retries. |
| `MCP-08` | Client issuer validation and credential binding | Applies RFC 9207 `iss` validation in MCP clients, binds pre-registered and legacy Dynamic Client Registration (DCR) credentials to the `issuer`, enforces PKCE `S256`, and sends the RFC 8707 `resource` parameter. |
| `MCP-09` | Elicitation secret isolation and MRTR state integrity | Uses URL-mode elicitation for secrets and verifies the authenticated user. Wherever `requestState` affects authorization, resource access, or business logic, the MCP server protects its integrity and enforces single use. |
| `MCP-10` | Task handle entropy and per-request authorization | Generates unguessable task IDs and verifies caller ownership on every `tasks/get`, `tasks/update`, and `tasks/cancel` call. |
| `MCP-11` | JSON Schema `$ref` and composition bounds | Disables automatic network `$ref` dereferencing, rejects unresolved external references, and bounds recursive or composed schemas supplied by another party. A server that validates only its own static schemas is `N/A` for composition bounds. |
| `MCP-12` | Static tool-poisoning indicators | Scans tool, prompt, and resource metadata for the 5 OWASP MCP03 static indicators and treats tool annotations as untrusted unless they come from trusted servers. Reports `FAIL` at Critical for indicator 4, indicator 5, or a confirmed adversarial match, `NEEDS INVESTIGATION` when ambiguous, and `PASS` for benign usage hints. |

## RCE and OWASP coverage

After checking the baseline controls, the skill inspects every tool handler for 7 RCE categories: command injection (CWE-78), dynamic code evaluation (CWE-94 and CWE-95), unsafe deserialization (CWE-502), path traversal (CWE-22), server-side template injection (CWE-1336), dependency hijacking (CWE-829), and server-side request forgery (CWE-918). It then maps observable evidence to all 10 risks in the [OWASP MCP Top 10, 2025 edition](../mcp/index.md), assigns `PASS`, `FAIL`, `NEEDS INVESTIGATION`, or `N/A`, and reuses baseline control results where they already cover a risk.

## Sample review output

!!! note "Illustrative example"
    This excerpt shows the structure of a completed report for a fictional remote Streamable HTTP MCP server (`inventory-mcp-server`). All file paths, line numbers, and statuses are placeholders.

### Protocol and transport (example)

| Check | Status | Severity | Justification |
|---|---|---|---|
| Target type | Server | - | `src/server.ts:12` registers MCP tool handlers and exposes an HTTP endpoint. |
| Target revisions | 2026-07-28 | - | `src/http/discover.ts:19` advertises `supportedVersions: ["2026-07-28"]`. |
| Transport and exposure | Network-exposed HTTP | - | `src/server.ts:44` binds `StreamableHttpServerTransport` on `0.0.0.0:8080`. |
| HTTP plus Server-Sent Events | PASS | - | No legacy `SSEServerTransport` or `/sse` route is configured. |
| Older protocol revision | PASS | - | Only `2026-07-28` is accepted in `src/http/version.ts:15`. |
| `server/discover` | PASS | - | `src/http/discover.ts:14` implements `server/discover`. |
| Unsupported version handling (HTTP 400 and `-32022`) | PASS | - | `src/http/version.ts:22` returns HTTP 400 with `-32022`, `data.supported`, and `data.requested`. |
| State model | State handles | - | `src/state/handles.ts:27` mints opaque handles. `Mcp-Session-Id` is ignored. |

### Control summary (example)

| Control | Name | Status | Severity | Justification |
|---|---|---|---|---|
| `MCP-01` | Auth and identity isolation | PASS | - | `src/auth/jwt.ts:42` validates `aud` against the dedicated server resource ID. `src/http/origin.ts:18` returns HTTP 403 on disallowed `Origin` values. |
| `MCP-02` | State handles (and legacy sessions) | PASS | - | `src/state/handles.ts:27` uses `crypto.randomBytes(32)` and keys records by `${tenantId}:${userId}:${handleId}`. |
| `MCP-03` | Rate limiting and abuse protection | NEEDS INVESTIGATION | Medium | `infra/apim-policy.xml:14` configures gateway throttling, but no server-side rate-limit middleware appears in `src/server.ts`. |
| `MCP-06` | Request header and body consistency | FAIL | High | `src/http/router.ts:61` dispatches from `params.name` without checking `Mcp-Name` or returning `-32020` on mismatch. |
| `MCP-08` | Client issuer validation and credential binding | N/A | - | Repository contains a remote MCP server only. |

### RCE summary (example)

| RCE class | Status | Severity | Justification |
|---|---|---|---|
| Command injection | AT RISK | Critical | `src/tools/export.ts:88` passes `args.filter` into `exec("csvtool --filter " + args.filter)` through a shell. |
| Path traversal | AT RISK | High | `src/tools/report.ts:53` joins `args.filename` into `fs.readFile` without canonicalizing against a fixed base directory. |
| SSRF | N/A | - | No tool handler issues outbound HTTP requests to caller-supplied URLs. |

### OWASP summary (example)

| Risk | Status | Justification |
|---|---|---|
| `MCP01:2025` | PASS | No hardcoded secrets found. Outbound clients use managed identities for Azure resources in `src/clients/storage.ts:12`. |
| `MCP05:2025` | FAIL | Shell command injection in `src/tools/export.ts:88` lets tool input reach `exec()`. |
| `MCP07:2025` | FAIL | Missing header-body verification (`MCP-06`) in `src/http/router.ts:61`. |

### Manual follow-ups (example)

- Confirm whether a sidecar or middleware outside `src/server.ts` enforces runtime rate limiting (`MCP-03`).
- Verify Microsoft Entra ID app registration scopes and Conditional Access assignments in the target tenant (`MCP02:2025`, `MCP07:2025`).

## Next steps

Use these pages after a review:

- Read the [OWASP MCP Top 10](../mcp/index.md) pages for Azure mitigations that address failed controls.
- Check [What's new](../whats-new.md) when the review flags 2025-11-25 legacy protocol behavior.
- Complete the [minimum safe baseline](../start/baseline.md) before you promote a new MCP server to production.

