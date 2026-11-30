export default {
  title: 'Layered Azure controls for intent flow subversion',
  description:
    'A user provides a goal to the MCP host, which anchors the goal and requests user confirmation for high-impact Multi Round-Trip Requests (MRTR). The MCP host calls Prompt Shields in Azure AI Content Safety to scan untrusted MCP tool outputs and retrieved documents, and Prompt Shields returns an attack verdict. The host sends goal-scoped calls to Azure AI Gateway, which enforces per-server tool allowlists and blocklists and reaches an MCP server in an Azure Virtual Network through virtual network integration. Azure AI Gateway sends audit and drift telemetry to a Log Analytics workspace, and Microsoft Sentinel runs drift detection queries on that workspace. Inside the Azure Virtual Network, the MCP server routes outbound traffic through Azure Firewall, which enforces its FQDN egress allowlist and blocks step 1 at the firewall to stop exfiltration to an unapproved external endpoint.',
  grid: `
    user  host      shields
    .     gateway   server
    .     law       firewall
    .     sentinel  ext
  `,
  narrow: `
    user      user
    host      host
    shields   .
    gateway   gateway
    law       .
    sentinel  .
    server    server
    firewall  firewall
    ext       ext
  `,
  nodes: [
    { id: 'user', label: 'User', sublabel: 'Goal and approval', role: 'actor' },
    { id: 'host', label: 'MCP host', sublabel: 'Goal anchor and MRTR', role: 'actor' },
    { id: 'shields', label: 'Prompt Shields', sublabel: 'Azure AI Content Safety', role: 'control' },
    { id: 'gateway', label: 'Azure AI Gateway', sublabel: 'Tool allowlists', role: 'control' },
    { id: 'server', label: 'MCP server', sublabel: 'Requests MRTR' },
    { id: 'law', label: 'Log Analytics workspace', sublabel: 'Audit and drift logs' },
    { id: 'sentinel', label: 'Microsoft Sentinel', sublabel: 'Drift detection' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'ext', label: 'External endpoint', sublabel: 'Unapproved destination', role: 'attacker' },
  ],
  zones: [{ label: 'Azure Virtual Network', nodes: ['server', 'firewall'], kind: 'vnet' }],
  edges: [
    { from: 'user', to: 'host', label: 'User goal' },
    { from: 'host', to: 'user', label: 'MRTR confirm', kind: 'control' },
    { from: 'host', to: 'shields', label: 'Scan outputs', kind: 'control' },
    { from: 'shields', to: 'host', label: 'Attack verdict', kind: 'control' },
    { from: 'host', to: 'gateway', label: 'Goal-scoped call' },
    { from: 'gateway', to: 'server', label: 'Allowed tool' },
    { from: 'gateway', to: 'law', kind: 'telemetry' },
    { from: 'sentinel', to: 'law', label: 'Drift queries', kind: 'control' },
    { from: 'server', to: 'firewall', label: 'Egress' },
    { from: 'firewall', to: 'ext', label: 'Blocked FQDN', kind: 'blocked', step: 1, stopAt: 'from' },
  ],
};
