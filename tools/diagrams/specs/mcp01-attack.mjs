export default {
  title: 'Credential and contextual secret leaks in an MCP deployment',
  description:
    'In step 1, an attacker runs a secret scan against a public source repository and finds a hardcoded database password. In step 2, the attacker signs in directly to the customer database inside the target environment with that stolen password. In step 3, on a second path, the attacker extracts a leaked token from model context, logs, and state inside the target environment. In step 4, the attacker replays that token against an over-scoped MCP server. In step 5, the MCP server reads records from the customer database.',
  grid: `
    attacker  repo     .
    attacker  .        db
    attacker  context  .
    attacker  .        mcp
  `,
  narrow: `
    attacker  repo
    .         db
    context   .
    mcp       mcp
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Scanner or prompt', role: 'attacker' },
    { id: 'repo', label: 'Source repository', sublabel: 'Hardcoded password', role: 'data' },
    { id: 'context', label: 'Model context', sublabel: 'Logs and state', role: 'data' },
    { id: 'mcp', label: 'MCP server', sublabel: 'Broad tool access' },
    { id: 'db', label: 'Customer database', sublabel: 'Customer records', role: 'data' },
  ],
  zones: [
    { label: 'Target environment', nodes: ['db', 'context', 'mcp'], kind: 'trust' },
  ],
  edges: [
    { from: 'attacker', to: 'repo', label: 'Secret scan', kind: 'attack', step: 1 },
    { from: 'attacker', to: 'db', label: 'Password sign-in', kind: 'attack', step: 2 },
    { from: 'attacker', to: 'context', label: 'Token extraction', kind: 'attack', step: 3 },
    { from: 'attacker', to: 'mcp', label: 'Token replay', kind: 'attack', step: 4 },
    { from: 'mcp', to: 'db', label: 'Record read', kind: 'attack', step: 5 },
  ],
};
