export default {
  title: 'Scope creep privilege escalation attack flow',
  description:
    'An attacker with phished developer credentials acquires a token that inherits a lingering write scope (Step 1) and tries to call an unused mutating tool on a shared MCP server (Step 2). A tool allowlist blocks Step 2 at the MCP server before the server can modify production repositories and build pipelines (Step 3).',
  grid: `
    .         .      control  .
    attacker  token  mcp      repos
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
      sublabel: 'Blocks unused write tool',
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
    { from: 'token', to: 'mcp', label: 'Calls mutating tool', kind: 'blocked' },
    { from: 'control', to: 'mcp', label: 'Enforces allowlist', kind: 'control' },
    { from: 'mcp', to: 'repos', label: 'Modifies repo', kind: 'blocked' },
  ],
};
