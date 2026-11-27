export default {
  title: 'Governing, discovering, and containing MCP servers on Azure',
  description:
    'Governance controls prevent and detect shadow MCP servers on Azure. Step 1: Azure Policy deny rules block an unapproved deployment that lacks required tags or approved endpoints with HTTP 403. Compliant deployments run inside a private virtual network with Microsoft Entra ID authentication and are registered in Azure API Center. Microsoft Defender for Cloud and Azure Resource Graph scan Azure Resource Manager inventory and posture for deployed MCP servers.',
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
    { from: 'unapproved', to: 'policy', label: 'Blocked with HTTP 403', kind: 'blocked', step: 1 },
    { from: 'policy', to: 'mcp', label: 'Allows compliant deploy', kind: 'control' },
    { from: 'mcp', to: 'apicenter', label: 'Registered in catalog', kind: 'control' },
    { from: 'discovery', to: 'mcp', label: 'Scans inventory and posture', kind: 'control' },
  ],
};
