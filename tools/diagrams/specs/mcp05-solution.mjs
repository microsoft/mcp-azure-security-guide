export default {
  title: 'Layered Azure controls for MCP command injection',
  description:
    'An MCP client sends requests to Azure API Management, which validates tokens and optionally calls Azure AI Content Safety Prompt Shields as a supporting signal to inspect inputs. API Management forwards validated calls to an MCP server inside a private virtual network. The MCP server validates request schemas and arguments against an allowlist, then runs tools through parameterized execution inside an isolated runtime such as a distroless container or Azure Container Apps dynamic sessions. Azure Firewall filters outbound traffic from the runtime with FQDN rules, and both API Management and the MCP server send audit logs to Azure Monitor Log Analytics.',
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
