export default {
  title: 'Supply chain attack through a compromised MCP dependency',
  description:
    'In step 1, an attacker hijacks a maintainer account or publishes a typosquatted package to a public registry such as npm or PyPI. In step 2, the build pipeline pulls the unpinned dependency. In step 3, the pipeline deploys the compromised artifact to the MCP server host in the production trust boundary. In step 4, backdoored code on the host copies cloud credentials or data to an external endpoint.',
  grid: `
    attacker  registry  build
    .         exfil     host
  `,
  narrow: `
    attacker
    registry
    build
    host
    exfil
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Account hijack or typosquat', role: 'attacker' },
    { id: 'registry', label: 'Public registry', sublabel: 'npm or PyPI' },
    { id: 'build', label: 'Build pipeline', sublabel: 'Unpinned install' },
    { id: 'host', label: 'MCP server host', sublabel: 'Backdoored runtime' },
    { id: 'exfil', label: 'External endpoint', sublabel: 'Attacker host', role: 'attacker' },
  ],
  zones: [{ label: 'Production', nodes: ['host'], kind: 'trust' }],
  edges: [
    { from: 'attacker', to: 'registry', label: 'Tampered package', kind: 'attack', step: 1 },
    { from: 'registry', to: 'build', label: 'Pull dependency', kind: 'attack', step: 2 },
    { from: 'build', to: 'host', label: 'Deploy artifact', kind: 'attack', step: 3 },
    { from: 'host', to: 'exfil', label: 'Stolen secrets', kind: 'attack', step: 4 },
  ],
};
