export default {
  title: 'Reference architecture for MCP servers on Azure',
  description:
    'This architecture separates Model Context Protocol (MCP) security controls on Microsoft Azure across four planes. In the identity plane, users and agents send the RFC 8707 resource parameter to request access tokens from Microsoft Entra ID. In the client and access plane, users and agents send requests to Azure API Management. API Management retrieves signing keys and issuer metadata from Microsoft Entra ID, validates the JWT and audience claim, enforces rate limits and policies, and forwards authorized calls. Inside the private execution plane, MCP servers run in an Azure Virtual Network and use managed identities for Azure resources. They read secrets from Azure Key Vault, reach Cosmos DB, Managed Redis, Storage, and internal APIs over Azure Private Link private endpoints, and send outbound traffic through Azure Firewall to allowlisted destinations. In the observability and detection plane, both API Management and the MCP servers send centralized telemetry to Azure Monitor Log Analytics, Azure Monitor Application Insights, and Microsoft Sentinel.',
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
