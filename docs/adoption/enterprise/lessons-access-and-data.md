---
summary: "Enforce authorization, least privilege, user context, read-write isolation, and redaction in MCP servers."
eyebrow: "Adoption · Operate"
icon: lock-check
journey: operate
---

# Lessons on access control and data protection

<!-- guide:journey -->

**Who this is for.** Architects, developers, and security reviewers scope identities, preserve user context, and filter tool outputs.

## Enforce security at every layer

Do not treat Azure API Management or another gateway as the only authorization boundary. A misconfiguration, internal network access, or leaked backend credentials can bypass the gateway. Gateways also miss context-dependent tool-handler rules.

Enforce authorization at every layer:

1. **Gateway.** [[svc:apim]] or [[svc:ai-gateway]] validates tokens, subscriptions, and rate limits.
2. **MCP server.** Validate the Microsoft Entra ID audience (`aud`) claim and tool-level scopes such as `read:customers`.
3. **Data store.** Data access code enforces per-item authorization by caller identity or region.
4. **Monitoring.** [[svc:app-insights]] records authorization outcomes per layer.

## Apply least privilege from day one

Never assign `Contributor`, `Owner`, or other broad Azure role-based access control (RBAC) roles to MCP server identities. Never grant unused Microsoft Graph permissions to MCP app registrations. A compromised MCP server inherits every permission on its identity. Excess permissions widen breaches and hinder audits.

Use [[cap:managed-identities-uami]] over service principals so Azure rotates credentials automatically. Define custom delegated scopes per operation, such as `read:customers` and `write:orders`. Avoid application permissions unless required. Schedule [[cap:entra-access-reviews]].

| MCP server | Avoid | Use instead |
|---|---|---|
| CRM reader | `Contributor` on subscription | `Cosmos DB Built-in Data Reader` scoped to the container with [[cap:cosmos-db-rbac]] |
| Order writer | `Owner` on resource group | Entra ID app role or delegated scope `write:orders` |
| Report generator | `Global Administrator` | `Reports.Read.All` on Microsoft Graph |

Review permissions every 90 days:

- [ ] Remove permissions unused for 90 days.
- [ ] Replace service principals with managed identities wherever possible.
- [ ] Verify app registrations hold no unused Graph admin consent.
- [ ] Audit which principals can grant permissions to MCP app registrations.

## Maintain user context throughout

Do not share one service principal or managed identity across agents. Shared identities hide which user initiated each call, block per-user authorization, blur audits, and let one compromised agent reach every other agent's data.

Choose the pattern that matches your workload:

- **On-Behalf-Of flow.** For a single user-facing agent, use [[cap:entra-obo]]. The MCP server exchanges the user token for a downstream token to keep user identity end to end.
- **Per-agent identity with token-verified user claims.** On multi-agent platforms, assign each agent a dedicated [[svc:entra-agent-id]] identity for agent and user attribution. Derive `oid`, `upn`, and `roles` only from a validated Entra ID On-Behalf-Of or Microsoft Entra Agent ID on-behalf-of token. Never read those claims from caller parameters, per control MCP-01.

Build server-side audit records from verified claims in flat fields for Log Analytics:

=== "Good: audit record built from verified token claims"

    ```jsonc
    // Server-side audit record populated from validated token claims, not caller parameters
    {
      "agent_id": "sales-copilot-agent-01",
      "user_id": "00000000-0000-0000-0000-000000000001",
      "user_upn": "alice@contoso.com",
      "user_roles": ["sales.read"],
      "mcp_method": "tools/call",
      "mcp_name": "get_customer",
      "arguments_redacted": {
        "customer_id": "12345"
      }
    }
    ```

=== "Bad: audit record with one shared identity"

    ```jsonc
    // Hides the initiating user behind one shared service principal
    {
      "agent_id": "mcp-service-principal",
      "mcp_method": "tools/call",
      "mcp_name": "get_customer",
      "arguments_redacted": {
        "customer_id": "12345"
      }
    }
    ```

User context lets [[svc:log-analytics]] attribute calls to a user and agent, and [[svc:sentinel]] alert when one user triggers unusual export volume.

## Separate read from write operations

Do not share one MCP server, policy, and identity across read and write tools. On one endpoint, prompt injection or an over-scoped read token can escalate to data modification or deletion.

Deploy separate reader and writer MCP servers with distinct identities, scopes, and approval paths:

- **Reader server.** Host `crm-reader-mcp` on [[svc:functions]] with a read-only managed identity and no human approval gate.
- **Writer server.** Host `crm-writer-mcp` on [[svc:container-apps]] with elevated Entra ID scopes and Multi Round-Trip Requests (MRTR) human confirmation. For calls through [[cap:foundry-mcp-tool]], set `require_approval`.

MRTR elicitation asks the MCP client user. Foundry `require_approval` returns an approval request to the calling application. Second-approver workflows, such as manager sign-off for high-value actions, need an external workflow system outside this guide.

## Validate inputs and filter outputs

Do not wrap internal APIs without argument validation and response filters. Unvalidated arguments allow SQL and command injection. Unfiltered outputs can expose personally identifiable information (PII), internal hostnames, or credentials in the model context window.

Validate tool arguments against a strict JSON Schema for types, formats, and bounds. Reject suspicious patterns before backend calls. On outbound responses, redact secrets and sensitive fields in server code, cap sizes, and verify outputs against authoritative sources.

| Pattern | Action | Audit log |
|---|---|---|
| Credit card number | Redact | Yes |
| Social Security Number format | Block response | Yes |
| Internal hostname | Replace with placeholder | Yes |
| API key or credential pattern | Block response | Alert security team |
| External email address | Redact when policy requires | Yes |

!!! warning "Purview DLP is not automatic for arbitrary MCP parameters"

    Do not rely on Microsoft Purview alone to redact MCP tool arguments or responses. Redact deterministically in MCP server code.

    These controls provide AI agent posture and audit visibility:

    - [[cap:purview-dspm]]
    - [[cap:purview-agent-365]]

    No Microsoft documentation confirms [[cap:purview-mcp-dlp]].

## Classify and control by sensitivity

Do not apply identical controls to public documentation and restricted financial records. Uniform controls either over-restrict low-risk tools or expose regulated GDPR, HIPAA, or PCI-DSS data.

Classify data with [[svc:purview]] and tag MCP servers by sensitivity tier. Isolate high-sensitivity tools on dedicated MCP servers with stricter authentication and approvals.

| Tool | Data classification | Access control |
|---|---|---|
| `get_public_docs` | Public | Any authenticated user |
| `search_kb_articles` | Internal | Entra ID with multifactor authentication |
| `get_customer_pii` | Confidential | Privileged role and audit logging |
| `export_financial_data` | Restricted | Human approval workflow and audit review |

## Access and data checklist

Confirm these controls before production rollout:

- [ ] Validate `aud` and tool scopes in MCP server code, not only at the gateway.
- [ ] Run scheduled Entra ID access reviews and remove unused permissions every 90 days.
- [ ] Use Entra ID On-Behalf-Of for user-facing agents to keep user context.
- [ ] Separate read-only and write MCP servers and identities.
- [ ] Validate inputs against strict schemas and redact response secrets and PII.

## Related risks and next steps

Related risks: [[risk:MCP01]], [[risk:MCP02]], [[risk:MCP05]], [[risk:MCP06]], [[risk:MCP07]], [[risk:MCP08]], [[risk:MCP10]]

Continue to [Lessons on governance, telemetry, and testing](lessons-operations.md), or return to [Enterprise patterns](../enterprise-patterns.md).
