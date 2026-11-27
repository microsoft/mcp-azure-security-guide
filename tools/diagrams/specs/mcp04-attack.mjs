export default {
  title: 'Supply chain attack through a compromised MCP dependency',
  description:
    'In step 1, an attacker hijacks a maintainer account or publishes a typosquatted package to a public registry such as npm or PyPI. In step 2, the build pipeline pulls the unpinned dependency. In step 3, the pipeline deploys the compromised artifact to the MCP server host inside the production environment. In step 4, backdoored code runs on the host and copies cloud credentials or data to an external server.',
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
    { id: 'exfil', label: 'External server', sublabel: 'Stolen data target', role: 'attacker' },
  ],
  zones: [{ label: 'Production environment', nodes: ['host'] }],
  edges: [
    { from: 'attacker', to: 'registry', label: 'Backdoored package', kind: 'attack', step: 1 },
    { from: 'registry', to: 'build', label: 'Unpinned pull', kind: 'attack', step: 2 },
    { from: 'build', to: 'host', label: 'Artifact deploy', kind: 'attack', step: 3 },
    { from: 'host', to: 'exfil', label: 'Stolen secrets', kind: 'attack', step: 4 },
  ],
};
