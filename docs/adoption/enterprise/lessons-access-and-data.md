---
summary: "Production lessons on defense-in-depth authorization, least privilege, user context preservation, read-write separation, and data protection for MCP servers."
eyebrow: "Adoption · Operate"
icon: lock-check
journey: operate
---

# Lessons on access control and data protection

<!-- guide:journey -->

**Who this is for.** This page is for architects, developers, and security reviewers who want to scope MCP server identities, preserve user context end to end, and keep sensitive data out of tool outputs.

## Enforce security at every layer

**Mistake:** Treating Azure API Management or another gateway as the only authorization boundary, and letting the MCP server trust every request that passes the gateway.

**Why it matters:** Gateways can be bypassed through misconfiguration, internal network access, or leaked backend credentials. A gateway check alone also misses context-dependent rules inside a tool handler.

**Azure approach:** Enforce authorization at every layer:

1. **Gateway:** [[svc:apim]] or [[svc:ai-gateway]] validates tokens, checks subscriptions, and enforces rate limits.
2. **MCP server:** Your server code validates the Microsoft Entra ID token `aud` claim and checks tool-level scopes such as `read:customers`.
3. **Data store:** Your data access code enforces per-item authorization scoped to the caller's identity or region.
4. **Monitoring:** [[svc:app-insights]] records authorization outcomes at each layer.

## Apply least privilege from day one

**Mistake:** Assigning broad Azure role-based access control (RBAC) roles such as `Contributor` or `Owner`, or granting unused Microsoft Graph permissions to MCP server app registrations.

**Why it matters:** A compromised MCP server inherits every permission attached to its identity, expanding the blast radius and complicating audits.

**Azure approach:** Prefer user-assigned managed identities to service principals so Azure rotates credentials automatically: [[cap:managed-identities-uami]]. Define custom delegated scopes per operation (`read:customers`, `write:orders`), avoid application permissions unless required, and run scheduled [[cap:entra-access-reviews]].

| MCP server | Avoid | Use instead |
|---|---|---|
| CRM reader | `Contributor` on subscription | `Cosmos DB Built-in Data Reader` scoped to the container ([[cap:cosmos-db-rbac]]) |
| Order writer | `Owner` on resource group | Entra app role or delegated scope `write:orders` |
| Report generator | `Global Administrator` | `Reports.Read.All` on Microsoft Graph |

Review permissions every 90 days:

- [ ] Remove permissions that have not been used in 90 days.
- [ ] Replace service principals with managed identities wherever possible.
- [ ] Verify app registrations do not hold admin consent to unused Graph APIs.
- [ ] Audit which principals can grant permissions to MCP app registrations.

## Maintain user context throughout

**Mistake:** Running all agents under one shared service principal or managed identity, hiding which user initiated each tool call.

**Why it matters:** Shared identities prevent user-specific authorization, blur audit trails, and give every agent the same blast radius.

**Azure approach:** Choose the pattern that matches your workload:

- **On-Behalf-Of (OBO) flow:** For user-facing agents calling downstream APIs directly, the MCP server uses [[cap:entra-obo]] to exchange the user's token for a downstream token that preserves user identity end to end.
- **Per-agent identity with token-verified user claims:** For multi-agent platforms that need per-agent attribution alongside the calling user's identity, assign each agent its own [[svc:entra-agent-id]] identity. Derive user claims (`oid`, `upn`, `roles`) only from a validated access token obtained through Entra ID On-Behalf-Of or the Entra Agent ID on-behalf-of flow, never from caller-supplied request parameters (MCP-01).

The server builds its audit record from those verified token claims:

=== "Good: audit record built from verified token claims"

    ```jsonc
    // Server-side audit record populated from validated token claims, not caller parameters
    {
      "identity": "sales-copilot-agent-01",
      "user": {
        "oid": "00000000-0000-0000-0000-000000000001",
        "upn": "alice@contoso.com",
        "roles": ["sales.read"]
      },
      "tool": "get_customer",
      "args": {
        "customer_id": "12345"
      }
    }
    ```

=== "Bad: audit record with one shared identity"

    ```jsonc
    // Hides the initiating user behind one shared service principal
    {
      "identity": "mcp-service-principal",
      "tool": "get_customer",
      "args": {
        "customer_id": "12345"
      }
    }
    ```

Preserving user context lets [[svc:log-analytics]] attribute every call to a specific user and agent, and lets [[svc:sentinel]] alert when one user triggers unusual export volume.

## Separate read from write operations

**Mistake:** Exposing read and write tools from the same MCP server under the same policy and identity.

**Why it matters:** A prompt injection or over-scoped token on a read workflow can escalate directly to data modification or deletion when write tools share the same endpoint.

**Azure approach:** Deploy separate reader and writer MCP servers with distinct identities, scopes, and approval paths:

- **Reader server (`crm-reader-mcp`):** Hosted on [[svc:functions]] with a read-only managed identity and no human approval gate.
- **Writer server (`crm-writer-mcp`):** Hosted on [[svc:container-apps]] with elevated Entra ID scopes, human-in-the-loop confirmation via Multi Round-Trip Requests (MRTR), and `require_approval` when invoked through [[cap:foundry-mcp-tool]].

Both MRTR elicitation and Foundry `require_approval` prompt the calling user. Second-approver workflows (such as manager sign-off for high-value actions) require an external workflow system and are out of scope for this guide.

## Validate inputs and filter outputs

**Mistake:** Wrapping internal APIs without validating tool arguments or filtering tool responses before returning them to the model.

**Why it matters:** Unvalidated arguments allow SQL and command injection. Unfiltered outputs can expose personally identifiable information (PII), internal hostnames, or credentials directly into the model context window.

**Azure approach:** Validate every tool argument against a strict JSON Schema (types, formats, bounds) and reject suspicious patterns before calling backends. On outbound responses, redact secrets and sensitive fields in server code, cap response sizes, and verify tool outputs against authoritative data sources.

| Pattern | Action | Audit log |
|---|---|---|
| Credit card number | Redact | Yes |
| Social Security Number format | Block response | Yes |
| Internal hostname | Replace with placeholder | Yes |
| API key or credential pattern | Block response | Alert security team |
| External email address | Redact when policy requires | Yes |

!!! warning "Purview data loss prevention is not automatic for arbitrary MCP parameters"

    [[cap:purview-dspm]] and [[cap:purview-agent-365]] provide posture and audit visibility for AI agents. No Microsoft documentation shows automatic data loss prevention (DLP) for MCP tool arguments: [[cap:purview-mcp-dlp]]. Do not rely on Microsoft Purview alone to redact sensitive fields inside MCP tool arguments or responses. Enforce deterministic redaction in your MCP server code.

## Classify and control by sensitivity

**Mistake:** Exposing public documentation and restricted financial records under identical access controls.

**Why it matters:** Uniform controls force either overly restrictive access for low-risk tools or unacceptable exposure for regulated data (GDPR, HIPAA, PCI-DSS).

**Azure approach:** Classify data sources with [[svc:purview]], tag MCP servers by sensitivity tier, and separate high-sensitivity tools onto dedicated servers with stricter authentication and approval controls.

| Tool | Data classification | Access control |
|---|---|---|
| `get_public_docs` | Public | Any authenticated user |
| `search_kb_articles` | Internal | Entra ID with multifactor authentication |
| `get_customer_pii` | Confidential | Privileged role and audit logging |
| `export_financial_data` | Restricted | Human approval workflow and audit review |

## Access and data checklist

- [ ] Validate token audience and tool scopes inside MCP server code, not only at the gateway.
- [ ] Run scheduled Entra ID access reviews and remove unused permissions every 90 days.
- [ ] Preserve user context end to end with Entra ID On-Behalf-Of flows for user-facing agents.
- [ ] Split read-only tools and mutating write tools onto separate MCP servers with distinct identities.
- [ ] Validate tool inputs against strict schemas and redact secrets and PII in server responses.

## Related risks and next steps

Related risks: [[risk:MCP01]] [[risk:MCP02]] [[risk:MCP05]] [[risk:MCP06]] [[risk:MCP07]] [[risk:MCP08]] [[risk:MCP10]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Lessons on governance, telemetry, and testing](lessons-operations.md).
