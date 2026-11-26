---
summary: "How to govern agent identities with Microsoft Entra Agent ID, understand Enterprise-Managed Authorization, and layer enterprise controls."
eyebrow: "Adoption · Operate"
journey: operate
---

# Identity and governance for enterprise MCP

<!-- guide:journey -->

This page is for identity architects and security engineers who need to assign distinct identities to agents, apply Conditional Access, evaluate Enterprise-Managed Authorization, and layer controls across Azure.

## Why agent identity requires more than API authentication

Traditional APIs serve predictable callers such as web applications, mobile applications, and backend services. MCP servers receive requests from agents whose tool choices and parameters are influenced by:

- User prompts that may contain hostile instructions.
- Tool descriptions that may be tampered with or poisoned.
- Context returned by earlier tool calls that may carry untrusted data.

Authentication alone does not protect a server against an authorized agent acting on tainted context. Enterprise deployments verify five dimensions on sensitive operations:

1. **Identity:** Which user, agent, and MCP client initiated the request.
2. **Authorization:** Which tools and data scopes that identity may invoke.
3. **Context:** What data the agent has read and which tools it called earlier.
4. **Intent:** Whether the requested tool call matches the user's task.
5. **Approval:** Whether a human must confirm a high-impact action before execution.

## Microsoft Entra Agent ID

[[cap:entra-agent-id-platform]] shipped to all Microsoft Entra ID tenants in April 2026. It models each agent as a single-tenant service principal with a dedicated `agent` subtype. Microsoft Entra ID documentation advises against using traditional service principals for AI agents.

Extending Entra security and observability features to agents requires [[cap:agent-365-commercial]] (available for Commercial tenants since 2026-05-01 through Microsoft 365 E7 or as an add-on to E5, A5, and Business Premium).

### Agent identity blueprints

An agent identity blueprint is a template that holds credentials and settings for one or more agent identities:

- A Conditional Access policy targeting a blueprint automatically applies to every agent identity created from it, including identities provisioned later.
- Never use blueprint client secrets in production. Authenticate blueprints with a managed identity federated credential instead.
- [[cap:entra-agent-blueprint-modes]] and [[cap:entra-local-agent-signin]] support local public-client agents, which require immutable single-instance mode (`isSingleInstance`) configured through Microsoft Graph beta.

### Conditional Access for agents

[[cap:entra-ca-agent-identities]] requires Microsoft 365 E7, or Microsoft Agent 365 paired with Entra ID P1 or E3. Microsoft consolidates agent policy configuration into one workflow in [Secure autonomous agents with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-autonomous-agents), covering two core controls:

- Allowlisting approved autonomous agents and blueprints.
- Blocking high-risk agent identities using [[cap:entra-ca-agent-risk]], which requires Entra ID P2 or Microsoft 365 E5 in addition to Agent 365.

!!! warning "Agent identity policies do not cover delegated user flows"

    Selecting an agent identity as the subject of a Conditional Access policy does not evaluate requests the agent makes on behalf of a signed-in user. Delegated on-behalf-of requests are evaluated against the signed-in user's Conditional Access policies instead. See [Conditional Access for agent identities](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id).

## Enterprise-Managed Authorization

!!! spec "Changed in 2026-07-28"

    Enterprise-Managed Authorization (`io.modelcontextprotocol/enterprise-managed-authorization`) is a Stable official MCP extension, declared stable on 2026-06-18 with its dated 2026-07-28 revision published on 2026-10-23. It was introduced alongside 2025-11-25 as Specification Enhancement Proposal (SEP) SEP-990 and lives outside the core specification. See [What's new](../../whats-new.md) for the full specification timeline.

Enterprise-Managed Authorization lets an enterprise identity provider govern MCP OAuth grants and revocation centrally instead of relying on per-server user consent prompts:

1. The MCP client exchanges its user identity assertion at the enterprise identity provider using an RFC 8693 token exchange (`requested_token_type` set to `urn:ietf:params:oauth:token-type:id-jag`) to obtain an Identity Assertion JWT Authorization Grant (ID-JAG, defined in an IETF Internet-Draft).
2. The MCP client presents that ID-JAG to the MCP server's authorization server as an RFC 7523 `jwt-bearer` grant.
3. The authorization server validates the ID-JAG against the trusted identity provider and issues a scoped access token for the MCP server.

!!! warning "Microsoft Entra ID support for ID-JAG is not yet verified"

    [[cap:entra-ema-id-jag]] is not documented as supported. No Microsoft Learn page confirms that Microsoft Entra ID issues ID-JAG tokens for Enterprise-Managed Authorization, a 2026-07-16 Microsoft blog notes that the Entra ID and App Service path does not issue ID-JAGs, and the MCP project's [Enterprise-Managed Authorization implementation list](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization) names Okta, Ping Identity, Auth0, Descope, and other providers, not Entra ID. Although live `/oauth21/2026-08` discovery metadata advertises the token type, treat ID-JAG issuance in Entra ID as unverified until Microsoft publishes formal support documentation.

Similarly, [[cap:entra-rfc8693-token-exchange]] is not documented on Microsoft Learn. For delegated downstream API calls from an MCP server on Azure today, use [[cap:entra-obo]]. Validate the incoming token's `aud` claim against your MCP server before calling the On-Behalf-Of endpoint, and relay any Conditional Access claims challenges (`401` with `WWW-Authenticate`) back to the client.

## Layered control strategy

No single control stops every agent failure mode. Layer controls across four boundaries so that a bypass in one layer is caught by the next:

| Layer | Controls | Azure services |
|---|---|---|
| 1. Gateway | Entra ID token validation, rate limits, IP restrictions, per-server tool lists | [[svc:apim]], [[svc:ai-gateway]] |
| 2. Capability | Tool-level authorization, data sensitivity checks, human approval for writes | MCP server code, [[svc:entra-agent-id]], [[svc:foundry]] |
| 3. Data | Row-level security, sensitivity classification, private network access | [[svc:cosmos-db]], [[svc:purview]], [[svc:private-link]] |
| 4. Audit and monitoring | Structured tool telemetry, centralized queries, threat detection alerts | [[svc:app-insights]], [[svc:log-analytics]], [[svc:sentinel]] |

## Identity and governance checklist

- [ ] Provision dedicated [[svc:entra-agent-id]] identities and blueprints instead of shared traditional service principals.
- [ ] Replace blueprint client secrets with managed identity federated credentials before production rollout.
- [ ] Apply Conditional Access policies to autonomous agent blueprints and maintain user Conditional Access policies for delegated flows.
- [ ] Use [[svc:entra-id]] On-Behalf-Of flows for downstream API calls instead of token passthrough or undocumented RFC 8693 grants.
- [ ] Enforce independent authorization checks at the gateway, MCP server, and data store layers.

## Related risks and next steps

Related risks: [[risk:MCP01]] [[risk:MCP02]] [[risk:MCP07]] [[risk:MCP08]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Lessons on access control and data protection](lessons-access-and-data.md).
