export default {
  title: 'Layered Azure controls for MCP03 tool poisoning',
  description:
    'A CI static scan checks tool descriptions, indicators, and signatures before deployment and registers approved entries in Azure API Center. Administrators configure Azure AI Gateway allowlists from those approved entries. Microsoft Defender for Cloud runs posture checks on Foundry agent MCP configuration. At runtime, the MCP host and agent pipeline calls Prompt Shields in Azure AI Content Safety to scan dynamic tool metadata and outputs. The host sends tool calls to Azure AI Gateway, which enforces tool allowlists and forwards allowed tools to a version-pinned MCP server inside an Azure Virtual Network. The MCP server sends runtime telemetry to Application Insights and sends egress through Azure Firewall to approved destinations.',
  grid: `
    scan      registry  monitor
    defender  .         .
    agent     gateway   server
    shields   .         firewall
    .         .         dest
  `,
  narrow: `
    scan      defender
    registry  agent
    .         .
    gateway   shields
    server    monitor
    firewall  .
    .         dest
  `,
  nodes: [
    { id: 'scan', label: 'CI static scan', sublabel: 'Indicators and signing', role: 'control' },
    { id: 'registry', label: 'Azure API Center', sublabel: 'Approved tool registry' },
    { id: 'monitor', label: 'Application Insights', sublabel: 'Runtime telemetry' },
    { id: 'agent', label: 'MCP host and agent', sublabel: 'Risk gating and hash pin', role: 'actor' },
    { id: 'gateway', label: 'Azure AI Gateway', sublabel: 'Tool allowlist and blocklist', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Pinned version', stack: true },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Azure AI Content Safety', role: 'control' },
    { id: 'defender', label: 'Microsoft Defender for Cloud', sublabel: 'Agent MCP posture' },
    { id: 'dest', label: 'Approved destinations', sublabel: 'Allowlisted APIs' },
  ],
  zones: [
    { label: 'Pre-deployment', nodes: ['scan', 'registry'], kind: 'group' },
    { label: 'Azure Virtual Network', nodes: ['server', 'firewall'], kind: 'vnet' },
  ],
  edges: [
    { from: 'scan', to: 'registry', label: 'Manifest approval', kind: 'control' },
    { from: 'registry', to: 'gateway', label: 'Approved entries', kind: 'control' },
    { from: 'agent', to: 'shields', label: 'Content scan', kind: 'control' },
    { from: 'defender', to: 'agent', label: 'Posture checks', kind: 'control' },
    { from: 'agent', to: 'gateway', label: 'Tool call' },
    { from: 'gateway', to: 'server', label: 'Allowed tool' },
    { from: 'server', to: 'monitor', kind: 'telemetry' },
    { from: 'server', to: 'firewall', label: 'Egress' },
    { from: 'firewall', to: 'dest', label: 'Allowed FQDNs' },
  ],
};
