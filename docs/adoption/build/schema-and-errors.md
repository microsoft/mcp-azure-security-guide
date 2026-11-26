---
summary: "Define safe JSON Schema 2020-12 tool contracts, structured outputs, and sanitized error messages with trace context."
eyebrow: "Adoption · Build"
icon: file-code-outline
journey: build
---

# Schema design and error handling

<!-- guide:journey -->

**Who this is for.** This page is for developers defining tool contracts and error responses in an MCP server. By the end of it, you can write valid JSON Schema 2020-12 input and output schemas, enforce 2026-07-28 schema and error rules, and return actionable errors without leaking internal details.

## Input schema (required) {#input-schema-required}

Every tool must define an `inputSchema` using JSON Schema. The schema acts as the contract between your tool and the calling agent.

Follow these Model Context Protocol (MCP) specification 2026-07-28 requirements:

- Set `inputSchema` to a valid JSON Schema object (never `null`) with `type: "object"` at the root.
- Default to JSON Schema 2020-12 when no `$schema` field is present.

For tools that take no parameters, the specification recommends `{"type": "object", "additionalProperties": false}`, though `{"type": "object"}` is also valid. It also recommends (`SHOULD`) keeping tool names between 1 and 128 characters, case-sensitive, using only `A-Z`, `a-z`, `0-9`, `_`, `-`, and `.`, and unique within a server.

!!! spec "Changed in 2026-07-28"

    JSON Schema 2020-12 became the default dialect in MCP specification 2025-11-25 under SEP-1613. MCP specification 2026-07-28 (SEP-2106) permits any JSON Schema 2020-12 keyword and adds two security rules. Implementations must not automatically dereference a `$ref` that resolves to a network URI, and any opt-in mode must default to off. Implementations should bound composition keywords by depth, subschema count, and time budget to prevent denial of service. Servers should also return `tools/list` results in a deterministic order to support caching. See [What's new](../../whats-new.md) for the full changelog.

Keep schemas simple and self-documenting. Clear property descriptions tell the model both what values are valid and when to choose each option.

??? example "Good input schema"

    ```json
    {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "customer_email": {
          "type": "string",
          "format": "email",
          "maxLength": 254,
          "description": "Customer email address for communication and ticket tracking."
        },
        "issue_type": {
          "type": "string",
          "enum": ["billing", "technical", "account"],
          "description": "Category of the support request. Use 'billing' for payment issues, 'technical' for product problems, or 'account' for login and access issues."
        },
        "priority": {
          "type": "string",
          "enum": ["low", "normal", "high", "urgent"],
          "default": "normal",
          "description": "Urgency level. Use 'urgent' only for system outages affecting multiple users. Default is 'normal' for standard requests."
        },
        "description": {
          "type": "string",
          "maxLength": 2000,
          "description": "Detailed description of the issue in the customer's own words, including error messages or symptoms."
        }
      },
      "required": ["customer_email", "issue_type", "description"]
    }
    ```

    This schema works well for five reasons:

    - `"additionalProperties": false` rejects unexpected fields before execution (MCP-04).
    - `maxLength` bounds cap free-text fields against oversized payloads (MCP-04).
    - Enums constrain choices and prevent invalid values.
    - Descriptions explain when to pick each option.
    - Required fields state what the caller must supply, and defaults cover common cases.

    Turn on format assertion in your validator, or add a `pattern`, because JSON Schema 2020-12 treats `format` as an annotation by default.

## Output schema (optional) {#output-schema-optional}

Tools can define an `outputSchema` to validate structured results.

When you provide an `outputSchema`:

- Servers must return structured results that conform to the schema.
- MCP clients should validate results against the schema.
- Results can include both `content` (unstructured) and `structuredContent` (structured) fields.

Output schemas enable strict validation, provide explicit types for downstream code, and help models parse tool responses reliably.

## Output content guidelines {#output-content-guidelines}

Return structured JSON with explicit fields rather than HTML or verbose prose. MCP supports additional content types such as base64-encoded images and resource links, but start with structured JSON unless a tool specifically requires richer media.

Avoid unstructured responses that bury values in prose:

```json
{
  "message": "Ticket #12345 created successfully. Assigned to IT team. Customer will be notified via email."
}
```

Prefer a full MCP tool result that places the structured object in `structuredContent` and also returns the serialized JSON in a `content` text block for compatibility:

```json
{
  "resultType": "complete",
  "content": [
    {
      "type": "text",
      "text": "{\"ticket_id\":\"12345\",\"status\":\"open\",\"assigned_team\":\"IT\",\"estimated_response_time\":\"2 hours\",\"next_steps\":[\"Customer notified via email\",\"IT team alerted\",\"Agent will follow up if no response in 2 hours\"]}"
    }
  ],
  "structuredContent": {
    "ticket_id": "12345",
    "status": "open",
    "assigned_team": "IT",
    "estimated_response_time": "2 hours",
    "next_steps": [
      "Customer notified via email",
      "IT team alerted",
      "Agent will follow up if no response in 2 hours"
    ]
  }
}
```

Structured fields let the agent read `ticket_id` and `status` directly without parsing prose.

## Two types of errors {#two-types-of-errors}

MCP distinguishes between errors an agent can correct and protocol-level failures.

**Tool execution errors** set `isError: true` for problems the model can understand and act on, such as missing permissions, validation failures, or rate limits:

```json
{
  "resultType": "complete",
  "content": [
    {
      "type": "text",
      "text": "User lacks permission to approve expenses over $5000. Required role: Finance.Approver. Your roles: Employee. Suggested action: Request approval from the finance team."
    }
  ],
  "isError": true
}
```

**Protocol errors** use JSON-RPC error objects for structural failures such as malformed requests, unknown tools, or invalid headers.

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 requires `resultType` on results (such as `"complete"`, `"input_required"`, or `"task"`). Resource-not-found errors move from `-32002` to `-32602` (SEP-2164), though clients should still accept `-32002` from older servers. Codes `-32020` through `-32099` are reserved for MCP, including `-32020` (`HeaderMismatch`), `-32021` (`MissingRequiredClientCapability`), and `-32022` (`UnsupportedProtocolVersion`). See [What's new](../../whats-new.md).

## Writing effective error messages {#writing-effective-error-messages}

Structure every tool execution error in three parts: what happened, why it happened, and what to do next.

??? example "Effective error messages"

    **Rate limit:**

    ```text
    Rate limit exceeded: 100 requests per minute. Current usage: 103 requests.
    Wait 45 seconds before retrying or reduce request frequency.
    ```

    **Validation error:**

    ```text
    Invalid date format in 'start_date' field. Received: '2024/12/23'.
    Expected format: YYYY-MM-DD (for example, '2024-12-23').
    ```

    **Permission error:**

    ```text
    Insufficient permissions to delete customer records. Required role: Admin.
    Your roles: Viewer, Editor. Contact your administrator to request Admin access.
    ```

    **Resource not found:**

    ```text
    No order #12345 is in your account. Verify the order ID and try again.
    ```

??? example "Poor error messages"

    Avoid vague messages such as `"Error"`, `"Invalid input"`, `"Permission denied"`, or `"Not found"`. They give the agent no context and no path to recover.

## Security considerations {#security-considerations}

!!! warning "Balance helpfulness with information disclosure"

    Error messages must help agents recover without exposing sensitive system details.

    Never expose these details in error messages:

    - Internal file paths, stack traces, or database schemas.
    - Other users' data, such as emails, names, or account details.
    - Whether specific resources exist, which enables enumeration attacks.
    - API keys, connection strings, or credentials.
    - Internal system architecture or backend service names.

    Safe details to include:

    - What business operation failed, such as a refund request or ticket creation.
    - Why it failed at a business logic level, such as insufficient permissions or an invalid date format.
    - What the agent should do next, such as waiting 45 seconds or requesting approval.
    - A sanitized request or correlation ID for support teams.

    Log full error details server-side for debugging and return sanitized messages to agents.

??? example "Secure versus insecure error messages"

    **Insecure (information disclosure):**

    ```text
    User john.doe@company.com does not exist in database table 'users'
    (connection: sql-prod-eastus.database.windows.net)
    ```

    **Secure alternative:**

    ```text
    Unable to process request. Verify the email address and try again.
    Request ID: req-abc-123
    ```

    **Insecure (excessive technical detail):**

    ```text
    NullReferenceException at OrderService.cs:142 in GetCustomerOrders().
    Stack trace: [...]
    ```

    **Secure alternative:**

    ```text
    Unable to retrieve orders at this time. Try again or contact support.
    Request ID: req-xyz-789
    ```

## Include tracing information {#include-tracing-information}

Include a sanitized request ID in tool error responses so operations teams can correlate agent failures with server logs:

```json
{
  "resultType": "complete",
  "content": [
    {
      "type": "text",
      "text": "Unable to create ticket due to a temporary service issue. Request ID: req-abc-123. Retry in a few moments."
    }
  ],
  "isError": true
}
```

In MCP specification 2026-07-28, `_meta` reserves `traceparent`, `tracestate`, and `baggage` for OpenTelemetry trace context propagation (SEP-414). Sending these keys is optional, and any present value must follow the W3C Trace Context and W3C Baggage formats. Log stack traces, redacted input parameters, user identity, and backend service names server-side only, such as in [[svc:app-insights]] and [[svc:log-analytics]].

## Schema and error checklist

Verify these items before exposing tools to agents:

- [ ] Every tool defines a valid JSON Schema 2020-12 `inputSchema` with `"additionalProperties": false`, string bounds, and no automatic network `$ref` dereferencing (MCP-04).
- [ ] Composition keywords are bounded by depth, subschema count, and time budget (MCP-11).
- [ ] Tool responses return structured JSON with `resultType` and conform to `outputSchema` when declared.
- [ ] Error messages state what failed, why, and the next action without leaking internal paths, schemas, or credentials.
- [ ] Sanitized request IDs link agent errors to server-side logs.

## Related risks and next steps

Related OWASP MCP Top 10, 2025 edition risks: [[risk:MCP05]] [[risk:MCP08]] [[risk:MCP10]]

- Return to [Tool design principles](tool-design.md).
- Continue to [Tasks extension security](tasks-security.md).
