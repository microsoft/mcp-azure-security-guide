export default {
  title: 'Layered Azure controls for intent flow subversion',
  description:
    'The user and MCP host anchor the original goal and confirm high-impact Multi Round-Trip Requests (MRTR). The host calls Azure AI Content Safety Prompt Shields to inspect untrusted MCP tool outputs and retrieved documents before they influence further actions. Goal-aligned calls go to Azure AI Gateway, which enforces per-server tool allowlists and blocklists and forwards only allowed tools to an MCP server inside a private virtual network. Azure AI Gateway also sends audit and drift telemetry to Azure Monitor Log Analytics and Microsoft Sentinel. Inside the private virtual network, Azure Firewall enforces FQDN egress rules and blocks step 1, stopping exfiltration to an unapproved external endpoint.',
  grid: `
    user     gateway   server
    shields  sentinel  firewall
    .        .         ext
  `,
  narrow: `
    .  shields   .
    .  user      .
    .  gateway   .
    .  server    .
    .  firewall  .
    .  ext       .
    .  sentinel  .
  `,
  nodes: [
    { id: 'user', label: 'User and MCP host', sublabel: 'MRTR confirmation', role: 'actor' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Untrusted output scan', role: 'control' },
    { id: 'gateway', label: 'Azure AI Gateway', sublabel: 'Tool allowlists and blocklists', role: 'control' },
    { id: 'sentinel', label: 'Microsoft Sentinel', sublabel: 'Log Analytics and drift', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'MRTR approval request' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress filtering', role: 'control' },
    { id: 'ext', label: 'Attacker endpoint', sublabel: 'Unapproved external host', role: 'attacker' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['server', 'firewall'] }],
  edges: [
    { from: 'user', to: 'shields', label: 'Output scan', kind: 'control', twoWay: true },
    { from: 'user', to: 'gateway', label: 'Goal-aligned call' },
    { from: 'gateway', to: 'server', label: 'Allowed tool only', kind: 'control' },
    { from: 'gateway', to: 'sentinel', label: 'Audit telemetry', kind: 'telemetry' },
    { from: 'server', to: 'firewall', label: 'Outbound traffic' },
    { from: 'firewall', to: 'ext', label: 'Blocked egress', kind: 'blocked', step: 1 },
  ],
};
