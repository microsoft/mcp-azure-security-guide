// Remote MCP server deployment architecture on Microsoft Azure.
export default {
  title: 'Remote MCP server deployment architecture on Azure',
  description:
    'Remote Model Context Protocol (MCP) deployment on Microsoft Azure. An MCP client authenticates with Microsoft Entra ID to obtain an OAuth access token and sends stateless Streamable HTTP requests to an Azure gateway such as Azure AI Gateway or Azure API Management. The gateway validates tokens against Microsoft Entra ID, enforces rate limits and tool controls, and fronts endpoints cataloged in Azure API Center. Authorized requests route into the private execution plane, where an MCP server hosted on Azure Functions, Azure Container Apps, or Azure App Service uses managed identities to call downstream APIs, Azure Key Vault, and data stores. Both the gateway and the compute host send audit logs and metrics to Application Insights and Log Analytics.',
  grid: `
    entra    .        apic     .
    client   gateway  host     backend
    telem    telem    telem    telem
  `,
  narrow: `
    .        client   client
    .        entra    apic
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
      items: ['JWT checks', 'Tool controls', 'Rate limits'],
      role: 'control',
    },
    {
      id: 'host',
      label: 'Compute host',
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
    { from: 'client', to: 'entra', label: 'Token', kind: 'control', twoWay: true },
    { from: 'client', to: 'gateway', label: 'Streamable HTTP' },
    { from: 'entra', to: 'gateway', label: 'Validate', kind: 'control' },
    { from: 'apic', to: 'gateway', label: 'Catalog', kind: 'control' },
    { from: 'gateway', to: 'host', label: 'Authorized call' },
    { from: 'host', to: 'backend', label: 'Managed identity' },
    { from: 'gateway', to: 'telem', kind: 'telemetry' },
    { from: 'host', to: 'telem', kind: 'telemetry' },
  ],
};
