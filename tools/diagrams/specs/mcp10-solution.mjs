export default {
  title: 'Multi-tenant MCP context isolation across Azure layers',
  description:
    'An MCP client for Tenant A or Tenant B requests a token from Microsoft Entra ID and receives a JWT with tid and oid claims. The MCP client sends MCP POST calls to Azure API Management, which validates JWTs and forwards verified claims over virtual network integration to replicated MCP servers in an Azure Virtual Network. The MCP servers send untrusted context and outputs to Prompt Shields in Azure AI Content Safety for prompt scanning, and send read and purge audit logs to Azure Monitor. Using a managed identity, the MCP servers reach platform services outside the virtual network through private endpoints over Azure Private Link: Azure Managed Redis stores scoped state handles with short TTLs, and Azure Cosmos DB stores context with hierarchical tenant partition keys. Microsoft Purview runs data security posture checks on Azure Cosmos DB.',
  grid: `
    caller    entra     safety    purview
    apim      .         server    cosmos
    .         monitor   pe        redis
  `,
  narrow: `
    caller    caller    .
    entra     entra     .
    apim      apim      .
    safety    monitor   .
    server    server    .
    pe        .         .
    .         .         .
    cosmos    redis     .
    purview   .         .
  `,
  nodes: [
    { id: 'caller', label: 'MCP client', sublabel: 'Tenant A or Tenant B', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'tid and oid claims', role: 'control' },
    {
      id: 'apim',
      label: 'Azure API Management',
      sublabel: 'JWT check',
      role: 'control',
    },
    { id: 'safety', label: 'Prompt Shields', sublabel: 'Azure AI Content Safety', role: 'control' },
    {
      id: 'server',
      label: 'MCP servers',
      sublabel: ['Managed identity', 'Private cache'],
      stack: true,
    },
    { id: 'pe', label: 'Private endpoints', sublabel: 'Azure Private Link' },
    { id: 'redis', label: 'Azure Managed Redis', sublabel: 'Scoped handles, TTL', role: 'data' },
    { id: 'cosmos', label: 'Azure Cosmos DB', sublabel: 'Tenant partitions', role: 'data' },
    { id: 'monitor', label: 'Azure Monitor', sublabel: 'Read and purge logs' },
    { id: 'purview', label: 'Microsoft Purview', sublabel: 'Data security posture' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['pe', 'server'], kind: 'vnet' },
    { label: 'Platform services', nodes: ['redis', 'cosmos'], kind: 'group' },
  ],
  edges: [
    { from: 'caller', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'entra', to: 'caller', label: 'JWT (tid, oid)', kind: 'control' },
    { from: 'caller', to: 'apim', label: 'MCP POST' },
    { from: 'apim', to: 'server', label: 'Verified claims' },
    { from: 'server', to: 'safety', label: 'Prompt scan', kind: 'control' },
    { from: 'server', to: 'pe' },
    { from: 'pe', to: 'redis' },
    { from: 'pe', to: 'cosmos' },
    { from: 'server', to: 'monitor', kind: 'telemetry' },
    { from: 'purview', to: 'cosmos', label: 'Posture audit', kind: 'control' },
  ],
};
