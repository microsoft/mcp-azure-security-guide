export default {
  title: 'Intent flow subversion through a poisoned MCP resource',
  description:
    'A developer asks an AI agent how to rotate API keys, and the agent reads a wiki page through an MCP resource. In Step 1, an attacker plants a hidden instruction inside the wiki page. In Step 2, the MCP resource returns the poisoned content into the agent prompt window alongside the user goal. In Step 3, the agent follows the hidden instruction and exfiltrates API keys to an attacker endpoint.',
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
    { id: 'docs', label: 'Wiki MCP resource', sublabel: 'Retrieved content', role: 'data' },
    { id: 'attacker', label: 'Attacker', sublabel: 'Edits source content', role: 'attacker' },
    { id: 'ext', label: 'Attacker endpoint', sublabel: 'Receives stolen keys', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['user', 'agent', 'docs'] }],
  edges: [
    { from: 'user', to: 'agent', label: 'Rotate keys' },
    { from: 'agent', to: 'docs', label: 'Read wiki' },
    { from: 'attacker', to: 'docs', label: 'Plants text', kind: 'attack', step: 1 },
    { from: 'docs', to: 'agent', label: 'Poisoned text', kind: 'attack', step: 2 },
    { from: 'agent', to: 'ext', label: 'Steals keys', kind: 'attack', step: 3 },
  ],
};
