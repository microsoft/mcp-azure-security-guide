// Reference architecture for Model Context Protocol (MCP) servers on Microsoft Azure.
export default {
  title: 'Reference architecture for MCP servers on Azure',
  description:
    'Layered security architecture for Model Context Protocol (MCP) servers on Microsoft Azure across four planes. Users and agents send the RFC 8707 resource parameter when requesting access tokens from Microsoft Entra ID, then send requests to Azure API Management. API Management retrieves signing keys and issuer metadata from Microsoft Entra ID, validates the token and audience claim, enforces rate limits and gateway policies, and forwards authorized calls into the private execution plane. Inside the virtual network, MCP servers use managed identities to read secrets from Azure Key Vault, access data stores and internal APIs over private endpoints, and route outbound traffic through Azure Firewall to allowlisted destinations. Both API Management and the MCP servers send logs and signals to centralized telemetry in Log Analytics, Application Insights, and Microsoft Sentinel.',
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
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Issues access tokens for the MCP server audience', role: 'control' },
    { id: 'users', label: 'Users and agents', sublabel: 'Humans, IDEs, AI agents', role: 'actor' },
    {
      id: 'apim',
      label: 'Azure API Management',
      sublabel: 'MCP gateway',
      items: ['JWT validation', 'Audience validation', 'Rate limiting', 'Policy enforcement'],
      role: 'control',
    },
    { id: 'mcp', label: 'MCP servers', items: ['Managed identities', 'Tool execution', 'Context handling'] },
    { id: 'kv', label: 'Azure Key Vault', role: 'data' },
    { id: 'data', label: 'Data and dependencies', sublabel: 'Cosmos DB, Redis, Storage, internal APIs', role: 'data' },
    { id: 'egress', label: 'Egress controls', sublabel: ['Azure Firewall', 'Allowlisted destinations'], role: 'control' },
    { id: 'telem', label: 'Centralized telemetry', sublabel: 'Log Analytics, Application Insights, Microsoft Sentinel' },
  ],
  zones: [
    { label: 'Identity plane', nodes: ['entra'] },
    { label: 'Client and access plane', nodes: ['apim'] },
    { label: 'Private execution plane (virtual network and private endpoints)', nodes: ['mcp', 'kv', 'data', 'egress'] },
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
