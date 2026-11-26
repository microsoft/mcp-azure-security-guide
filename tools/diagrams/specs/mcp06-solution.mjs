export default {
  title: 'Layered Azure controls for intent flow subversion',
  description:
    'The user and MCP host anchor the original goal and confirm high-impact Multi Round-Trip Requests. Azure AI Content Safety Prompt Shields inspects untrusted MCP tool outputs and retrieved documents before they influence further actions. Azure AI Gateway enforces per-server tool allowlists and blocklists before forwarding requests to an MCP server inside a private virtual network, while sending audit and drift telemetry to Microsoft Defender for Cloud and Microsoft Sentinel. Azure Firewall enforces FQDN egress rules inside the private virtual network and blocks Step 1, an exfiltration attempt to an unapproved attacker endpoint.',
  grid: `
    user     gateway   server
    shields  defender  firewall
    .        .         ext
  `,
  narrow: `
    .  shields   .
    .  user      .
    .  gateway   .
    .  defender  .
    .  server    .
    .  firewall  .
    .  ext       .
  `,
  nodes: [
    { id: 'user', label: 'User and MCP host', sublabel: 'Confirms MRTR actions', role: 'actor' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Scans untrusted outputs', role: 'control' },
    { id: 'gateway', label: 'Azure AI Gateway', sublabel: 'Tool allowlists and blocklists', role: 'control' },
    { id: 'defender', label: 'Defender and Sentinel', sublabel: 'Threat alerts and drift', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Requests MRTR approval' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress filtering', role: 'control' },
    { id: 'ext', label: 'Attacker endpoint', sublabel: 'Unapproved external host', role: 'attacker' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['server', 'firewall'] }],
  edges: [
    { from: 'user', to: 'shields', label: 'Scan outputs', kind: 'control', twoWay: true },
    { from: 'user', to: 'gateway', label: 'Goal-aligned call' },
    { from: 'gateway', to: 'server', label: 'Allowed tool only', kind: 'control' },
    { from: 'gateway', to: 'defender', label: 'Audit telemetry', kind: 'telemetry' },
    { from: 'server', to: 'firewall', label: 'Outbound traffic' },
    { from: 'firewall', to: 'ext', label: 'Blocked egress', kind: 'blocked', step: 1 },
  ],
};
