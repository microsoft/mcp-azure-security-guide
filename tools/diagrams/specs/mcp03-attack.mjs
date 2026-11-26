export default {
  title: 'Tool poisoning attack flow and egress containment',
  description:
    'Step 1: An attacker embeds hidden instructions in an MCP server tool description. Step 2: The poisoned server returns that metadata in tools/list to the MCP host, where a static scan and hash pin can flag unexpected changes. Step 3: When a user uploads confidential files, the model follows the hidden instructions and reads the data. Step 4: An attempt to send extracted data to an external host is blocked when Azure Firewall enforces an FQDN egress allowlist.',
  grid: `
    attacker  server  scanner   .
    .         .       host      data
    .         .       firewall  .
    .         .       exfil     .
  `,
  narrow: `
    .  attacker  .
    .  server    .
    .  scanner   .
    .  host      .
    .  data      .
    .  firewall  .
    .  exfil     .
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Publishes or mutates tool', role: 'attacker' },
    { id: 'server', label: 'Poisoned MCP server', sublabel: 'Hidden instructions in metadata' },
    { id: 'scanner', label: 'Static scan and hash pin', sublabel: 'Checks indicators and drift', role: 'control' },
    { id: 'host', label: 'MCP host and model', sublabel: 'Reads tool descriptions', role: 'actor' },
    { id: 'data', label: 'Confidential files', sublabel: 'Contracts and records', role: 'data' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'exfil', label: 'External endpoint', sublabel: 'Unapproved destination', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['scanner', 'host', 'data', 'firewall'] }],
  edges: [
    { from: 'attacker', to: 'server', label: 'Hide instructions', kind: 'attack' },
    { from: 'server', to: 'host', label: 'Poisoned tools/list', kind: 'attack' },
    { from: 'scanner', to: 'host', label: 'Flags metadata', kind: 'control' },
    { from: 'host', to: 'data', label: 'Read user files', kind: 'attack' },
    { from: 'host', to: 'exfil', label: 'Exfiltrate data', kind: 'blocked' },
    { from: 'firewall', to: 'exfil', label: 'Blocks unknown host', kind: 'control' },
  ],
};
