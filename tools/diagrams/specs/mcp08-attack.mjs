export default {
  title: 'Undetected data exfiltration from an unmonitored MCP server',
  description: 'In step 1, an attacker with a compromised token calls tools on an MCP server without audit logging in an unmonitored Azure environment. In step 2, the server reads customer data. In step 3, the attacker exfiltrates that data to an external endpoint. The server emits no logs or traces, so a telemetry gap keeps events out of monitoring. The security team gets no alerts and cannot measure the breach scope.',
  grid: `
    attacker  mcp    data
    sec       blind  exfil
  `,
  narrow: `
    attacker  .
    mcp       .
    data      .
    exfil     .
    blind     .
    sec       .
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Compromised token', role: 'attacker' },
    { id: 'mcp', label: 'MCP server', sublabel: 'No audit logging' },
    { id: 'data', label: 'Customer data', role: 'data' },
    { id: 'exfil', label: 'External endpoint', role: 'attacker' },
    { id: 'blind', label: 'Telemetry gap', sublabel: 'No logs or traces', role: 'boundary-note' },
    { id: 'sec', label: 'Security team', sublabel: 'No breach visibility', role: 'actor' },
  ],
  zones: [
    { label: 'Unmonitored Azure environment', nodes: ['mcp', 'data'] },
  ],
  edges: [
    { from: 'attacker', to: 'mcp', label: 'Tool calls', kind: 'attack' },
    { from: 'mcp', to: 'data', label: 'Record reads', kind: 'attack' },
    { from: 'data', to: 'exfil', label: 'Data exfiltration', kind: 'attack' },
    { from: 'mcp', to: 'blind', label: 'No telemetry', kind: 'telemetry' },
    { from: 'blind', to: 'sec', label: 'No alerts', kind: 'telemetry' },
  ],
};
