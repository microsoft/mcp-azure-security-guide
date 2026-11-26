// Test fixture, not published: an attack flow across five nodes, left to right.
// It has an attacker, two attack steps (one labelled, one not), a blocked step
// that a control stops, and one trust zone. The control edge is listed between
// the attack steps on purpose: it does not count towards step numbers.
export default {
  title: 'Attack flow fixture',
  description: 'Placeholder attack flow used by the diagram engine tests.',
  grid: `
    .         .       .       control  .
    attacker  node-b  node-c  node-d   node-e
  `,
  nodes: [
    { id: 'attacker', label: 'Attacker', role: 'attacker' },
    { id: 'node-b', label: 'Node B', sublabel: 'Placeholder detail' },
    { id: 'node-c', label: 'Node C' },
    { id: 'node-d', label: 'Node D' },
    { id: 'node-e', label: 'Node E', role: 'data' },
    { id: 'control', label: 'Control', sublabel: 'Stops step 3', role: 'control' },
  ],
  zones: [{ label: 'Trust zone', nodes: ['node-c', 'node-d', 'node-e'] }],
  edges: [
    { from: 'attacker', to: 'node-b', label: 'Attack', kind: 'attack' },
    { from: 'control', to: 'node-d', label: 'Blocks', kind: 'control' },
    { from: 'node-b', to: 'node-c', kind: 'attack' },
    { from: 'node-c', to: 'node-d', label: 'Blocked', kind: 'blocked' },
    { from: 'node-d', to: 'node-e', label: 'Flow' },
  ],
};
