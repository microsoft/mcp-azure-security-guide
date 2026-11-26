export default {
  title: 'Command injection attack path through an unsanitized MCP tool',
  description:
    'Step 1: An attacker submits a crafted prompt or malicious URL to the AI agent. Step 2: The agent sends tool arguments containing shell metacharacters to the MCP server inside the server host. Step 3: The MCP server concatenates the arguments into a shell command string and passes it to the operating system shell. Step 4: The shell executes the injected command and reads sensitive host files or environment secrets.',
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
    { id: 'agent', label: 'AI Agent', sublabel: 'Builds tool call', role: 'actor' },
    { id: 'server', label: 'MCP Server', sublabel: 'Builds shell string' },
    { id: 'shell', label: 'OS Shell', sublabel: 'Runs injected command' },
    { id: 'data', label: 'Host Data', sublabel: 'Files and secrets', role: 'data' },
  ],
  zones: [{ label: 'Server Host', nodes: ['server', 'shell', 'data'] }],
  edges: [
    { from: 'attacker', to: 'agent', label: 'Crafted prompt', kind: 'attack', step: 1 },
    { from: 'agent', to: 'server', label: 'Tool arguments', kind: 'attack', step: 2 },
    { from: 'server', to: 'shell', label: 'Shell string', kind: 'attack', step: 3 },
    { from: 'shell', to: 'data', label: 'Reads host files', kind: 'attack', step: 4 },
  ],
};
