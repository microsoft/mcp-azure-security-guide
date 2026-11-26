export default {
  title: 'Cross-tenant context leakage through state handles and shared caches',
  description:
    'Company A sends a valid pipeline request to a multi-tenant MCP server. In Step 1, the server writes Company A context to a shared store under an unbound state handle. In Step 2, untrusted input injects persistent instructions into the shared store. In Step 3, a state-handle mix-up or a public cacheScope response places Company A data into a shared intermediary cache. In Step 4, the shared cache serves Company A confidential data to Company B.',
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
    { from: 'server', to: 'store', label: 'Unbound handle write', kind: 'attack', step: 1 },
    { from: 'attacker', to: 'store', label: 'Injects shared memory', kind: 'attack', step: 2 },
    { from: 'server', to: 'cache', label: 'Mix-up or public cache', kind: 'attack', step: 3 },
    { from: 'cache', to: 'tenantB', label: 'Leaks Tenant A data', kind: 'attack', step: 4 },
  ],
};
