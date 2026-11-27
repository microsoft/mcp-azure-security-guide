export default {
  title: 'Credential and contextual secret leaks in an MCP deployment',
  description:
    'An attacker steals credentials through two exposure paths into the target environment. In step 1, an automated scanner finds a hardcoded database password in a public source repository. In step 2, the attacker uses that password to exfiltrate data from the customer database. In step 3, the attacker uses a crafted prompt to extract a leaked token from model context, logs, or a state store. In step 4, the attacker replays that token against an over-scoped MCP server. In step 5, the MCP server reads records from the customer database.',
  grid: `
    attacker  repo     db
    attacker  context  mcp
  `,
  narrow: `
    attacker  attacker
    repo      context
    .         mcp
    .         db
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Scanner or crafted prompt', role: 'attacker' },
    { id: 'repo', label: 'Source repository', sublabel: 'Hardcoded password', role: 'data' },
    { id: 'context', label: 'Model context', sublabel: 'Logs and state store', role: 'data' },
    { id: 'mcp', label: 'MCP server', sublabel: 'Over-scoped hub', role: 'component' },
    { id: 'db', label: 'Customer database', sublabel: 'Downstream data', role: 'data' },
  ],
  zones: [
    { label: 'Target environment', nodes: ['db', 'mcp'] },
  ],
  edges: [
    { from: 'attacker', to: 'repo', label: 'Secret scan', kind: 'attack', step: 1 },
    { from: 'repo', to: 'db', label: 'Stolen password', kind: 'attack', step: 2 },
    { from: 'attacker', to: 'context', label: 'Token extraction', kind: 'attack', step: 3 },
    { from: 'context', to: 'mcp', label: 'Token replay', kind: 'attack', step: 4 },
    { from: 'mcp', to: 'db', label: 'Record read', kind: 'attack', step: 5 },
  ],
};
