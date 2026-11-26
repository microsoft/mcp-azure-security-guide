// Behaviour of the generated SVG files, checked on the published specs and the
// attack-flow fixture.   node --test "tools/diagrams/*.test.mjs"

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { renderAll, renderDiagram } from './build.mjs';
import fixture from './fixtures/attack-flow.mjs';
import { DiagramError } from './layout.mjs';

const BUILD = pathToFileURL(fileURLToPath(new URL('./build.mjs', import.meta.url))).href;
const files = { ...(await renderAll()), ...renderDiagram('attack-flow', fixture).files };
const svgs = Object.entries(files).filter(([file]) => file.endsWith('.svg'));

const attrs = (tag) => Object.fromEntries([...tag.matchAll(/([\w:-]+)="([^"]*)"/g)].map((m) => [m[1], m[2]]));
const tags = (svg, name) => [...svg.matchAll(new RegExp(`<${name}\\s[^>]*>`, 'g'))].map((m) => attrs(m[0]));
const hasClass = (a, cls) => (a.class ?? '').split(' ').includes(cls);
const box = (a) => ({ x0: +a.x, y0: +a.y, x1: +a.x + +a.width, y1: +a.y + +a.height });
const overlap = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const viewBox = (svg) => attrs(svg.match(/<svg\s[^>]*>/)[0]).viewBox.split(' ').map(Number);
const pathPoints = (d) => [...d.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)|A[\d.]+ [\d.]+ 0 0 [01] (-?[\d.]+) (-?[\d.]+)/g)].map((m) => (m[1] === undefined ? [+m[3], +m[4]] : [+m[1], +m[2]]));
const edgeName = (a) => `${a['data-from']} -> ${a['data-to']}`;

// Label pills (class dg-pill) and step numbers (class dg-step) of each edge.
const edgeGroups = (svg, cls) =>
  [...svg.matchAll(new RegExp(`<g class="${cls}" data-from="([^"]*)" data-to="([^"]*)">([\\s\\S]*?)</g>`, 'g'))].map((m) => ({
    edge: `${m[1]} -> ${m[2]}`,
    rect: box(tags(m[3], 'rect')[0]),
    texts: [...m[3].matchAll(/<text\s[^>]*>([^<]*)<\/text>/g)].map((t) => ({ ...attrs(t[0]), content: t[1] })),
  }));

// How far along a path a point lies, or -1 when the point is not on the path.
const distanceAlong = (points, [x, y]) => {
  let run = 0;
  for (let k = 0; k + 1 < points.length; k++) {
    const [[ax, ay], [bx, by]] = [points[k], points[k + 1]];
    const within = (v, a, b) => v >= Math.min(a, b) - 0.6 && v <= Math.max(a, b) + 0.6;
    if ((ax === bx && Math.abs(x - ax) < 0.6 && within(y, ay, by)) || (ay === by && Math.abs(y - ay) < 0.6 && within(x, ax, bx))) {
      return run + Math.abs(x - ax) + Math.abs(y - ay);
    }
    run += Math.hypot(bx - ax, by - ay);
  }
  return -1;
};
const pathLength = (points) => points.slice(1).reduce((sum, [x, y], k) => sum + Math.hypot(x - points[k][0], y - points[k][1]), 0);

test('two builds produce the same bytes, in this process and in a fresh one', async () => {
  const again = await renderAll();
  const child = spawnSync(process.execPath, ['--input-type=module', '-e', `import { renderAll } from ${JSON.stringify(BUILD)}; process.stdout.write(JSON.stringify(await renderAll()));`], { encoding: 'utf8' });
  assert.equal(child.status, 0, child.stderr);
  const fresh = JSON.parse(child.stdout);
  assert.deepEqual(Object.keys(fresh).sort(), Object.keys(again).sort());
  for (const [file, text] of Object.entries(again)) {
    assert.equal(text, files[file], `${file} changed between builds`);
    assert.equal(fresh[file], text, `${file} differs in a fresh process`);
  }
});

test('no two node boxes, edge labels, step numbers, or zone tabs overlap, and node text stays in its box', () => {
  for (const [file, svg] of svgs) {
    const shapes = [
      ...tags(svg, 'rect').filter((a) => hasClass(a, 'dg-box')).map((a) => ({ what: `node ${a['data-node']}`, ...box(a) })),
      ...edgeGroups(svg, 'dg-pill').map((g) => ({ what: `the label of ${g.edge}`, edge: g.edge, ...g.rect })),
      ...edgeGroups(svg, 'dg-step').map((g) => ({ what: `the step number of ${g.edge}`, edge: g.edge, ...g.rect })),
      ...tags(svg, 'rect').filter((a) => hasClass(a, 'dg-tab')).map((a) => ({ what: 'zone tab', ...box(a) })),
    ];
    assert.ok(shapes.length > 0);
    shapes.forEach((a, i) =>
      shapes.slice(i + 1).forEach((b) => {
        // A step number sits on its own edge's label pill.
        if (!(a.edge && a.edge === b.edge)) assert.ok(!overlap(a, b), `${file}: ${a.what} overlaps ${b.what}`);
      }),
    );
    for (const group of svg.split('<g class="dg-node').slice(1)) {
      const node = group.slice(0, group.indexOf('</g>'));
      const rect = box(tags(node, 'rect')[0]);
      for (const t of tags(node, 'text')) {
        assert.ok(+t.x > rect.x0 && +t.x < rect.x1 && +t.y > rect.y0 && +t.y < rect.y1, `${file}: text at ${t.x},${t.y} is outside its node box`);
      }
    }
  }
});

test('every edge starts on its source\'s border, ends on its target\'s border or just short of it when blocked, and never crosses a node box', () => {
  const onBorder = ([x, y], r) =>
    ((Math.abs(x - r.x0) < 0.6 || Math.abs(x - r.x1) < 0.6) && y >= r.y0 && y <= r.y1) ||
    ((Math.abs(y - r.y0) < 0.6 || Math.abs(y - r.y1) < 0.6) && x >= r.x0 && x <= r.x1);
  // Distance from a line's end to the box it heads into, or NaN when it heads elsewhere.
  const shortOf = ([x, y], [px, py], r) => {
    if (y === py) return y > r.y0 && y < r.y1 ? (x > px ? r.x0 - x : x - r.x1) : NaN;
    return x > r.x0 && x < r.x1 ? (y > py ? r.y0 - y : y - r.y1) : NaN;
  };
  for (const [file, svg] of svgs) {
    const nodes = new Map(tags(svg, 'rect').filter((a) => hasClass(a, 'dg-box')).map((a) => [a['data-node'], box(a)]));
    const edges = tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'));
    assert.ok(edges.length > 0);
    for (const e of edges) {
      const points = pathPoints(e.d);
      const name = `${file}: edge ${edgeName(e)}`;
      const target = nodes.get(e['data-to']);
      assert.ok(onBorder(points[0], nodes.get(e['data-from'])), `${name} does not start on its node's border`);
      if (hasClass(e, 'dg-edge-blocked')) {
        const gap = shortOf(points.at(-1), points.at(-2), target);
        assert.ok(gap > 2 && gap <= 8, `${name} should stop 2 to 8 units before its target, not ${gap}`);
      } else {
        assert.ok(onBorder(points.at(-1), target), `${name} does not end on its node's border`);
      }
      for (let k = 0; k + 1 < points.length; k++) {
        const [[ax, ay], [bx, by]] = [points[k], points[k + 1]];
        const seg = { x0: Math.min(ax, bx), y0: Math.min(ay, by), x1: Math.max(ax, bx), y1: Math.max(ay, by) };
        for (const [id, r] of nodes) {
          const inner = { x0: r.x0 + 1, y0: r.y0 + 1, x1: r.x1 - 1, y1: r.y1 - 1 };
          assert.ok(!(seg.x0 < inner.x1 && inner.x0 < seg.x1 + 0.01 && seg.y0 < inner.y1 && inner.y0 < seg.y1 + 0.01), `${name} crosses node ${id}`);
        }
      }
    }
  }
});

test('the narrow layout fits 360 units and its smallest text is at least 14 px when drawn 350 px wide', () => {
  const narrow = svgs.filter(([file]) => file.endsWith('.narrow.svg'));
  assert.equal(narrow.length, svgs.length - narrow.length, 'every diagram has a narrow layout');
  for (const [file, svg] of narrow) {
    const [, , width] = viewBox(svg);
    assert.ok(width <= 360, `${file} is ${width} units wide`);
    const smallest = Math.min(...tags(svg, 'text').map((t) => +t['font-size']));
    assert.ok((smallest * 350) / width >= 14, `${file}: ${smallest} px text draws at ${((smallest * 350) / width).toFixed(2)} px`);
  }
});

test('a label too long for its box fails the build with a message naming the node and label', () => {
  const withLabel = (label) => ({ ...fixture, nodes: fixture.nodes.map((n) => (n.id === 'node-c' ? { ...n, label } : n)) });
  const word = 'Unbreakablesupercalifragilisticexpialidocious';
  assert.throws(
    () => renderDiagram('too-long', withLabel(word)),
    (error) => error instanceof DiagramError && error.message.includes(`node "node-c" label "${word}"`) && /word too wide/.test(error.message),
  );
  const sentence = 'A label that keeps going and going well past the three lines a node box allows for its title';
  assert.throws(
    () => renderDiagram('too-long', withLabel(sentence)),
    (error) => error instanceof DiagramError && error.message.includes(`node "node-c" label "${sentence}"`) && /the limit is 3/.test(error.message),
  );
});

test('ids are unique in each file, differ between files, and every reference resolves', () => {
  const owner = new Map();
  for (const [file, svg] of svgs) {
    const ids = [...svg.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(ids.length > 0);
    assert.equal(new Set(ids).size, ids.length, `${file} repeats an id`);
    for (const id of ids) {
      assert.ok(!owner.has(id), `${file} and ${owner.get(id)} both use id "${id}"`);
      owner.set(id, file);
    }
    const refs = [...svg.matchAll(/url\(#([^)]+)\)/g)].map((m) => m[1]);
    refs.push(...attrs(svg.match(/<svg\s[^>]*>/)[0])['aria-labelledby'].split(' '));
    for (const ref of refs) assert.ok(ids.includes(ref), `${file} refers to missing id "${ref}"`);
  }
});

// The step each attack or blocked edge should show: its `step`, or else its
// position among the attack and blocked edges, counting from 1.
const attackSteps = (spec) =>
  spec.edges
    .filter((e) => e.kind === 'attack' || e.kind === 'blocked')
    .map((e, k) => ({ edge: `${e.from} -> ${e.to}`, step: String(e.step ?? k + 1), labelled: Boolean(e.label) }));

test('attack and blocked edges show their step numbers, and the fixture reads in step order in both layouts', () => {
  const expected = attackSteps(fixture);
  assert.ok(expected.some((s) => s.labelled) && expected.some((s) => !s.labelled), 'the fixture needs a labelled and an unlabelled attack step');
  for (const file of ['attack-flow.svg', 'attack-flow.narrow.svg']) {
    const svg = files[file];
    const [, , width] = viewBox(svg);
    const steps = edgeGroups(svg, 'dg-step');
    const pills = edgeGroups(svg, 'dg-pill');
    const lines = tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'));
    assert.deepEqual(steps.map((g) => g.edge).sort(), expected.map((s) => s.edge).sort(), `${file}: each attack step needs one step number`);
    for (const want of expected) {
      const { rect, texts } = steps.find((g) => g.edge === want.edge);
      const name = `${file}: the step number of ${want.edge}`;
      assert.deepEqual(texts.map((t) => t.content), [want.step], name);
      if (file.endsWith('.narrow.svg')) assert.ok((+texts[0]['font-size'] * 350) / width >= 14, `${name} draws under 14 px`);
      if (want.labelled) {
        const pill = pills.find((g) => g.edge === want.edge).rect;
        const inside = rect.x0 >= pill.x0 && rect.x1 <= pill.x1 && rect.y0 >= pill.y0 && rect.y1 <= pill.y1;
        assert.ok(inside && rect.x0 - pill.x0 <= 4, `${name} should sit at the start of its label pill`);
      } else {
        const points = pathPoints(lines.find((a) => edgeName(a) === want.edge).d);
        const along = distanceAlong(points, [(rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2]);
        assert.ok(along >= 0 && along < pathLength(points) / 2, `${name} should sit on its line, nearer the source`);
      }
    }
    // The fixture runs left to right, and top to bottom in the narrow layout.
    const position = (r) => (file.endsWith('.narrow.svg') ? r.y0 + r.y1 : r.x0 + r.x1);
    const order = [...steps].sort((a, b) => +a.texts[0].content - +b.texts[0].content).map((g) => position(g.rect));
    assert.deepEqual(order, [...order].sort((a, b) => a - b), `${file}: the step numbers are out of reading order`);
  }
  const renumbered = { ...fixture, edges: fixture.edges.map((e) => (`${e.from} -> ${e.to}` === expected[1].edge ? { ...e, step: 7 } : e)) };
  const shown = edgeGroups(renderDiagram('attack-flow', renumbered).files['attack-flow.svg'], 'dg-step').map((g) => [g.edge, g.texts[0].content]);
  assert.ok(shown.some(([edge, step]) => edge === expected[1].edge && step === '7'), 'an explicit step replaces the position');
  assert.deepEqual(shown.sort(), attackSteps(renumbered).map((s) => [s.edge, s.step]).sort());
  // A long unlabelled attack step: its number still sits near the source.
  const spaced = renderDiagram('spaced', {
    title: 'Spaced attack step',
    grid: 'attacker . . . . target',
    nodes: [{ id: 'attacker', label: 'Attacker', role: 'attacker' }, { id: 'target', label: 'Target' }],
    edges: [{ from: 'attacker', to: 'target', kind: 'attack' }],
  });
  for (const [file, svg] of Object.entries(spaced.files)) {
    const [{ rect }] = edgeGroups(svg, 'dg-step');
    const points = pathPoints(tags(svg, 'path').find((a) => hasClass(a, 'dg-edge')).d);
    const along = distanceAlong(points, [(rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2]);
    assert.ok(along >= 0 && along < pathLength(points) / 4, `${file}: the step number should sit near the source, not ${along} units along`);
  }
});

test('a blocked edge ends in a stop bar across the line, never in an arrowhead', () => {
  let fixtureBlocked = 0;
  for (const [file, svg] of svgs) {
    const ends = new Map(
      [...svg.matchAll(/<marker\s([^>]*)>([\s\S]*?)<\/marker>/g)].map((m) => {
        const marker = attrs(m[1]);
        const bar = tags(m[2], 'rect')[0];
        // The marker turns with the line, so a bar across the line is taller than it is wide.
        const across = bar && marker.orient === 'auto' && +bar.height >= 3 * +bar.width;
        return [marker.id, across ? 'stop bar' : /<path\s[^>]*d="M[^"]*Z"/.test(m[2]) ? 'arrowhead' : 'other'];
      }),
    );
    for (const e of tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'))) {
      const name = `${file}: edge ${edgeName(e)}`;
      const end = ends.get(e['marker-end']?.match(/^url\(#(.+)\)$/)?.[1]);
      if (hasClass(e, 'dg-edge-blocked')) {
        if (file.startsWith('attack-flow')) fixtureBlocked += 1;
        assert.equal(end, 'stop bar', `${name} should end in a stop bar`);
        assert.equal(e['marker-start'], undefined, `${name} should have no marker at its start`);
      } else {
        assert.equal(end, 'arrowhead', `${name} should end in an arrowhead`);
      }
    }
  }
  assert.equal(fixtureBlocked, 2, 'the fixture has one blocked edge in each layout');
});

test('the build rejects a step on an edge that is not an attack step, and a two-way blocked edge', () => {
  const firstEdge = (change) => ({ ...fixture, edges: fixture.edges.map((e, i) => (i === 0 ? { ...e, ...change } : e)) });
  for (const change of [{ kind: 'flow', step: 2 }, { kind: 'blocked', twoWay: true }]) {
    assert.throws(() => renderDiagram('bad', firstEdge(change)), (error) => error instanceof DiagramError && /edge 1\b/.test(error.message), JSON.stringify(change));
  }
});
