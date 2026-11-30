export default {
  title: 'Layered Azure controls for MCP command injection',
  description:
    'An MCP client sends an MCP request to Azure API Management, which validates tokens and reaches the Azure Virtual Network through virtual network integration. Azure API Management calls Prompt Shields in Azure AI Content Safety as an additional input scan signal, then forwards validated calls to an MCP server inside the Azure Virtual Network. The MCP server validates request schemas and arguments against an allowlist and runs tools using argument arrays in an isolated distroless container. The isolated runtime sends outbound traffic to Azure Firewall inside the virtual network, which forwards traffic to allowed FQDNs at approved destinations. Azure API Management sends gateway logs and the MCP server sends audit logs to a Log Analytics workspace.',
  grid: `
    .        .         logs
    client   gateway   server
    .        shields   sandbox
    .        dest      firewall
  `,
  narrow: `
    client    shields
    gateway   gateway
    .         logs
    server    server
    sandbox   sandbox
    firewall  firewall
    dest      dest
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'Agent or user', role: 'actor' },
    { id: 'gateway', label: 'Azure API Management', sublabel: 'Token validation', role: 'control' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Azure AI Content Safety', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Schema and allowlist' },
    { id: 'sandbox', label: 'Isolated runtime', sublabel: 'Distroless container' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'dest', label: 'Approved destinations', sublabel: 'Allowlisted APIs' },
    { id: 'logs', label: 'Log Analytics workspace', sublabel: 'Audit trail' },
  ],
  zones: [{ label: 'Azure Virtual Network', nodes: ['server', 'sandbox', 'firewall'], kind: 'vnet' }],
  edges: [
    { from: 'client', to: 'gateway', label: 'MCP request' },
    { from: 'gateway', to: 'shields', label: 'Input scan', kind: 'control' },
    { from: 'gateway', to: 'server', label: 'Validated call' },
    { from: 'server', to: 'sandbox', label: 'Argument array' },
    { from: 'sandbox', to: 'firewall', label: 'Egress' },
    { from: 'firewall', to: 'dest', label: 'Allowed FQDNs' },
    { from: 'gateway', to: 'logs', label: 'Gateway logs', kind: 'telemetry' },
    { from: 'server', to: 'logs', label: 'Audit logs', kind: 'telemetry' },
  ],
};
