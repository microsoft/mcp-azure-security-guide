export default {
  title: 'Remote MCP server deployment architecture on Azure',
  description:
    'An MCP client, such as an IDE or AI agent, discovers approved servers in Azure API Center and requests OAuth tokens from Microsoft Entra ID. The client sends stateless Streamable HTTP requests to an MCP gateway, either Azure AI Gateway or Azure API Management. The gateway fetches signing keys from Microsoft Entra ID, enforces policies, and forwards authorized calls over virtual network integration to replicated MCP servers on Azure Functions, Azure Container Apps, or Azure App Service inside an Azure Virtual Network. Using managed identities, the MCP servers reach platform services outside the virtual network through private endpoints over Azure Private Link: Azure Key Vault for secrets and data stores and APIs for Azure PaaS services. In an observability group, the gateway sends logs to a Log Analytics workspace and the MCP servers send traces and metrics to Application Insights.',
  grid: `
    apic      entra     kv        data
    client    .         pe        pe
    .         gateway   host      host
    .         law       appins    .
  `,
  narrow: `
    client    client    .
    entra     apic      .
    gateway   gateway   .
    .         law       .
    .         appins    .
    host      host      .
    pe        .         .
    .         .         .
    kv        data      .
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'IDE or AI agent', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Scoped OAuth tokens', role: 'control' },
    { id: 'apic', label: 'Azure API Center', sublabel: 'Approved server catalog' },
    {
      id: 'gateway',
      label: 'MCP gateway',
      sublabel: 'AI Gateway or API Management',
      role: 'control',
    },
    {
      id: 'host',
      label: 'MCP servers',
      sublabel: ['Functions, Container Apps,', 'or App Service'],
      stack: true,
    },
    { id: 'pe', label: 'Private endpoints', sublabel: 'Azure Private Link' },
    { id: 'kv', label: 'Azure Key Vault', sublabel: 'Secrets', role: 'data' },
    { id: 'data', label: 'Data stores and APIs', sublabel: 'Azure PaaS services', role: 'data' },
    { id: 'law', label: 'Log Analytics workspace', sublabel: 'Audit logs' },
    { id: 'appins', label: 'Application Insights', sublabel: 'Traces and metrics' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['pe', 'host'], kind: 'vnet' },
    { label: 'Platform services', nodes: ['kv', 'data'], kind: 'group' },
    { label: 'Observability', nodes: ['law', 'appins'], kind: 'group' },
  ],
  edges: [
    { from: 'client', to: 'apic', label: 'Discovery' },
    { from: 'client', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'client', to: 'gateway', label: 'Streamable HTTP' },
    { from: 'gateway', to: 'entra', label: 'Signing keys', kind: 'control' },
    { from: 'gateway', to: 'host' },
    { from: 'host', to: 'pe', label: 'Managed identity' },
    { from: 'pe', to: 'kv' },
    { from: 'pe', to: 'data' },
    { from: 'gateway', to: 'law', kind: 'telemetry' },
    { from: 'host', to: 'appins', kind: 'telemetry' },
  ],
};
