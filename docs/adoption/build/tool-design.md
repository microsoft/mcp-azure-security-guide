---
summary: "Design task-oriented MCP tools with bounded tool counts, clear descriptions, server-side guardrails, and structured outputs."
eyebrow: "Adoption · Build"
icon: tools
journey: build
---

# Tool design principles

<!-- guide:journey -->

**Who this is for.** This page is for developers designing tools for an MCP server. By the end of it, you can separate task-oriented tools from raw API wrappers, apply five core tool design rules, and avoid the four most common anti-patterns.

## Experience-oriented versus system APIs {#experience-oriented-vs-system-apis}

A frequent mistake when building MCP servers is treating them like REST APIs and exposing every operation as a separate tool. Large tool sets lower tool-selection accuracy.

Design for agent experience rather than API completeness. Traditional APIs expose endpoints for caller flexibility. MCP tools should expose tasks that accomplish a specific user goal. Apply two rules when you choose tools:

- Avoid auto-generating tools from OpenAPI specifications that expose every endpoint.
- Prefer task-oriented tools that encapsulate multi-step workflows.

| System API approach | Experience-oriented approach |
| --- | --- |
| `create_ticket`, `add_comment`, `assign_ticket`, `notify_user` | `file_support_request` (runs all 4 steps internally) |
| `list_deployments`, `get_deployment`, `get_logs` | `summarize_recent_deployments` (aggregates and summarizes) |
| `search_orders`, `get_order_details`, `get_customer_info` | `lookup_order` (combines all 3 and returns full context) |

Each tool invocation consumes tokens and forces the model to reason about the next step. Combining related operations into a single tool reduces complexity and improves reliability.

## Key design guidelines {#key-design-guidelines}

Apply these five guidelines when you design any MCP tool.

??? tip "1. Limit tool count"

    Language models perform worse when choosing from large tool sets. Keep each MCP server focused on a single domain with a manageable number of tools.

    If you have many operations, reduce the tool count:

    - Split operations across domain-specific MCP servers, such as Sales, Finance, and IT.
    - Group related operations into composite tools.
    - Use tool parameters for variations, such as a `status` parameter instead of `get_active_orders` and `get_pending_orders`.

    As a rule of thumb, if a single MCP server exposes more than 15 tools, consolidate them or split them across multiple servers.

??? tip "2. Use task-focused naming"

    Tool names should describe what the user accomplishes rather than what the backend system executes.

    - Replace `execute_sql_query` with `analyze_sales_trends`.
    - Replace `get_tickets_by_status` with `find_open_support_issues`.
    - Replace `update_record` with `change_customer_address`.

??? tip "3. Return decision-ready data"

    Return actionable summaries rather than raw data dumps that the model must parse. Instead of returning 100 rows of deployment logs, return a structured summary:

    ```json
    {
      "summary": "3 deployments in last 24h: 2 successful, 1 failed",
      "failed_deployment": {
        "name": "api-v2.1.3",
        "error": "Health check timeout",
        "recommendation": "Check database connection pool settings"
      },
      "recent_deployments": [
        {
          "name": "api-v2.1.3",
          "status": "failed"
        },
        {
          "name": "api-v2.1.2",
          "status": "succeeded"
        }
      ]
    }
    ```

??? tip "4. Embed guardrails server-side"

    Do not rely on language models to enforce business rules. Validate and constrain every operation inside your MCP server implementation:

    - Verify that refund amounts do not exceed the order total.
    - Block account deletion when the balance is greater than 0.
    - Require manager approval for expenses over $5000.
    - Enforce data residency rules based on tenant identity.

??? tip "5. Write clear descriptions"

    The description is the model's primary signal for when and how to call a tool. Keep descriptions to 2 or 3 sentences, start with an action verb, state what happens automatically, and specify when to use the tool:

    ```json
    {
      "name": "file_support_request",
      "description": "Creates a new support ticket with customer details, issue description, and priority. Automatically assigns the ticket to the right team based on category. Use when a customer reports a problem or needs help.",
      "inputSchema": {
        "type": "object",
        "additionalProperties": false,
        "properties": {
          "customer_email": {
            "type": "string",
            "format": "email",
            "maxLength": 254
          },
          "issue_type": {
            "type": "string",
            "enum": ["billing", "technical", "account"]
          },
          "description": {
            "type": "string",
            "maxLength": 2000
          }
        },
        "required": ["customer_email", "issue_type", "description"]
      }
    }
    ```

## Common anti-patterns {#common-anti-patterns}

Avoid these four patterns when building MCP tools.

??? warning "Exposing raw database queries"

    An `execute_sql(query: string)` tool creates SQL injection and data exposure risks, relies on models to generate valid SQL, and prevents reliable access control.

    Create purpose-specific tools such as `get_customer_orders` or `search_products` instead.

??? warning "Exposing too many similar tools"

    Exposing `get_active_orders`, `get_pending_orders`, `get_completed_orders`, and `get_cancelled_orders` inflates the tool count and confuses tool selection.

    Use a single `get_orders` tool with a `status` enum parameter instead.

??? warning "Returning unstructured text"

    Returning HTML, Markdown, or long prose forces the model to parse text and increases extraction errors.

    Return JSON with explicit fields that the agent can reference directly.

??? warning "Omitting rate limits and quotas"

    Allowing unlimited tool invocations lets runaway agent loops exhaust backend resources.

    Enforce rate limits in the MCP server, keyed by the caller's identity, and return HTTP 429 with `Retry-After` (MCP-03). Add a gateway limit as a second layer with [[cap:apim-mcp-passthrough]] or [[cap:ai-gateway-tool-controls]].

!!! warning "API Management policy scope"

    [[svc:apim]] applies MCP policies server-wide across all tools on an MCP server rather than per tool. When you need per-server tool allowlists or blocklists, use [[cap:ai-gateway-tool-controls]].

## Tool design checklist

Verify these items before writing tool schemas:

- [ ] Each MCP server exposes at most 15 focused, task-oriented tools.
- [ ] Every tool name describes a user task rather than a low-level database or CRUD call.
- [ ] Business rules and authorization checks run on the MCP server, never in prompt text alone (MCP-04).
- [ ] Tool descriptions state the action, automatic side effects, and intended trigger in 2 to 3 sentences.
- [ ] Rate limits run inside the MCP server per caller identity, with gateway limits as a second layer (MCP-03).

## Related risks and next steps

Related OWASP MCP Top 10, 2025 edition risks: [[risk:MCP02]] [[risk:MCP03]] [[risk:MCP05]]

- Return to the [Development best practices overview](../development-best-practices.md).
- Continue to [Schema design and error handling](schema-and-errors.md).
