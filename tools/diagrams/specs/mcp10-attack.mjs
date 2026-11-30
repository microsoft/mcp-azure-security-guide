export default {
  title: 'Cross-tenant context leakage through state handles and shared caches',
  description:
    'A Tenant A caller from Company A sends a valid request to a multi-tenant MCP server inside a multi-tenant MCP service. In step 1, untrusted input injects persistent instructions into a shared context store. In step 2, the server writes Company A context to the shared context store with flat keys and no tenant scope. In step 3, the server reads mixed or poisoned state from the shared context store. A Tenant B caller from Company B sends an unrelated request to the server. In step 4, the server returns Company A data or injected instructions to the Tenant B caller through a handle mix-up. In step 5, the server writes a result with a public cacheScope to a shared cache without tenant isolation. In step 6, the shared cache serves Tenant A data to the Tenant B caller.',
  grid: `
    attacker  tenantA   .
    store     server    .
    .         cache     tenantB
  `,
  narrow: `
    .  tenantA   .
    .  attacker  .
    .  store     .
    .  server    .
    .  cache     .
    .  tenantB   .
  `,
  nodes: [
    { id: 'tenantA', label: 'Tenant A caller', sublabel: 'Company A salesperson', role: 'actor' },
    { id: 'tenantB', label: 'Tenant B caller', sublabel: 'Company B employee', role: 'actor' },
    { id: 'attacker', label: 'Untrusted input', sublabel: 'Context injection', role: 'attacker' },
    { id: 'server', label: 'Multi-tenant MCP server', sublabel: 'Unbound handles' },
    { id: 'store', label: 'Shared context store', sublabel: 'Flat keys, no scope', role: 'data' },
    { id: 'cache', label: 'Shared cache', sublabel: 'No tenant isolation', role: 'data' },
  ],
  zones: [{ label: 'Multi-tenant MCP service', nodes: ['server', 'store', 'cache'], kind: 'trust' }],
  edges: [
    { from: 'tenantA', to: 'server', label: 'Valid request' },
    { from: 'server', to: 'store', label: 'Unbound write', kind: 'attack', step: 2 },
    { from: 'attacker', to: 'store', label: 'Memory injection', kind: 'attack', step: 1 },
    { from: 'store', to: 'server', label: 'Mixed state', kind: 'attack', step: 3 },
    { from: 'tenantB', to: 'server', label: 'Unrelated call' },
    { from: 'server', to: 'tenantB', label: 'Handle mix-up', kind: 'attack', step: 4 },
    { from: 'server', to: 'cache', label: 'Public cacheScope', kind: 'attack', step: 5 },
    { from: 'cache', to: 'tenantB', label: 'Tenant A data', kind: 'attack', step: 6 },
  ],
};
