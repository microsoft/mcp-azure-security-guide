export default {
  title: 'How a forgotten demo MCP server exposes internal data',
  description:
    'A data science team deploys an unauthenticated demo MCP server to a public Container App with internal database credentials, bypassing review. Step 1: an external attacker scans public endpoints and invokes tools on the exposed MCP server without authentication. Step 2: the MCP server queries the internal database using its stored credentials. Step 3: the shadow MCP server returns sensitive internal records to the attacker in the tool response.',
  grid: `
    team      shadow   db
    .         attacker .
  `,
  narrow: `
    .  team      .
    .  attacker  .
    .  shadow    .
    .  db        .
  `,
  nodes: [
    { id: 'team', label: 'Data science team', sublabel: 'Bypasses review', role: 'actor' },
    { id: 'attacker', label: 'External attacker', sublabel: 'Internet scanner', role: 'attacker' },
    { id: 'shadow', label: 'Shadow MCP server', sublabel: ['Public endpoint', 'No auth'] },
    { id: 'db', label: 'Internal database', sublabel: 'Sensitive records', role: 'data' },
  ],
  zones: [{ label: 'Internal network', nodes: ['db'] }],
  edges: [
    { from: 'team', to: 'shadow', label: 'Quick demo deploy' },
    { from: 'attacker', to: 'shadow', label: 'Calls public tools', kind: 'attack', step: 1 },
    { from: 'shadow', to: 'db', label: 'Queries with stored credentials', kind: 'attack', step: 2 },
    { from: 'shadow', to: 'attacker', label: 'Returns tool response', kind: 'attack', step: 3 },
  ],
};
