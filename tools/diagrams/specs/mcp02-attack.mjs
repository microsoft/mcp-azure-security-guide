export default {
  title: 'Scope creep privilege escalation attack flow',
  description:
    'An attacker with phished developer credentials acquires a token that inherits a lingering write scope (Step 1), calls a mutating tool on a shared MCP server (Step 2), and tries to modify production repositories and build pipelines (Step 3). A tool allowlist and least-privilege RBAC control blocks Step 3 at the production boundary.',
  grid: `
    .         .      .    control
    attacker  token  mcp  repos
  `,
  narrow: `
    attacker  attacker
    token     token
    mcp       control
    repos     repos
  `,
  nodes: [
    {
      id: 'attacker',
      label: 'Phished user',
      sublabel: 'Stolen developer login',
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
      sublabel: 'Revokes stale scope',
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
    { from: 'attacker', to: 'token', label: 'Reuses stale scope', kind: 'attack' },
    { from: 'token', to: 'mcp', label: 'Calls mutating tool', kind: 'attack' },
    { from: 'control', to: 'repos', label: 'Enforces least privilege', kind: 'control' },
    { from: 'mcp', to: 'repos', label: 'Modifies repo', kind: 'blocked' },
  ],
};
