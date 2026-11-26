export default {
  title: 'Undetected data exfiltration from an unmonitored MCP server',
  description: 'Step 1: an attacker with a compromised token invokes tools on an MCP server that has no audit logging. Step 2: the MCP server reads customer records inside an unmonitored Azure environment. Step 3: the attacker exfiltrates customer data to an external endpoint. Because the MCP server sends no telemetry, no events reach monitoring and the security team receives no alerts and cannot measure the scope of the breach.',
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
    { id: 'sec', label: 'Security team', sublabel: 'Cannot scope breach', role: 'actor' },
  ],
  zones: [
    { label: 'Unmonitored Azure environment', nodes: ['mcp', 'data'] },
  ],
  edges: [
    { from: 'attacker', to: 'mcp', label: 'Invokes tools', kind: 'attack' },
    { from: 'mcp', to: 'data', label: 'Reads records', kind: 'attack' },
    { from: 'data', to: 'exfil', label: 'Exfiltrates data', kind: 'attack' },
    { from: 'mcp', to: 'blind', label: 'No events sent', kind: 'telemetry' },
    { from: 'blind', to: 'sec', label: 'No alerts', kind: 'telemetry' },
  ],
};
