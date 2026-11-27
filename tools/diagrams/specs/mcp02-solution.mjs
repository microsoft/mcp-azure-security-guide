export default {
  title: 'Least-privilege Azure architecture for MCP servers',
  description:
    'Microsoft Entra ID enforces delegated permission scopes, Conditional Access, and access reviews, and issues a short-lived JWT to an MCP client or autonomous agent with a dedicated Microsoft Entra Agent ID. The caller sends the MCP request with that JWT to Azure AI Gateway, which enforces per-server tool allowlists and blocklists and forwards only allowed tools. Inside a private virtual network, the MCP server checks the token, verifies header-body consistency with error -32020 on mismatch, and enforces RBAC before making scoped calls to backend APIs. Both Azure AI Gateway and the MCP server send audit and drift telemetry to Azure Monitor.',
  grid: `
    entra  .        .
    agent  gateway  logs
    .      mcp      backend
  `,
  narrow: `
    entra    .
    agent    .
    gateway  .
    mcp      .
    backend  .
    logs     .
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
      sublabel: 'Tool allowlist and blocklist',
      role: 'control',
    },
    {
      id: 'mcp',
      label: 'MCP server',
      sublabel: 'Token, -32020, and RBAC checks',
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
      sublabel: 'Audit and drift alerts',
      role: 'control',
    },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['mcp', 'backend'] }],
  edges: [
    { from: 'entra', to: 'agent', label: 'Short-lived JWT', kind: 'control' },
    { from: 'agent', to: 'gateway', label: 'MCP call with JWT' },
    { from: 'gateway', to: 'mcp', label: 'Allowed tool only', kind: 'control' },
    { from: 'mcp', to: 'backend', label: 'Scoped call' },
    { from: 'gateway', to: 'logs', kind: 'telemetry' },
    { from: 'mcp', to: 'logs', kind: 'telemetry' },
  ],
};
