export default {
  title: 'Cross-server token replay without audience validation',
  description:
    'An HR user requests an HR token from Microsoft Entra ID and receives a valid HR access token intended for the HR MCP server in the HR trust zone. In step 1, an attacker targets the HR user with social engineering. In step 2, the HR user hands over the HR token to the attacker. In step 3, the attacker replays the HR token against the Finance MCP server in the Finance trust zone. In step 4, the Finance MCP server skips audience claim validation and grants unauthorized read access to financial data.',
  grid: `
    entra     user      hr
    .         attacker  finance
    .         .         data
  `,
  narrow: `
    entra     hr
    user      user
    attacker  attacker
    finance   finance
    data      data
  `,
  nodes: [
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'HR token issuer', role: 'control' },
    { id: 'user', label: 'HR user', sublabel: 'HR employee', role: 'actor' },
    { id: 'hr', label: 'HR MCP server', sublabel: 'Intended audience' },
    { id: 'attacker', label: 'Attacker', sublabel: 'Token thief', role: 'attacker' },
    { id: 'finance', label: 'Finance MCP server', sublabel: 'No audience check' },
    { id: 'data', label: 'Financial data', sublabel: 'Accounting records', role: 'data' },
  ],
  zones: [
    { label: 'HR trust zone', nodes: ['hr'], kind: 'trust' },
    { label: 'Finance trust zone', nodes: ['finance', 'data'], kind: 'trust' },
  ],
  edges: [
    { from: 'user', to: 'entra', label: 'Token request', kind: 'control' },
    { from: 'entra', to: 'user', label: 'HR token', kind: 'control' },
    { from: 'user', to: 'hr', label: 'Intended call' },
    { from: 'attacker', to: 'user', label: 'Social engineering', kind: 'attack', step: 1 },
    { from: 'user', to: 'attacker', label: 'HR token stolen', kind: 'attack', step: 2 },
    { from: 'attacker', to: 'finance', label: 'Replay HR token', kind: 'attack', step: 3 },
    { from: 'finance', to: 'data', label: 'Unauthorized read', kind: 'attack', step: 4 },
  ],
};
