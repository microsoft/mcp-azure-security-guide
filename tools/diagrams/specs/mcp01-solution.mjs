export default {
  title: 'Passwordless identity, private Key Vault access, and scoped tokens for MCP servers',
  description:
    'An MCP client sends an MCP request with a scoped JWT to an MCP server inside an Azure Virtual Network. The MCP server uses a managed identity and sends a token request to Microsoft Entra ID using managed identity or the On-Behalf-Of flow. Microsoft Entra ID returns a scoped downstream token to the MCP server. For third-party secrets, the MCP server sends a private request to a private endpoint over Azure Private Link inside the virtual network, which performs an RBAC-authorized secret read from Azure Key Vault outside the virtual network. Azure Key Vault disables public network access and enforces Azure RBAC and rotation. The MCP server calls the backend database or API with the runtime credential.',
  grid: `
    .       entra   kv
    client  mcp     pe
    .       db      .
  `,
  narrow: `
    entra   entra   .
    client  .       .
    mcp     mcp     .
    pe      .       .
    kv      kv      .
    db      db      .
  `,
  nodes: [
    { id: 'client', label: 'MCP client', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Managed identity or OBO', role: 'control' },
    { id: 'mcp', label: 'MCP server', sublabel: 'Managed identity', stack: true },
    { id: 'pe', label: 'Private endpoint', sublabel: 'Azure Private Link' },
    { id: 'kv', label: 'Azure Key Vault', sublabel: ['RBAC and rotation', 'No public access'], role: 'data' },
    { id: 'db', label: 'Backend service', sublabel: 'Database or API', role: 'data' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['mcp', 'pe'], kind: 'vnet' },
  ],
  edges: [
    { from: 'client', to: 'mcp', label: 'Scoped JWT call' },
    { from: 'mcp', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'entra', to: 'mcp', label: 'Downstream token', kind: 'control' },
    { from: 'mcp', to: 'pe', label: 'Private request' },
    { from: 'pe', to: 'kv', label: 'RBAC secret read' },
    { from: 'mcp', to: 'db', label: 'Runtime credential' },
  ],
};
