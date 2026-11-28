export default {
  title: 'Privilege escalation through stale scopes and unused MCP tools',
  description:
    'In step 1, an attacker uses phished developer credentials to sign in to Microsoft Entra ID and obtain an access token that inherits a stale write scope. In step 2, the attacker sends a write-tool call carrying that stale-scope token to a tool allowlist placed in front of a shared MCP server. The tool allowlist enforces approved tools only and blocks the unused write tool at the allowlist before the request reaches the shared MCP server. That block prevents the shared MCP server from using its repository access to modify production repositories and build pipelines inside the production boundary.',
  grid: `
    attacker  control  mcp
    entra     .        repos
  `,
  narrow: `
    attacker  entra
    control   control
    mcp       mcp
    repos     repos
  `,
  nodes: [
    {
      id: 'attacker',
      label: 'Attacker',
      sublabel: 'Phished developer',
      role: 'attacker',
    },
    {
      id: 'entra',
      label: 'Microsoft Entra ID',
      sublabel: 'Stale write scope',
      role: 'control',
    },
    {
      id: 'control',
      label: 'Tool allowlist',
      sublabel: 'Approved tools only',
      role: 'control',
    },
    {
      id: 'mcp',
      label: 'Shared MCP server',
      sublabel: 'Unused write tool',
    },
    {
      id: 'repos',
      label: 'Production repositories',
      sublabel: 'Code and pipelines',
      role: 'data',
    },
  ],
  zones: [{ label: 'Production boundary', nodes: ['repos'], kind: 'trust' }],
  edges: [
    { from: 'attacker', to: 'entra', label: 'Stolen login', kind: 'attack', step: 1 },
    { from: 'attacker', to: 'control', label: 'Write call + JWT', kind: 'attack', step: 2 },
    { from: 'control', to: 'mcp', label: 'Blocked write tool', kind: 'blocked', step: false, stopAt: 'from' },
    { from: 'mcp', to: 'repos', label: 'Repository access' },
  ],
};
