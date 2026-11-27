export default {
  title: 'Command injection attack path through an unsanitized MCP tool',
  description:
    'In step 1, an attacker submits a crafted prompt to an AI agent. In step 2, the agent sends tool arguments containing shell metacharacters to an MCP server inside the server host. In step 3, the MCP server concatenates those arguments into a shell command string and passes it to the operating system shell. In step 4, the shell runs the injected command and reads sensitive host files and environment secrets.',
  grid: `
    attacker  server  shell
    agent     .       data
  `,
  narrow: `
    attacker
    agent
    server
    shell
    data
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Crafted input', role: 'attacker' },
    { id: 'agent', label: 'AI agent', sublabel: 'Tool call builder', role: 'actor' },
    { id: 'server', label: 'MCP server', sublabel: 'Shell string builder' },
    { id: 'shell', label: 'Operating system shell', sublabel: 'Injected command' },
    { id: 'data', label: 'Host data', sublabel: 'Files and secrets', role: 'data' },
  ],
  zones: [{ label: 'Server host', nodes: ['server', 'shell', 'data'] }],
  edges: [
    { from: 'attacker', to: 'agent', label: 'Crafted prompt', kind: 'attack', step: 1 },
    { from: 'agent', to: 'server', label: 'Tool arguments', kind: 'attack', step: 2 },
    { from: 'server', to: 'shell', label: 'Shell string', kind: 'attack', step: 3 },
    { from: 'shell', to: 'data', label: 'Host file read', kind: 'attack', step: 4 },
  ],
};
