export default {
  title: 'Governance, discovery, and containment for MCP servers on Azure',
  description:
    'In step 1, Azure Policy deny rules return HTTP 403 to block an unapproved deployment that lacks required review and approval tags. An owning team submits a reviewed, tagged deployment through Azure Policy, which allows the compliant MCP server inside an Azure Virtual Network with a private endpoint and Microsoft Entra ID authentication. The owning team registers the approved MCP server in the Azure API Center private registry. In continuous discovery, Microsoft Defender for Cloud runs MCP posture checks and Azure Resource Graph runs ARM inventory queries against deployed MCP servers.',
  grid: `
    unapproved  team       apicenter
    policy      mcp        mcp
    .           defender   arg
  `,
  narrow: `
    unapproved  team       .
    policy      apicenter  .
    mcp         mcp        .
    .           .          .
    defender    defender   .
    arg         arg        .
  `,
  nodes: [
    { id: 'unapproved', label: 'Unapproved server', sublabel: 'No review or tags', role: 'attacker' },
    { id: 'team', label: 'Owning team', sublabel: 'Reviewed release', role: 'actor' },
    { id: 'policy', label: 'Azure Policy', sublabel: 'Deny rules and tags', role: 'control' },
    { id: 'apicenter', label: 'Azure API Center', sublabel: 'Private MCP registry' },
    { id: 'mcp', label: 'Approved MCP server', sublabel: ['Private endpoint', 'Microsoft Entra ID'] },
    { id: 'defender', label: 'Microsoft Defender for Cloud', sublabel: 'MCP posture checks' },
    { id: 'arg', label: 'Azure Resource Graph', sublabel: 'ARM inventory' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['mcp'], kind: 'vnet' },
    { label: 'Continuous discovery', nodes: ['defender', 'arg'], kind: 'group' },
  ],
  edges: [
    { from: 'unapproved', to: 'policy', label: 'HTTP 403', kind: 'blocked', step: 1, stopAt: 'to' },
    { from: 'team', to: 'policy', label: 'Tagged deploy', kind: 'control' },
    { from: 'team', to: 'apicenter', label: 'Registers server', kind: 'control' },
    { from: 'policy', to: 'mcp', label: 'Compliant deploy', kind: 'control' },
    { from: 'defender', to: 'mcp', label: 'Posture scan', kind: 'control' },
    { from: 'arg', to: 'mcp', label: 'Inventory query', kind: 'control' },
  ],
};
