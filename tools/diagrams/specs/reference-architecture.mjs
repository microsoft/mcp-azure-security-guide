export default {
  title: 'Reference architecture for MCP servers on Azure',
  description:
    'Users and agents request a scoped token from Microsoft Entra ID, then send MCP calls with that JWT to Azure API Management. Azure API Management fetches signing keys from Microsoft Entra ID, validates tokens and rate limits, and reaches replicated MCP servers in an Azure Virtual Network through virtual network integration. MCP servers use managed identities and reach Azure Key Vault, Azure Cosmos DB, and Azure Managed Redis, which are platform services outside the virtual network, through private endpoints over Azure Private Link. They send egress to Azure Firewall in AzureFirewallSubnet inside the virtual network, which forwards traffic to allowed FQDNs at approved external destinations. Azure API Management sends logs to a Log Analytics workspace, MCP servers send traces to Application Insights, and Microsoft Sentinel runs queries on the Log Analytics workspace.',
  grid: `
    .         entra     pe        kv
    users     apim      mcp       cosmos
    law       appins    .         redis
    sentinel  sentinel  firewall  dest
  `,
  narrow: `
    users     users     .
    entra     entra     .
    apim      apim      .
    .         law       .
    .         sentinel  .
    .         appins    .
    mcp       mcp       .
    pe        firewall  .
    .         dest      .
    kv        cosmos    .
    redis     redis     .
  `,
  nodes: [
    { id: 'users', label: 'Users and agents', sublabel: 'IDEs and AI agents', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Scoped OAuth tokens', role: 'control' },
    {
      id: 'apim',
      label: 'Azure API Management',
      sublabel: 'Virtual network integration',
      role: 'control',
    },
    { id: 'mcp', label: 'MCP servers', sublabel: 'Managed identities', stack: true },
    { id: 'pe', label: 'Private endpoints', sublabel: 'Azure Private Link' },
    { id: 'firewall', label: 'Azure Firewall', sublabel: 'FQDN egress allowlist', role: 'control' },
    { id: 'kv', label: 'Azure Key Vault', sublabel: 'Secrets', role: 'data' },
    { id: 'cosmos', label: 'Azure Cosmos DB', sublabel: 'State', role: 'data' },
    { id: 'redis', label: 'Azure Managed Redis', sublabel: 'Cache', role: 'data' },
    { id: 'dest', label: 'Approved destinations', sublabel: 'External APIs' },
    { id: 'law', label: 'Log Analytics workspace', sublabel: 'Audit logs' },
    { id: 'appins', label: 'Application Insights', sublabel: 'Traces' },
    { id: 'sentinel', label: 'Microsoft Sentinel', sublabel: 'SIEM rules' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['pe', 'mcp', 'firewall'], kind: 'vnet' },
    { label: 'AzureFirewallSubnet', nodes: ['firewall'], kind: 'subnet' },
    { label: 'Platform services', nodes: ['kv', 'cosmos', 'redis'], kind: 'group' },
    { label: 'Observability and detection', nodes: ['sentinel', 'law', 'appins'], kind: 'group' },
  ],
  edges: [
    { from: 'users', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'users', to: 'apim', label: 'MCP + JWT' },
    { from: 'apim', to: 'entra', label: 'Signing keys', kind: 'control' },
    { from: 'apim', to: 'mcp' },
    { from: 'mcp', to: 'pe' },
    { from: 'pe', to: 'kv' },
    { from: 'pe', to: 'cosmos' },
    { from: 'pe', to: 'redis' },
    { from: 'mcp', to: 'firewall', label: 'Egress' },
    { from: 'firewall', to: 'dest', label: 'Allowed FQDNs' },
    { from: 'apim', to: 'law', kind: 'telemetry' },
    { from: 'mcp', to: 'appins', kind: 'telemetry' },
    { from: 'sentinel', to: 'law', label: 'Queries', kind: 'control' },
  ],
};
