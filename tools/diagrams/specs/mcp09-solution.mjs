export default {
  title: 'Governing, discovering, and containing MCP servers on Azure',
  description:
    'Governance controls prevent and detect shadow MCP servers on Azure. Step 1: Azure Policy deny rules block an unapproved deployment that lacks required tags or approved endpoints with HTTP 403. Compliant deployments register in Azure API Center, run inside a private virtual network with Microsoft Entra ID authentication, and report inventory and posture signals to Microsoft Defender for Cloud and Azure Resource Graph.',
  grid: `
    unapproved  policy     mcp
    .           apicenter  discovery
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
    { from: 'apicenter', to: 'mcp', label: 'Approved catalog entry', kind: 'control' },
    { from: 'mcp', to: 'discovery', label: 'Inventory and posture', kind: 'telemetry' },
  ],
};
