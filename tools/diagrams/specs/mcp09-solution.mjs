export default {
  title: 'Governance, discovery, and containment for MCP servers on Azure',
  description:
    'Governance controls prevent, catalog, and detect shadow MCP servers on Azure. In step 1, Azure Policy deny rules block an unapproved deployment that lacks required tags or approved endpoints with HTTP 403. Azure Policy allows compliant deployments to run inside a private virtual network with private endpoints and Microsoft Entra ID authentication. Teams register approved MCP servers in the Azure API Center private registry. Microsoft Defender for Cloud and Azure Resource Graph scan Azure Resource Manager inventory and security posture for deployed MCP servers.',
  grid: `
    unapproved  policy
    discovery   mcp
    .           apicenter
  `,
  narrow: `
    unapproved  unapproved
    policy      apicenter
    mcp         mcp
    discovery   discovery
  `,
  nodes: [
    { id: 'unapproved', label: 'Unapproved deployment', sublabel: 'No review or tags', role: 'attacker' },
    { id: 'policy', label: 'Azure Policy', sublabel: 'Deny rules and tags', role: 'control' },
    { id: 'apicenter', label: 'Azure API Center', sublabel: 'Private MCP registry', role: 'control' },
    { id: 'mcp', label: 'Approved MCP server', sublabel: 'Private endpoint, Entra ID' },
    { id: 'discovery', label: 'Continuous discovery', sublabel: ['Defender for Cloud', 'Resource Graph'], role: 'control' },
  ],
  zones: [{ label: 'Private virtual network', nodes: ['mcp'] }],
  edges: [
    { from: 'unapproved', to: 'policy', label: 'HTTP 403 block', kind: 'blocked', step: 1 },
    { from: 'policy', to: 'mcp', label: 'Compliant deployment', kind: 'control' },
    { from: 'mcp', to: 'apicenter', label: 'Catalog registration', kind: 'control' },
    { from: 'discovery', to: 'mcp', label: 'Inventory and posture scan', kind: 'control' },
  ],
};
