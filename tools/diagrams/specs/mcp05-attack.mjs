export default {
  title: 'Command injection attack path through an unsanitized MCP tool',
  description:
    'In step 1, an attacker submits a crafted prompt to an AI agent. In step 2, the agent sends tool arguments with shell metacharacters to an unsanitized MCP server inside the server host trust boundary. In step 3, the server joins those arguments into a shell string and passes it to the operating system shell. In step 4, the shell runs the injected command and reads host files and secrets.',
  grid: `
    attacker  .       .
    agent     server  shell
    .         .       data
  `,
  narrow: `
    attacker
    agent
    server
    shell
    data
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', sublabel: 'Malicious input', role: 'attacker' },
    { id: 'agent', label: 'AI agent', sublabel: 'MCP host and model', role: 'actor' },
    { id: 'server', label: 'MCP server', sublabel: 'Unsanitized tool' },
    { id: 'shell', label: 'Operating system shell', sublabel: 'Injected command' },
    { id: 'data', label: 'Host data', sublabel: 'Settings and secrets', role: 'data' },
  ],
  zones: [{ label: 'Server host', nodes: ['server', 'shell', 'data'], kind: 'trust' }],
  edges: [
    { from: 'attacker', to: 'agent', label: 'Crafted prompt', kind: 'attack', step: 1 },
    { from: 'agent', to: 'server', label: 'Tool arguments', kind: 'attack', step: 2 },
    { from: 'server', to: 'shell', label: 'Shell string', kind: 'attack', step: 3 },
    { from: 'shell', to: 'data', label: 'Read host files', kind: 'attack', step: 4 },
  ],
};
