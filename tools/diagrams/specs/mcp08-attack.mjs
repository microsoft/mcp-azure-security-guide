export default {
  title: 'Undetected data exfiltration from an unmonitored MCP server',
  description: 'In step 1, an attacker with a compromised token calls tools on an MCP server that has no audit logging inside an unmonitored Azure environment. In step 2, the MCP server reads customer data. In step 3, the attacker exfiltrates that customer data to an external endpoint. Because the MCP server emits no logs or traces, a telemetry gap prevents events from reaching monitoring, and the security team receives no alerts and cannot measure the scope of the breach.',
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
