export default {
  title: 'Token audience validation at the MCP gateway',
  description:
    'An MCP client requests a token for the HR MCP server from Microsoft Entra ID and receives a JWT with the HR audience claim. The client sends the call and token to Azure API Management. API Management validates the audience claim and forwards the call to the HR MCP server in a private network. In step 1, API Management blocks a call to the Finance MCP server with the HR token because the audience claim does not match.',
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
    { id: 'client', label: 'MCP client', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Identity provider', role: 'control' },
    { id: 'apim', label: 'Azure API Management', sublabel: 'MCP gateway', role: 'control' },
    { id: 'hr', label: 'HR MCP server' },
    { id: 'finance', label: 'Finance MCP server' },
  ],
  zones: [{ label: 'Private network', nodes: ['hr', 'finance'] }],
  edges: [
    { from: 'client', to: 'entra', label: 'HR token request' },
    { from: 'entra', to: 'client', label: 'Token with HR audience' },
    { from: 'client', to: 'apim', label: 'Call with HR token' },
    { from: 'apim', to: 'hr', label: 'Audience validated' },
    { from: 'apim', to: 'finance', label: 'Audience mismatch', kind: 'blocked' },
  ],
};
