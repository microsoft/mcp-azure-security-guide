---
risk: MCP09
---

# MCP09: Shadow MCP Servers

## Key takeaways

- Catalog every approved remote and local MCP server in [[svc:api-center]] as one allowlist source.
- Assign [[cap:azure-policy-foundry-mcp-tools]]. Add custom deny rules for approval tags.
- Deny public network access to MCP servers by default and require approved virtual networks.
- Run weekly [[svc:resource-graph]] queries. Add Azure Resource Manager checks for Azure API Management MCP APIs and Azure Functions MCP triggers.
- Review [[svc:defender-for-cloud]] MCP recommendations and enforce a GitHub Copilot enterprise allowlist.

## Real-world scenario

![A developer monitors a patched official MCP server while an attacker pulls data from a forgotten, cobwebbed test server with a feature flag left on.](../images/mcp09-scenario.webp)

!!! attack "Scenario: The demo that never left"

    The data science team needs to demo an AI agent at a conference next week. Under time pressure, they deploy an MCP server to Azure Container Apps with minimal configuration: no authentication, public internet access, and an admin password of `conference123`. The demo goes well, everyone moves on to other projects, and the server is forgotten.

    Three months later, an external researcher doing internet scans finds this server, gains access, and discovers it has database credentials for internal systems. The temporary demo server exposed the company's infrastructure for months.

    <!-- guide:seen-in-production -->

## Understanding the risk

A shadow MCP server lacks an owner, security review, and catalog entry. Teams connect demos or tests to sensitive data and tools, then forget them. Unlike a forgotten file share, a forgotten MCP server exposes executable operations that attackers can call directly.

Three patterns create shadow MCP servers:

- **Internet-exposed.** Demo, test, or hackathon MCP servers sit on public endpoints without authentication or network controls.
- **Unapproved internal.** Teams run MCP servers in corporate subscriptions or virtual networks outside central review.
- **Client-connected external.** Workstations or MCP hosts call unvetted public MCP servers from community catalogs or package registries.

The official MCP Registry is in preview, with a stable v0.1 API since 2025-10-24 and an OpenAPI specification for public and private sub-registries. Moderation removes only illegal content, malware, spam, and broken servers, so vulnerable MCP servers stay listed. Review public listings before use.

<!-- guide:diagram mcp09-attack -->

## The Azure solution

Use pre-deployment governance, subscription-wide discovery, and network controls to prevent shadow MCP servers and limit exposure when governance fails.

| Control | Service | Status | Layer |
|---|---|---|---|
| Private MCP inventory and allowlist source | [[svc:api-center]] | [[status:api-center-mcp-registry]] | Governance |
| Foundry private tool catalog | [[svc:foundry]] | [[status:foundry-private-tool-catalog]] | Governance |
| Built-in Foundry MCP endpoint policies | [[svc:azure-policy]] | [[status:azure-policy-foundry-mcp-tools]] | Deployment |
| Custom deny rules for tags and settings | [[svc:azure-policy]] | [[status:azure-policy-deny]] | Deployment |
| Scheduled discovery across Container Apps, Azure App Service, and session pools | [[svc:resource-graph]] | [[status:resource-graph-mcp-discovery]] | Discovery |
| Agent discovery, posture, and MCP recommendations | [[svc:defender-for-cloud]] | [[status:defender-mcp-allowed-tools]] | Security posture |
| Egress FQDN filtering for approved endpoints | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |

<!-- guide:diagram mcp09-solution -->

### Catalog approved servers in API Center

Register every approved remote and local MCP server in [[svc:api-center]] with an owner, risk classification, and security review date. Connect that catalog to [[svc:foundry]] for developer discovery:

- [[cap:api-center-mcp-registry]]
- [[cap:foundry-private-tool-catalog]]

API Center cannot block unregistered endpoints. Pair it with client allowlists and CI/CD registration gates so unreviewed servers never reach production.

!!! warning "Tenant allow-all settings live in clients, not Azure"

    Neither Azure nor Foundry documents a tenant-wide MCP allow-all setting. For GitHub Copilot, define your enterprise allowlist in `managed-settings.json` and keep it aligned with API Center. GitHub recommends this generally available control over its public-preview registry policy. Use one GitHub method, not both. With an allowlist, GitHub recommends that you set the public-preview **Restrict MCP access to registry servers** policy to **Allow all**. That keeps the allowlist as the single source of truth.

    In Visual Studio Code, `chat.mcp.access` accepts `all`, `registry`, or `none`, and a policy setting of `none` overrides `allowedMcpServers`.

### Enforce deployment standards and lifecycle ownership

Use [[svc:azure-policy]] to block known MCP deployment patterns and limit the MCP endpoints Foundry agents call:

- [[cap:azure-policy-foundry-mcp-tools]]
- [[cap:azure-policy-deny]]

Require `mcp-server-approved`, `owner`, and `security-review-date` tags on compute resources. Deny rules return HTTP 403 before the resource provider processes a non-compliant deployment and flag existing ones.

Publish an acceptable-use policy that requires security sign-off before an MCP server accesses internal data, plus developer education and onboarding docs. Provide secure-by-default templates with Microsoft Entra ID authentication, team-bound service identities, logging, and rate limits, plus sanctioned sandbox subscriptions. Alert on untagged deployments to assign an owner and start review or shutdown.

### Discover existing shadow servers

Use [[svc:defender-for-cloud]] and [[svc:resource-graph]] to find ungoverned MCP workloads across subscriptions:

- [[cap:defender-ai-agent-posture]]
- [[cap:defender-mcp-allowed-tools]]: Medium severity, `"Foundry Agent's MCP tool should be configured with allowed tools list (Preview)"`.
- [[cap:defender-mcp-human-in-the-loop]]: High severity, `"Foundry AI Agent with Indirect prompt Injection risk should require human in the loop control for MCP tool actions (Preview)"`.
- [[cap:resource-graph-mcp-discovery]]

Defender for Cloud sends alerts to [[svc:defender-xdr]] through [[cap:defender-ai-threat-protection]]. Enable [[cap:defender-foundry-agent-threat-protection]] for Foundry AI agents.

### Network security

Network controls limit exposure when teams bypass governance:

- Deny public access on MCP servers by default.
- Join MCP servers to approved Azure Virtual Network instances. Connect backend data stores over Azure Private Link private endpoints.
- Route outbound client and agent traffic through [[cap:azure-firewall-fqdn]] to reach only approved domains.
- Separate development, demo, and staging virtual networks and credentials from production.

## Implement

Enforce approved endpoints, block untagged deployments, and inventory MCP servers.

=== "Built-in Azure Policy"

    Assign these Foundry built-in Azure Policy definitions for agents and toolboxes:

    - `e7352ad2-6c86-4a07-9573-47f67b557ba8`: allows only approved tool types, MCP endpoints, and MCP connectors (`Audit`, `Deny`, or `Disabled`).
    - `7740c22b-07ef-4bac-9f5a-e38d188f80b7`: blocks denied tools and MCP endpoints (`Audit`, `Deny`, or `Disabled`).

    !!! warning "Configure approvedToolTypes carefully"

        Do not add `mcp` to `approvedToolTypes`, or every MCP server passes. Because it defaults to empty, list all needed non-MCP tool types.

    Pass URL patterns in `approvedMcpEndpoints` for `e7352ad2-6c86-4a07-9573-47f67b557ba8`:

    ```json
    {
      "effect": {
        "value": "Deny"
      },
      "approvedMcpEndpoints": {
        "value": [
          "https://mcp.contoso.com/*"
        ]
      },
      "approvedToolTypes": {
        "value": [
          "code_interpreter",
          "file_search"
        ]
      }
    }
    ```

=== "Custom Azure Policy"

    This custom rule denies Container Apps whose image name contains `mcp` without `mcp-server-approved=true`. Renamed images bypass name checks, so add private-network policies and registry gates.

    ```json
    {
      "mode": "All",
      "policyRule": {
        "if": {
          "allOf": [
            {
              "field": "type",
              "equals": "Microsoft.App/containerApps"
            },
            {
              "count": {
                "field": "Microsoft.App/containerApps/template.containers[*]",
                "where": {
                  "field": "Microsoft.App/containerApps/template.containers[*].image",
                  "like": "*mcp*"
                }
              },
              "greater": 0
            },
            {
              "field": "tags['mcp-server-approved']",
              "notEquals": "true"
            }
          ]
        },
        "then": {
          "effect": "deny"
        }
      }
    }
    ```

    Apply this rule to [[cap:container-apps-dynamic-sessions-mcp]]. It denies MCP-enabled pools where the default API key stays active:

    ```json
    {
      "mode": "All",
      "policyRule": {
        "if": {
          "allOf": [
            {
              "field": "type",
              "equals": "Microsoft.App/sessionPools"
            },
            {
              "field": "Microsoft.App/sessionPools/mcpServerSettings.isMcpServerEnabled",
              "equals": "true"
            },
            {
              "field": "Microsoft.App/sessionPools/mcpServerSettings.isMcpServerApiKeyDisabled",
              "notEquals": "true"
            }
          ]
        },
        "then": {
          "effect": "deny"
        }
      }
    }
    ```

    Aliases exist for `Microsoft.ApiManagement/service/apis/type` (`mcp`) and `Microsoft.Web/sites/aiIntegration.mcp.servers[*]`, not for `Microsoft.ApiManagement/aigateways` or Azure Functions MCP bindings.

=== "Kusto"

    Run these Azure Resource Graph queries across all subscriptions.

    Find untagged Container Apps with `mcp` in the image name:

    ```kusto
    resources
    | where type =~ 'microsoft.app/containerapps'
    | mv-expand container = properties.template.containers
    | extend image = tostring(container.image)
    | where image matches regex @'(?i)mcp'
    | extend approved = tostring(tags['mcp-server-approved'])
    | where approved != 'true'
    | project subscriptionId, resourceGroup, name, image, approved
    ```

    Find App Service apps with built-in MCP servers:

    ```kusto
    resources
    | where type =~ 'microsoft.web/sites'
    | where isnotempty(properties.aiIntegration.mcp.servers)
    | project subscriptionId, resourceGroup, name, servers = properties.aiIntegration.mcp.servers
    ```

    Find dynamic sessions pools with MCP enabled and the default API key active:

    ```kusto
    resources
    | where type =~ 'microsoft.app/sessionpools'
    | where tobool(properties.mcpServerSettings.isMcpServerEnabled) == true
    | where tobool(properties.mcpServerSettings.isMcpServerApiKeyDisabled) != true
    | project subscriptionId, resourceGroup, name
    ```

    !!! warning "Resource Graph discovery limits"

        Resource Graph does not support `microsoft.apimanagement/service/apis` (API Management MCP APIs) or `microsoft.web/sites/functions` (Functions MCP triggers). Inventory them with mandatory tags or scheduled Azure Resource Manager list calls.

=== "API Center and clients"

    1. Open API Center in the Azure portal and select **Inventory**, **Assets**, **Register an asset**, and **MCP server**.
    2. For remote servers, enter the runtime URL, environment, owner, and review metadata. For local servers, enter the package registry, name, version, and runtime hint. You can also sync from API Management or Git.
    3. Configure GitHub Copilot with the API Center registry URL below, without `/v0.1/servers`.
    4. In your enterprise `managed-settings.json`, list approved servers under `allowedMcpServers` by `serverUrl` or `serverCommand` to block unlisted servers. Set **Restrict MCP access to registry servers** to **Allow all**. To use that public-preview policy instead, omit the allowlist and set the policy to **Registry only** with the URL below. **Registry only** blocks Copilot connectors and is not GitHub's recommended control.
    5. In Visual Studio Code, set `chat.mcp.access` to `registry` for connected registry servers only, or `none` to disable MCP.

    Use this registry URL format in step 3:

    ```text
    https://<api-center-name>.data.<region>.azure-apicenter.ms/workspaces/default
    ```

## Detect and respond

### Detection

Run weekly subscription scans and alert on drift:

- Schedule the Resource Graph queries above for Container Apps, App Service MCP apps, and dynamic sessions pools without `mcp-server-approved=true` or `owner`.
- Query tagged Function Apps (`tags['mcp'] =~ 'true'`) and run scheduled Azure Resource Manager list scripts for API Management and Function Apps.
- Alert when external scans find `/mcp`, `/agent/tools`, or `/context`, and review Defender for Cloud MCP recommendations.

Use this query to list Function Apps tagged as MCP servers:

```kusto
resources
| where type =~ 'microsoft.web/sites' and kind contains 'functionapp'
| where tags['mcp'] =~ 'true'
| project subscriptionId, resourceGroup, name, owner = tostring(tags['owner'])
```

### Response

Follow these steps when you find an unapproved or forgotten MCP server:

1. **Contain network access.** Block public ingress or add a deny network security group rule before deletion to cut off attackers and keep evidence.
2. **Preserve forensic state.** Export the resource configuration, image digest, environment variables, and diagnostic logs to an isolated store.
3. **Revoke and rotate credentials.** Disable managed identities and service principals the server can use. Rotate reachable API keys and database passwords, and check audit logs for unauthorized reads or writes.
4. **Decommission or onboard.** Delete forgotten and unapproved servers. For valid business needs, redeploy from an approved template with Entra ID authentication, private networking, required tags, and API Center registration. Track time to detect and decommission in your threat-hunting reviews.

## Review checklist

Run these checks before deployment approval and during shadow-server audits. IDs match the [MCP implementation security review](../tools/security-review-skill.md) skill.

- [ ] Register every MCP server in API Center with an owner, risk classification, and security review date (`MCP09:2025`).
- [ ] Confirm internal and external scans find no undocumented MCP endpoints or exposed non-standard ports (`MCP09:2025`).
- [ ] Isolate development, demo, and staging MCP servers from production virtual networks and credentials (`MCP09:2025`).
- [ ] Authenticate every remote MCP request with Entra ID, enforce server-side authorization, and block anonymous production endpoints (`MCP-01`).
- [ ] Build remote MCP servers from approved templates with an official MCP SDK (`MCP-05`).
- [ ] On MCP specification 2026-07-28, verify `MCP-Protocol-Version` and `Mcp-Method` on every request, and required `Mcp-Name` (`tools/call`, `resources/read`, `prompts/get`), match the JSON-RPC body (`MCP-06`).
- [ ] Assign Azure Policy deny rules for approval tags, private networking, and approved Foundry MCP endpoints (`MCP09:2025`).
- [ ] Schedule weekly Resource Graph and Azure Resource Manager checks for Container Apps, App Service, session pools, API Management, and Functions (`MCP09:2025`).
- [ ] Enforce client allowlists such as GitHub Copilot `managed-settings.json` and Visual Studio Code `chat.mcp.access` for approved MCP servers (`MCP09:2025`).
- [ ] Bind OAuth client credentials to the authorization server `issuer` that issued them. Never reuse them with another authorization server (`MCP-08`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
