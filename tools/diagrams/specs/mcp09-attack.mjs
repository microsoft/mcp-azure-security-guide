export default {
  title: 'Data exposure through a forgotten shadow MCP server',
  description:
    'A data science team deploys an unreviewed shadow MCP server on Azure Container Apps with public ingress and no authentication. In step 1, an external attacker scans public endpoints and sends unauthenticated tool calls to the shadow MCP server. In step 2, the shadow MCP server uses stored credentials to query an internal database in the internal systems boundary. In step 3, the shadow MCP server returns sensitive internal records to the attacker in tool responses.',
  grid: `
    team    .
    shadow  attacker
    db      .
  `,
  narrow: `
    team    attacker
    shadow  shadow
    db      db
  `,
  nodes: [
    { id: 'team', label: 'Data science team', sublabel: 'Unreviewed deployment', role: 'actor' },
    { id: 'attacker', label: 'External attacker', sublabel: 'Internet scanner', role: 'attacker' },
    { id: 'shadow', label: 'Shadow MCP server', sublabel: ['Azure Container Apps', 'Public, anonymous'] },
    { id: 'db', label: 'Internal database', sublabel: 'Sensitive records', role: 'data' },
  ],
  zones: [{ label: 'Internal systems', nodes: ['db'], kind: 'trust' }],
  edges: [
    { from: 'team', to: 'shadow', label: 'Demo deployment' },
    { from: 'attacker', to: 'shadow', label: 'Public call', kind: 'attack', step: 1 },
    { from: 'shadow', to: 'db', label: 'Credential query', kind: 'attack', step: 2 },
    { from: 'shadow', to: 'attacker', label: 'Internal records', kind: 'attack', step: 3 },
  ],
};
