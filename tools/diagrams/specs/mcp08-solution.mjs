export default {
  title: 'Correlated MCP telemetry, immutable storage, and SIEM detection on Azure',
  description: 'An MCP client that passes W3C traceparent in _meta obtains a token from Microsoft Entra ID and sends an MCP request through Azure API Management to an MCP server inside a private virtual network. Four telemetry sources forward to a central Azure Monitor Log Analytics and Azure Monitor Application Insights workspace in the observability and security plane. Those sources are Microsoft Entra ID sign-in and audit logs, Azure API Management gateway telemetry, OpenTelemetry traces from the MCP server, and virtual network flow logs with Traffic Analytics. The workspace exports audit logs to immutable Azure Storage. Microsoft Sentinel runs analytics rules over the workspace, and Microsoft Defender for Cloud alerts reach Microsoft Defender XDR.',
  grid: `
    entra    client   .        .
    .        apim     mcp      flow
    monitor  monitor  monitor  monitor
    worm     .        .        siem
  `,
  narrow: `
    entra    .
    client   .
    apim     .
    mcp      .
    flow     .
    monitor  .
    worm     .
    siem     .
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'W3C traceparent', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Sign-in and audit logs', role: 'control' },
    { id: 'apim', label: 'Azure API Management', sublabel: 'Gateway telemetry', role: 'control' },
    { id: 'mcp', label: 'MCP server', sublabel: 'OpenTelemetry traces' },
    { id: 'flow', label: 'Network flow logs', sublabel: 'Traffic Analytics', role: 'control' },
    { id: 'monitor', label: 'Log Analytics and Application Insights', sublabel: 'Central workspace', role: 'control' },
    { id: 'worm', label: 'Immutable Azure Storage', sublabel: 'Audit log archive', role: 'data' },
    { id: 'siem', label: 'Sentinel and Defender XDR', sublabel: 'Alerts and response', role: 'control' },
  ],
  zones: [
    { label: 'Private virtual network', nodes: ['mcp', 'flow'] },
    { label: 'Observability and security plane', nodes: ['monitor', 'worm', 'siem'] },
  ],
  edges: [
    { from: 'client', to: 'entra', label: 'Token', kind: 'control', twoWay: true },
    { from: 'client', to: 'apim', label: 'MCP request' },
    { from: 'apim', to: 'mcp', label: 'Trace' },
    { from: 'entra', to: 'monitor', kind: 'telemetry' },
    { from: 'apim', to: 'monitor', kind: 'telemetry' },
    { from: 'mcp', to: 'monitor', kind: 'telemetry' },
    { from: 'flow', to: 'monitor', kind: 'telemetry' },
    { from: 'monitor', to: 'worm', kind: 'telemetry' },
    { from: 'monitor', to: 'siem', kind: 'control' },
  ],
};
