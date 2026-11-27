---
summary: "Govern agents with Microsoft Entra Agent ID, evaluate Enterprise-Managed Authorization, and layer Azure controls."
eyebrow: "Adoption · Operate"
icon: shield-account
journey: operate
---

# Identity and governance for enterprise MCP

<!-- guide:journey -->

**Who this is for.** Identity architects and security engineers govern agent identities, apply Conditional Access, and layer controls.

## Why agent identity requires more than API authentication

Unlike predictable web, mobile, or backend API callers, MCP agents pick tools and parameters from untrusted inputs:

- User prompts that may carry hostile instructions.
- Tool descriptions attackers may poison or alter.
- Prior tool outputs that may inject untrusted data.

Authentication alone does not stop an authorized agent that uses tainted context. Verify five dimensions before each sensitive operation:

- **Identity.** Identify the user, agent, and MCP client.
- **Authorization.** Confirm the caller holds the required tool and data scopes.
- **Context.** Inspect the data the agent read and its prior tool calls.
- **Intent.** Confirm the tool call matches the user's task.
- **Approval.** Check whether a high-impact action needs human confirmation.

## Microsoft Entra Agent ID

Microsoft Entra ID models each agent as a single-tenant service principal with an `agent` subtype. Provision agents via [[cap:entra-agent-id-platform]]. It shipped to all tenants in April 2026. Entra ID documentation advises against traditional service principals for AI agents.

Entra ID agent security and observability require [[cap:agent-365-commercial]].

### Agent identity blueprints

An agent identity blueprint is a template that holds credentials and settings for one or more agent identities. Follow three rules:

- Target blueprints in Conditional Access so each policy covers all current and future identities from that blueprint.
- Authenticate production blueprints with a managed identity federated credential, never client secrets.
- Configure local public-client agents with [[cap:entra-agent-blueprint-modes]] and [[cap:entra-local-agent-signin]].

### Conditional Access for agents

Allow only approved agents and blueprints with [[cap:entra-ca-agent-identities]]. Block high-risk autonomous agents with [[cap:entra-ca-agent-risk]]. See [Secure autonomous agents with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-autonomous-agents) for policy setup. See [[risk:MCP07]] for identity and blueprint configuration.

!!! warning "Agent identity policies do not cover delegated user flows"

    Keep user Conditional Access policies for delegated flows. Agent identity policies do not evaluate requests on behalf of a signed-in user. Entra ID applies the signed-in user's policies to delegated on-behalf-of requests instead. See [Conditional Access for agent identities](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id).

## Enterprise-Managed Authorization

!!! note "Extension status"

    `io.modelcontextprotocol/enterprise-managed-authorization` is a Stable official MCP extension outside the core specification. It began as a Specification Enhancement Proposal (SEP), SEP-990, with MCP specification 2025-11-25. The MCP project declared it stable on 2026-06-18 and published revision 2026-07-28 on 2026-10-23. See [What's new](../../whats-new.md).

Enterprise-Managed Authorization lets an enterprise identity provider govern MCP OAuth grants and revocation centrally without per-server prompts:

1. The MCP client exchanges its user identity assertion via RFC 8693 at the identity provider with `requested_token_type` set to `urn:ietf:params:oauth:token-type:id-jag`. The provider returns an Identity Assertion JWT Authorization Grant (ID-JAG), defined in an IETF Internet-Draft.
2. The MCP client sends the ID-JAG to the MCP server's authorization server as an RFC 7523 `jwt-bearer` grant.
3. The authorization server validates the ID-JAG against the trusted identity provider and issues a scoped access token for the MCP server.

!!! warning "Microsoft Entra ID support for ID-JAG is not yet verified"

    Treat Entra ID ID-JAG issuance as unverified until Microsoft publishes formal support documentation. No Microsoft Learn page confirms [[cap:entra-ema-id-jag]]. Live `/oauth21/2026-08` discovery metadata advertises the token type. A [2026-07-16 Microsoft blog post](https://techcommunity.microsoft.com/blog/appsonazureblog/mcp-enterprise-authorization-is-here-%E2%80%94-what-entra-and-app-service-can-do-today/4537433) notes the Entra ID and Azure App Service path does not issue ID-JAGs. The MCP [Enterprise-Managed Authorization implementation list](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization) names Okta, Ping Identity, Auth0, Descope, and other providers, not Entra ID.

Microsoft Learn does not document [[cap:entra-rfc8693-token-exchange]]. For delegated downstream API calls from an MCP server on Azure, use [[cap:entra-obo]]. Validate the caller token's audience (`aud`) claim against your MCP server before you call the On-Behalf-Of endpoint. Relay Conditional Access claims challenges to the MCP client as HTTP `401` with a `WWW-Authenticate` header.

## Layered control strategy

Layer controls across four boundaries so each layer catches a prior bypass:

| Layer | Controls | Azure services |
|---|---|---|
| 1. Gateway | Entra ID token validation, rate limits, IP restrictions, per-server tool lists | [[svc:apim]], [[svc:ai-gateway]] |
| 2. Capability | Tool authorization, data sensitivity checks, human write approval | MCP server code, [[svc:entra-agent-id]], [[svc:foundry]] |
| 3. Data | Per-item data-layer authorization, sensitivity classification, private network access | [[svc:cosmos-db]], [[svc:purview]], [[svc:private-link]] |
| 4. Audit and monitoring | Structured tool telemetry, central queries, threat alerts | [[svc:app-insights]], [[svc:log-analytics]], [[svc:sentinel]] |

## Identity and governance checklist

Confirm these controls before rollout:

- [ ] Provision dedicated [[svc:entra-agent-id]] identities and blueprints, not shared traditional service principals.
- [ ] Replace blueprint client secrets with managed identity federated credentials.
- [ ] Apply Conditional Access to autonomous agent blueprints and keep user policies for delegated flows.
- [ ] Use [[svc:entra-id]] On-Behalf-Of for downstream API calls, not token passthrough or undocumented RFC 8693 grants.
- [ ] Enforce independent authorization at the gateway, MCP server, and data layers.

## Related risks and next steps

Related risks: [[risk:MCP01]], [[risk:MCP02]], [[risk:MCP07]], [[risk:MCP08]]

Continue to [Lessons on access control and data protection](lessons-access-and-data.md), or return to [Enterprise patterns](../enterprise-patterns.md).
