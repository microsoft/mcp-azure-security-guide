import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readdirSync } from 'node:fs';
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
const dataBox = (a) => {
  const [x0, y0, x1, y1] = a['data-b'].split(',').map(Number);
  return { x0, y0, x1, y1 };
};
const overlap = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const viewBox = (svg) => attrs(svg.match(/<svg\s[^>]*>/)[0]).viewBox.split(' ').map(Number);
const pathPoints = (d) => [...d.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)|A[\d.]+ [\d.]+ 0 0 [01] (-?[\d.]+) (-?[\d.]+)/g)].map((m) => (m[1] === undefined ? [+m[3], +m[4]] : [+m[1], +m[2]]));
const edgeName = (a) => `${a['data-from']} -> ${a['data-to']}`;

const edgeGroups = (svg, cls) =>
  [...svg.matchAll(new RegExp(`<g class="${cls}[^"]*"([^>]*)>([\\s\\S]*?)</g>`, 'g'))].map((m) => {
    const a = attrs(m[1]);
    const rect = a['data-b'] ? dataBox(a) : box(tags(m[2], 'rect')[0]);
    return {
      edge: `${a['data-from']} -> ${a['data-to']}`,
      rect,
      texts: [...m[2].matchAll(/<text\s[^>]*>([^<]*)<\/text>/g)].map((t) => ({ ...attrs(t[0]), content: t[1] })),
    };
  });

const zoneLabels = (svg) =>
  [...svg.matchAll(/<g class="dg-zone-label[^"]*"([^>]*)>/g)].map((m) => dataBox(attrs(m[1])));

const nodeRects = (svg) => {
  const map = new Map();
  for (const m of svg.matchAll(/<g class="dg-node([^"]*)">([\s\S]*?)<\/g>/g)) {
    const stacked = m[1].includes('dg-stacked');
    const b = tags(m[2], 'rect').find((a) => hasClass(a, 'dg-box'));
    const cyl = !b && tags(m[2], 'path').find((a) => hasClass(a, 'dg-cyl'));
    const id = b ? b['data-node'] : cyl['data-node'];
    const r = b ? box(b) : (() => {
      const [x0, y0, x1, y1] = cyl['data-box'].split(',').map(Number);
      return { x0, y0, x1, y1 };
    })();
    map.set(id, {
      box: r,
      outer: stacked ? { x0: r.x0, y0: r.y0, x1: r.x1 + 6, y1: r.y1 + 6 } : r,
      body: m[2],
    });
  }
  return map;
};

const narrowMinFont = (svg) => {
  const style = svg.match(/<style>([\s\S]*?)<\/style>/)[1];
  const sizes = [...style.matchAll(/\.dg-narrow[^}]*font-size:([\d.]+)px/g)].map((m) => +m[1]);
  return Math.min(...sizes);
};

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

test('no two node boxes, edge labels, step numbers, or zone labels overlap, and node text stays in its box', () => {
  for (const [file, svg] of svgs) {
    const nodes = nodeRects(svg);
    const shapes = [
      ...[...nodes].map(([id, n]) => ({ what: `node ${id}`, ...n.outer })),
      ...edgeGroups(svg, 'dg-edge-label').map((g) => ({ what: `the label of ${g.edge}`, edge: g.edge, ...g.rect })),
      ...edgeGroups(svg, 'dg-step').map((g) => ({ what: `the step number of ${g.edge}`, edge: g.edge, ...g.rect })),
      ...zoneLabels(svg).map((r) => ({ what: 'zone label', ...r })),
    ];
    assert.ok(shapes.length > 0);
    shapes.forEach((a, i) =>
      shapes.slice(i + 1).forEach((b) => {
        if (!(a.edge && a.edge === b.edge)) assert.ok(!overlap(a, b), `${file}: ${a.what} overlaps ${b.what}`);
      }),
    );
    for (const [, n] of nodes) {
      for (const t of tags(n.body, 'text')) {
        assert.ok(+t.x > n.box.x0 && +t.x < n.box.x1 && +t.y > n.box.y0 && +t.y < n.box.y1, `${file}: text at ${t.x},${t.y} is outside its node box`);
      }
    }
  }
});

test('every edge starts on its source\'s border (or 3 units out for stopAt=from), ends on its target\'s border or just short of it when blocked, and never crosses a node box', () => {
  const onBorder = ([x, y], r) =>
    ((Math.abs(x - r.x0) < 0.6 || Math.abs(x - r.x1) < 0.6) && y >= r.y0 && y <= r.y1) ||
    ((Math.abs(y - r.y0) < 0.6 || Math.abs(y - r.y1) < 0.6) && x >= r.x0 && x <= r.x1);
  const shortOf = ([x, y], [px, py], r) => {
    if (y === py) return y > r.y0 && y < r.y1 ? (x > px ? r.x0 - x : x - r.x1) : NaN;
    return x > r.x0 && x < r.x1 ? (y > py ? r.y0 - y : y - r.y1) : NaN;
  };
  for (const [file, svg] of svgs) {
    const nodes = nodeRects(svg);
    const edges = tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'));
    assert.ok(edges.length > 0);
    for (const e of edges) {
      const points = pathPoints(e.d);
      const name = `${file}: edge ${edgeName(e)}`;
      const source = nodes.get(e['data-from']).outer;
      const target = nodes.get(e['data-to']).outer;
      if (e['data-stop-at'] === 'from') {
        const gap = shortOf(points[0], points[1], source);
        assert.ok(gap >= 2 && gap <= 5, `${name} should start 2 to 5 units past its source control, not ${gap}`);
      } else {
        assert.ok(onBorder(points[0], source), `${name} does not start on its node's border`);
      }
      if (hasClass(e, 'dg-edge-blocked')) {
        const gap = shortOf(points.at(-1), points.at(-2), target);
        assert.ok(gap > 2 && gap <= 8, `${name} should stop 2 to 8 units before its target, not ${gap}`);
      } else {
        assert.ok(onBorder(points.at(-1), target), `${name} does not end on its node's border`);
      }
      for (let k = 0; k + 1 < points.length; k++) {
        const [[ax, ay], [bx, by]] = [points[k], points[k + 1]];
        const seg = { x0: Math.min(ax, bx), y0: Math.min(ay, by), x1: Math.max(ax, bx), y1: Math.max(ay, by) };
        for (const [id, n] of nodes) {
          const r = n.outer;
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
    const smallest = narrowMinFont(svg);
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
    const labels = edgeGroups(svg, 'dg-edge-label');
    const lines = tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'));
    assert.deepEqual(steps.map((g) => g.edge).sort(), expected.map((s) => s.edge).sort(), `${file}: each attack step needs one step number`);
    for (const want of expected) {
      const { rect, texts } = steps.find((g) => g.edge === want.edge);
      const name = `${file}: the step number of ${want.edge}`;
      assert.deepEqual(texts.map((t) => t.content), [want.step], name);
      if (file.endsWith('.narrow.svg')) assert.ok((narrowMinFont(svg) * 350) / width >= 14, `${name} draws under 14 px`);
      if (want.labelled) {
        const lbl = labels.find((g) => g.edge === want.edge).rect;
        const inside = rect.x0 >= lbl.x0 - 1 && rect.x1 <= lbl.x1 + 1 && rect.y0 >= lbl.y0 - 1 && rect.y1 <= lbl.y1 + 1;
        assert.ok(inside, `${name} should sit beside its edge label`);
      } else {
        const points = pathPoints(lines.find((a) => edgeName(a) === want.edge).d);
        const along = distanceAlong(points, [(rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2]);
        assert.ok(along >= 0 && along < pathLength(points) / 2, `${name} should sit on its line, nearer the source`);
      }
    }
    const position = (r) => (file.endsWith('.narrow.svg') ? r.y0 + r.y1 : r.x0 + r.x1);
    const order = [...steps].sort((a, b) => +a.texts[0].content - +b.texts[0].content).map((g) => position(g.rect));
    assert.deepEqual(order, [...order].sort((a, b) => a - b), `${file}: the step numbers are out of reading order`);
  }
  const renumbered = { ...fixture, edges: fixture.edges.map((e) => (`${e.from} -> ${e.to}` === expected[1].edge ? { ...e, step: 7 } : e)) };
  const shown = edgeGroups(renderDiagram('attack-flow', renumbered).files['attack-flow.svg'], 'dg-step').map((g) => [g.edge, g.texts[0].content]);
  assert.ok(shown.some(([edge, step]) => edge === expected[1].edge && step === '7'), 'an explicit step replaces the position');
  assert.deepEqual(shown.sort(), attackSteps(renumbered).map((s) => [s.edge, s.step]).sort());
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

test('a blocked edge carries a stop bar at its enforcing control and never ends in an arrowhead', () => {
  let fixtureBlocked = 0;
  for (const [file, svg] of svgs) {
    const markers = new Map(
      [...svg.matchAll(/<marker\s([^>]*)>([\s\S]*?)<\/marker>/g)].map((m) => {
        const marker = attrs(m[1]);
        const bar = tags(m[2], 'rect')[0];
        const across = bar && marker.orient === 'auto' && +bar.height >= 3 * +bar.width;
        const kind = across ? 'stop bar' : /<path\s[^>]*d="M[^"]*Z"/.test(m[2]) ? 'arrowhead' : /<circle\s/.test(m[2]) ? 'dot' : 'other';
        return [marker.id, kind];
      }),
    );
    for (const e of tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'))) {
      const name = `${file}: edge ${edgeName(e)}`;
      const start = markers.get(e['marker-start']?.match(/^url\(#(.+)\)$/)?.[1]);
      const end = markers.get(e['marker-end']?.match(/^url\(#(.+)\)$/)?.[1]);
      if (hasClass(e, 'dg-edge-blocked')) {
        if (file.startsWith('attack-flow')) fixtureBlocked += 1;
        if (e['data-stop-at'] === 'from') {
          assert.equal(start, 'stop bar', `${name} should carry its stop bar at the enforcing source control`);
          assert.equal(end, undefined, `${name} should have no arrowhead at its blocked target`);
        } else {
          assert.equal(end, 'stop bar', `${name} should end in a stop bar`);
          assert.equal(start, 'dot', `${name} should start with an endpoint dot`);
        }
      } else {
        assert.equal(end, 'arrowhead', `${name} should end in an arrowhead`);
        assert.equal(start, 'dot', `${name} should start with an endpoint dot`);
      }
    }
  }
  assert.equal(fixtureBlocked, 2, 'the fixture has one blocked edge in each layout');
});

test('the build rejects twoWay edges, invalid steps, invalid zone kinds, and stopAt on non-blocked edges', () => {
  const firstEdge = (change) => ({ ...fixture, edges: fixture.edges.map((e, i) => (i === 0 ? { ...e, ...change } : e)) });
  assert.throws(
    () => renderDiagram('bad', firstEdge({ kind: 'flow', twoWay: true })),
    (error) => error instanceof DiagramError && /twoWay/.test(error.message),
  );
  for (const change of [{ kind: 'flow', step: 2 }, { kind: 'flow', stopAt: 'from' }, { kind: 'attack', step: false }]) {
    assert.throws(() => renderDiagram('bad', firstEdge(change)), (error) => error instanceof DiagramError && /edge 1\b/.test(error.message), JSON.stringify(change));
  }
  assert.throws(
    () => renderDiagram('bad', { ...fixture, zones: [{ label: 'Bad', nodes: ['node-c'], kind: 'bogus' }] }),
    (error) => error instanceof DiagramError && /kind "bogus"/.test(error.message),
  );
});

test('every diagram includes a compact footer legend listing only used semantics and stays within 20 KB', () => {
  for (const [file, svg] of svgs) {
    assert.ok(svg.includes('<g class="dg-legend">'), `${file} is missing its footer legend`);
    assert.ok(Buffer.byteLength(svg, 'utf8') <= 20000, `${file} is ${Buffer.byteLength(svg, 'utf8')} bytes (> 20000)`);
  }
});

test('no label carries an on-line halo class, every container label sits bottom-right, different edge labels stay >= 16 units apart, and no foreign line or container border passes within 12 units of an edge label', () => {
  const grow = (r, by) => ({ x0: r.x0 - by, y0: r.y0 - by, x1: r.x1 + by, y1: r.y1 + by });
  const segHits = (r, ax, ay, bx, by) => {
    const vertical = Math.abs(ax - bx) < 0.6;
    if (vertical) return r.x0 < ax && ax < r.x1 && Math.min(ay, by) < r.y1 && Math.max(ay, by) > r.y0;
    return r.y0 < ay && ay < r.y1 && Math.min(ax, bx) < r.x1 && Math.max(ax, bx) > r.x0;
  };
  const PILOTS = new Set([
    'reference-architecture.svg', 'reference-architecture.narrow.svg',
    'mcp03-attack.svg', 'mcp03-attack.narrow.svg',
    'mcp03-solution.svg', 'mcp03-solution.narrow.svg',
  ]);
  for (const [file, svg] of svgs) {
    assert.ok(!svg.includes('dg-elabel-halo'), `${file}: contains an on-line halo class`);
    const [, , W, H] = viewBox(svg);
    const zoneRects = [];
    for (const m of svg.matchAll(/<g class="dg-zone-label[^"]*"([^>]*)>([\s\S]*?)<\/g>/g)) {
      const a = attrs(m[0]);
      const lb = dataBox(a);
      const [zx0, zy0, zx1, zy1] = a['data-z'].split(',').map(Number);
      const kind = a.class.match(/dg-zlabel-(\w+)/)?.[1];
      zoneRects.push({ x0: zx0, y0: zy0, x1: zx1, y1: zy1, kind });
      const textCount = [...m[2].matchAll(/<text\s/g)].length;
      if (PILOTS.has(file)) {
        assert.equal(textCount, 1, `${file}: pilot container label wrapped to ${textCount} lines`);
      } else {
        assert.ok(textCount <= 2, `${file}: container label wrapped to ${textCount} lines`);
      }
      assert.ok(Math.abs(lb.x1 - (zx1 - 8)) <= 0.6 && Math.abs(lb.y1 - (zy1 - 8)) <= 0.6, `${file}: container label is not bottom-right (8px inset)`);
      assert.ok(lb.x0 >= zx0 + 7 && lb.y0 >= zy0 + 7, `${file}: container label overflows its box`);
      // Every container stays >= 8 units from each canvas edge.
      assert.ok(zx0 >= 8 && zy0 >= 8 && W - zx1 >= 8 && H - zy1 >= 8, `${file}: container (${zx0},${zy0},${zx1},${zy1}) is within 8 units of canvas (${W}x${H})`);
    }
    for (const z of zoneRects) {
      if (z.kind !== 'subnet') continue;
      const parent = zoneRects.find((p) => p.kind === 'vnet');
      if (parent) {
        assert.ok(
          z.x0 - parent.x0 >= 8 && z.y0 - parent.y0 >= 8 && parent.x1 - z.x1 >= 8 && parent.y1 - z.y1 >= 8,
          `${file}: subnet is closer than 8 units to its parent VNet border`,
        );
      }
    }
    const labels = edgeGroups(svg, 'dg-edge-label');
    labels.forEach((a, i) =>
      labels.slice(i + 1).forEach((b) => {
        assert.ok(!overlap(grow(a.rect, 15.5), b.rect), `${file}: label of ${a.edge} is closer than 16 units to label of ${b.edge}`);
      }),
    );
    const edges = tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge')).map((e) => ({ edge: edgeName(e), pts: pathPoints(e.d) }));
    for (const lbl of labels) {
      const clearance = grow(lbl.rect, 11.5);
      for (const e of edges) {
        if (e.edge === lbl.edge) continue;
        for (let k = 0; k + 1 < e.pts.length; k++) {
          const [[ax, ay], [bx, by]] = [e.pts[k], e.pts[k + 1]];
          assert.ok(!segHits(clearance, ax, ay, bx, by), `${file}: foreign line ${e.edge} passes within 12 units of label of ${lbl.edge}`);
        }
      }
      for (const z of zoneRects) {
        const borders = [
          [z.x0, z.y0, z.x1, z.y0],
          [z.x0, z.y1, z.x1, z.y1],
          [z.x0, z.y0, z.x0, z.y1],
          [z.x1, z.y0, z.x1, z.y1],
        ];
        for (const [ax, ay, bx, by] of borders) {
          assert.ok(!segHits(clearance, ax, ay, bx, by), `${file}: container border passes within 12 units of label of ${lbl.edge}`);
        }
      }
    }
  }
});

test('all 44 SVGs have rounded corners, <= 2 bends, arcs >= 6, inner segments >= 16, no border hugs, and no crossings', () => {
  const pathCmds = (d) =>
    [...d.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)|A([\d.]+) ([\d.]+) 0 0 [01] (-?[\d.]+) (-?[\d.]+)/g)].map((m) =>
      m[1] !== undefined ? { x: +m[1], y: +m[2] } : { x: +m[5], y: +m[6], r: +m[3] },
    );
  const hasSharpCorner = (d) => {
    const tokens = [...d.matchAll(/([MLA])([^MLA]+)/g)].map((t) => ({ cmd: t[1], nums: t[2].trim().split(/\s+/).map(Number) }));
    let prev = null;
    let cur = null;
    for (const t of tokens) {
      if (t.cmd === 'M') {
        cur = [t.nums[0], t.nums[1]];
        prev = null;
      } else if (t.cmd === 'A') {
        cur = [t.nums[5], t.nums[6]];
        prev = null;
      } else if (t.cmd === 'L') {
        const next = [t.nums[0], t.nums[1]];
        if (prev && cur) {
          const dx1 = Math.sign(cur[0] - prev[0]);
          const dy1 = Math.sign(cur[1] - prev[1]);
          const dx2 = Math.sign(next[0] - cur[0]);
          const dy2 = Math.sign(next[1] - cur[1]);
          if ((dx1 !== 0 || dy1 !== 0) && (dx2 !== 0 || dy2 !== 0) && (dx1 !== dx2 || dy1 !== dy2)) return true;
        }
        prev = cur;
        cur = next;
      }
    }
    return false;
  };
  for (const [file, svg] of svgs) {
    const edges = tags(svg, 'path').filter((a) => hasClass(a, 'dg-edge'));
    const nodes = nodeRects(svg);
    const zoneRects = [...svg.matchAll(/<g class="dg-zone-label[^"]*"[^>]*>/g)].map((m) => {
      const [x0, y0, x1, y1] = attrs(m[0])['data-z'].split(',').map(Number);
      return { x0, y0, x1, y1 };
    });
    const segsByEdge = [];
    for (const e of edges) {
      const name = `${file}: ${edgeName(e)}`;
      assert.ok(!hasSharpCorner(e.d), `${name} has an unrounded corner`);
      const cmds = pathCmds(e.d);
      const arcs = cmds.filter((c) => c.r !== undefined);
      assert.ok(arcs.length <= 2, `${name} has ${arcs.length} bends (limit 2)`);
      if (!file.endsWith('.narrow.svg')) {
        const a = nodes.get(e['data-from']).box;
        const b = nodes.get(e['data-to']).box;
        const sharesLane = (a.x0 < b.x1 && b.x0 < a.x1) || (a.y0 < b.y1 && b.y0 < a.y1);
        if (sharesLane) assert.ok(arcs.length < 2, `${name} has a 2-bend loop between tiles in the same row or column`);
      }
      for (const a of arcs) assert.ok(a.r >= 6, `${name} has arc radius ${a.r} (< 6)`);
      let prevArc = -1;
      for (let i = 0; i < cmds.length; i++) {
        if (cmds[i].r !== undefined) {
          if (prevArc >= 0 && i - 1 > prevArc) {
            const len = Math.hypot(cmds[i - 1].x - cmds[prevArc].x, cmds[i - 1].y - cmds[prevArc].y);
            assert.ok(len >= 16, `${name} has inner straight segment ${len.toFixed(1)} (< 16)`);
          }
          prevArc = i;
        }
      }
      const pts = pathPoints(e.d);
      const segs = [];
      for (let k = 0; k + 1 < pts.length; k++) {
        const [[ax, ay], [bx, by]] = [pts[k], pts[k + 1]];
        const vertical = Math.abs(ax - bx) < 0.6;
        const at = vertical ? ax : ay;
        const lo = vertical ? Math.min(ay, by) : Math.min(ax, bx);
        const hi = vertical ? Math.max(ay, by) : Math.max(ax, bx);
        segs.push({ vertical, at, lo, hi });
        for (const z of zoneRects) {
          const overlapAlong = vertical ? Math.min(hi, z.y1) - Math.max(lo, z.y0) : Math.min(hi, z.x1) - Math.max(lo, z.x0);
          if (overlapAlong > 24) {
            const dist = vertical ? Math.min(Math.abs(at - z.x0), Math.abs(at - z.x1)) : Math.min(Math.abs(at - z.y0), Math.abs(at - z.y1));
            assert.ok(dist >= 12, `${name} runs ${overlapAlong.toFixed(0)} units at ${dist.toFixed(1)} units from a container border`);
          }
        }
      }
      segsByEdge.push({ edge: edgeName(e), segs });
    }
    let crossings = 0;
    for (let i = 0; i < segsByEdge.length; i++) {
      for (let j = i + 1; j < segsByEdge.length; j++) {
        for (const a of segsByEdge[i].segs) {
          for (const b of segsByEdge[j].segs) {
            if (a.vertical !== b.vertical) {
              const v = a.vertical ? a : b;
              const h = a.vertical ? b : a;
              if (v.at > h.lo + 1 && v.at < h.hi - 1 && h.at > v.lo + 1 && h.at < v.hi - 1) crossings += 1;
            }
          }
        }
      }
    }
    assert.equal(crossings, 0, `${file} has ${crossings} edge crossings`);
  }
  // The 52.5rem (840px) breakpoint holds 13.5-unit text at 11.4px only up to floor(840 * 13.5 / 11.4) = 994 units.
  // Reject 878..899 (between the 46.3rem and 52.5rem rules) and >= 995 (above the 52.5rem text floor).
  const MAX_WIDE_WIDTH = Math.floor((840 * 13.5) / 11.4);
  const wideWidthAllowed = (w) => !(w >= 878 && w <= 899) && w <= MAX_WIDE_WIDTH;
  assert.equal(MAX_WIDE_WIDTH, 994);
  assert.equal(wideWidthAllowed(877), true);
  assert.equal(wideWidthAllowed(878), false);
  assert.equal(wideWidthAllowed(899), false);
  assert.equal(wideWidthAllowed(900), true);
  assert.equal(wideWidthAllowed(994), true);
  assert.equal(wideWidthAllowed(995), false);
  assert.equal(wideWidthAllowed(1300), false);
  assert.equal(wideWidthAllowed(viewBox(files['attack-flow.svg'])[2]), false);
  for (const [file, svg] of svgs) {
    if (file.endsWith('.narrow.svg') || file === 'attack-flow.svg') continue;
    const [, , w] = viewBox(svg);
    assert.ok(wideWidthAllowed(w), `${file}: wide width ${w} is outside the covered breakpoints (rejects 878..899 and >= ${MAX_WIDE_WIDTH + 1})`);
  }
  // Bus taps enter Azure Key Vault, Azure Cosmos DB, and Azure Managed Redis within +/- 2 units of vertical center.
  const raSvg = files['reference-architecture.svg'];
  const raNodes = nodeRects(raSvg);
  for (const id of ['kv', 'cosmos', 'redis']) {
    const r = raNodes.get(id).box;
    const cy = (r.y0 + r.y1) / 2;
    const edge = tags(raSvg, 'path').find((a) => hasClass(a, 'dg-edge') && a['data-from'] === 'pe' && a['data-to'] === id);
    const end = pathPoints(edge.d).at(-1);
    assert.ok(Math.abs(end[1] - cy) <= 2, `reference-architecture.svg: pe -> ${id} enters at y=${end[1]}, target center=${cy}`);
  }
  // mcp01-solution narrow pe -> kv must stay straight (no detour around container label).
  const m01Edge = tags(files['mcp01-solution.narrow.svg'], 'path').find((a) => hasClass(a, 'dg-edge') && a['data-from'] === 'pe' && a['data-to'] === 'kv');
  assert.equal(pathCmds(m01Edge.d).filter((c) => c.r !== undefined).length, 0, 'mcp01-solution.narrow.svg: pe -> kv should be straight');
  // Base .dg-edge stroke-width stays identical across wide and narrow (narrow uses .dg-narrow .dg-edge).
  for (const [file, svg] of svgs) {
    assert.ok(svg.includes('.dg-edge{fill:none;stroke-width:1.4;'), `${file}: conflicting base .dg-edge stroke-width`);
  }
});

test('mcp03-attack narrow step badges read in order 1 < 2 < {3, 4} < 5 by y', () => {
  const steps = edgeGroups(files['mcp03-attack.narrow.svg'], 'dg-step');
  const yOf = Object.fromEntries(steps.map((g) => [+g.texts[0].content, (g.rect.y0 + g.rect.y1) / 2]));
  assert.ok(yOf[1] < yOf[2], `expected step 1 (${yOf[1]}) < step 2 (${yOf[2]})`);
  assert.ok(yOf[2] < Math.min(yOf[3], yOf[4]), `expected step 2 (${yOf[2]}) < min(3:${yOf[3]}, 4:${yOf[4]})`);
  assert.ok(Math.max(yOf[3], yOf[4]) < yOf[5], `expected max(3:${yOf[3]}, 4:${yOf[4]}) < step 5 (${yOf[5]})`);
});

test('a routing failure names the edge that failed, not an earlier unrouted edge', () => {
  const blocked = {
    title: 'Unroutable edge test',
    description: 'An edge blocked by a single row of adjacent tiles fails with its own edge name.',
    grid: 'x . . . . . . . . y a b c',
    nodes: ['x', 'y', 'a', 'b', 'c'].map((id) => ({ id, label: id })),
    edges: [
      { from: 'x', to: 'y' },
      { from: 'a', to: 'c' },
    ],
  };
  assert.throws(
    () => renderDiagram('blocked', blocked),
    (error) => error instanceof DiagramError && error.message.includes('"a" -> "c"'),
  );
});

test('no spec string, manifest entry, or SVG text uses a banned informal abbreviation', async () => {
  const banned = /\b(APIM|VNet|VNET|ACA|OTel|NSG|AAD)\b|&|\b(auth|repos?|config|docs|rep)\b/i;
  const hits = [];
  const specsDir = new URL('./specs/', import.meta.url);
  for (const file of readdirSync(specsDir).filter((f) => f.endsWith('.mjs')).sort()) {
    const spec = (await import(new URL(file, specsDir).href)).default;
    const texts = [
      spec.title,
      spec.description,
      ...spec.nodes.flatMap((n) => [n.label, ...[].concat(n.sublabel ?? []), ...[].concat(n.items ?? [])]),
      ...(spec.edges ?? []).map((e) => e.label),
      ...(spec.zones ?? []).map((z) => z.label),
    ].filter(Boolean);
    for (const text of texts) {
      const m = String(text).match(banned);
      if (m) hits.push(`spec ${file}: "${m[0]}" in "${text}"`);
    }
  }
  for (const [file, svg] of svgs) {
    const body = svg.replace(/<style>[\s\S]*?<\/style>/g, '');
    for (const m of body.matchAll(/<(text|title|desc)[^>]*>([^<]*)<\/\1>/g)) {
      const text = m[2].replace(/&amp;/g, '&').replace(/&lt;|&gt;|&quot;|&#39;/g, '');
      const hit = text.match(banned);
      if (hit) hits.push(`svg ${file}: "${hit[0]}" in "${text.slice(0, 60)}"`);
    }
  }
  const manifest = JSON.parse(files['manifest.json']);
  for (const [name, entry] of Object.entries(manifest)) {
    for (const text of [entry.title, entry.description]) {
      const hit = String(text).match(banned);
      if (hit) hits.push(`manifest ${name}: "${hit[0]}"`);
    }
  }
  assert.deepEqual(hits, []);
});
