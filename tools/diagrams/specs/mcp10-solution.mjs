export default {
  title: 'Multi-tenant MCP context isolation across Azure layers',
  description:
    'An MCP client authenticates with Microsoft Entra ID to obtain a token with tenant and user claims, then sends MCP POST requests to Azure API Management. API Management validates the token and forwards verified tenant and user claims to the MCP server inside a private virtual network without caching private responses. The MCP server inspects untrusted context and outputs with Prompt Shields, stores ephemeral state handles in Azure Managed Redis keyed by tenant, user, and handle with short expiry, persists data in Azure Cosmos DB with hierarchical partition keys and Entra ID data-plane access control, and emits read and purge telemetry to Azure Monitor. Microsoft Purview monitors data security posture separately.',
  grid: `
    caller    entra     safety
    apim      server    redis
    monitor   server    cosmos
    purview   .         .
  `,
  narrow: `
    entra     caller
    apim      apim
    redis     server
    cosmos    server
    safety    monitor
    purview   purview
  `,
  nodes: [
    { id: 'caller', label: 'MCP client', sublabel: 'Tenant A or Tenant B', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Issues tid and oid', role: 'control' },
    { id: 'apim', label: 'API Management', sublabel: 'Validates JWT, passes claims', role: 'control' },
    { id: 'safety', label: 'Prompt Shields', sublabel: 'Prompt attack scan', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Scoped handles, private cache' },
    { id: 'redis', label: 'Managed Redis', sublabel: 'Scoped keys and TTL', role: 'data' },
    { id: 'cosmos', label: 'Cosmos DB', sublabel: 'Tenant partition keys', role: 'data' },
    { id: 'monitor', label: 'Azure Monitor', sublabel: 'Audit logs and alerts', role: 'control' },
    { id: 'purview', label: 'Microsoft Purview', sublabel: 'DSPM posture', role: 'control' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['server', 'redis', 'cosmos'] }],
  edges: [
    { from: 'caller', to: 'entra', label: 'Auth', kind: 'control' },
    { from: 'caller', to: 'apim', label: 'MCP POST' },
    { from: 'apim', to: 'server', label: 'Claims', kind: 'control' },
    { from: 'server', to: 'safety', label: 'Scan', kind: 'control' },
    { from: 'server', to: 'redis', label: 'Handles' },
    { from: 'server', to: 'cosmos', label: 'Partition' },
    { from: 'server', to: 'monitor', label: 'Audit logs', kind: 'telemetry' },
  ],
};
