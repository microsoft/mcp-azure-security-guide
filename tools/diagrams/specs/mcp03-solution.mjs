export default {
  title: 'Layered Azure controls for MCP03 tool poisoning',
  description:
    'A CI static scan checks tool descriptions, indicators, and signatures before registering approved manifests in Azure API Center. Administrators configure Azure AI Gateway tool allowlists and blocklists from those approved entries. On the host side, Microsoft Defender for Cloud checks Microsoft Foundry agent MCP posture, and the MCP host and agent pipeline calls Azure AI Content Safety Prompt Shields to scan dynamic tool metadata and outputs. The MCP host sends tool calls through Azure AI Gateway, which forwards only allowed tools to a version-pinned MCP server inside an Azure Virtual Network. The MCP server sends runtime telemetry to Azure Monitor Application Insights, and Azure Firewall restricts its outbound calls to allowlisted FQDNs.',
  grid: `
    scan     registry  monitor
    agent    gateway   server
    shields  defender  firewall
    .        .         dest
  `,
  narrow: `
    .  shields   .
    .  defender  .
    .  agent     .
    .  scan      .
    .  registry  .
    .  gateway   .
    .  server    .
    .  firewall  .
    .  dest      .
    .  monitor   .
  `,
  nodes: [
    { id: 'scan', label: 'CI static scan', sublabel: 'Indicators and signing', role: 'control' },
    { id: 'registry', label: 'Azure API Center', sublabel: 'Approved tool registry', role: 'control' },
    { id: 'monitor', label: 'Application Insights', sublabel: 'Runtime telemetry', role: 'control' },
    { id: 'agent', label: 'MCP host and agent', sublabel: 'Risk gating and hash pin', role: 'actor' },
    { id: 'gateway', label: 'Azure AI Gateway', sublabel: 'Tool allowlist and blocklist', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Pinned version' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Metadata and output scan', role: 'control' },
    { id: 'defender', label: 'Defender for Cloud', sublabel: 'MCP posture checks', role: 'control' },
    { id: 'dest', label: 'Approved destinations', sublabel: 'Allowlisted APIs', role: 'data' },
  ],
  zones: [{ label: 'Azure Virtual Network', nodes: ['server', 'firewall'] }],
  edges: [
    { from: 'scan', to: 'registry', label: 'Manifest approval', kind: 'control' },
    { from: 'registry', to: 'gateway', label: 'Admin allowlist setup', kind: 'control' },
    { from: 'agent', to: 'shields', label: 'Content scan', kind: 'control' },
    { from: 'defender', to: 'agent', label: 'Posture checks', kind: 'control' },
    { from: 'agent', to: 'gateway', label: 'Tool call' },
    { from: 'gateway', to: 'server', label: 'Allowed tool' },
    { from: 'server', to: 'monitor', label: 'Telemetry', kind: 'telemetry' },
    { from: 'server', to: 'firewall', label: 'Outbound call' },
    { from: 'firewall', to: 'dest', label: 'Allowed FQDN' },
  ],
};
