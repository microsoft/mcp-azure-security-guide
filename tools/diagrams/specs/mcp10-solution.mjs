export default {
  title: 'Multi-tenant MCP context isolation across Azure layers',
  description:
    'An MCP client for Tenant A or Tenant B authenticates with Microsoft Entra ID to obtain a token carrying tenant and user claims, then sends MCP POST requests to Azure API Management. API Management validates the JWT and forwards verified tenant and user claims to the MCP server inside a private virtual network without caching private responses. The MCP server calls Azure AI Content Safety Prompt Shields to scan untrusted context and outputs. Inside the private virtual network, the MCP server stores ephemeral state handles in Azure Managed Redis under keys scoped to tenant, user, and handle, with short TTLs. It persists data in Azure Cosmos DB with hierarchical tenant partition keys and Entra ID data-plane access control. The MCP server sends read and purge audit logs to Azure Monitor, while Microsoft Purview monitors data security posture separately.',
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
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'tid and oid claims', role: 'control' },
    { id: 'apim', label: 'API Management', sublabel: 'JWT check and claims', role: 'control' },
    { id: 'safety', label: 'Prompt Shields', sublabel: 'Prompt attack scan', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Scoped handles, private cache' },
    { id: 'redis', label: 'Managed Redis', sublabel: 'Scoped keys and TTL', role: 'data' },
    { id: 'cosmos', label: 'Cosmos DB', sublabel: 'Tenant partition keys', role: 'data' },
    { id: 'monitor', label: 'Azure Monitor', sublabel: 'Audit logs and alerts', role: 'control' },
    { id: 'purview', label: 'Microsoft Purview', sublabel: 'Data security posture', role: 'control' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['server', 'redis', 'cosmos'] }],
  edges: [
    { from: 'caller', to: 'entra', label: 'Token', kind: 'control' },
    { from: 'caller', to: 'apim', label: 'MCP POST' },
    { from: 'apim', to: 'server', label: 'Claims', kind: 'control' },
    { from: 'server', to: 'safety', label: 'Scan', kind: 'control' },
    { from: 'server', to: 'redis', label: 'Handles' },
    { from: 'server', to: 'cosmos', label: 'Partition' },
    { from: 'server', to: 'monitor', label: 'Audit logs', kind: 'telemetry' },
  ],
};
