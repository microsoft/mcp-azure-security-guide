export default {
  title: 'Multi-tenant MCP context isolation across Azure layers',
  description:
    'An MCP client authenticates with Microsoft Entra ID to obtain a token with tenant and user claims, then sends MCP POST requests to Azure API Management. API Management validates the token and forwards verified tenant and user claims to the MCP server inside a private virtual network without caching private responses. The MCP server inspects untrusted context and outputs with Prompt Shields and PII detection, stores ephemeral state handles in Azure Cache for Redis keyed by tenant, user, and handle with short expiry, persists data in Azure Cosmos DB with hierarchical partition keys, and emits read and purge telemetry to Azure Monitor and Microsoft Purview.',
  grid: `
    caller    entra     safety
    apim      server    redis
    audit     server    cosmos
  `,
  narrow: `
    entra     caller
    apim      apim
    redis     server
    cosmos    server
    safety    audit
  `,
  nodes: [
    { id: 'caller', label: 'MCP client', sublabel: 'Tenant A or Tenant B', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Issues tid and oid', role: 'control' },
    { id: 'apim', label: 'API Management', sublabel: 'Validates JWT, passes claims', role: 'control' },
    { id: 'safety', label: 'Prompt Shields', sublabel: 'PII and attack scan', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Scoped handles, private cache' },
    { id: 'redis', label: 'Cache for Redis', sublabel: 'Scoped keys and TTL', role: 'data' },
    { id: 'cosmos', label: 'Cosmos DB', sublabel: 'Tenant partition keys', role: 'data' },
    { id: 'audit', label: 'Monitor and Purview', sublabel: 'Audit logs and DSPM', role: 'control' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['server', 'redis', 'cosmos'] }],
  edges: [
    { from: 'caller', to: 'entra', label: 'Auth', kind: 'control' },
    { from: 'caller', to: 'apim', label: 'MCP POST' },
    { from: 'apim', to: 'server', label: 'Claims', kind: 'control' },
    { from: 'server', to: 'safety', label: 'Scan', kind: 'control' },
    { from: 'server', to: 'redis', label: 'Handles' },
    { from: 'server', to: 'cosmos', label: 'Partition' },
    { from: 'server', to: 'audit', label: 'Audit logs', kind: 'telemetry' },
  ],
};
