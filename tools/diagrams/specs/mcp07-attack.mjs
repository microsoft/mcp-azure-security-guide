export default {
  title: 'Cross-server token replay without audience validation',
  description:
    'Microsoft Entra ID issues a valid token for the HR MCP server to an HR user. In step 1, an attacker obtains that HR token through social engineering. In step 2, the attacker replays the HR token against the Finance MCP server inside the Finance trust zone, which skips audience claim validation. In step 3, the Finance MCP server accepts the token and grants unauthorized access to financial data.',
  grid: `
    entra     user      hr
    .         attacker  finance
    .         .         data
  `,
  narrow: `
    entra     hr
    user      .
    attacker  .
    finance   .
    data      .
  `,
  nodes: [
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'HR token issuer', role: 'control' },
    { id: 'user', label: 'HR user', sublabel: 'Valid HR token', role: 'actor' },
    { id: 'hr', label: 'HR MCP server', sublabel: 'Intended audience' },
    { id: 'attacker', label: 'Attacker', role: 'attacker' },
    { id: 'finance', label: 'Finance MCP server', sublabel: 'No audience check' },
    { id: 'data', label: 'Financial data', role: 'data' },
  ],
  zones: [{ label: 'Finance trust zone', nodes: ['finance', 'data'] }],
  edges: [
    { from: 'entra', to: 'user', label: 'HR access token' },
    { from: 'user', to: 'hr', label: 'Intended target' },
    { from: 'user', to: 'attacker', label: 'Social engineering', kind: 'attack' },
    { from: 'attacker', to: 'finance', label: 'HR token replay', kind: 'attack' },
    { from: 'finance', to: 'data', label: 'Unauthorized access', kind: 'attack' },
  ],
};
