export default {
  title: 'Cross-tenant context leakage through state handles and shared caches',
  description:
    'Company A sends a valid pipeline request to a multi-tenant MCP server. In Step 1, the server writes Company A context to a shared store under an unbound state handle. In Step 2, untrusted input injects persistent instructions into the shared store. Two leak paths follow. In Step 3, the server reads Company A context or injected instructions from the shared store under a mixed-up handle, and in Step 4 returns that data to Company B. In Step 5, a public cacheScope result lands in a shared intermediary cache, and in Step 6 the shared cache serves Company A data to Company B.',
  grid: `
    tenantA   server    store
    .         cache     attacker
    tenantB   .         .
  `,
  narrow: `
    tenantA   .
    server    .
    store     .
    attacker  .
    cache     .
    tenantB   .
  `,
  nodes: [
    { id: 'tenantA', label: 'Tenant A caller', sublabel: 'Company A sales rep', role: 'actor' },
    { id: 'tenantB', label: 'Tenant B caller', sublabel: 'Company B employee', role: 'actor' },
    { id: 'attacker', label: 'Untrusted input', sublabel: 'Context injection source', role: 'attacker' },
    { id: 'server', label: 'Multi-tenant MCP server', sublabel: 'Unbound state handles' },
    { id: 'store', label: 'Shared context store', sublabel: 'Flat keys, no tenant scope', role: 'data' },
    { id: 'cache', label: 'Shared cache', sublabel: 'Ignores tenant identity' },
  ],
  edges: [
    { from: 'tenantA', to: 'server', label: 'Valid request' },
    { from: 'server', to: 'store', label: 'Unbound write', kind: 'attack', step: 1 },
    { from: 'attacker', to: 'store', label: 'Injects memory', kind: 'attack', step: 2 },
    { from: 'store', to: 'server', label: 'Mixed or poisoned state', kind: 'attack', step: 3 },
    { from: 'server', to: 'tenantB', label: 'Handle mix-up', kind: 'attack', step: 4 },
    { from: 'server', to: 'cache', label: 'Public cacheScope', kind: 'attack', step: 5 },
    { from: 'cache', to: 'tenantB', label: 'Serves Tenant A', kind: 'attack', step: 6 },
  ],
};
