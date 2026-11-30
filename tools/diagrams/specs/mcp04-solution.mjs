export default {
  title: 'Azure supply chain controls across governance, build, and runtime',
  description:
    'In the governance group, Azure API Center tracks approved MCP servers and supplies the approved catalog to Microsoft Foundry. In the build boundary, the build pipeline restores pinned packages from private Azure Artifacts feeds, runs dependency audits and signature checks, generates SBOM records, and pushes signed container images to Azure Container Registry. Inside an Azure Virtual Network, the MCP server uses a managed identity, requests scoped RBAC tokens from Microsoft Entra ID, and pulls signed images from Azure Container Registry through private endpoints over Azure Private Link. The MCP server sends outbound traffic to Azure Firewall inside the virtual network, which forwards requests to allowed FQDNs at approved destinations such as private feeds and Azure APIs.',
  grid: `
    apic      pipeline   acr
    foundry   artifacts  pe
    .         entra      server
    .         dest       firewall
  `,
  narrow: `
    apic      apic
    foundry   foundry
    artifacts artifacts
    pipeline  pipeline
    acr       entra
    pe        server
    firewall  firewall
    dest      dest
  `,
  nodes: [
    { id: 'apic', label: 'Azure API Center', sublabel: 'Private MCP registry' },
    { id: 'foundry', label: 'Microsoft Foundry', sublabel: 'Private tool catalog' },
    { id: 'artifacts', label: 'Azure Artifacts', sublabel: 'Pinned private feed', role: 'data' },
    { id: 'pipeline', label: 'Build pipeline', sublabel: 'Audit and signing gate', role: 'control' },
    { id: 'acr', label: 'Azure Container Registry', sublabel: 'Signed images', role: 'data' },
    { id: 'pe', label: 'Private endpoints', sublabel: 'Azure Private Link' },
    { id: 'server', label: 'MCP server', sublabel: ['Pinned image', 'Managed identity'], stack: true },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Scoped RBAC roles', role: 'control' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'dest', label: 'Approved destinations', sublabel: 'Feeds and Azure APIs' },
  ],
  zones: [
    { label: 'Governance', nodes: ['apic', 'foundry'], kind: 'group' },
    { label: 'Build boundary', nodes: ['artifacts', 'pipeline'], kind: 'trust' },
    { label: 'Azure Virtual Network', nodes: ['pe', 'server', 'firewall'], kind: 'vnet' },
  ],
  edges: [
    { from: 'apic', to: 'foundry', label: 'Approved catalog', kind: 'control' },
    { from: 'pipeline', to: 'artifacts', label: 'Restore packages' },
    { from: 'pipeline', to: 'acr', label: 'Push image' },
    { from: 'server', to: 'pe' },
    { from: 'pe', to: 'acr', label: 'Image pull' },
    { from: 'server', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'server', to: 'firewall', label: 'Egress' },
    { from: 'firewall', to: 'dest', label: 'Allowed FQDNs' },
  ],
};
