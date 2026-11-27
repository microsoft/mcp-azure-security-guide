---
summary: "Audit Model Context Protocol (MCP) server, MCP client, and tool handler code in your AI code agent."
eyebrow: "Security tools"
icon: "clipboard-check-outline"
---

# MCP implementation security review skill

The skill checks 12 baseline controls aligned with [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) and 7 remote code execution (RCE) classes. It maps all 10 [OWASP MCP Top 10, 2025 edition](../mcp/index.md) risks with file and line evidence and separates manual checks. See the [skill definition](https://github.com/microsoft/mcp-azure-security-guide/blob/main/skills/mcp-implementation-security-review/SKILL.md) for the full rule set.

## Install the skill

Install the skill with `npx` and the `skills` CLI:

```bash
npx skills add microsoft/mcp-azure-security-guide --skill mcp-implementation-security-review
```

## Run a security review

Run the skill:

1. Open your MCP server or client repository in an AI code agent with Agent Skills support.
2. Prompt the agent: "Review this MCP server for security against MCP-01 through MCP-12 and the OWASP MCP Top 10."
3. Inspect the protocol, control, RCE, and OWASP tables. Check every `NEEDS INVESTIGATION` item against your deployment and identity provider.

All server targets run all 7 RCE checks. Control scope depends on target type:

- **Network-exposed HTTP servers.** Scores `MCP-01` through `MCP-07`, applicable `MCP-09` through `MCP-12`, and all 10 OWASP risks. Marks `MCP-08` `N/A`.
- **Localhost HTTP servers.** Scores `Origin` under `MCP-01`, `MCP-06`, `MCP-07`, applicable `MCP-09`, `MCP-11`, `MCP-12`, and OWASP checks. Adds best-practice notes for other network controls.
- **Local stdio servers.** Evaluates `MCP-09`, `MCP-11`, and `MCP-12`. Marks `MCP-01` through `MCP-07` `N/A` with best-practice notes, plus `MCP-08`, `MCP-10` (unless tasks exist), and network-dependent OWASP risks (`MCP07:2025`, `MCP09:2025`) `N/A`.
- **MCP clients.** Evaluates `MCP-08`, `MCP-09`, `MCP-11`, `MCP-12`, received tokens, server legacy session ID refusal, and `MCP-07` cache isolation when caching results.
- **Gateways or proxies.** Evaluates `MCP-01` (audience and no token passthrough), `MCP-06` (intermediary headers), `MCP-07` (cache rules), `MCP-11`, and `MCP-12`.
- **Older protocol revisions.** Servers that target only 2025-11-25 or earlier get a Low issue, use legacy `MCP-02`, and mark 2026-07-28-only controls (`MCP-06`, `MCP-07`) as `N/A`. HTTP plus Server-Sent Events gets a Medium issue. Dual-revision servers run both branches. See [What's new](../whats-new.md).

## Baseline controls

The skill checks 12 controls:

| Control | Name | Checks |
|---|---|---|
| `MCP-01` | Identity isolation | Authenticates every inbound request, validates the audience (`aud`) claim, rejects invalid `Origin` with HTTP 403, and blocks token passthrough. |
| `MCP-02` | State handles, legacy sessions | Mints random opaque handles bound to the verified principal, returns HTTP 405 on `GET` and `DELETE`, and ignores inbound `Mcp-Session-Id`. |
| `MCP-03` | Rate limits | Enforces per-identity and per-handle runtime limits on discovery and invocation, with HTTP 429 and `Retry-After`. |
| `MCP-04` | Schema validation | Validates all tool arguments server-side with strict JSON Schema 2020-12 that rejects unspecified properties. |
| `MCP-05` | SDK-first | Uses a patched official MCP SDK for remote MCP servers, not custom transport. |
| `MCP-06` | Header consistency | Matches `MCP-Protocol-Version`, `Mcp-Method`, applicable `Mcp-Name`, and `Mcp-Param-*` to the JSON-RPC body, with HTTP 400 and `-32020` on mismatch. |
| `MCP-07` | Cache scope | Emits `ttlMs` and `cacheScope` on the 6 cacheable methods, sets `cacheScope: "private"` for user or tenant results, and never caches Multi Round-Trip Requests (MRTR) retries. |
| `MCP-08` | Client issuer | Runs RFC 9207 `iss` checks in MCP clients, binds pre-registered and legacy Dynamic Client Registration (DCR) credentials to the `issuer`, enforces PKCE `S256`, and sends RFC 8707 `resource`. |
| `MCP-09` | Secret and MRTR state | Uses URL-mode elicitation for secrets and verifies the authenticated user. Protects `requestState` integrity and single use wherever it affects authorization, resource access, or business logic. |
| `MCP-10` | Task authorization | Generates unguessable task IDs and checks caller ownership on every `tasks/get`, `tasks/update`, and `tasks/cancel`. |
| `MCP-11` | Schema `$ref` bounds | Disables automatic retrieval of network `$ref` URIs, rejects unresolved external references, and bounds third-party recursive or composed schemas. Servers that validate only their own static schemas are `N/A` for composition bounds. |
| `MCP-12` | Static MCP03 checks | Scans tool, prompt, and resource metadata for the 5 OWASP MCP03 static indicators and treats annotations as untrusted unless from trusted servers. Reports Critical `FAIL` for indicators 4, 5, or confirmed adversarial matches, `NEEDS INVESTIGATION` if ambiguous, and `PASS` for benign hints. |

## RCE and OWASP coverage

The skill checks every tool handler for 7 RCE classes:

- Command injection (CWE-78)
- Dynamic code evaluation (CWE-94, CWE-95)
- Unsafe deserialization (CWE-502)
- Path traversal (CWE-22)
- Server-side template injection (CWE-1336)
- Dependency hijacking (CWE-829)
- Server-side request forgery (CWE-918)

It maps observable evidence to all 10 [OWASP MCP Top 10, 2025 edition](../mcp/index.md) risks as `PASS`, `FAIL`, `NEEDS INVESTIGATION`, or `N/A`, and reuses baseline control results where applicable.

## Sample review output

!!! note "Illustrative example"
    This excerpt shows a fictional remote Streamable HTTP MCP server (`inventory-mcp-server`). Paths, lines, and statuses are placeholders.

### Protocol and transport (example)

| Check | Status | Severity | Justification |
|---|---|---|---|
| Target type | Server | - | `src/server.ts:12` registers HTTP MCP tools. |
| Target revisions | 2026-07-28 | - | `src/http/discover.ts:19` advertises `supportedVersions: ["2026-07-28"]`. |
| Transport | Network-exposed HTTP | - | `src/server.ts:44` binds `StreamableHttpServerTransport` on `0.0.0.0:8080`. |
| HTTP plus Server-Sent Events | PASS | - | No `SSEServerTransport` or `/sse` route. |
| Older revision | PASS | - | `src/http/version.ts:15` accepts only `2026-07-28`. |
| `server/discover` | PASS | - | `src/http/discover.ts:14` implements `server/discover`. |
| Unsupported version (HTTP 400, `-32022`) | PASS | - | `src/http/version.ts:22` returns HTTP 400, `-32022`, `data.supported`, and `data.requested`. |
| State model | State handles | - | `src/state/handles.ts:27` mints opaque handles and ignores `Mcp-Session-Id`. |

### Control summary (example)

| Control | Name | Status | Severity | Justification |
|---|---|---|---|---|
| `MCP-01` | Identity isolation | PASS | - | `src/auth/jwt.ts:42` checks `aud`. `src/http/origin.ts:18` returns HTTP 403 on bad `Origin`. |
| `MCP-02` | State handles | PASS | - | `src/state/handles.ts:27` uses `crypto.randomBytes(32)` and keys `${tenantId}:${userId}:${handleId}`. |
| `MCP-03` | Rate limits | NEEDS INVESTIGATION | Medium | `infra/apim-policy.xml:14` sets gateway throttling, but `src/server.ts` lacks runtime limits. |
| `MCP-06` | Header consistency | FAIL | High | `src/http/router.ts:61` dispatches `params.name` without `Mcp-Name` or `-32020`. |
| `MCP-08` | Client issuer | N/A | - | Server-only repository. |

### RCE summary (example)

| RCE class | Status | Severity | Justification |
|---|---|---|---|
| Command injection | AT RISK | Critical | `src/tools/export.ts:88` passes `args.filter` to shell `exec("csvtool --filter " + args.filter)`. |
| Path traversal | AT RISK | High | `src/tools/report.ts:53` passes `args.filename` to `fs.readFile` without a canonical base-path check. |
| SSRF | N/A | - | No caller-supplied URL calls. |

### OWASP summary (example)

| Risk | Status | Justification |
|---|---|---|
| `MCP01:2025` | PASS | No hardcoded secrets. `src/clients/storage.ts:12` uses managed identities for Azure resources. |
| `MCP05:2025` | FAIL | Shell injection at `src/tools/export.ts:88` reaches `exec()`. |
| `MCP07:2025` | FAIL | No `MCP-06` check at `src/http/router.ts:61`. |

### Manual follow-ups (example)

- Confirm external sidecar or middleware runtime rate limits (`MCP-03`).
- Verify Microsoft Entra ID app scopes and Conditional Access (`MCP02:2025`, `MCP07:2025`).

## Next steps

Act on your review:

- Apply Azure mitigations from the [OWASP MCP Top 10](../mcp/index.md) for failed controls.
- Check [What's new](../whats-new.md) for 2025-11-25 legacy flags.
- Complete the [minimum safe baseline](../start/baseline.md) before production.

