export default {
  title: 'Passwordless identity, private Key Vault access, and scoped tokens for MCP servers',
  description:
    'An MCP client sends a scoped token to an MCP server inside an Azure Virtual Network. Instead of storing credentials, the MCP server authenticates to Microsoft Entra ID with a user-assigned managed identity or the On-Behalf-Of flow. For third-party secrets, the MCP server connects through an Azure Private Link private endpoint to Azure Key Vault. Key Vault has public access disabled, enforces role-based access control, and stores secrets that their owners rotate on a schedule. The MCP server then calls the backend database or API with the runtime credential.',
  grid: `
    .       entra   .
    client  mcp     pe
    .       db      kv
  `,
  narrow: `
    client  entra
    mcp     .
    pe      db
    kv      .
  `,
  nodes: [
    { id: 'client', label: 'MCP client', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Managed identity or OBO', role: 'control' },
    { id: 'mcp', label: 'MCP server', sublabel: 'Managed identity', role: 'component' },
    { id: 'pe', label: 'Private endpoint', sublabel: 'No public access', role: 'control' },
    { id: 'kv', label: 'Azure Key Vault', sublabel: 'RBAC and rotation', role: 'data' },
    { id: 'db', label: 'Backend service', sublabel: 'Database or API', role: 'data' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['mcp', 'pe'] },
  ],
  edges: [
    { from: 'client', to: 'mcp', label: 'Scoped token' },
    { from: 'mcp', to: 'entra', label: 'Identity or OBO', kind: 'control', twoWay: true },
    { from: 'mcp', to: 'pe', label: 'Private request' },
    { from: 'pe', to: 'kv', label: 'RBAC secret read', kind: 'control' },
    { from: 'mcp', to: 'db', label: 'Runtime credential' },
  ],
};
