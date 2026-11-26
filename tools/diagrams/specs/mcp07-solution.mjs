// Redraw of the original MCP07 solution image (mcp07) in docs/diagrams.
// Every label matches that image word for word.
export default {
  title: 'Token audience validation at the MCP gateway',
  description: '',
  grid: `
    client   entra
    apim     hr
    .        finance
  `,
  narrow: `
    entra    entra
    client   client
    apim     apim
    hr       finance
  `,
  nodes: [
    { id: 'client', label: 'Client / Agent', role: 'actor' },
    { id: 'entra', label: 'Entra ID', sublabel: 'Identity Provider', role: 'control' },
    { id: 'apim', label: 'API Management (MCP Gateway)', role: 'control' },
    { id: 'hr', label: 'MCP Server – HR' },
    { id: 'finance', label: 'MCP Server – Finance' },
  ],
  zones: [{ label: 'Private Network', nodes: ['hr', 'finance'] }],
  edges: [
    { from: 'client', to: 'entra', label: 'Request token for HR' },
    { from: 'entra', to: 'client', label: 'JWT (aud=HR)' },
    { from: 'client', to: 'apim', label: 'API call with HR token' },
    { from: 'apim', to: 'hr', label: 'aud validated' },
    { from: 'apim', to: 'finance', label: 'aud mismatch', kind: 'control' },
  ],
};
