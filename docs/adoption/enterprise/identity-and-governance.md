---
summary: "Govern agent identities with Microsoft Entra Agent ID, evaluate Enterprise-Managed Authorization, and layer controls across Azure."
eyebrow: "Adoption · Operate"
icon: shield-account
journey: operate
---

# Identity and governance for enterprise MCP

<!-- guide:journey -->

**Who this is for.** Identity architects and security engineers use this page to assign distinct identities to agents, apply Conditional Access, evaluate Enterprise-Managed Authorization, and layer controls across Azure.

## Why agent identity requires more than API authentication

Traditional APIs serve predictable callers such as web applications, mobile applications, and backend services. MCP servers receive requests from agents whose tool choices and parameters depend on untrusted inputs:

- User prompts that may carry hostile instructions.
- Tool descriptions that an attacker may poison or alter.
- Outputs from earlier tool calls that may inject untrusted data.

Authentication alone does not stop an authorized agent from acting on tainted context. Verify five dimensions before running a sensitive operation:

- **Identity.** Identify the user, agent, and MCP client behind the request.
- **Authorization.** Confirm that the caller holds the required tool and data scopes.
- **Context.** Inspect what data the agent read and which tools it called earlier.
- **Intent.** Check that the requested tool call matches the user's task.
- **Approval.** Require human confirmation before high-impact actions run.

## Microsoft Entra Agent ID

Microsoft Entra ID models each agent as a single-tenant service principal with a dedicated `agent` subtype through [[cap:entra-agent-id-platform]]. This platform shipped to all tenants in April 2026. Entra ID documentation advises against using traditional service principals for AI agents.

Extending Entra ID security and observability features to agents requires [[cap:agent-365-commercial]].

### Agent identity blueprints

An agent identity blueprint is a template that holds credentials and settings for one or more agent identities. Apply three rules when you configure blueprints:

- Target blueprints in Conditional Access policies so each policy covers every agent identity created from that blueprint, including identities provisioned later.
- Authenticate blueprints with a managed identity federated credential in production, never with blueprint client secrets.
- Configure local public-client agents with [[cap:entra-agent-blueprint-modes]] and [[cap:entra-local-agent-signin]].

### Conditional Access for agents

Allow only approved agent identities and blueprints with [[cap:entra-ca-agent-identities]], and block high-risk autonomous agents with [[cap:entra-ca-agent-risk]]. Microsoft consolidates agent policy setup in [Secure autonomous agents with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-autonomous-agents). See [[risk:MCP07]] for identity and blueprint configuration.

!!! warning "Agent identity policies do not cover delegated user flows"

    A Conditional Access policy that targets an agent identity does not evaluate requests the agent makes on behalf of a signed-in user. Entra ID evaluates delegated on-behalf-of requests against the signed-in user's Conditional Access policies instead. See [Conditional Access for agent identities](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id).

## Enterprise-Managed Authorization

!!! note "Extension status"

    The Enterprise-Managed Authorization extension, `io.modelcontextprotocol/enterprise-managed-authorization`, is a Stable official MCP extension outside the core specification. The MCP project declared it stable on 2026-06-18 and published its dated 2026-07-28 revision on 2026-10-23. It was introduced alongside MCP specification 2025-11-25 as a Specification Enhancement Proposal (SEP), SEP-990. See [What's new](../../whats-new.md) for the full specification timeline.

Enterprise-Managed Authorization lets an enterprise identity provider govern MCP OAuth grants and revocation centrally instead of prompting users per server:

1. The MCP client exchanges its user identity assertion at the enterprise identity provider through an RFC 8693 token exchange with `requested_token_type` set to `urn:ietf:params:oauth:token-type:id-jag`. The identity provider returns an Identity Assertion JWT Authorization Grant (ID-JAG), which is defined in an IETF Internet-Draft.
2. The MCP client presents the ID-JAG to the MCP server's authorization server as an RFC 7523 `jwt-bearer` grant.
3. The authorization server validates the ID-JAG against the trusted identity provider and issues a scoped access token for the MCP server.

!!! warning "Microsoft Entra ID support for ID-JAG is not yet verified"

    No Microsoft Learn page confirms [[cap:entra-ema-id-jag]]. A [2026-07-16 Microsoft blog post](https://techcommunity.microsoft.com/blog/appsonazureblog/mcp-enterprise-authorization-is-here-%E2%80%94-what-entra-and-app-service-can-do-today/4537433) notes that the Entra ID and Azure App Service path does not issue ID-JAGs. The MCP project's [Enterprise-Managed Authorization implementation list](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization) names Okta, Ping Identity, Auth0, Descope, and other providers, not Entra ID. Live `/oauth21/2026-08` discovery metadata advertises the token type, but treat ID-JAG issuance in Entra ID as unverified until Microsoft publishes formal support documentation.

Microsoft Learn also does not document [[cap:entra-rfc8693-token-exchange]]. For delegated downstream API calls from an MCP server on Azure, use [[cap:entra-obo]]. Validate the incoming token's audience (`aud`) claim against your MCP server before calling the On-Behalf-Of endpoint. If Entra ID returns a Conditional Access claims challenge as an HTTP `401` response with a `WWW-Authenticate` header, relay it to the MCP client.

## Layered control strategy

No single control stops every agent failure mode. Layer controls across four boundaries so the next layer catches a bypass in the one before it:

| Layer | Controls | Azure services |
|---|---|---|
| 1. Gateway | Entra ID token validation, rate limits, IP restrictions, per-server tool lists | [[svc:apim]], [[svc:ai-gateway]] |
| 2. Capability | Tool-level authorization, data sensitivity checks, human approval for writes | MCP server code, [[svc:entra-agent-id]], [[svc:foundry]] |
| 3. Data | Per-item authorization in your data layer, sensitivity classification, private network access | [[svc:cosmos-db]], [[svc:purview]], [[svc:private-link]] |
| 4. Audit and monitoring | Structured tool telemetry, centralized queries, threat detection alerts | [[svc:app-insights]], [[svc:log-analytics]], [[svc:sentinel]] |

## Identity and governance checklist

Confirm these identity and governance controls before production rollout:

- [ ] Provision dedicated [[svc:entra-agent-id]] identities and blueprints instead of shared traditional service principals.
- [ ] Replace blueprint client secrets with managed identity federated credentials before production rollout.
- [ ] Apply Conditional Access policies to autonomous agent blueprints and maintain user Conditional Access policies for delegated flows.
- [ ] Use [[svc:entra-id]] On-Behalf-Of flows for downstream API calls instead of token passthrough or undocumented RFC 8693 grants.
- [ ] Enforce independent authorization checks at the gateway, MCP server, and data store layers.

## Related risks and next steps

Related risks: [[risk:MCP01]] [[risk:MCP02]] [[risk:MCP07]] [[risk:MCP08]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Lessons on access control and data protection](lessons-access-and-data.md).
