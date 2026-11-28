export default {
  title: 'Azure supply chain controls across governance, build, and runtime',
  description:
    'In the governance zone, platform teams register approved MCP servers in Azure API Center, which supplies the Microsoft Foundry private tool catalog. In the build boundary, pipelines pull cached, pinned packages from private Azure Artifacts feeds and audit dependencies. The pipelines verify signatures, generate Software Bill of Materials (SBOM) records, and deploy signed container images to the MCP server. In an Azure Virtual Network, the server uses a user-assigned managed identity with scoped RBAC roles for Azure resource access. Azure Firewall in that network filters outbound traffic with an FQDN egress allowlist.',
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
    { from: 'pipeline', to: 'server', label: 'Signed artifact' },
    { from: 'uami', to: 'server', label: 'Scoped identity', kind: 'control' },
    { from: 'server', to: 'firewall', label: 'Egress filter', kind: 'control' },
  ],
};
