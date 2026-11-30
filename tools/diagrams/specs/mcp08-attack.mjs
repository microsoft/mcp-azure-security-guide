export default {
  title: 'Undetected data exfiltration from an unmonitored MCP server',
  description:
    'In step 1, an attacker with a compromised token sends tool calls to an MCP server that has no audit logging inside an unmonitored Azure environment. In step 2, the MCP server reads sensitive records from customer data. In step 3, the MCP server returns those records to the attacker in tool responses. In step 4, the attacker sends the exfiltrated data to an external endpoint. A telemetry gap leaves no logs or traces, so the security team gets no alerts and cannot measure breach scope.',
  grid: `
    attacker  mcp    data
    exfil     blind  sec
  `,
  narrow: `
    .  attacker  attacker
    .  mcp       mcp
    .  data      data
    .  exfil     exfil
    .  blind     sec
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Compromised token', role: 'attacker' },
    { id: 'mcp', label: 'MCP server', sublabel: 'No audit logging' },
    { id: 'data', label: 'Customer data', sublabel: 'Sensitive records', role: 'data' },
    { id: 'exfil', label: 'External endpoint', sublabel: 'Attacker host', role: 'attacker' },
    { id: 'blind', label: 'Telemetry gap', sublabel: 'No logs or traces', role: 'boundary-note' },
    { id: 'sec', label: 'Security team', sublabel: 'No alerts or scope', role: 'actor' },
  ],
  zones: [
    { label: 'Unmonitored Azure environment', nodes: ['mcp', 'data'], kind: 'trust' },
  ],
  edges: [
    { from: 'attacker', to: 'mcp', label: 'Tool calls', kind: 'attack', step: 1 },
    { from: 'mcp', to: 'data', label: 'Record reads', kind: 'attack', step: 2 },
    { from: 'mcp', to: 'attacker', label: 'Data in response', kind: 'attack', step: 3 },
    { from: 'attacker', to: 'exfil', label: 'Exfiltrated data', kind: 'attack', step: 4 },
  ],
};
