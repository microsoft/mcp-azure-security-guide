export default {
  title: 'Cross-tenant context leakage through state handles and shared caches',
  description:
    'A Tenant A caller from Company A sends a valid pipeline request to a multi-tenant MCP server. In step 1, the server writes Company A context to a shared context store with flat keys and an unbound state handle. In step 2, untrusted input injects persistent instructions into the shared store. Two leakage paths follow. In step 3, the server reads mixed or poisoned state from the shared store, and in step 4, returns Company A data or injected instructions to a Tenant B caller from Company B under a mixed-up handle. In step 5, a result with a public cacheScope lands in a shared cache that ignores tenant identity. In step 6, the shared cache serves Company A data to Company B.',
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
    { id: 'cache', label: 'Shared cache', sublabel: 'No tenant isolation' },
  ],
  edges: [
    { from: 'tenantA', to: 'server', label: 'Valid request' },
    { from: 'server', to: 'store', label: 'Unbound write', kind: 'attack', step: 1 },
    { from: 'attacker', to: 'store', label: 'Memory injection', kind: 'attack', step: 2 },
    { from: 'store', to: 'server', label: 'Mixed or poisoned state', kind: 'attack', step: 3 },
    { from: 'server', to: 'tenantB', label: 'Handle mix-up', kind: 'attack', step: 4 },
    { from: 'server', to: 'cache', label: 'Public cacheScope', kind: 'attack', step: 5 },
    { from: 'cache', to: 'tenantB', label: 'Tenant A data', kind: 'attack', step: 6 },
  ],
};
