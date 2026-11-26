---
summary: "Govern Model Context Protocol (MCP) extensions in production by enforcing lifecycle stage rules, inventorying approved extensions in Azure API Center, and tracking deprecation windows."
eyebrow: "Adoption · Govern"
icon: "puzzle-check"
journey: govern
---

# Extensions governance

<!-- guide:journey -->

**Who this is for.** This page is for platform architects, security reviewers, and governance leads who run MCP servers on Azure. After reading this page, you can:

- Define a production policy for MCP extension lifecycle stages and documented exceptions.
- Inventory approved MCP servers and their declared extensions in Azure API Center.
- Track specification deprecation windows and schedule migrations before removal eligibility dates.

## How MCP extensions work

Model Context Protocol (MCP) specification 2026-07-28 introduced the `extensions` capability field through SEP-2133 (a Specification Enhancement Proposal), merged on 2026-01-26. Clients and servers negotiate extensions explicitly on each interaction rather than enabling optional behavior by default.

An MCP extension uses a vendor-prefixed identifier in the format `{vendor-prefix}/{extension-name}`:

- Official extensions maintained by the MCP project use `io.modelcontextprotocol` as the prefix, such as `io.modelcontextprotocol/tasks` and `io.modelcontextprotocol/enterprise-managed-authorization`.
- Third-party extensions use a reversed domain name controlled by the vendor.

Clients declare supported extensions in `_meta["io.modelcontextprotocol/clientCapabilities"].extensions` on every request. Servers advertise the extensions they support in [`server/discover`](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) responses. Extensions are disabled by default at every stage and require explicit developer opt-in on both sides. See the [MCP Extensions overview](https://modelcontextprotocol.io/extensions/overview) for the live list of official extensions.

!!! spec "Changed in 2026-07-28"

    Specification 2026-07-28 moved Tasks out of core into the `io.modelcontextprotocol/tasks` extension (SEP-2663) and added the `extensions` capability field (SEP-2133). The three lifecycle stages (Experimental, Beta, and Stable) were added after the release by [SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle), merged on 2026-10-29, so they do not appear in the 2026-07-28 changelog. See [What's new](../whats-new.md) for the full timeline.

## Extension lifecycle stages

[SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle) assigns every official MCP extension to one of three stages. Governance teams must distinguish between an extension's MCP specification stage and the release status of the Azure service that implements it.

| Stage | Current official extensions | Production policy |
|---|---|---|
| Stable | OAuth Client Credentials, [Enterprise-Managed Authorization](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization), MCP Apps | Allowed after security review and inventory registration |
| Beta | [MCP Tasks](https://modelcontextprotocol.io/extensions/tasks/overview) (marked "Beta, to Core"), Skills, Server Cards, Events (SEP-3415) | Blocked by default. Requires a time-bound documented exception |
| Experimental | Interceptors, tool-annotations | Prohibited in production |

Two official extensions need extra care on Azure:

- **Enterprise-Managed Authorization.** The MCP project declared `io.modelcontextprotocol/enterprise-managed-authorization` Stable on 2026-06-18 and published its dated 2026-07-28 revision on 2026-10-23. That stage reflects MCP maturity, not Microsoft Entra ID support. Microsoft Entra ID support is [[cap:entra-ema-id-jag]]. See [Enterprise-Managed Authorization](enterprise/identity-and-governance.md#enterprise-managed-authorization) for alternatives on Azure.
- **MCP Tasks.** `io.modelcontextprotocol/tasks` is Beta in the MCP project, so a strict policy that allows only Stable extensions excludes it. Status on Microsoft Foundry: [[cap:foundry-mcp-tasks]]

## Production extension policy

Enforce a default-deny posture for MCP extensions across all production environments:

- **Allow only reviewed Stable extensions.** Require a security review before enabling any Stable extension in a production MCP server or MCP host. Verify sandbox and content security controls for client-facing extensions such as MCP Apps, which runs in a sandboxed iframe configured with `_meta.ui.csp`.
- **Require documented exceptions for Beta extensions.** When a workload needs a Beta extension such as `io.modelcontextprotocol/tasks`, record an exception with an owner, a review date, and compensating controls. For Tasks, enforce the two specification requirements from SEP-2663: generate unguessable task IDs with sufficient entropy, and run authentication and authorization checks on every `tasks/get`, `tasks/update`, and `tasks/cancel` request. Add guide-recommended time-to-live limits and polling rate limits even though the extension specification leaves them optional. See [Tasks extension security](build/tasks-security.md) for implementation details.
- **Block Experimental and unreviewed vendor extensions.** Reject Experimental extensions in production builds. Require any third-party `{vendor-prefix}/{extension-name}` extension to publish its source specification, security model, and deprecation commitment before review.

## Inventory extensions in Azure API Center

Use Azure API Center as your private registry of approved remote and local MCP servers. Register each server as the [Azure API Center MCP registration guide](https://learn.microsoft.com/en-us/azure/api-center/register-discover-mcp-server) shows. You can record each server's owner and the `extensions` its `server/discover` response advertises using [[cap:api-center-custom-metadata]], because API Center registers MCP servers as API entries of type MCP. The MCP registration steps do not list custom metadata fields directly, so define the properties on the API entity type first and keep sensitive text out of property names.

Pair the inventory with catalog discovery and runtime enforcement:

- Private registry: [[cap:api-center-mcp-registry]]
- Foundry discovery: [[cap:foundry-private-tool-catalog]]
- Foundry endpoint enforcement: [[cap:azure-policy-foundry-mcp-tools]]
- Gateway tool controls: [[cap:ai-gateway-tool-controls]]
- Gateway protocol enforcement: [[cap:ai-gateway-mcp-2026-07-28]]

!!! warning "Platform limits on registry and extension enforcement"

    Azure API Center provides an enterprise inventory, not a runtime extension firewall. Neither API Center nor Foundry exposes a tenant-wide "allow all" MCP switch to turn off. The "Restrict MCP access to registry servers" policy belongs to [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-mcp-usage/restrict-based-on-registry) (public preview in GitHub), and Visual Studio Code uses the `chat.mcp.access` setting.

    Do not treat presence in the public [MCP Registry](https://modelcontextprotocol.io/registry/about) as security approval. The public registry is in preview and follows a [minimal moderation policy](https://modelcontextprotocol.io/registry/moderation-policy) that removes only illegal content, malware, spam, and broken servers. Vulnerable servers remain listed.

## Track deprecation windows

Specification 2026-07-28 introduced a formal [feature lifecycle and deprecation policy](https://modelcontextprotocol.io/community/feature-lifecycle) through SEP-2596, tracked in the [deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated). Under [SEP-3398](https://modelcontextprotocol.io/seps/3398-release-cycle-updates), MCP targets March and September releases, with 2027-03-30 and 2027-09-28 as the next planned targets. Removal is a Core Maintainer decision, so the dates below mark earliest removal eligibility rather than guaranteed removal dates.

| Feature or transport | Status in 2026-07-28 | Earliest removal eligibility | Required action |
|---|---|---|---|
| HTTP plus Server-Sent Events | Deprecated since 2025-03-26, reclassified by SEP-2596 | Eligible now (3 months after SEP-2596 reached Final on 2026-05-18) | Migrate to Streamable HTTP immediately |
| Dynamic Client Registration (DCR) | Deprecated in 2026-07-28 | First revision released on or after 2027-07-28 (the first release targeted on or after that date is 2027-09-28) | Plan migration to Client ID Metadata Documents (CIMD) or pre-registration |
| Roots, Sampling, and Logging | Deprecated in 2026-07-28 (SEP-2577) | First revision released on or after 2027-07-28 (the first release targeted on or after that date is 2027-09-28) | Roots: pass directories or files through tool parameters, resource URIs, or server configuration. Sampling: call LLM provider APIs directly. Logging: log to `stderr` for `stdio` servers and use OpenTelemetry |
| `initialize`, `Mcp-Session-Id`, Server-Sent Events resumability, `ping`, `logging/setLevel` | Removed in 2026-07-28 (`initialize` and `Mcp-Session-Id` by SEP-2567 and SEP-2575) | Already removed | Upgrade servers that require `initialize` (2025-11-25 or older revision) and implement `server/discover` |

!!! warning "Security exception to the 12-month window"

    The standard 12-month minimum deprecation window can shrink to 90 days when an active security risk requires faster removal. Keep your API Center inventory current so you can identify affected servers before an accelerated deadline.

Follow [Migration guidance](migration-guidance.md) to implement `server/discover`, pin supported protocol versions, and test `UnsupportedProtocolVersionError` (`-32022`) handling across your fleet.

## Governance checklist

Verify these controls before approving MCP extensions for production:

- [ ] Publish a written policy that permits only reviewed Stable MCP extensions in production and blocks Experimental extensions.
- [ ] Require a time-bound exception with an owner and compensating controls for any Beta extension, including `io.modelcontextprotocol/tasks`.
- [ ] Register every approved remote and local MCP server in [[svc:api-center]] and record the `extensions` each server advertises in `server/discover`.
- [ ] Configure [[svc:azure-policy]] for Foundry MCP endpoints and [[svc:ai-gateway]] tool controls to enforce approved servers at runtime.
- [ ] Audit your inventory for HTTP plus Server-Sent Events endpoints and migrate them to Streamable HTTP now.
- [ ] Schedule migrations off Dynamic Client Registration, Roots, Sampling, and Logging before the 2027-07-28 eligibility date.
- [ ] Verify that every server implements `server/discover` and rejects unsupported versions with HTTP 400 and error code `-32022`.

## Related risks

- [[risk:MCP04]] for supply-chain controls over third-party servers and extensions.
- [[risk:MCP09]] for preventing shadow MCP servers and unapproved endpoints.
- [[risk:MCP02]] for restricting tool and extension privileges.
- [[risk:MCP07]] for authentication and CIMD controls.

