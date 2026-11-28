---
summary: "Govern Model Context Protocol (MCP) extensions with stage rules, an Azure API Center inventory, and deprecation schedules."
eyebrow: "Adoption · Govern"
icon: "puzzle-check"
journey: govern
---

# Extensions governance

<!-- guide:journey -->

**Who this is for.** Microsoft Azure architects, reviewers, and governance leads set stage policies, inventory MCP servers, and schedule deprecation migrations here.

## How MCP extensions work

Model Context Protocol (MCP) specification 2026-07-28 added the `extensions` capability field via Specification Enhancement Proposal (SEP) SEP-2133, merged 2026-01-26. MCP clients and MCP servers negotiate `{vendor-prefix}/{extension-name}` extensions per request:

- Official extensions use `io.modelcontextprotocol`, such as `io.modelcontextprotocol/tasks` and `io.modelcontextprotocol/enterprise-managed-authorization`.
- Third-party extensions use the vendor's reversed domain name.

MCP clients declare them in `_meta["io.modelcontextprotocol/clientCapabilities"].extensions`, and MCP servers advertise them in [`server/discover`](https://modelcontextprotocol.io/specification/2026-07-28/server/discover). Both sides disable extensions by default at every stage and require developer opt-in. See [MCP Extensions overview](https://modelcontextprotocol.io/extensions/overview) for the live list.

!!! spec "Changed in 2026-07-28"

    Specification 2026-07-28 moved Tasks to `io.modelcontextprotocol/tasks` (SEP-2663) and added `extensions` (SEP-2133). [SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle), merged 2026-10-29, added Experimental, Beta, and Stable stages after release, so the 2026-07-28 changelog omits them. See [What's new](../whats-new.md).

## Extension lifecycle stages

[SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle) defines three official extension stages. Track MCP stages separately from Azure release status.

| Stage | Current official extensions | Production policy |
|---|---|---|
| Stable | OAuth Client Credentials, [Enterprise-Managed Authorization](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization), MCP Apps | Allow after security review and registration |
| Beta | [MCP Tasks](https://modelcontextprotocol.io/extensions/tasks/overview) ("Beta, to Core"), Skills, Server Cards, Events (SEP-3415) | Block by default. Time-bound documented exception only |
| Experimental | Interceptors, tool-annotations | Prohibit in production |

Two extensions need Azure checks:

- **Enterprise-Managed Authorization.** The MCP project declared `io.modelcontextprotocol/enterprise-managed-authorization` Stable on 2026-06-18 and published revision 2026-07-28 on 2026-10-23. That stage tracks MCP maturity, not Microsoft Entra ID support. See [Enterprise-Managed Authorization](enterprise/identity-and-governance.md#enterprise-managed-authorization) for Azure alternatives.
    - **Entra ID support today.** [[cap:entra-ema-id-jag]]
- **MCP Tasks.** `io.modelcontextprotocol/tasks` is Beta, so Stable-only policies block it.
    - **Microsoft Foundry support today.** [[cap:foundry-mcp-tasks]]

## Production extension policy

Block unapproved MCP extensions by default across all production environments:

- **Allow only reviewed Stable extensions.** Review every Stable extension for security before production use on an MCP server or MCP host. Check sandbox and content security controls for client-facing extensions such as MCP Apps. MCP Apps runs in a sandboxed iframe with `_meta.ui.csp`.
- **Require Beta exceptions.** Record an exception with an owner, review date, and compensating controls for any Beta extension such as `io.modelcontextprotocol/tasks`. Enforce both SEP-2663 rules on Tasks: unguessable task IDs with sufficient entropy, and authentication and authorization on every `tasks/get`, `tasks/update`, and `tasks/cancel` call. Set time-to-live (TTL) and polling rate limits, which this guide recommends although the specification leaves them optional. See [Tasks extension security](build/tasks-security.md).
- **Block Experimental and unreviewed vendor extensions.** Reject Experimental extensions in production. Require third-party `{vendor-prefix}/{extension-name}` vendors to publish a source specification, security model, and deprecation commitment before review.

## Inventory extensions in Azure API Center

Register approved remote and local MCP servers in API Center via the [Azure API Center MCP registration guide](https://learn.microsoft.com/en-us/azure/api-center/register-discover-mcp-server). The registration steps lack owner and extension fields. Define custom owner and extension metadata and assign it to APIs. Then record each server's owner and `server/discover` `extensions`.

Pair the registry with metadata, discovery, and enforcement:

- **Custom metadata.** [[cap:api-center-custom-metadata]]
- **Private registry.** [[cap:api-center-mcp-registry]]
- **Foundry discovery.** [[cap:foundry-private-tool-catalog]]
- **Foundry endpoint enforcement.** [[cap:azure-policy-foundry-mcp-tools]]
- **Gateway tool controls.** [[cap:ai-gateway-tool-controls]]
- **Gateway protocol enforcement.** [[cap:ai-gateway-mcp-2026-07-28]]

!!! warning "Platform limits on registry and extension enforcement"

    Use API Center as an inventory, not a runtime extension firewall. Neither API Center nor Foundry has a tenant-wide "allow all" MCP switch. [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-mcp-usage/restrict-based-on-registry) offers "Restrict MCP access to registry servers" in public preview, but GitHub recommends its generally available `managed-settings.json` allowlist. Visual Studio Code gates MCP access with `chat.mcp.access`.

    Do not treat the preview public [MCP Registry](https://modelcontextprotocol.io/registry/about) as security approval. Its [minimal moderation policy](https://modelcontextprotocol.io/registry/moderation-policy) removes only illegal content, malware, spam, and broken servers. Vulnerable servers stay listed.

## Track deprecation windows

Specification 2026-07-28 introduced the [feature lifecycle and deprecation policy](https://modelcontextprotocol.io/community/feature-lifecycle) through SEP-2596, tracked in the [deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated). [SEP-3398](https://modelcontextprotocol.io/seps/3398-release-cycle-updates) sets March and September releases, with 2027-03-30 and 2027-09-28 planned next. Core Maintainers decide removals, so dates show earliest eligibility only.

| Feature or transport | Status in 2026-07-28 | Earliest removal eligibility | Required action |
|---|---|---|---|
| HTTP plus Server-Sent Events | Deprecated 2025-03-26, reclassified by SEP-2596 | Eligible now (3 months after SEP-2596 Final on 2026-05-18) | Migrate to Streamable HTTP now |
| Dynamic Client Registration (DCR) | Deprecated in 2026-07-28 | First release on or after 2027-07-28, targeted for 2027-09-28 | Plan migration to Client ID Metadata Documents (CIMD) or pre-registration |
| Roots, Sampling, and Logging | Deprecated in 2026-07-28 (SEP-2577) | First release on or after 2027-07-28, targeted for 2027-09-28 | Roots: pass files or directories via tool parameters, resource URIs, or server configuration. Sampling: call LLM provider APIs directly. Logging: log to `stderr` on `stdio` servers and use OpenTelemetry |
| `initialize`, `Mcp-Session-Id`, Server-Sent Events resumability, `ping`, `logging/setLevel` | Removed in 2026-07-28 (`initialize`, `Mcp-Session-Id` via SEP-2567, SEP-2575) | Removed | Upgrade 2025-11-25 or older servers and implement `server/discover` |

!!! warning "Security exception to the 12-month window"

    Keep API Center current to find affected servers fast. Active security risks can cut the 12-month minimum deprecation window to 90 days.

Follow [Migration guidance](migration-guidance.md) to add `server/discover`, pin protocol versions, and test `UnsupportedProtocolVersionError` (`-32022`).

## Governance checklist

Verify before production:

- [ ] Publish a written policy that allows only reviewed Stable extensions and blocks Experimental ones.
- [ ] Record a time-bound exception with an owner, review date, and compensating controls for any Beta extension such as `io.modelcontextprotocol/tasks`.
- [ ] Register every approved remote and local MCP server in [[svc:api-center]] and record the `extensions` each server advertises in `server/discover`.
- [ ] Enforce approved servers via [[svc:azure-policy]] for Foundry and [[svc:ai-gateway]] tool controls.
- [ ] Audit the inventory for HTTP plus Server-Sent Events endpoints and migrate them to Streamable HTTP now.
- [ ] Schedule migrations off DCR, Roots, Sampling, and Logging before the 2027-07-28 eligibility date.
- [ ] Verify every MCP server serves `server/discover` and rejects unsupported versions with HTTP `400` and `-32022`.

## Related risks

Review these OWASP MCP Top 10, 2025 edition risks:

- [[risk:MCP04]] for third-party supply-chain controls.
- [[risk:MCP09]] to block shadow MCP servers and unapproved endpoints.
- [[risk:MCP02]] to limit tool and extension privileges.
- [[risk:MCP07]] for authentication and CIMD controls.

