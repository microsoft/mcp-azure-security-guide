export default {
  title: 'Reference architecture for MCP servers on Azure',
  description:
    'In the identity plane, users and agents send the RFC 8707 resource parameter to Microsoft Entra ID for access tokens. In the client and access plane, users and agents send requests to Azure API Management. API Management fetches Entra ID signing keys and issuer metadata, validates the JWT and audience claim, enforces rate limits and policies, and forwards authorized calls. In the private execution plane, MCP servers run in an Azure Virtual Network with managed identities and read Azure Key Vault secrets. They reach Cosmos DB, Managed Redis, Storage, and internal APIs over Azure Private Link private endpoints and route egress through Azure Firewall to allowlisted destinations. In the observability and detection plane, API Management and the MCP servers send telemetry to Azure Monitor Log Analytics, Application Insights, and Microsoft Sentinel.',
  grid: `
    entra   .       .       kv
    users   apim    mcp     data
    .       .       .       egress
    telem   telem   telem   telem
  `,
  narrow: `
    .   users   users
    .   entra   entra
    .   apim    apim
    .   mcp     mcp
    .   .       kv
    .   .       data
    .   .       egress
    .   telem   telem
  `,
  nodes: [
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Tokens per MCP server audience', role: 'control' },
    { id: 'users', label: 'Users and agents', sublabel: 'End users, IDEs, AI agents', role: 'actor' },
    {
      id: 'apim',
      label: 'Azure API Management',
      sublabel: 'MCP gateway',
      items: ['JWT validation', 'Audience validation', 'Rate limiting', 'Policy enforcement'],
      role: 'control',
    },
    { id: 'mcp', label: 'MCP servers', items: ['Managed identities', 'Tool execution', 'Context handling'] },
    { id: 'kv', label: 'Azure Key Vault', role: 'data' },
    { id: 'data', label: 'Data and dependencies', sublabel: 'Cosmos DB, Managed Redis, Storage, APIs', role: 'data' },
    { id: 'egress', label: 'Egress controls', sublabel: ['Azure Firewall', 'Allowlisted destinations'], role: 'control' },
    { id: 'telem', label: 'Centralized telemetry', sublabel: 'Log Analytics, Application Insights, Microsoft Sentinel' },
  ],
  zones: [
    { label: 'Identity plane', nodes: ['entra'] },
    { label: 'Client and access plane', nodes: ['apim'] },
    { label: 'Private execution plane, virtual network and private endpoints', nodes: ['mcp', 'kv', 'data', 'egress'] },
    { label: 'Observability and detection plane', nodes: ['telem'] },
  ],
  edges: [
    { from: 'users', to: 'apim' },
    { from: 'apim', to: 'mcp' },
    { from: 'mcp', to: 'kv' },
    { from: 'mcp', to: 'data' },
    { from: 'mcp', to: 'egress' },
    { from: 'entra', to: 'apim', label: 'Signing keys and issuer metadata', kind: 'control' },
    { from: 'users', to: 'entra', label: 'Access token', kind: 'control', twoWay: true },
    { from: 'apim', to: 'telem', kind: 'telemetry' },
    { from: 'mcp', to: 'telem', kind: 'telemetry' },
  ],
};
