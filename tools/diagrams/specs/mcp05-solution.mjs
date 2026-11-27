export default {
  title: 'Layered Azure controls for MCP command injection',
  description:
    'An MCP client calls Azure API Management, which validates tokens. API Management optionally calls Azure AI Content Safety Prompt Shields as a supporting signal to inspect inputs. API Management then forwards validated calls to an MCP server in a private virtual network. The MCP server validates request schemas and arguments against an allowlist. It runs tools with parameterized execution in an isolated runtime, such as a distroless container or Azure Container Apps dynamic sessions. Azure Firewall filters runtime egress with FQDN rules, and API Management and the server send audit logs to Azure Monitor Log Analytics.',
  grid: `
    client   gateway   server
    shields  logs      sandbox
    .        .         firewall
  `,
  narrow: `
    client    client
    gateway   gateway
    shields   logs
    server    server
    sandbox   sandbox
    firewall  firewall
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'Agent or user', role: 'actor' },
    { id: 'gateway', label: 'API Management', sublabel: 'Token validation', role: 'control' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Supporting signal', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Allowlist and argument array', role: 'control' },
    { id: 'sandbox', label: 'Isolated runtime', sublabel: 'Distroless or sandbox' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'Egress FQDN rules', role: 'control' },
    { id: 'logs', label: 'Log Analytics', sublabel: 'Audit trail', role: 'data' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['server', 'sandbox', 'firewall'] }],
  edges: [
    { from: 'client', to: 'gateway', label: 'MCP request' },
    { from: 'gateway', to: 'shields', label: 'Input scan', kind: 'control' },
    { from: 'gateway', to: 'server', label: 'Validated call' },
    { from: 'server', to: 'sandbox', label: 'Parameterized execution', kind: 'control' },
    { from: 'sandbox', to: 'firewall', label: 'Filtered egress', kind: 'control' },
    { from: 'gateway', to: 'logs', label: 'Gateway logs', kind: 'telemetry' },
    { from: 'server', to: 'logs', label: 'Audit logs', kind: 'telemetry' },
  ],
};
