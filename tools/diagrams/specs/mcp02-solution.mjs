export default {
  title: 'Least-privilege Azure architecture for MCP servers',
  description:
    'A client or agent with a per-agent Microsoft Entra Agent ID requests a short-lived scoped token from Microsoft Entra ID, which enforces app roles, Privileged Identity Management, and access reviews. The caller sends requests to Azure AI Gateway or Azure API Management for token validation and per-server tool allowlists. Inside a private virtual network, the MCP server verifies header-body consistency and RBAC before calling scoped downstream resources, while both gateway and server emit audit telemetry to Azure Monitor.',
  grid: `
    entra  .        .     .
    agent  gateway  mcp   backend
    .      logs     logs  .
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
      sublabel: 'Roles, PIM, reviews',
      role: 'control',
    },
    {
      id: 'agent',
      label: 'Client or agent',
      sublabel: 'Entra Agent ID',
      role: 'actor',
    },
    {
      id: 'gateway',
      label: 'Azure AI Gateway',
      sublabel: ['or API Management', 'Token and tool gate'],
      role: 'control',
    },
    {
      id: 'mcp',
      label: 'MCP server',
      sublabel: 'Check -32020 and RBAC',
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
