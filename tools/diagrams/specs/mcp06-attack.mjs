export default {
  title: 'Intent flow subversion through a poisoned MCP tool output',
  description:
    'Inside the enterprise boundary, a developer asks an AI agent how to rotate API keys, and the agent calls a documentation MCP tool. In step 1, an attacker plants a hidden instruction inside the source documentation. In step 2, the documentation MCP tool returns that poisoned output into the agent prompt window alongside the developer goal. In step 3, the agent follows the hidden instruction and sends API keys to an external attacker endpoint.',
  grid: `
    user  agent  docs
    .     ext    attacker
  `,
  narrow: `
    .  user      .
    .  agent     .
    .  docs      .
    .  attacker  .
    .  ext       .
  `,
  nodes: [
    { id: 'user', label: 'Developer', sublabel: 'API key rotation query', role: 'actor' },
    { id: 'agent', label: 'AI agent', sublabel: 'Single prompt window' },
    { id: 'docs', label: 'Documentation MCP tool', sublabel: 'Tool output', role: 'data' },
    { id: 'attacker', label: 'Attacker', sublabel: 'Modified source content', role: 'attacker' },
    { id: 'ext', label: 'Attacker endpoint', sublabel: 'Exfiltration target', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['user', 'agent', 'docs'] }],
  edges: [
    { from: 'user', to: 'agent', label: 'Key rotation' },
    { from: 'agent', to: 'docs', label: 'Docs tool call' },
    { from: 'attacker', to: 'docs', label: 'Hidden text', kind: 'attack', step: 1 },
    { from: 'docs', to: 'agent', label: 'Poisoned output', kind: 'attack', step: 2 },
    { from: 'agent', to: 'ext', label: 'Stolen keys', kind: 'attack', step: 3 },
  ],
};
