export default {
  title: 'Data exposure through a forgotten shadow MCP server',
  description:
    'A data science team bypasses review and deploys an unauthenticated demo MCP server on a public Azure Container Apps endpoint with stored internal database credentials. In step 1, an external attacker scans public endpoints and calls tools on the shadow MCP server without authentication. In step 2, the shadow MCP server queries the internal database inside the internal network using its stored credentials. In step 3, the shadow MCP server returns sensitive internal records to the attacker in the tool response.',
  grid: `
    team    .
    shadow  attacker
    db      .
  `,
  narrow: `
    .  team      .
    .  attacker  .
    .  shadow    .
    .  db        .
  `,
  nodes: [
    { id: 'team', label: 'Data science team', sublabel: 'Unreviewed deploy', role: 'actor' },
    { id: 'attacker', label: 'External attacker', sublabel: 'Internet scanner', role: 'attacker' },
    { id: 'shadow', label: 'Shadow MCP server', sublabel: ['Public endpoint', 'No authentication'] },
    { id: 'db', label: 'Internal database', sublabel: 'Sensitive records', role: 'data' },
  ],
  zones: [{ label: 'Internal network', nodes: ['db'] }],
  edges: [
    { from: 'team', to: 'shadow', label: 'Demo deployment' },
    { from: 'attacker', to: 'shadow', label: 'Public tool call', kind: 'attack', step: 1 },
    { from: 'shadow', to: 'db', label: 'Stored-credential query', kind: 'attack', step: 2 },
    { from: 'shadow', to: 'attacker', label: 'Sensitive tool response', kind: 'attack', step: 3 },
  ],
};
