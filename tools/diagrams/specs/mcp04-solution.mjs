export default {
  title: 'Azure supply chain controls across governance, build, and runtime',
  description:
    'Platform teams register approved MCP servers in Azure API Center, which supplies the Microsoft Foundry private tool catalog. Build pipelines pull pinned packages through Azure Artifacts feeds, then audit them, verify signatures, and generate SBOM records before deploying signed MCP servers into a virtual network. User-assigned managed identities restrict Azure resource access, and Azure Firewall enforces outbound FQDN allowlists.',
  grid: `
    apic     artifacts  pipeline
    foundry  uami       server
    .        .          firewall
  `,
  narrow: `
    apic      .
    foundry   .
    artifacts .
    pipeline  .
    uami      .
    server    .
    firewall  .
  `,
  nodes: [
    { id: 'apic', label: 'Azure API Center', sublabel: 'Private MCP registry', role: 'control' },
    { id: 'foundry', label: 'Microsoft Foundry', sublabel: 'Private tool catalog', role: 'control' },
    { id: 'artifacts', label: 'Azure Artifacts', sublabel: 'Private package feed', role: 'control' },
    { id: 'pipeline', label: 'Build pipeline', sublabel: 'SBOM and signature check' },
    { id: 'uami', label: 'Managed identity', sublabel: 'Scoped RBAC roles', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Pinned container image' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
  ],
  zones: [
    { label: 'Governance', nodes: ['apic', 'foundry'] },
    { label: 'Build boundary', nodes: ['artifacts', 'pipeline'] },
    { label: 'Virtual network', nodes: ['server', 'firewall'] },
  ],
  edges: [
    { from: 'apic', to: 'foundry', label: 'Approved catalog', kind: 'control' },
    { from: 'artifacts', to: 'pipeline', label: 'Cached packages' },
    { from: 'pipeline', to: 'server', label: 'Signed deploy' },
    { from: 'uami', to: 'server', label: 'Scoped identity', kind: 'control' },
    { from: 'server', to: 'firewall', label: 'Egress filter', kind: 'control' },
  ],
};
