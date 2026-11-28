export default {
  title: 'Least-privilege Azure architecture for MCP servers',
  description:
    'An MCP client or autonomous agent with a dedicated Microsoft Entra Agent ID sends a token request to Microsoft Entra ID, which enforces delegated permission scopes, Conditional Access, and access reviews and returns a short-lived JWT. The caller sends the MCP request and JWT to Azure AI Gateway, which enforces per-server tool allowlists and blocklists and reaches an Azure Virtual Network through virtual network integration. Azure AI Gateway forwards only allowed tools to the MCP server inside the Azure Virtual Network. The MCP server validates the token, checks header-body consistency with error -32020 on mismatch, and enforces RBAC. It sends private requests through a private endpoint over Azure Private Link to scoped backend APIs outside the virtual network. Azure AI Gateway sends audit logs and the MCP server sends drift telemetry to Azure Monitor.',
  grid: `
    agent    entra    logs
    gateway  .        .
    mcp      pe       backend
  `,
  narrow: `
    entra    entra
    agent    agent
    gateway  gateway
    .        logs
    mcp      mcp
    pe       .
    backend  backend
  `,
  nodes: [
    {
      id: 'entra',
      label: 'Microsoft Entra ID',
      sublabel: 'Scopes and reviews',
      role: 'control',
    },
    {
      id: 'agent',
      label: 'MCP client or agent',
      sublabel: 'Entra Agent ID',
      role: 'actor',
    },
    {
      id: 'gateway',
      label: 'Azure AI Gateway',
      sublabel: 'Tool allowlist',
      role: 'control',
    },
    {
      id: 'mcp',
      label: 'MCP server',
      sublabel: 'Token, -32020, RBAC',
      stack: true,
    },
    {
      id: 'pe',
      label: 'Private endpoint',
      sublabel: 'Azure Private Link',
    },
    {
      id: 'backend',
      label: 'Backend APIs',
      sublabel: 'Scoped read or write',
      role: 'data',
    },
    {
      id: 'logs',
      label: 'Azure Monitor',
      sublabel: 'Audit and drift logs',
    },
  ],
  zones: [{ label: 'Azure Virtual Network', nodes: ['mcp', 'pe'], kind: 'vnet' }],
  edges: [
    { from: 'agent', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'entra', to: 'agent', label: 'Short-lived JWT', kind: 'control' },
    { from: 'agent', to: 'gateway', label: 'MCP + JWT' },
    { from: 'gateway', to: 'mcp', label: 'Allowed tool' },
    { from: 'mcp', to: 'pe', label: 'Private request' },
    { from: 'pe', to: 'backend', label: 'Scoped call' },
    { from: 'gateway', to: 'logs', label: 'Audit logs', kind: 'telemetry' },
    { from: 'mcp', to: 'logs', label: 'Drift telemetry', kind: 'telemetry' },
  ],
};
