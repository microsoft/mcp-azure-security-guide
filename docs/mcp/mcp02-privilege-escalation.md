---
risk: MCP02
---

# MCP02: Privilege Escalation via Scope Creep

## Key takeaways

- Define explicit delegated permission scopes in [[svc:entra-id]] for each MCP tool capability and avoid broad admin roles.
- Assign each autonomous agent a dedicated identity with [[svc:entra-agent-id]] and govern groups of agents through blueprints.
- Enforce per-server tool allowlists and blocklists with [[svc:ai-gateway]] instead of relying on server-wide [[svc:apim]] policies.
- Restrict [[svc:azure-mcp-server]] to the minimum namespaces or tools and enable read-only mode whenever write access is unnecessary.
- Reject mismatches between `Mcp-Method` or `Mcp-Name` headers and the JSON-RPC request body with HTTP 400 and error `-32020` at the MCP server.
- Make elevated role assignments eligible and time-bound with [[cap:entra-pim-azure-resources]], and run recurring [[cap:entra-access-reviews]].

## Real-world scenario

![Sketch of a user's scope growing through forgotten feature flags until the user holds superadmin privileges](../images/mcp02-scenario.webp)

!!! attack "Scenario: The feature that never left"

    Madeline's team builds an MCP server to help developers check code quality. Initially, it only needs read-only access to GitHub repositories. Six months later, a new feature requires write access to update README files. A developer grants write permissions, the feature launches, and the team moves on.

    A year later, the README feature is deprecated but the write permissions remain. When a developer's credentials are later compromised through a phishing attack, the attacker inherits the MCP server's accumulated permissions. What began as a read-only tool can now read and modify production repositories, inject malicious code, and alter build pipelines.

    <!-- guide:seen-in-production -->

## Understanding the risk

Permissions tend to expand over time but rarely contract. As MCP servers evolve, new features often require additional scopes, roles, or privileges. When features are removed or changed, those permissions are rarely revisited.

The result is scope creep. An MCP server accumulates more authority than it uses. Because MCP servers often operate as shared services on behalf of many users, excess permissions widen the blast radius. A single compromised token, identity, or service account can unlock capabilities that were never intended to be exposed.

The Model Context Protocol (MCP) specification 2026-07-28 defines explicit request metadata headers under Specification Enhancement Proposal (SEP) SEP-2243 for [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http). Clients send `MCP-Protocol-Version` and `Mcp-Method` on every request, and send `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get` requests (plus `tasks/get`, `tasks/update`, and `tasks/cancel` when the Tasks extension is enabled). Any MCP server that processes the request body must reject a mismatch between these headers and the JSON-RPC body with HTTP 400 and JSON-RPC error `-32020` (`HeaderMismatchError`). Relying on gateway header checks without server-side body verification lets a caller bypass per-tool rules by spoofing headers.

Default-open tool configurations compound scope creep on the host side. For example, in Microsoft Foundry's MCP tool, passing an empty `allowed_tools` list (`[]`) permits every tool exposed by the MCP server rather than zero tools.

<!-- guide:diagram mcp02-attack -->

## The Azure solution

Reducing privilege creep requires intentional permission design, automatic expiration, per-tool enforcement, and continuous review.

| Control | Service | Status | Layer |
|---|---|---|---|
| Per-agent identities and blueprints | [[svc:entra-agent-id]] | [[status:entra-agent-id-platform]] | Identity |
| Conditional Access for agent identities | [[svc:entra-agent-id]] | [[status:entra-ca-agent-identities]] | Identity |
| Recurring entitlement reviews | [[svc:entra-id]] | [[status:entra-access-reviews]] | Governance |
| Per-server tool allowlists and blocklists | [[svc:ai-gateway]] | [[status:ai-gateway-tool-controls]] | Gateway |
| Server-wide token and scope validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Per-tool header routing in API Management | [[svc:apim]] | [[status:apim-mcp-header-routing]] | Gateway |
| Namespace, tool, and read-only scoping | [[svc:azure-mcp-server]] | [[status:azure-mcp-server-3]] | Server |
| Host-side `allowed_tools` and approval gates | [[svc:foundry]] | [[status:foundry-mcp-tool]] | Host |
| Allowed tools list posture recommendation | [[svc:defender-for-cloud]] | [[status:defender-mcp-allowed-tools]] | Posture |

<!-- guide:diagram mcp02-solution -->

### Identity and least-privilege roles

Expose explicit, capability-based delegated permission scopes in Microsoft Entra ID aligned to specific MCP tools, such as `mcp.repos.read` or `mcp.docs.update`. Avoid broad or catch-all roles and scopes that grant more access than required.

Assign each autonomous agent its own identity with [[svc:entra-agent-id]] instead of sharing a traditional service principal across agents. Agent identities are single-tenant service principals with an `agent` subtype. Group related agents under an agent identity blueprint so a single Conditional Access policy covers every identity created from that blueprint. Conditional Access for agents requires Microsoft 365 E7, or Microsoft Agent 365 plus Microsoft Entra ID P1 or Microsoft 365 E3. Agent-identity Conditional Access policies do not cover delegated on-behalf-of user requests, which follow the signed-in user's policies.

Enforce time-bound elevated role assignments so high-privilege access expires automatically instead of persisting as standing privilege. Use [[cap:entra-pim-azure-resources]] to make built-in and custom Azure resource role assignments eligible at resource scope. Operators then activate them just in time. Give each agent its own Entra Agent ID identity, as described above, so a stolen token acts only as that agent. Run each MCP server in its own container, and apply the rules in Network security so a compromised server cannot reach other workloads.

### Gateway tool controls and API Management limits

Use [[svc:ai-gateway]] as the documented gateway control for restricting individual tools. Azure AI Gateway enforces per-server `allowList`, `blockList` (where block wins), `accessState`, and request rate limits before forwarding calls to backends (see the [Azure AI Gateway MCP tool controls lab](https://github.com/Azure/aigateway/blob/main/labs/05-mcp-tool-controls/README.md)). It also provides [[cap:ai-gateway-mcp-2026-07-28]].

!!! warning "API Management policies apply to all tools on a server"

    In [[svc:apim]], policies apply to every API operation exposed as a tool on an MCP server, not to individual tools. [[cap:apim-mcp-header-routing]] is not documented. Do not rely on an API Management policy that branches on `Mcp-Method` or `Mcp-Name` for per-tool control. Split high-privilege write tools onto a separate MCP server with its own audience and scope requirements, or enforce per-tool allowlists in [[svc:ai-gateway]] and in your MCP server code.

An intermediary that enforces policy on mirrored MCP headers should also verify that `MCP-Protocol-Version` names a revision requiring header-body validation and reject requests that do not meet that requirement.

### Server and host tool scoping

Pin [[svc:azure-mcp-server]] to stable version 3.0 or later because the npm `latest` tag points to a 4.0 beta. Restrict the exposed tools with `--namespace`, `--tool`, and `--read-only`, and pair those flags with Azure RBAC so callers can reach only authorized Azure resources.

When connecting an MCP server to the [[svc:foundry]] MCP tool, list approved tool names in `allowed_tools` and enable `require_approval` for state-changing operations. Track missing allowlists with [[cap:defender-mcp-allowed-tools]].

### Policy-as-code, change management, and access reviews

Encode MCP role assignments, scope mappings, and tool allowlists as policy-as-code in Bicep, Terraform, or Open Policy Agent Rego rules. Enforce those definitions in CI/CD pull request checks with separation of duties and human approval for non-routine permission grants. Record every permission change in immutable, tamper-evident audit logs.

!!! warning "Azure does not reduce permissions automatically"

    Azure does not reduce permissions based on actual usage. Run recurring [[cap:entra-access-reviews]] and remove permissions that no tool uses.

### Network security

Place MCP servers and downstream data stores inside a [[svc:virtual-network]] and expose backends through a [[svc:private-link]] so callers cannot bypass gateway token checks or tool allowlists. Separate read-only MCP servers from write-capable MCP servers across distinct endpoints or subnets so network rules reinforce your scope boundaries.

Configure the network security group on the MCP server subnet according to your gateway service and tier:

- **Azure API Management.** Classic Developer and Premium tiers support virtual network injection, and Premium v2 supports injection into a delegated subnet. Standard v2 and Premium v2 also support outbound-only virtual network integration. When you use virtual network injection or integration, allow inbound traffic only from the API Management subnet or integration subnet. Without virtual network connectivity, allow the static public IP address of the classic Developer, Basic, Standard, or Premium tier. Consumption and the v2 tiers have no deterministic IP address, so you can allow only the Azure region's IP ranges.
- **Azure AI Gateway.** Azure AI Gateway is a separate service from API Management and documents no outbound IP address or service tag to allow-list. Enable [[cap:ai-gateway-vnet-integration]] and allow inbound traffic only from the delegated integration subnet.

## Implement

Apply these controls together. Enforce server-wide token and scope checks at the gateway, restrict exposed tools on the server, and verify header-body consistency and per-tool scopes inside your MCP server code.

=== "API Management policy"

    Attach this policy in the `<inbound>` section of your MCP server API in Azure API Management to validate the token audience, client application, and required `scp` claim for delegated user calls. For autonomous agents that present app-only tokens, check the `roles` claim instead of `scp`, or expose a separate API for app-only callers. Replace the placeholders with your tenant, client, and audience values, and test the claim check against a real token from your tenant.

    ```xml
    <inbound>
        <base />
        <validate-azure-ad-token tenant-id="{{tenant-id}}" header-name="Authorization"
            failed-validation-httpcode="401"
            failed-validation-error-message="Unauthorized. Access token is missing or invalid."
            output-token-variable-name="jwt">
            <client-application-ids>
                <application-id>{{client-app-id}}</application-id>
            </client-application-ids>
            <audiences>
                <audience>{{mcp-audience}}</audience>
            </audiences>
            <required-claims>
                <claim name="scp" match="any" separator=" ">
                    <value>mcp.repos.read</value>
                </claim>
            </required-claims>
        </validate-azure-ad-token>
    </inbound>
    ```

=== "Bash"

    Pin Azure MCP Server to the stable 3.0.0 release and restrict exposed tools to the minimum namespaces or tool names needed. Never pass `--dangerously-disable-http-incoming-auth`, `--dangerously-disable-elicitation`, or `--dangerously-disable-ssrf-protections-by-namespace` in production.

    ```bash
    # Run only read-only storage tools (7 tools with --namespace storage alone)
    npx -y @azure/mcp@3.0.0 server start \
        --namespace storage \
        --read-only

    # Expose a single explicitly approved tool (--tool cannot be combined with --namespace)
    npx -y @azure/mcp@3.0.0 server start \
        --tool azmcp_storage_account_get \
        --read-only
    ```

=== "Python"

    Validate `MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`, and any `Mcp-Param-*` headers against the parsed JSON-RPC body before checking per-tool scopes. Pass `headers` as a case-insensitive mapping (the helper normalizes header names to lowercase) and pass the tool's `inputSchema` so the helper resolves each `x-mcp-header` annotation, formats booleans as lowercase `"true"` or `"false"`, and decodes Base64 sentinel values (`=?base64?...?=`). Reject a missing `_meta` protocol version with HTTP 400 and `-32602`, reject any header-body mismatch or missing annotated header with HTTP 400 and `-32020`, and return HTTP 403 with a `WWW-Authenticate` step-up challenge when a caller lacks the required scope.

    ```python
    import base64
    import binascii
    from collections.abc import Mapping
    from typing import Any

    INVALID_PARAMS_CODE = -32602
    HEADER_MISMATCH_CODE = -32020
    BASE64_PREFIX = "=?base64?"
    BASE64_SUFFIX = "?="
    NAMED_METHODS = {
        "tools/call": "name",
        "resources/read": "uri",
        "prompts/get": "name",
        "tasks/get": "taskId",
        "tasks/update": "taskId",
        "tasks/cancel": "taskId",
    }
    TOOL_REQUIRED_SCOPES = {
        "check_code_quality": "mcp.repos.read",
        "update_readme": "mcp.docs.update",
    }


    def _decode_header_value(raw: str) -> str | None:
        """Decode an MCP Base64 header sentinel, or return None if invalid."""
        if raw.startswith(BASE64_PREFIX) and raw.endswith(BASE64_SUFFIX):
            encoded = raw[len(BASE64_PREFIX):-len(BASE64_SUFFIX)]
            try:
                return base64.b64decode(encoded, validate=True).decode("utf-8")
            except (binascii.Error, UnicodeDecodeError):
                return None
        return raw


    def _iter_x_mcp_headers(
        schema: Mapping[str, Any],
        prefix: tuple[str, ...] = (),
    ) -> list[tuple[tuple[str, ...], str]]:
        """Collect (argument_path, header_name) pairs from statically reachable properties."""
        pairs: list[tuple[tuple[str, ...], str]] = []
        properties = schema.get("properties")
        if not isinstance(properties, Mapping):
            return pairs
        for prop_name, prop_schema in properties.items():
            if not isinstance(prop_schema, Mapping):
                continue
            path = (*prefix, str(prop_name))
            header_name = prop_schema.get("x-mcp-header")
            if isinstance(header_name, str) and header_name:
                pairs.append((path, f"mcp-param-{header_name.lower()}"))
            pairs.extend(_iter_x_mcp_headers(prop_schema, path))
        return pairs


    def _read_path(mapping: Mapping[str, Any], path: tuple[str, ...]) -> tuple[bool, Any]:
        """Return (found, value) for a nested argument path."""
        current: Any = mapping
        for segment in path:
            if not isinstance(current, Mapping) or segment not in current:
                return False, None
            current = current[segment]
        return True, current


    def _format_param_value(value: Any) -> str | None:
        """Format scalar JSON values per 2026-07-28 Streamable HTTP encoding rules."""
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return str(value)
        if isinstance(value, str):
            return value
        return None


    def authorize_mcp_request(
        headers: Mapping[str, str],
        body: Mapping[str, Any],
        token_scopes: set[str],
        input_schema: Mapping[str, Any] | None = None,
    ) -> tuple[int, dict[str, str], dict[str, Any] | None]:
        """Verify 2026-07-28 header-body consistency and per-tool scopes."""
        lower_headers = {k.lower(): v for k, v in headers.items()}
        method = body.get("method")
        params = body.get("params") or {}
        meta = params.get("_meta") or {}

        body_version = meta.get("io.modelcontextprotocol/protocolVersion")
        if not body_version:
            return 400, {}, {
                "code": INVALID_PARAMS_CODE,
                "message": "InvalidParams: missing _meta protocolVersion.",
            }

        header_version = lower_headers.get("mcp-protocol-version")
        header_method = lower_headers.get("mcp-method")

        if header_method != method or header_version != body_version:
            return 400, {}, {
                "code": HEADER_MISMATCH_CODE,
                "message": "HeaderMismatch: MCP headers do not match request body.",
            }

        name_field = NAMED_METHODS.get(str(method))
        if name_field:
            expected_name = params.get(name_field)
            raw_name = lower_headers.get("mcp-name")
            decoded_name = _decode_header_value(raw_name) if raw_name is not None else None
            if decoded_name is None or decoded_name != expected_name:
                return 400, {}, {
                    "code": HEADER_MISMATCH_CODE,
                    "message": "HeaderMismatch: Mcp-Name does not match request body.",
                }

        if method == "tools/call" and input_schema is not None:
            arguments = params.get("arguments") or {}
            for path, header_key in _iter_x_mcp_headers(input_schema):
                found, arg_value = _read_path(arguments, path)
                raw_header = lower_headers.get(header_key)
                if not found or arg_value is None:
                    if raw_header is not None:
                        return 400, {}, {
                            "code": HEADER_MISMATCH_CODE,
                            "message": "HeaderMismatch: unexpected Mcp-Param header.",
                        }
                    continue
                expected = _format_param_value(arg_value)
                decoded = _decode_header_value(raw_header) if raw_header is not None else None
                if expected is None or decoded is None or decoded != expected:
                    return 400, {}, {
                        "code": HEADER_MISMATCH_CODE,
                        "message": "HeaderMismatch: Mcp-Param header does not match request body.",
                    }

        if method == "tools/call":
            tool_name = params.get("name")
            required_scope = TOOL_REQUIRED_SCOPES.get(str(tool_name))
            if required_scope is None:
                return 403, {}, None
            if required_scope not in token_scopes:
                challenge = f'Bearer error="insufficient_scope", scope="{required_scope}"'
                return 403, {"WWW-Authenticate": challenge}, None

        return 200, {}, None
    ```

## Detect and respond

Monitor both permission grants in Microsoft Entra ID and authorization rejections at your gateway so you spot scope creep and abuse early.

Run this Kusto query in Azure Monitor Log Analytics to find new delegated permission grants, App Role assignments, and privileged role activations over the last 24 hours:

```kusto
// Requires Microsoft Entra ID AuditLogs forwarded to Log Analytics
AuditLogs
| where TimeGenerated > ago(24h)
| where OperationName in (
    "Add app role assignment to service principal",
    "Add delegated permission grant",
    "Update application"
) or OperationName startswith "Add member to role"
| extend InitiatedByUser = tostring(InitiatedBy.user.userPrincipalName)
| extend TargetResource = tostring(TargetResources[0].displayName)
| project TimeGenerated, OperationName, InitiatedByUser, TargetResource, Result
| order by TimeGenerated desc
```

Run this Kusto query to find repeated HTTP 400, 401, and 403 responses. HTTP 400 includes the `-32020` header mismatches that the MCP server returns:

```kusto
// Requires Azure API Management diagnostic logs forwarded to Log Analytics
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| where ResponseCode in (400, 401, 403)
| where Url has "/mcp"
| summarize RejectionCount = count() by CallerIpAddress, ApiId, ResponseCode, bin(TimeGenerated, 15m)
| where RejectionCount >= 5
| order by TimeGenerated desc, RejectionCount desc
```

When an alert indicates unexpected scope expansion or unauthorized tool calls, take these steps:

1. Revoke refresh tokens or disable the affected user account or Entra Agent ID identity in Microsoft Entra ID.
2. Add the abused tool to the server's `blockList` in Azure AI Gateway (block overrides allow) or revoke the elevated permission grant or role assignment.
3. Review downstream repositories, build pipelines, and Azure resources accessed during the exposure window using the audit signals in [[risk:MCP08]].
4. Rotate any downstream credentials reachable from the MCP server and complete an Entra ID access review before restoring access.

## Review checklist

Use these checks alongside the [MCP implementation security review](../tools/security-review-skill.md) skill before releasing an MCP server or approving a permission change:

- [ ] Verify every inbound request is authenticated and authorized on every call at the server boundary, with unique server `aud` validation and no token passthrough (`MCP-01`).
- [ ] Confirm delegated permission scopes and App Roles follow least privilege, with no wildcard or broad admin scopes unless documented and approved (skill `MCP02:2025` test).
- [ ] Verify tools cannot expand their own permissions or register new privileged capabilities at runtime (skill `MCP02:2025` test).
- [ ] Assign autonomous agents dedicated Entra Agent ID identities governed by blueprints and Conditional Access instead of shared service principals (`MCP-01`).
- [ ] Enforce per-tool allowlists in Azure AI Gateway or server code rather than relying on server-wide API Management policies or an empty Foundry `allowed_tools` list.
- [ ] Verify Streamable HTTP servers targeting MCP specification 2026-07-28 check `MCP-Protocol-Version`, `Mcp-Method`, applicable `Mcp-Name`, and `Mcp-Param-*` headers against the JSON-RPC body and reject mismatches with HTTP 400 and `-32020` (`MCP-06`).
- [ ] Pin Azure MCP Server deployments to stable 3.0 or later, restrict exposed tools with `--namespace`, `--tool`, or `--read-only`, and omit all `--dangerously-disable-*` flags.
- [ ] Store permission definitions in policy-as-code with pull request review, enforce time-bound elevated role assignments, and run scheduled Entra ID access reviews.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
