// Redraw of the original reference architecture image in docs/diagrams.
// Every label matches that image word for word.
export default {
  title: 'Reference architecture for MCP servers on Azure',
  description: '',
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
    { id: 'entra', label: 'Azure Entra ID', sublabel: ['OAuth 2.1', 'Resource Indicators'], role: 'control' },
    { id: 'users', label: 'Users / Agents', sublabel: '(Humans, IDEs, AI Agents)', role: 'actor' },
    {
      id: 'apim',
      label: 'API Management (MCP Gateway)',
      items: ['JWT validation', 'Audience enforcement', 'Rate limiting', 'Policy enforcement'],
      role: 'control',
    },
    { id: 'mcp', label: 'MCP Servers', items: ['Managed Identity', 'Tool execution', 'Context handling'] },
    { id: 'kv', label: 'Azure Key Vault', role: 'data' },
    { id: 'data', label: 'Data & Dependencies', sublabel: '(Cosmos DB, Redis, Storage, Internal APIs)', role: 'data' },
    { id: 'egress', label: 'Egress Controls', sublabel: ['(Firewall / NAT', 'Allow-listed destinations)'], role: 'control' },
    { id: 'telem', label: 'Centralized Telemetry', sublabel: '(Log Analytics, App Insights, Sentinel)' },
  ],
  zones: [
    { label: 'Identity Plane (Cross-cutting)', nodes: ['entra'] },
    { label: 'Client & Access Plane', nodes: ['apim'] },
    { label: 'Private Execution Plane (VNET / Private Endpoints)', nodes: ['mcp', 'kv', 'data', 'egress'] },
    { label: 'Observability & Detection Plane (Cross-cutting)', nodes: ['telem'] },
  ],
  edges: [
    { from: 'users', to: 'apim' },
    { from: 'apim', to: 'mcp' },
    { from: 'mcp', to: 'kv' },
    { from: 'mcp', to: 'data' },
    { from: 'mcp', to: 'egress' },
    { from: 'entra', to: 'apim', label: 'Authorization', kind: 'control' },
    { from: 'users', to: 'entra', label: 'Auth Token', kind: 'control', twoWay: true },
    { from: 'apim', to: 'telem', kind: 'telemetry' },
    { from: 'mcp', to: 'telem', kind: 'telemetry' },
  ],
};
