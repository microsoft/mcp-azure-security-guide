---
summary: "Visual reference for every guide component, token, and mkdocs-shadcn block the guide uses."
eyebrow: "Reference · Components"
icon: "palette-swatch-outline"
search:
  exclude: true
---

# Components

## Badges

<!-- guide:coverage-legend -->

| Status | Badge |
|---|---|
| Generally available | [[status:apim-mcp-content-safety]] |
| Preview | [[status:app-gateway-containers-mcp]] |
| Not yet verified | [[status:apim-mcp-2026-07-28]] |
| Not available | [[status:purview-mcp-dlp]] |

## References

- [[svc:apim]], [[svc:entra-id]], [[svc:key-vault]]
- [[risk:MCP01]], [[risk:MCP03]], [[risk:MCP10]]

## Capabilities

- [[cap:apim-rest-to-mcp]]
- [[cap:functions-mcp-prompt-trigger]]
- [[cap:apim-mcp-2026-07-28]]
- [[cap:apim-mcp-content-safety]]

Accept only tokens issued for your MCP server. Acquire separate downstream tokens through [[cap:entra-obo]] to enforce the token passthrough ban.

| Service | Note |
|---|---|
| [[svc:entra-id]] | [[capnote:entra-obo]] |

## Hover cards

When a term needs context, use a hover card to show a definition inline on hover, focus, or tap.

An MCP server mints an [opaque state handle]^[A server-issued value that clients return on later requests. Clients cannot read it. Never treat it as authentication.] for state across requests and uses Microsoft Entra ID OBO for a separate downstream token.

## Risk cards

<!-- guide:risk-grid -->

## Path cards

<!-- guide:path-cards -->

## Journey

<!-- guide:journey -->

## Tables

| Control | Service | Status | Layer |
|---|---|---|---|
| Passwordless Azure-to-Azure identity | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| Centralized secret storage, RBAC, and rotation | [[svc:key-vault]] | [[status:key-vault-rbac]] | Secrets |
| Delegated downstream token exchange with On-Behalf-Of | [[svc:entra-id]] | [[status:entra-obo]] | Identity |
| Inbound token audience validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Document prompt injection inspection | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |
| RFC 8693 token exchange grant | [[svc:entra-id]] | [[status:entra-rfc8693-token-exchange]] | Identity |

<!-- guide:camp-map -->

## Diagram

<!-- guide:diagram mcp07-solution -->

## Admonitions

!!! note

    The authors of this guide maintain this crosswalk. It is not an official OWASP publication.

!!! abstract

    Use MCP when multiple AI clients and frameworks must call the same backend capability.

!!! info

    JSON Schema 2020-12 became the default dialect for MCP tool schemas in Model Context Protocol (MCP) specification 2025-11-25 under Specification Enhancement Proposal (SEP) SEP-1613.

!!! tip

    Start with a single read-only workflow. Validate tool descriptions, telemetry, and access controls before you expose write actions or a broader tool catalog.

!!! success

    Use MCP when an AI model needs to discover and call your API at runtime without custom connector code for each client.

!!! question

    Before you build an MCP server, answer one question. Does the AI system need to discover and reason about this capability at runtime, or is a fixed integration simpler and safer?

!!! warning

    Error messages must help agents recover without exposing sensitive system details.

!!! failure

    Avoid MCP when your API has inconsistent schemas, missing parameter descriptions, or ambiguous input and output contracts.

!!! danger

    MCP does not fix weak API design. An LLM cannot infer undocumented dependencies better than a human developer, and inconsistent endpoints are harder to govern and easier to exploit.

!!! bug

    HTML, Markdown, and long prose force the model to parse unstructured text and increase extraction errors.

!!! example

    Tool names should describe what the user accomplishes rather than what the backend system executes.

!!! quote

    Azure does not infer which tenant owns a record from its contents. Your application architecture must enforce tenant isolation.

!!! attack "Scenario: The accidental GitHub leak"

    Nelson is a developer building an MCP server that connects to his company's customer database. To test his setup, he hardcodes the database password in source code:

    `connection_string = 'Server=prod;Password=SuperSecret123'`

    He commits the code to GitHub. Within hours, automated bots scanning public repositories find the credential.

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol-level sessions and the `Mcp-Session-Id` header under SEP-2567 and SEP-2575. MCP servers that need state across requests now mint an opaque state handle instead of keeping a protocol session. Read [What's new](../whats-new.md) for the full list of 2026-07-28 changes.

## Collapsible blocks

??? tip "Safe starting point"

    Start with a single read-only workflow. Validate tool descriptions, telemetry, and access controls before you expose write actions or a broader tool catalog.

???+ warning "Platform limits"

    Account for these limits when you choose a gateway or protocol:

    - In [[svc:foundry]], A2A agent targets are text-only with no streaming, and `AgentOnBehalfOfUser` authentication is in preview.
    - In [[svc:apim]], MCP policies apply to all tools on a server rather than per tool, and API Management workspaces are not supported. When you need per-server tool allowlists and blocklists, use [[cap:ai-gateway-tool-controls]].

??? attack "Scenario: The accidental GitHub leak"

    He commits the code to GitHub. Within hours, automated bots scanning public repositories find the credential.

## Content tabs

=== "Kusto"

    ```kusto
    AppTraces
    | where TimeGenerated > ago(24h)
    | where Message matches regex @"(?i)(Bearer\s+[A-Za-z0-9\-._~+/]+=*|Password\s*=|AccountKey\s*=)"
    | project TimeGenerated, AppRoleName, OperationId, SeverityLevel
    | order by TimeGenerated desc
    ```

=== "Python"

    ```python
    import os
    from azure.identity import ManagedIdentityCredential
    from azure.keyvault.secrets import SecretClient


    def get_runtime_secret(secret_name: str) -> str:
        """Retrieve a third-party secret from Key Vault using a user-assigned managed identity."""
        vault_url = os.environ["KEY_VAULT_URL"]
        client_id = os.environ["AZURE_CLIENT_ID"]
        credential = ManagedIdentityCredential(client_id=client_id)
        client = SecretClient(vault_url=vault_url, credential=credential)
        return client.get_secret(secret_name).value
    ```

## Task list

- [ ] Confirm that no passwords, API keys, tokens, or connection strings exist in source control, configuration files, or build-time environment variables (`MCP-01`).
- [ ] Verify that the MCP server uses a dedicated application identity, validates its own `aud` claim on every request, and never forwards the caller's inbound `Authorization` header to upstream APIs (`MCP-01`).
- [x] Verify that delegated downstream calls use Microsoft Entra ID On-Behalf-Of to acquire a separate token rather than token passthrough (`MCP-01`).

## Code

Send Azure Key Vault `AuditEvent` diagnostics and MCP server application logs to [[svc:log-analytics]] so you can detect credential abuse and accidental token logging.

```kusto
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.KEYVAULT"
| where OperationName in ("SecretGet", "SecretList")
| summarize
    TotalCalls = count(),
    DeniedCalls = countif(httpStatusCode_d in (401, 403))
    by CallerIPAddress, identity_claim_oid_g, bin(TimeGenerated, 15m)
| where DeniedCalls > 0 or TotalCalls > 50
| order by TimeGenerated desc
```

## Rendered on other pages

Other pages on the site render the remaining hook components:

- [Home](../index.md) renders the hero.
- [MCP01: Token Mismanagement and Secret Exposure](../mcp/mcp01-token-mismanagement.md) renders the risk banner, seen-in-production strip, hands-on block, and next-steps strip.
- [MCP04: Software Supply Chain Attacks and Dependency Tampering](../mcp/mcp04-supply-chain.md) renders the mention-only hands-on block.
- [When to use MCP](../adoption/when-to-use-mcp.md) renders the adoption journey with the current step highlighted.
- [OWASP MCP Top 10](../mcp/index.md) renders the risk matrix.
- [OWASP framework crosswalk](../mcp/crosswalk.md) renders the crosswalk table.
- [MCP security incidents](../mcp/incidents.md) renders the incident cards.
- [Azure services](../mcp/azure-services.md) renders the service catalog.
- [Start here](../start/index.md) renders the reader paths.
