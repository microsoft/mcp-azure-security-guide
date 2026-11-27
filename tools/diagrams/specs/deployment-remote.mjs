export default {
  title: 'Remote MCP server deployment architecture on Azure',
  description:
    'An MCP client gets OAuth access tokens from Microsoft Entra ID and discovers approved servers in Azure API Center, in the identity and governance zone. The client, such as an IDE or AI agent, sends stateless Streamable HTTP requests to Azure AI Gateway or Azure API Management. The gateway validates JWTs with Entra ID and enforces tool controls and rate limits. Authorized calls reach the MCP server host in the private execution plane on Azure Functions, Container Apps, or App Service. The host uses managed identities to call Azure APIs, Azure Key Vault, and data stores. The gateway and host send audit logs and metrics to Azure Monitor Application Insights and Log Analytics.',
  grid: `
    apic     entra    .
    client   gateway  telem
    .        host     host
    .        backend  backend
  `,
  narrow: `
    .        entra    apic
    .        client   client
    .        gateway  gateway
    .        host     host
    .        backend  backend
    .        telem    telem
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'IDE or AI agent', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'OAuth and Conditional Access', role: 'control' },
    { id: 'apic', label: 'Azure API Center', sublabel: 'Approved server catalog', role: 'control' },
    {
      id: 'gateway',
      label: 'Azure gateway',
      sublabel: 'AI Gateway or API Management',
      items: ['JWT validation', 'Tool controls', 'Rate limits'],
      role: 'control',
    },
    {
      id: 'host',
      label: 'MCP server host',
      sublabel: 'Functions, Container Apps, App Service',
      items: ['Streamable HTTP', 'Managed identity'],
    },
    { id: 'backend', label: 'Azure backends', sublabel: 'APIs, Key Vault, data stores', role: 'data' },
    { id: 'telem', label: 'Centralized telemetry', sublabel: 'Application Insights and Log Analytics' },
  ],
  zones: [
    { label: 'Identity and governance', nodes: ['entra', 'apic'] },
    { label: 'Private execution plane', nodes: ['host', 'backend'] },
  ],
  edges: [
    { from: 'client', to: 'gateway', label: 'Streamable HTTP' },
    { from: 'entra', to: 'gateway', label: 'Validation', kind: 'control' },
    { from: 'client', to: 'entra', label: 'Token', kind: 'control', twoWay: true },
    { from: 'client', to: 'apic', label: 'Discovery' },
    { from: 'gateway', to: 'host', label: 'Authorized call' },
    { from: 'host', to: 'backend', label: 'Managed identity' },
    { from: 'gateway', to: 'telem', kind: 'telemetry' },
    { from: 'host', to: 'telem', kind: 'telemetry' },
  ],
};
