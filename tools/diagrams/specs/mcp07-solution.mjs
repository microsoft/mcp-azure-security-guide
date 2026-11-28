export default {
  title: 'Token audience validation at the MCP gateway',
  description:
    'An MCP client requests an HR token from Microsoft Entra ID and receives a JSON Web Token with the HR audience claim. The MCP client sends the call with that HR token to Azure API Management. Azure API Management fetches signing keys from Microsoft Entra ID, validates the audience claim, and forwards the call to the HR MCP server in an Azure Virtual Network through virtual network integration. In step 1, Azure API Management blocks a call to the Finance MCP server at the gateway because the token audience claim does not match.',
  grid: `
    .        entra   .
    client   apim    hr
    .        .       finance
  `,
  narrow: `
    client   client
    entra    .
    apim     apim
    hr       finance
  `,
  nodes: [
    { id: 'client', label: 'MCP client', sublabel: 'OAuth 2.1 caller', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Server-scoped tokens', role: 'control' },
    { id: 'apim', label: 'Azure API Management', sublabel: 'Audience check', role: 'control' },
    { id: 'hr', label: 'HR MCP server', sublabel: 'aud: HR app ID' },
    { id: 'finance', label: 'Finance MCP server', sublabel: 'aud: Finance app ID' },
  ],
  zones: [{ label: 'Azure Virtual Network', nodes: ['hr', 'finance'], kind: 'vnet' }],
  edges: [
    { from: 'client', to: 'entra', label: 'HR token request', kind: 'control' },
    { from: 'entra', to: 'client', label: 'HR JWT', kind: 'control' },
    { from: 'apim', to: 'entra', label: 'Signing keys', kind: 'control' },
    { from: 'client', to: 'apim', label: 'Call with HR JWT' },
    { from: 'apim', to: 'hr', label: 'Audience match' },
    { from: 'apim', to: 'finance', label: 'Wrong audience', kind: 'blocked', step: 1, stopAt: 'from' },
  ],
};
