export default {
  title: 'Intent flow subversion through a poisoned MCP tool output',
  description:
    'A developer asks an AI agent how to rotate API keys, and the agent calls a documentation MCP tool. In step 1, an attacker plants a hidden instruction inside the documentation page. In step 2, the documentation MCP tool returns the poisoned tool output into the agent prompt window alongside the user goal. In step 3, the agent follows the hidden instruction and exfiltrates API keys to an attacker endpoint.',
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
    { id: 'user', label: 'Developer', sublabel: 'Asks to rotate API keys', role: 'actor' },
    { id: 'agent', label: 'AI agent', sublabel: 'Single prompt window' },
    { id: 'docs', label: 'Documentation MCP tool', sublabel: 'Tool output', role: 'data' },
    { id: 'attacker', label: 'Attacker', sublabel: 'Edits source content', role: 'attacker' },
    { id: 'ext', label: 'Attacker endpoint', sublabel: 'Receives stolen keys', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['user', 'agent', 'docs'] }],
  edges: [
    { from: 'user', to: 'agent', label: 'Rotate keys' },
    { from: 'agent', to: 'docs', label: 'Call docs tool' },
    { from: 'attacker', to: 'docs', label: 'Plants text', kind: 'attack', step: 1 },
    { from: 'docs', to: 'agent', label: 'Poisoned output', kind: 'attack', step: 2 },
    { from: 'agent', to: 'ext', label: 'Steals keys', kind: 'attack', step: 3 },
  ],
};
