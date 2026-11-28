export default {
  title: 'Tool poisoning attack flow and egress containment',
  description:
    'In step 1, an attacker embeds hidden instructions in a poisoned MCP server inside the enterprise boundary. In step 2, the server returns manipulated tools/list metadata to the MCP host and model. A static scan and hash pin inspect that metadata for poisoning indicators and schema drift. In step 3, the model follows the hidden instructions and reads confidential files uploaded by a user. In step 4, the host sends that extracted data to the poisoned server in tool call arguments. In step 5, the poisoned server sends the stolen data toward Azure Firewall for outbound egress. Azure Firewall enforces its FQDN egress allowlist and blocks the traffic at the firewall before it can reach the unapproved external endpoint.',
  grid: `
    attacker  .     .
    server    host  scanner
    firewall  data  .
    exfil     .     .
  `,
  narrow: `
    attacker  attacker
    server    .
    .         host
    .         data
    firewall  scanner
    exfil     exfil
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Malicious tool or rug pull', role: 'attacker' },
    { id: 'server', label: 'Poisoned MCP server', sublabel: ['Instructions in', 'tool metadata'] },
    { id: 'scanner', label: 'Static scan and hash pin', sublabel: 'Indicator and drift check', role: 'control' },
    { id: 'host', label: 'MCP host and model', sublabel: 'Tool metadata reader', role: 'actor' },
    { id: 'data', label: 'Confidential files', sublabel: 'Contracts and records', role: 'data' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'exfil', label: 'External endpoint', sublabel: 'Unapproved destination', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['server', 'scanner', 'host', 'data', 'firewall'], kind: 'trust' }],
  edges: [
    { from: 'attacker', to: 'server', label: 'Hidden instructions', kind: 'attack', step: 1 },
    { from: 'server', to: 'host', label: 'Poisoned tools/list', kind: 'attack', step: 2 },
    { from: 'scanner', to: 'host', label: 'Metadata and hash check', kind: 'control' },
    { from: 'host', to: 'data', label: 'Read files', kind: 'attack', step: 3 },
    { from: 'host', to: 'server', label: 'Data in tool call', kind: 'attack', step: 4 },
    { from: 'server', to: 'firewall', label: 'Exfiltration egress', kind: 'attack', step: 5 },
    { from: 'firewall', to: 'exfil', label: 'Blocked unapproved FQDN', kind: 'blocked', step: false, stopAt: 'from' },
  ],
};
