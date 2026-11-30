export default {
  title: 'Correlated MCP telemetry, immutable storage, and SIEM detection on Azure',
  description:
    'An MCP client requests a scoped token from Microsoft Entra ID. The MCP client sends an MCP request with W3C traceparent to Azure API Management, which uses virtual network integration to forward the MCP request with traceparent to an MCP server inside an Azure Virtual Network with flow logs enabled. Microsoft Entra ID sends sign-in and audit logs, Azure API Management sends gateway logs, and Azure Network Watcher outside the virtual network sends virtual network flow logs and traffic analytics to a central Log Analytics workspace in the observability and detection group. The MCP server sends OpenTelemetry traces to Application Insights, which stores them in the Log Analytics workspace. The Log Analytics workspace exports audit data to immutable Azure Blob Storage. Microsoft Sentinel runs analytics rules on the Log Analytics workspace and sends SIEM incidents to Microsoft Defender XDR. Microsoft Defender for Cloud sends AI and agent threat alerts to Microsoft Defender XDR.',
  grid: `
    .         client    apim      .
    watcher   entra     mcp       .
    .         .         .         appins
    law       law       law       law
    worm      sentinel  defender  defender
    .         xdr       xdr       .
  `,
  narrow: `
    .  entra     entra     .
    .  client    client    .
    .  apim      apim      .
    .  mcp       mcp       .
    .  appins    appins    .
    .  law       law       .
    .  worm      sentinel  .
    .  xdr       xdr       .
    .  defender  defender  .
    .  watcher   watcher   .
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'W3C traceparent', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Scoped OAuth tokens', role: 'control' },
    {
      id: 'apim',
      label: 'Azure API Management',
      sublabel: 'Virtual network integration',
      role: 'control',
    },
    { id: 'mcp', label: 'MCP server', sublabel: 'Structured logs' },
    { id: 'watcher', label: 'Azure Network Watcher', sublabel: ['Flow logs', 'Traffic analytics'] },
    { id: 'appins', label: 'Application Insights', sublabel: 'Distributed traces' },
    { id: 'law', label: 'Log Analytics workspace', sublabel: 'Central log store' },
    { id: 'worm', label: 'Azure Blob Storage', sublabel: 'Immutable archive', role: 'data' },
    { id: 'sentinel', label: 'Microsoft Sentinel', sublabel: 'SIEM analytics' },
    { id: 'defender', label: 'Microsoft Defender for Cloud', sublabel: 'AI and agent alerts' },
    { id: 'xdr', label: 'Microsoft Defender XDR', sublabel: 'Unified incidents' },
  ],
  zones: [
    { label: 'Azure Virtual Network', nodes: ['mcp'], kind: 'vnet' },
    {
      label: 'Observability and detection',
      nodes: ['law', 'appins', 'worm', 'sentinel', 'xdr', 'defender'],
      kind: 'group',
    },
  ],
  edges: [
    { from: 'client', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'client', to: 'apim', label: 'MCP request' },
    { from: 'apim', to: 'mcp', label: 'MCP + traceparent' },
    { from: 'entra', to: 'law', label: 'Sign-in logs', kind: 'telemetry' },
    { from: 'apim', to: 'law', label: 'Gateway logs', kind: 'telemetry' },
    { from: 'mcp', to: 'appins', label: 'OpenTelemetry traces', kind: 'telemetry' },
    { from: 'appins', to: 'law', label: 'Log store', kind: 'telemetry' },
    { from: 'watcher', to: 'law', label: 'Flow logs', kind: 'telemetry' },
    { from: 'law', to: 'worm', label: 'Audit export', kind: 'telemetry' },
    { from: 'sentinel', to: 'law', label: 'Analytics rules', kind: 'control' },
    { from: 'sentinel', to: 'xdr', label: 'SIEM incidents', kind: 'telemetry' },
    { from: 'defender', to: 'xdr', label: 'Threat alerts', kind: 'telemetry' },
  ],
};
