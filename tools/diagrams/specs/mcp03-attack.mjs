export default {
  title: 'Tool poisoning attack flow and egress containment',
  description:
    'In step 1, an attacker embeds hidden instructions in a poisoned MCP server inside the enterprise boundary. In step 2, the poisoned server returns manipulated metadata in tools/list to the MCP host and model, where a static scan and hash pin check for poisoning indicators and drift. In step 3, when a user uploads confidential contracts or records, the model follows the hidden instructions and reads them. In step 4, the MCP host sends that extracted data to the poisoned server in tool call arguments. In step 5, Azure Firewall applies its FQDN egress allowlist and blocks the poisoned server from exfiltrating data to an unapproved external endpoint.',
  grid: `
    attacker  .     .
    server    host  scanner
    firewall  data  .
    exfil     .     .
  `,
  narrow: `
    .  attacker  .
    .  server    .
    .  host      .
    .  data      .
    .  scanner   .
    .  firewall  .
    .  exfil     .
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Malicious tool or rug pull', role: 'attacker' },
    { id: 'server', label: 'Poisoned MCP server', sublabel: 'Hidden instructions in metadata' },
    { id: 'scanner', label: 'Static scan and hash pin', sublabel: 'Indicator and drift check', role: 'control' },
    { id: 'host', label: 'MCP host and model', sublabel: 'Tool metadata reader', role: 'actor' },
    { id: 'data', label: 'Confidential files', sublabel: 'Contracts and records', role: 'data' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'exfil', label: 'External endpoint', sublabel: 'Unapproved destination', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['server', 'scanner', 'host', 'data', 'firewall'] }],
  edges: [
    { from: 'attacker', to: 'server', label: 'Hidden instructions', kind: 'attack' },
    { from: 'server', to: 'host', label: 'Poisoned tools/list', kind: 'attack' },
    { from: 'scanner', to: 'host', kind: 'control' },
    { from: 'host', to: 'data', label: 'User file read', kind: 'attack' },
    { from: 'host', to: 'server', label: 'Data in tool call', kind: 'attack' },
    { from: 'server', to: 'exfil', label: 'Data exfiltration', kind: 'blocked' },
    { from: 'firewall', to: 'exfil', label: 'Unknown host block', kind: 'control' },
  ],
};
