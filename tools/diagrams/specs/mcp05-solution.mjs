export default {
  title: 'Layered Azure controls for MCP command injection prevention',
  description:
    'An MCP client sends requests through Azure API Management, which validates authentication and request schemas and optionally checks inputs with Azure AI Content Safety Prompt Shields as a supporting signal. Inside a private virtual network, the MCP server validates arguments against an allowlist and invokes tools with parameterized execution inside an isolated runtime such as a distroless container or Azure Container Apps dynamic sessions. Azure Firewall blocks unauthorized outbound traffic from the runtime, while API Management and the MCP server send audit logs to Azure Monitor Log Analytics.',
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
    { id: 'client', label: 'MCP Client', sublabel: 'Agent or user', role: 'actor' },
    { id: 'gateway', label: 'API Management', sublabel: 'Auth and schema', role: 'control' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Supporting signal', role: 'control' },
    { id: 'server', label: 'MCP Server', sublabel: 'Allowlist and argv', role: 'control' },
    { id: 'sandbox', label: 'Isolated Runtime', sublabel: 'Distroless or sandbox' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'Egress FQDN rules', role: 'control' },
    { id: 'logs', label: 'Log Analytics', sublabel: 'Audit trail', role: 'data' },
  ],
  zones: [{ label: 'Private Virtual Network', nodes: ['server', 'sandbox', 'firewall'] }],
  edges: [
    { from: 'client', to: 'gateway', label: 'MCP request' },
    { from: 'gateway', to: 'shields', label: 'Inspect input', kind: 'control' },
    { from: 'gateway', to: 'server', label: 'Validated call' },
    { from: 'server', to: 'sandbox', label: 'Parameterized exec', kind: 'control' },
    { from: 'sandbox', to: 'firewall', label: 'Filtered egress', kind: 'control' },
    { from: 'gateway', to: 'logs', label: 'Gateway logs', kind: 'telemetry' },
    { from: 'server', to: 'logs', label: 'Audit logs', kind: 'telemetry' },
  ],
};
