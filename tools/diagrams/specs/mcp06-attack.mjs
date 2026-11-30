export default {
  title: 'Intent flow subversion through a poisoned MCP tool output',
  description:
    'In the enterprise boundary, a developer asks an AI agent how to rotate API keys. The agent calls a documentation MCP tool, which reads a page from source documentation. In step 1, an attacker plants hidden instructions in the source documentation. In step 2, the source documentation returns the poisoned page to the documentation MCP tool. In step 3, the tool returns that poisoned output into the agent prompt window beside the developer goal. In step 4, the agent follows the hidden instructions and sends API keys to an external endpoint.',
  grid: `
    ext    .     attacker
    agent  docs  source
    user   .     .
  `,
  narrow: `
    attacker  attacker
    source    source
    docs      docs
    agent     agent
    .         user
    ext       ext
  `,
  nodes: [
    { id: 'user', label: 'Developer', sublabel: 'Authorized user', role: 'actor' },
    { id: 'agent', label: 'AI agent', sublabel: 'Single prompt window', role: 'actor' },
    { id: 'docs', label: 'Documentation MCP tool', sublabel: 'Returns tool output' },
    { id: 'source', label: 'Source documentation', sublabel: 'Internal wiki page', role: 'data' },
    { id: 'attacker', label: 'Attacker', sublabel: 'Edits source content', role: 'attacker' },
    { id: 'ext', label: 'External endpoint', sublabel: 'Exfiltration target', role: 'attacker' },
  ],
  zones: [{ label: 'Enterprise boundary', nodes: ['user', 'agent', 'docs', 'source'], kind: 'trust' }],
  edges: [
    { from: 'user', to: 'agent', label: 'Key rotation?' },
    { from: 'agent', to: 'docs', label: 'Tool call' },
    { from: 'docs', to: 'source', label: 'Read page' },
    { from: 'attacker', to: 'source', label: 'Hidden text', kind: 'attack', step: 1 },
    { from: 'source', to: 'docs', label: 'Poisoned page', kind: 'attack', step: 2 },
    { from: 'docs', to: 'agent', label: 'Poisoned output', kind: 'attack', step: 3 },
    { from: 'agent', to: 'ext', label: 'Stolen API keys', kind: 'attack', step: 4 },
  ],
};
