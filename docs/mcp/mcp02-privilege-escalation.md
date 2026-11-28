---
risk: MCP02
---

# MCP02: Privilege Escalation via Scope Creep

## Key takeaways

- Define explicit delegated permission scopes in [[svc:entra-id]] for each MCP tool capability and avoid broad admin roles.
- Give each autonomous agent a dedicated [[svc:entra-agent-id]] identity and govern agent groups with blueprints.
- Enforce per-server tool allowlists and blocklists in [[svc:ai-gateway]], not server-wide [[svc:apim]] policies.
- Limit [[svc:azure-mcp-server]] to minimum namespaces or tools, with read-only mode when tools need no writes.
- In your MCP server, reject `Mcp-Method` or `Mcp-Name` mismatches against the body with HTTP 400 and `-32020`.
- Make elevated roles eligible and time-bound with [[cap:entra-pim-azure-resources]]. Run periodic [[cap:entra-access-reviews]].

## Real-world scenario

![Sketch of a user's scope growing through forgotten feature flags until the user holds superadmin privileges](../images/mcp02-scenario.webp)

!!! attack "Scenario: The feature that never left"

    Madeline's team builds an MCP server to help developers check code quality. Initially, it only needs read-only access to GitHub repositories. Six months later, a new feature requires write access to update README files. A developer grants write permissions, the feature launches, and the team moves on.

    A year later, the README feature is deprecated but the write permissions remain. When a developer's credentials are later compromised through a phishing attack, the attacker inherits the MCP server's accumulated permissions. What began as a read-only tool can now read and modify production repositories, inject malicious code, and alter build pipelines.

    <!-- guide:seen-in-production -->

## Understanding the risk

Teams add permissions for new capabilities and rarely revoke them when capabilities change or retire. That drift creates scope creep. The MCP server accumulates more authority than it uses. Because MCP servers often serve many users, excess permissions let one compromised token, identity, or service account unlock unintended capabilities.

Model Context Protocol (MCP) specification 2026-07-28 defines request metadata headers under Specification Enhancement Proposal (SEP) SEP-2243 for [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http). MCP clients send `MCP-Protocol-Version` and `Mcp-Method` on every request. They send `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`, plus `tasks/get`, `tasks/update`, and `tasks/cancel` with the Tasks extension. Servers that process the body must reject header-body mismatches with HTTP 400 and JSON-RPC error `-32020` (`HeaderMismatchError`). Gateway checks without server-side body verification let callers spoof headers to bypass per-tool rules.

Default-open hosts worsen scope creep. In Microsoft Foundry's MCP tool, an empty `allowed_tools` list (`[]`) permits every tool instead of zero.

<!-- guide:diagram mcp02-attack -->

## The Azure solution

Control scope creep with explicit scopes, expiration, per-tool checks, and periodic reviews.

| Control | Service | Status | Layer |
|---|---|---|---|
| Per-agent identities and blueprints | [[svc:entra-agent-id]] | [[status:entra-agent-id-platform]] | Identity |
| Conditional Access for agent identities | [[svc:entra-agent-id]] | [[status:entra-ca-agent-identities]] | Identity |
| Periodic entitlement reviews | [[svc:entra-id]] | [[status:entra-access-reviews]] | Governance |
| Per-server tool allowlists and blocklists | [[svc:ai-gateway]] | [[status:ai-gateway-tool-controls]] | Gateway |
| Server-wide token and scope validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Per-tool header routing | [[svc:apim]] | [[status:apim-mcp-header-routing]] | Gateway |
| Namespace, tool, and read-only limits | [[svc:azure-mcp-server]] | [[status:azure-mcp-server-3]] | Server |
| Host-side `allowed_tools` and approval gates | [[svc:foundry]] | [[status:foundry-mcp-tool]] | Host |
| Allowed tools list posture recommendation | [[svc:defender-for-cloud]] | [[status:defender-mcp-allowed-tools]] | Posture |

<!-- guide:diagram mcp02-solution -->

### Identity and least-privilege roles

Define explicit delegated permission scopes in Microsoft Entra ID per MCP tool, such as `mcp.repos.read` or `mcp.docs.update`. Avoid broad or catch-all roles and scopes that grant more access than required.

Give each autonomous agent a dedicated [[svc:entra-agent-id]] identity instead of a shared service principal. A stolen token then affects only that agent. Agent identities are single-tenant service principals with an `agent` subtype. Group related agents under an agent identity blueprint so one Conditional Access policy covers every identity created from it. Agent Conditional Access requires Microsoft 365 E7, or Microsoft Agent 365 plus Entra ID P1 or Microsoft 365 E3. Agent Conditional Access excludes delegated on-behalf-of user requests, which follow the signed-in user's policies.

Make elevated built-in and custom Azure resource roles eligible and time-bound at resource scope with [[cap:entra-pim-azure-resources]]. Operators activate them just in time, so elevated access expires automatically. Isolate each MCP server in its own container with the Network security controls to block access to other workloads.

### Gateway tool controls and API Management limits

Use [[svc:ai-gateway]] for per-tool controls. It enforces per-server `allowList`, `blockList`, `accessState`, and request rate limits before backend calls, and `blockList` overrides `allowList`. See the [Azure AI Gateway MCP tool controls lab](https://github.com/Azure/aigateway/blob/main/labs/05-mcp-tool-controls/README.md). It also provides [[cap:ai-gateway-mcp-2026-07-28]].

!!! warning "API Management policies apply to all tools on an MCP server"

    [[svc:apim]] policies apply server-wide to every tool, not individual tools. Microsoft Learn does not document [[cap:apim-mcp-header-routing]]. Do not rely on `Mcp-Method` or `Mcp-Name` policy branches for per-tool control. Move high-privilege write tools to a separate MCP server with its own audience and scopes. Otherwise, enforce per-tool allowlists in [[svc:ai-gateway]] and your MCP server.

Intermediaries that enforce policy on mirrored MCP headers should reject requests unless `MCP-Protocol-Version` names a revision that requires header-body validation.

### Server and host tool scoping

Pin [[svc:azure-mcp-server]] to stable version 3.0 or later because the npm `latest` tag points to a 4.0 beta. Pair `--namespace` or `--tool` and `--read-only` with Azure RBAC so callers reach only authorized Azure resources.

In the [[svc:foundry]] MCP tool, list approved tools in `allowed_tools` and set `require_approval` for state-changing operations. Track servers without allowlists with [[cap:defender-mcp-allowed-tools]].

### Policy-as-code, change management, and access reviews

Encode MCP role assignments, scope mappings, and allowlists as policy-as-code in Bicep, Terraform, or Open Policy Agent Rego. Enforce them in CI/CD pull requests with separation of duties and human approval for non-routine grants. Log every permission change in immutable, tamper-evident audit logs.

!!! warning "Azure does not reduce permissions automatically"

    Azure does not reduce permissions based on actual usage. Remove unused permissions with periodic [[cap:entra-access-reviews]].

### Network security

Place MCP servers in a [[svc:virtual-network]]. Connect them to downstream data stores and backends through a [[svc:private-link]]. Callers then cannot bypass gateway token checks or tool allowlists. Separate read-only and write-capable MCP servers onto distinct endpoints or subnets to reinforce scope boundaries.

Set the MCP server subnet network security group by gateway tier:

- **Azure API Management.** Classic Developer and Premium tiers support virtual network injection, and Premium v2 injects into a delegated subnet. Standard v2 and Premium v2 support outbound-only virtual network integration. With either option, allow inbound traffic only from the API Management or integration subnet. Without virtual network connectivity, allow the static public IP of the classic Developer, Basic, Standard, or Premium tier. Consumption and v2 tiers lack deterministic IPs, so allow only the Azure region's IP ranges.
- **Azure AI Gateway.** Azure AI Gateway is separate from API Management and documents no outbound IP or service tag. Allow inbound traffic only from the delegated subnet after you enable [[cap:ai-gateway-vnet-integration]].

## Implement

Enforce server-wide gateway token checks and restrict MCP server tools. Verify header-body consistency and per-tool scopes in server code.

=== "API Management policy"

    Attach this policy to `<inbound>` on your API Management MCP API. It validates the audience, client application, and `scp` claim for delegated calls. For app-only agent tokens, check `roles` instead, or expose a separate API. Replace placeholders with your tenant, client, and audience values and test against a real tenant token.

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

    Pin Azure MCP Server to the stable 3.0.0 release and limit exposed namespaces or tools to the minimum. Never pass `--dangerously-disable-http-incoming-auth`, `--dangerously-disable-elicitation`, or `--dangerously-disable-ssrf-protections-by-namespace` in production.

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

    Validate `MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`, and `Mcp-Param-*` headers against the JSON-RPC body before per-tool scope checks. Pass `headers` as a case-insensitive mapping and pass the tool's `inputSchema`. The helper lowercases header names, resolves `x-mcp-header`, formats booleans as `"true"` or `"false"`, and decodes Base64 sentinels (`=?base64?...?=`).

    The helper rejects requests in four cases:

    - HTTP 400 and `-32602` when `_meta` lacks a protocol version.
    - HTTP 400 and `-32020` on a header-body mismatch or missing annotated header.
    - HTTP 403 with no challenge when `TOOL_REQUIRED_SCOPES` omits the tool. It denies unlisted tools by default.
    - HTTP 403 with a `WWW-Authenticate` step-up challenge when the caller lacks the required scope.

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

Monitor Entra ID permission grants and gateway rejections to spot scope creep early.

Query Azure Monitor Log Analytics for new delegated grants, App Role assignments, and privileged role activations in the last 24 hours:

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

Query repeated HTTP 400, 401, and 403 responses. HTTP 400 includes MCP server `-32020` header mismatches:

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

When alerts show unexpected scope expansion or unauthorized tool calls, act in order:

1. Revoke refresh tokens or disable the affected user or Entra Agent ID identity in Entra ID.
2. Add the abused tool to Azure AI Gateway `blockList`, which overrides `allowList`, or revoke the elevated grant or role.
3. Check downstream repositories, build pipelines, and Azure resources accessed in the exposure window with [[risk:MCP08]].
4. Rotate reachable downstream credentials and complete an Entra ID access review before you restore access.

## Review checklist

Run these checks alongside the [MCP implementation security review](../tools/security-review-skill.md) skill before a release or permission change:

- [ ] Verify the MCP server authenticates and authorizes every request, validates its unique `aud` claim, and blocks token passthrough (`MCP-01`).
- [ ] Confirm least-privilege delegated scopes and App Roles, with no wildcard or broad admin scopes unless documented and approved (skill `MCP02:2025` test).
- [ ] Verify tools cannot expand their own permissions or register privileged capabilities at runtime (skill `MCP02:2025` test).
- [ ] Confirm autonomous agents use dedicated Entra Agent ID identities under blueprints and Conditional Access, not shared service principals (`MCP-01`).
- [ ] Confirm Azure AI Gateway or MCP server code enforces per-tool allowlists, not server-wide API Management policies or an empty Foundry `allowed_tools` list.
- [ ] Verify 2026-07-28 Streamable HTTP servers validate `MCP-Protocol-Version`, `Mcp-Method`, applicable `Mcp-Name`, and `Mcp-Param-*` headers against the body and reject mismatches with HTTP 400 and `-32020` (`MCP-06`).
- [ ] Confirm Azure MCP Server pins stable version 3.0 or later, scopes tools with `--namespace`, `--tool`, or `--read-only`, and omits all `--dangerously-disable-*` flags.
- [ ] Confirm time-bound elevated roles, periodic Entra ID access reviews, and policy-as-code permissions with pull request review.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
