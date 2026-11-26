export default {
  title: 'Cross-server token replay without audience validation',
  description:
    'Microsoft Entra ID issues a valid token for the HR MCP server. Step 1: an attacker obtains that HR token through social engineering. Step 2: the attacker replays the token against the Finance MCP server, which skips audience claim validation. Step 3: the Finance MCP server accepts the token and grants unauthorized access to financial data.',
  grid: `
    entra     hr       .
    attacker  finance  data
  `,
  narrow: `
    hr
    entra
    attacker
    finance
    data
  `,
  nodes: [
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Issues token for HR', role: 'control' },
    { id: 'hr', label: 'HR MCP server', sublabel: 'Intended audience' },
    { id: 'attacker', label: 'Attacker', role: 'attacker' },
    { id: 'finance', label: 'Finance MCP server', sublabel: 'Skips audience check' },
    { id: 'data', label: 'Financial data', role: 'data' },
  ],
  zones: [{ label: 'Finance trust zone', nodes: ['finance', 'data'] }],
  edges: [
    { from: 'entra', to: 'hr', label: 'Intended for HR' },
    { from: 'entra', to: 'attacker', label: 'Obtains HR token', kind: 'attack' },
    { from: 'attacker', to: 'finance', label: 'Replays HR token', kind: 'attack' },
    { from: 'finance', to: 'data', label: 'Unauthorized access', kind: 'attack' },
  ],
};
