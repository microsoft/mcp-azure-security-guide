---
summary: "Design task-oriented MCP tools with bounded tool counts, clear descriptions, server-side guardrails, and structured outputs."
eyebrow: "Adoption · Build"
icon: tools
journey: build
---

# Tool design principles

<!-- guide:journey -->

**Who this is for.** Read this page if you design tools for an MCP server. Use it to build task-oriented tools instead of raw API wrappers, apply 5 design guidelines, and avoid 4 common anti-patterns.

## Experience-oriented versus system APIs {#experience-oriented-vs-system-apis}

Do not treat an MCP server like a REST API by exposing every endpoint as a separate tool. Large tool sets lower tool-selection accuracy.

Design tools around user goals instead of API completeness. Traditional APIs expose granular endpoints for caller flexibility, while MCP tools should complete a specific user task. Apply 2 rules when you define tools:

- Do not auto-generate a tool for every endpoint in an OpenAPI specification.
- Combine multi-step workflows into single task-oriented tools.

| System API approach | Experience-oriented approach |
| --- | --- |
| `create_ticket`, `add_comment`, `assign_ticket`, `notify_user` | `file_support_request`. Runs all 4 steps internally. |
| `list_deployments`, `get_deployment`, `get_logs` | `summarize_recent_deployments`. Aggregates and summarizes deployments. |
| `search_orders`, `get_order_details`, `get_customer_info` | `lookup_order`. Combines all 3 calls and returns full context. |

Each tool call consumes tokens and forces the model to decide the next step. Combining related operations into one tool cuts extra reasoning steps and improves reliability.

## Key design guidelines {#key-design-guidelines}

Apply these 5 guidelines when you design tools for an MCP server.

??? tip "1. Limit tool count"

    Language models pick tools less accurately as the tool set grows. Keep each MCP server focused on one domain.

    When your domain has many operations, reduce the tool count:

    - Split operations across domain-specific MCP servers, such as Sales, Finance, and IT.
    - Group related operations into composite tools.
    - Replace variant tools with parameters, such as a `status` parameter instead of `get_active_orders` and `get_pending_orders`.

    As a rule of thumb, if one MCP server exposes more than 15 tools, consolidate related tools or split them across separate servers.

??? tip "2. Use task-focused naming"

    Name each tool after the user goal, not the backend operation:

    - Replace `execute_sql_query` with `analyze_sales_trends`.
    - Replace `get_tickets_by_status` with `find_open_support_issues`.
    - Replace `update_record` with `change_customer_address`.

??? tip "3. Return decision-ready data"

    Return structured summaries instead of raw data dumps that the model must parse. For example, return this summary instead of 100 rows of deployment logs:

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

    Do not rely on language models to enforce business rules. Validate and constrain every operation inside your MCP server code:

    - Reject refunds that exceed the order total.
    - Block account deletion when the balance is greater than 0.
    - Require manager approval for expenses over $5000.
    - Enforce data residency rules based on tenant identity.

??? tip "5. Write clear descriptions"

    The model relies on the tool description to decide when and how to call a tool. Keep each description to 2 or 3 sentences. Start with an action verb, state any automatic side effects, and say when to use the tool:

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

Avoid these 4 patterns when you design tools for an MCP server.

??? warning "Exposing raw database queries"

    An `execute_sql(query: string)` tool creates SQL injection and data exposure risks. It also relies on the model to write valid SQL and prevents reliable access control.

    Expose purpose-specific tools such as `get_customer_orders` or `search_products` instead.

??? warning "Exposing too many similar tools"

    Exposing separate tools such as `get_active_orders`, `get_pending_orders`, `get_completed_orders`, and `get_cancelled_orders` inflates the tool count and lowers tool-selection accuracy.

    Use one `get_orders` tool with a `status` enum parameter instead.

??? warning "Returning unstructured text"

    Returning HTML, Markdown, or long prose forces the model to parse text and increases extraction errors.

    Return JSON with explicit fields that the agent can reference directly.

??? warning "Omitting rate limits and quotas"

    Without rate limits, a runaway agent loop can exhaust backend resources.

    Enforce per-caller rate limits in the MCP server and return HTTP 429 with `Retry-After` (MCP-03). Add a second rate limit at the gateway with [[cap:apim-mcp-passthrough]] or [[cap:ai-gateway-tool-controls]].

!!! warning "API Management policy scope"

    [[svc:apim]] applies MCP policies across every tool on an MCP server rather than to individual tools. To allow or block individual tools on each server, use [[cap:ai-gateway-tool-controls]].

## Tool design checklist

Verify these items before you write tool schemas:

- [ ] Limit each MCP server to at most 15 focused, task-oriented tools.
- [ ] Name every tool after a user task instead of a low-level database or CRUD call.
- [ ] Enforce business rules and authorization checks in the MCP server, never in prompt text alone (MCP-04).
- [ ] Write 2 to 3 sentence descriptions that state the action, automatic side effects, and intended trigger.
- [ ] Enforce per-caller rate limits in the MCP server, with gateway limits as a second layer (MCP-03).

## Related risks and next steps

Related OWASP MCP Top 10, 2025 edition risks: [[risk:MCP02]] [[risk:MCP03]] [[risk:MCP05]]

- Return to the [Development best practices overview](../development-best-practices.md).
- Continue to [Schema design and error handling](schema-and-errors.md).
