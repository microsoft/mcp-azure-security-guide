export default {
  title: 'Credential and contextual secret leakage paths in an MCP deployment',
  description:
    'An attacker obtains credentials through two exposed secret stores. In step 1, an automated scanner finds a hardcoded database password in a public source repository and, in step 2, uses it to exfiltrate data from the customer database. In step 3, the attacker uses a crafted prompt to extract a leaked token from model context, logs, or a state store, replays that token against the over-scoped MCP server in step 4, and accesses the customer database in step 5.',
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
    { id: 'repo', label: 'Source Repo', sublabel: 'Hardcoded password', role: 'data' },
    { id: 'context', label: 'Model Context', sublabel: 'Logs and state store', role: 'data' },
    { id: 'mcp', label: 'MCP Server', sublabel: 'Over-scoped hub', role: 'component' },
    { id: 'db', label: 'Customer Database', sublabel: 'Downstream data', role: 'data' },
  ],
  zones: [
    { label: 'Target Environment', nodes: ['db', 'mcp'] },
  ],
  edges: [
    { from: 'attacker', to: 'repo', label: 'Finds secret', kind: 'attack', step: 1 },
    { from: 'repo', to: 'db', label: 'Exfiltrates data', kind: 'attack', step: 2 },
    { from: 'attacker', to: 'context', label: 'Extracts token', kind: 'attack', step: 3 },
    { from: 'context', to: 'mcp', label: 'Replays token', kind: 'attack', step: 4 },
    { from: 'mcp', to: 'db', label: 'Reads records', kind: 'attack', step: 5 },
  ],
};
