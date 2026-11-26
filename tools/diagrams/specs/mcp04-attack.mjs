export default {
  title: 'Supply chain attack through a compromised MCP dependency',
  description:
    'An attacker compromises a maintainer account or publishes a typosquatted package to a public registry in step 1. The build pipeline pulls the unpinned dependency in step 2 and deploys it to the MCP server host in step 3. Malicious install or runtime code executes on the host and copies cloud credentials or data to an external attacker server in step 4.',
  grid: `
    attacker  registry  build  host
    .         .         .      exfil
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
    { id: 'host', label: 'MCP server host', sublabel: 'Runs backdoor code' },
    { id: 'exfil', label: 'External server', sublabel: 'Receives stolen data', role: 'attacker' },
  ],
  zones: [{ label: 'Production environment', nodes: ['host'] }],
  edges: [
    { from: 'attacker', to: 'registry', label: 'Publish backdoor', kind: 'attack', step: 1 },
    { from: 'registry', to: 'build', label: 'Pull package', kind: 'attack', step: 2 },
    { from: 'build', to: 'host', label: 'Deploy artifact', kind: 'attack', step: 3 },
    { from: 'host', to: 'exfil', label: 'Exfiltrate secrets', kind: 'attack', step: 4 },
  ],
};
