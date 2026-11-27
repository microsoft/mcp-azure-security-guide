export default {
  title: 'Privilege escalation through stale scopes and unused MCP tools',
  description:
    'In step 1, an attacker with stolen developer credentials gets an access token that inherits a stale write scope. In step 2, the attacker tries to call an unused write tool on a shared MCP server, and a tool allowlist blocks the request. That block stops step 3 before the server modifies production repositories and build pipelines in the production boundary.',
  grid: `
    attacker  token  .
    control   mcp    repos
  `,
  narrow: `
    .  attacker  .
    .  token     .
    .  control   .
    .  mcp       .
    .  repos     .
  `,
  nodes: [
    {
      id: 'attacker',
      label: 'Phished developer',
      sublabel: 'Stolen login',
      role: 'attacker',
    },
    {
      id: 'token',
      label: 'Access token',
      sublabel: 'Stale write scope',
    },
    {
      id: 'mcp',
      label: 'Shared MCP server',
      sublabel: 'Unused write tool',
    },
    {
      id: 'control',
      label: 'Tool allowlist',
      sublabel: 'Approved tools only',
      role: 'control',
    },
    {
      id: 'repos',
      label: 'Production repos',
      sublabel: 'Code and pipelines',
      role: 'data',
    },
  ],
  zones: [{ label: 'Production boundary', nodes: ['repos'] }],
  edges: [
    { from: 'attacker', to: 'token', label: 'Stale scope reuse', kind: 'attack' },
    { from: 'token', to: 'mcp', label: 'Mutating tool call', kind: 'blocked' },
    { from: 'control', to: 'mcp', label: 'Allowlist check', kind: 'control' },
    { from: 'mcp', to: 'repos', label: 'Repository change', kind: 'blocked' },
  ],
};
