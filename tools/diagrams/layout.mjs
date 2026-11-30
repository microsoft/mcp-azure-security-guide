import { routeEdges, segments } from './route.mjs';

export class DiagramError extends Error {
  name = 'DiagramError';
}

export const ROLES = ['actor', 'attacker', 'component', 'control', 'data', 'boundary-note'];
export const KINDS = ['flow', 'attack', 'blocked', 'control', 'telemetry'];
export const ZONE_KINDS = ['group', 'vnet', 'subnet', 'trust'];
const STEP_KINDS = ['attack', 'blocked'];

const SHARED = {
  padX: 11, stackOffset: 6, zonePad: 12, lane: 10,
  zoneLabelInset: 8, zoneLabelGap: 14, labelGap: 6,
  badgeTextGap: 6, stopBarGap: 6, stopFromOffset: 3,
  stub: 14, radius: 6, inset: 14, pitch: 26, crowdingGap: 12,
  detour: { bend: 60, tightBend: 30, crossing: 180, zoneBorder: 40, wrongSide: 80, overlapPerPx: 10 },
};

const LAYOUTS = {
  wide: {
    ...SHARED, flow: 'x', target: 820, minNode: 136, maxNode: 220, minH: 64, cylRy: 5, actorR: 14,
    fs: { label: 14.5, body: 13.5, edge: 13.5, zone: 13.5, legend: 13.5 },
    lh: { label: 19, body: 18, edge: 17, zone: 17, legend: 18 },
    padY: 12, bullet: 12, margin: 9, gap: 36, rowGap: 36, corridor: 28, stub: 16,
    zonePad: 8, arrow: 8, dotR: 2.5,
  },
  narrow: {
    ...SHARED, flow: 'y', width: 360, minNode: 96, minH: 56, cylRy: 4, actorR: 12,
    padX: 8, zonePad: 10, zoneLabelGap: 16, labelGap: 5,
    fs: { label: 15.5, body: 15, edge: 15, zone: 15, legend: 15 },
    lh: { label: 20, body: 19, edge: 19, zone: 19, legend: 20 },
    padY: 10, bullet: 12, margin: 8, gap: 24, rowGap: 36, corridor: 24, stub: 12,
    arrow: 8.5, dotR: 2.5,
  },
};

// Advance widths in thousandths of an em for METRIC_CHARS, the widest of Geist,
// Inter, Segoe UI, and Arial as measured in Chromium, so estimates stay on the
// safe side for the site font and the system-ui fallbacks.
const METRIC_CHARS = " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~\u2022\u2013\u2014\u2026\u2018\u2019\u201c\u201d\u00d7\u2192\u2190\u2194\u00b7\u00e9";
const ADVANCE = {
  400: '278,284,403,600,629,889,800,254,333,333,469,684,278,429,278,480,663,556,619,613,618,626,624,556,604,624,297,297,684,684,684,559,1015,668,680,722,722,667,611,778,722,278,597,667,580,898,748,778,667,778,722,667,611,722,667,949,667,667,613,347,455,347,684,557,333,556,595,546,595,561,395,594,581,244,260,590,267,877,581,586,595,595,379,524,392,575,536,819,585,537,549,389,296,389,684,500,591,1000,1000,229,229,377,377,684,1000,1000,1310,333,561',
  600: '278,333,474,617,656,906,722,266,333,333,513,694,278,439,278,508,687,556,642,637,644,656,648,556,646,651,333,333,694,694,694,611,996,722,722,725,722,667,611,778,735,292,617,722,611,924,767,778,667,778,722,668,627,722,709,991,680,674,627,375,485,375,694,560,333,580,621,580,621,591,429,620,611,278,308,628,297,892,611,611,621,621,409,556,427,611,584,839,628,570,579,421,330,421,694,452,594,1000,1000,278,278,500,500,694,1000,1000,1315,333,591',
};
const EM = Object.fromEntries(
  Object.entries(ADVANCE).map(([weight, list]) => {
    const values = list.split(',').map((v) => Number(v) / 1000);
    return [weight, new Map([...METRIC_CHARS].map((ch, k) => [ch, values[k]]))];
  }),
);

export function textWidth(text, size, weight) {
  let em = 0;
  for (const ch of text) em += EM[weight].get(ch) ?? 1;
  return em * size * 1.04;
}

const words = (text) =>
  text
    .split(/\s+/)
    .filter(Boolean)
    .reduce((out, w) => (out.length && /^[/&\u2013\u2014-]$/.test(w) ? [...out.slice(0, -1), `${out.at(-1)} ${w}`] : [...out, w]), []);

function wrap(text, width, size, weight) {
  const lines = [];
  let line = '';
  for (const word of words(text)) {
    const next = line ? `${line} ${word}` : word;
    if (line && textWidth(next, size, weight) > width) {
      lines.push(line);
      line = word;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function balance(text, width, size, weight) {
  const lines = wrap(text, width, size, weight);
  if (lines.length < 2) return lines;
  let lo = Math.max(...words(text).map((word) => textWidth(word, size, weight)));
  let hi = width;
  if (lo > hi) return lines;
  while (hi - lo > 0.5) {
    const mid = (lo + hi) / 2;
    if (wrap(text, mid, size, weight).length === lines.length) hi = mid;
    else lo = mid;
  }
  const even = wrap(text, hi, size, weight);
  const breaksAfterPunctuation = (ls) => ls.slice(0, -1).filter((line) => /[,;:)/&\u2013\u2014-]$/.test(line)).length;
  return breaksAfterPunctuation(lines) > breaksAfterPunctuation(even) ? lines : even;
}

const SPEC_KEYS = ['title', 'description', 'grid', 'narrow', 'nodes', 'zones', 'edges'];
const NODE_KEYS = ['id', 'label', 'sublabel', 'items', 'role', 'stack'];
const ZONE_KEYS = ['label', 'nodes', 'kind'];
const EDGE_KEYS = ['from', 'to', 'label', 'kind', 'step', 'stopAt'];

export function parseSpec(raw, name) {
  const fail = (message) => {
    throw new DiagramError(`${name}: ${message}`);
  };
  if (!/^[a-z0-9][a-z0-9-]*$/.test(name)) fail('diagram names use lowercase letters, digits, and hyphens');
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) fail('the spec must be an object exported as default');
  const keys = (value, allowed, what) => {
    if (!value || typeof value !== 'object' || Array.isArray(value)) fail(`${what} must be an object`);
    for (const key of Object.keys(value)) if (!allowed.includes(key)) fail(`${what} has an unknown field "${key}"; use ${allowed.join(', ')}`);
  };
  const text = (value, what, allowEmpty = false) => {
    if (typeof value !== 'string' || (!allowEmpty && !value.trim())) fail(`${what} must be ${allowEmpty ? 'a string' : 'a non-empty string'}`);
    return value.trim();
  };
  const list = (value, what) => {
    if (value === undefined) return [];
    if (!Array.isArray(value) || !value.length) fail(`${what} must be a non-empty array`);
    return value;
  };
  keys(raw, SPEC_KEYS, 'the spec');
  const title = text(raw.title, 'title');
  const description = text(raw.description ?? '', 'description', true);

  const nodes = new Map();
  for (const n of list(raw.nodes, 'nodes')) {
    keys(n, NODE_KEYS, `node ${JSON.stringify(n?.id ?? '?')}`);
    if (typeof n.id !== 'string' || !/^[a-z][a-z0-9-]*$/i.test(n.id)) fail(`node id ${JSON.stringify(n.id)} must start with a letter and use letters, digits, and hyphens`);
    if (nodes.has(n.id)) fail(`node id "${n.id}" is used twice`);
    const role = n.role ?? 'component';
    if (!ROLES.includes(role)) fail(`node "${n.id}" has role "${role}"; use ${ROLES.join(', ')}`);
    if (n.stack !== undefined && typeof n.stack !== 'boolean') fail(`node "${n.id}" stack must be true or false`);
    const sublabel = n.sublabel === undefined ? [] : Array.isArray(n.sublabel) ? n.sublabel : [n.sublabel];
    nodes.set(n.id, {
      id: n.id,
      role,
      stack: n.stack === true,
      label: text(n.label, `node "${n.id}" label`),
      sublabel: sublabel.map((s) => text(s, `node "${n.id}" sublabel`)),
      items: list(n.items, `node "${n.id}" items`).map((s) => text(s, `node "${n.id}" item`)),
    });
  }
  if (!nodes.size) fail('nodes must be a non-empty array');

  const zones = list(raw.zones, 'zones').map((z, zi) => {
    keys(z, ZONE_KEYS, `zone ${zi + 1}`);
    const label = text(z.label, `zone ${zi + 1} label`);
    const kind = z.kind ?? 'group';
    if (!ZONE_KINDS.includes(kind)) fail(`zone "${label}" has kind "${kind}"; use ${ZONE_KINDS.join(', ')}`);
    const members = list(z.nodes, `zone "${label}" nodes`);
    for (const id of members) if (!nodes.has(id)) fail(`zone "${label}" lists "${id}", which is not a node id`);
    if (new Set(members).size !== members.length) fail(`zone "${label}" lists a node twice`);
    return { zi, label, kind, nodes: members };
  });

  let steps = 0;
  const edges = list(raw.edges, 'edges').map((e, i) => {
    if (e && typeof e === 'object' && !Array.isArray(e) && 'twoWay' in e) {
      fail(`edge ${i + 1} sets "twoWay", which is not allowed; draw single-direction edges from the initiator to the dependency`);
    }
    keys(e, EDGE_KEYS, `edge ${i + 1}`);
    for (const end of ['from', 'to']) if (!nodes.has(e[end])) fail(`edge ${i + 1} ${end} "${e[end]}" is not a node id`);
    if (e.from === e.to) fail(`edge ${i + 1} starts and ends at "${e.from}"`);
    const kind = e.kind ?? 'flow';
    if (!KINDS.includes(kind)) fail(`edge ${i + 1} has kind "${kind}"; use ${KINDS.join(', ')}`);
    if (e.stopAt !== undefined && kind !== 'blocked') fail(`edge ${i + 1} sets "stopAt", which is only valid on blocked edges`);
    if (e.stopAt !== undefined && e.stopAt !== 'from' && e.stopAt !== 'to') fail(`edge ${i + 1} stopAt must be "from" or "to"`);
    const stopAt =
      kind !== 'blocked'
        ? null
        : e.stopAt ?? (nodes.get(e.from).role === 'control' && nodes.get(e.to).role !== 'control' ? 'from' : 'to');
    const numbered = STEP_KINDS.includes(kind);
    if (e.step !== undefined && !numbered) fail(`edge ${i + 1} has a step, but only attack and blocked edges carry step numbers`);
    if (e.step === false && kind !== 'blocked') fail(`edge ${i + 1} cannot set step to false unless kind is "blocked"`);
    if (e.step !== undefined && e.step !== false && !(Number.isInteger(e.step) && e.step > 0)) {
      fail(`edge ${i + 1} step must be a whole number from 1`);
    }
    let step = null;
    if (numbered && e.step !== false) {
      steps += 1;
      step = e.step ?? steps;
    }
    return {
      i,
      from: e.from,
      to: e.to,
      kind,
      stopAt,
      label: e.label === undefined ? '' : text(e.label, `edge ${i + 1} label`),
      step,
    };
  });

  const grid = (source, which) => {
    if (typeof source !== 'string') fail(`${which} must be a string`);
    const rows = source.split('\n').map((line) => line.trim()).filter(Boolean).map((line) => line.split(/\s+/));
    if (!rows.length) fail(`${which} is empty`);
    return readCells(rows, nodes, which, fail);
  };
  const wide = grid(raw.grid, 'grid');
  const narrow = raw.narrow === undefined ? readCells(wide.cells[0].map((_, c) => wide.cells.map((row) => row[c])), nodes, 'narrow', fail) : grid(raw.narrow, 'narrow');
  return { name, title, description, nodes, zones, edges, grids: { wide, narrow } };
}

function readCells(rows, nodes, which, fail) {
  const width = Math.max(...rows.map((row) => row.length));
  const cells = rows.map((row) => [...row, ...Array(width - row.length).fill('.')]);
  const areas = new Map();
  cells.forEach((row, r) =>
    row.forEach((id, c) => {
      if (id === '.') return;
      if (!nodes.has(id)) fail(`${which} names "${id}", which is not a node id`);
      const a = areas.get(id);
      areas.set(id, a ? { c0: Math.min(a.c0, c), r0: Math.min(a.r0, r), c1: Math.max(a.c1, c), r1: Math.max(a.r1, r), n: a.n + 1 } : { c0: c, r0: r, c1: c, r1: r, n: 1 });
    }),
  );
  for (const id of nodes.keys()) if (!areas.has(id)) fail(`${which} does not place node "${id}"`);
  for (const [id, a] of areas) if (a.n !== (a.c1 - a.c0 + 1) * (a.r1 - a.r0 + 1)) fail(`${which} cells for "${id}" do not form a rectangle`);
  return { cells, areas };
}

export function layoutDiagram(spec, mode) {
  const L = LAYOUTS[mode];
  const where = `${spec.name}, ${mode} layout`;
  const state = { colExtra: [], rowExtra: [], zoneExtraTop: [], zoneExtraLeft: [], zoneExtraRight: [], zoneExtraBottom: [], edgeShift: {}, padTop: 0, padBottom: 0 };
  let stuck = [];
  for (let pass = 0; pass < 20; pass++) {
    const geom = place(spec, mode, L, state, where);
    const paths = routeEdges(geom, spec.edges, L);
    const lost = paths.findIndex((path) => path === null);
    if (lost >= 0) {
      const e = spec.edges[lost];
      throw new DiagramError(`${where}: no route for edge "${e.from}" -> "${e.to}". Leave an empty grid cell between the nodes, or move them.`);
    }
    // Check whether any edge still passes within 12 units of a fixed bottom-right zone label;
    // if so, widen the zone slightly on the left so the edge port can shift left of the label.
    const zClear = checkZoneLabelClearance(geom, paths, state);
    if (zClear) continue;

    const labels = placeLabels(spec, mode, geom, paths, L, where, state);
    if (labels.stuck.length) {
      const most = { colExtra: [], rowExtra: [] };
      let padTop = 0;
      let padBottom = 0;
      for (const g of labels.grow) {
        if (g.axis === 'padTop') padTop = Math.max(padTop, g.amount);
        else if (g.axis === 'padBottom') padBottom = Math.max(padBottom, g.amount);
        else if (g.axis === 'edgeShift') state.edgeShift[g.index] = g.amount;
        else if (g.axis === 'zoneExtraTop') state.zoneExtraTop[g.index] = (state.zoneExtraTop[g.index] ?? 0) + g.amount;
        else if (g.axis === 'zoneExtraRight') state.zoneExtraRight[g.index] = (state.zoneExtraRight[g.index] ?? 0) + g.amount;
        else most[g.axis][g.index] = Math.max(most[g.axis][g.index] ?? 0, g.amount);
      }
      state.padTop += padTop;
      state.padBottom += padBottom;
      for (const axis of Object.keys(most)) most[axis].forEach((amount, index) => (state[axis][index] = (state[axis][index] ?? 0) + amount));
      stuck = labels.stuck;
      continue;
    }
    const legend = layoutLegend(spec, geom, L);
    return {
      mode,
      L,
      W: geom.W,
      H: legend ? legend.bottom : geom.H,
      nodes: geom.nodeList,
      zones: geom.zones.map((z) => ({ label: z.label, kind: z.kind, rect: z.rect, labelBox: z.labelBox })),
      edges: spec.edges.map((e, i) => ({ ...e, points: paths[i].points, labelBox: labels.list[i] ?? null, badge: labels.badges[i] ?? null })),
      legend,
    };
  }
  const names = stuck.map(what).join(', ');
  throw new DiagramError(`${where}: no room for ${names} after 20 layout passes. Shorten the labels or leave more empty grid cells.`);
}

function checkZoneLabelClearance(geom, paths, state) {
  const segs = paths.flatMap((p) => segments(p.points));
  for (const z of geom.zones) {
    const lb = z.labelBox.rect;
    const hit = segs.some((s) =>
      s.vertical
        ? s.at > lb.x0 - 12 && s.at < lb.x1 + 12 && s.lo < lb.y1 + 12 && s.hi > lb.y0 - 12
        : s.at > lb.y0 - 12 && s.at < lb.y1 + 12 && s.lo < lb.x1 + 12 && s.hi > lb.x0 - 12,
    );
    if (hit && (state.zoneExtraBottom[z.zi] ?? 0) < 36) {
      state.zoneExtraBottom[z.zi] = (state.zoneExtraBottom[z.zi] ?? 0) + 12;
      return true;
    }
  }
  return false;
}

function place(spec, mode, L, state, where) {
  const { cells, areas } = spec.grids[mode];
  const nCols = cells[0].length;
  const nRows = cells.length;
  const usedCol = Array.from({ length: nCols }, (_, c) => cells.some((row) => row[c] !== '.'));
  const usedRow = cells.map((row) => row.some((id) => id !== '.'));

  const zones = spec.zones.map((z) => {
    const box = z.nodes.map((id) => areas.get(id)).reduce((a, b) => ({ c0: Math.min(a.c0, b.c0), r0: Math.min(a.r0, b.r0), c1: Math.max(a.c1, b.c1), r1: Math.max(a.r1, b.r1) }));
    for (const [id, a] of areas) {
      if (!z.nodes.includes(id) && a.c0 <= box.c1 && a.c1 >= box.c0 && a.r0 <= box.r1 && a.r1 >= box.r0) {
        throw new DiagramError(`${where}: zone "${z.label}" would cover node "${id}", which is not in the zone. Move "${id}" or add it to the zone.`);
      }
    }
    return { ...z, box, labelW: Math.ceil(textWidth(z.label, L.fs.zone, '400')) };
  });
  const inside = (a, b) => a.c0 >= b.c0 && a.c1 <= b.c1 && a.r0 >= b.r0 && a.r1 <= b.r1;
  for (const a of zones) {
    for (const b of zones) {
      if (a.zi >= b.zi) continue;
      const touch = a.box.c0 <= b.box.c1 && a.box.c1 >= b.box.c0 && a.box.r0 <= b.box.r1 && a.box.r1 >= b.box.r0;
      const same = inside(a.box, b.box) && inside(b.box, a.box);
      if (touch && (same || !(inside(a.box, b.box) || inside(b.box, a.box)))) {
        throw new DiagramError(`${where}: zones "${a.label}" and "${b.label}" overlap. Zones must be apart, or one must sit inside the other.`);
      }
    }
  }
  const edgeOf = { left: 'c0', right: 'c1', top: 'r0', bottom: 'r1' };
  const zoneLinesCount = (z) => {
    if (mode !== 'narrow' || z.box.c0 !== z.box.c1) return 1;
    // Use a 2-line bottom-right label ONLY when a narrow 1-column zone has a direct downward exit
    // from a bottom-row node that a 1-line label would force to detour (e.g. mcp01-solution narrow).
    const bottomNodes = z.nodes.filter((id) => areas.get(id).r1 === z.box.r1);
    const hasDownExit = spec.edges.some((e) => {
      if (!bottomNodes.includes(e.from) || z.nodes.includes(e.to)) return false;
      const fa = areas.get(e.from);
      const ta = areas.get(e.to);
      return ta.r0 > fa.r1 && ta.c0 <= fa.c1 && ta.c1 >= fa.c0;
    });
    if (!hasDownExit) return 1;
    const two = balance(z.label, Math.ceil(z.labelW * 0.65), L.fs.zone, '400');
    return two.length === 2 ? 2 : 1;
  };
  const zoneLineTexts = new Map(
    zones.map((z) => {
      const n = zoneLinesCount(z);
      if (n === 2) {
        const lines = balance(z.label, Math.ceil(z.labelW * 0.65), L.fs.zone, '400');
        return [z.zi, lines];
      }
      return [z.zi, [z.label]];
    }),
  );
  const ext = (z, side) => {
    const nLines = zoneLineTexts.get(z.zi).length;
    let own = L.zonePad;
    if (side === 'bottom') own = L.zoneLabelInset + nLines * L.lh.zone + L.zoneLabelGap + (state.zoneExtraBottom[z.zi] ?? 0);
    else if (side === 'top') own = L.zonePad + (state.zoneExtraTop[z.zi] ?? 0);
    else if (side === 'left') own = L.zonePad + (state.zoneExtraLeft[z.zi] ?? 0);
    else if (side === 'right') own = L.zonePad + (state.zoneExtraRight[z.zi] ?? 0);
    const kids = zones.filter((k) => k !== z && inside(k.box, z.box) && k.box[edgeOf[side]] === z.box[edgeOf[side]]);
    return own + Math.max(0, ...kids.map((k) => ext(k, side)));
  };
  const outer = (side, index) => Math.max(0, ...zones.filter((z) => z.box[edgeOf[side]] === index).map((z) => ext(z, side)));

  const gapX = (i) => {
    const a = outer('right', i);
    const b = outer('left', i + 1);
    const base = usedCol[i] && usedCol[i + 1] ? Math.max(L.gap, a + b + 2 * L.lane) : a + b + 4;
    return base + (state.colExtra[i] ?? 0);
  };
  const gapY = (j) => {
    const a = outer('bottom', j);
    const b = outer('top', j + 1);
    const base = usedRow[j] && usedRow[j + 1] ? Math.max(L.rowGap, a + b + 2 * L.lane) : a + b + 4;
    return base + (state.rowExtra[j] ?? 0);
  };

  // Pre-ensure every zone can fit its single-line label + 16 units of horizontal padding.
  const gapsX0 = Array.from({ length: nCols - 1 }, (_, i) => gapX(i));
  let left = L.margin + outer('left', 0);
  const right = L.margin + outer('right', nCols - 1);
  const nodeCols = usedCol.filter(Boolean).length;
  const fixed = left + right + gapsX0.reduce((s, g) => s + g, 0) + (nCols - nodeCols) * L.corridor;
  const share = (L.width ?? L.target) - fixed;
  const colWidth = Math.floor(L.width ? share / nodeCols : Math.min(L.maxNode, Math.max(L.minNode, share / nodeCols)));
  if (colWidth < L.minNode) {
    throw new DiagramError(`${where}: ${nodeCols} node columns leave ${colWidth} px each, below the ${L.minNode} px minimum. Use fewer columns in the ${mode} grid.`);
  }
  if (L.width) left += Math.floor((share - colWidth * nodeCols) / 2);
  const colW = usedCol.map((u) => (u ? colWidth : L.corridor));
  const colX = [];
  for (let c = 0, x = left; c < nCols; c++) {
    colX[c] = x;
    x += colW[c] + (gapsX0[c] ?? 0);
  }
  const W = L.width ?? colX[nCols - 1] + colW[nCols - 1] + right;

  const blocks = new Map();
  for (const [id, a] of areas) {
    blocks.set(id, nodeBlock(spec.nodes.get(id), colX[a.c1] + colW[a.c1] - colX[a.c0], L, where));
  }
  const gapsY = Array.from({ length: nRows - 1 }, (_, j) => gapY(j));
  const rowH = usedRow.map((u) => (u ? L.minH : L.corridor));
  for (const [id, a] of areas) if (a.r0 === a.r1) rowH[a.r0] = Math.max(rowH[a.r0], blocks.get(id).height);
  for (const [id, a] of areas) {
    if (a.r0 === a.r1) continue;
    let total = 0;
    for (let r = a.r0; r <= a.r1; r++) total += rowH[r] + (r < a.r1 ? gapsY[r] : 0);
    if (blocks.get(id).height > total) rowH[a.r1] += blocks.get(id).height - total;
  }
  const top = L.margin + state.padTop + outer('top', 0);
  const rowY = [];
  for (let r = 0, y = top; r < nRows; r++) {
    rowY[r] = y;
    y += rowH[r] + (gapsY[r] ?? 0);
  }
  const H = rowY[nRows - 1] + rowH[nRows - 1] + L.margin + state.padBottom + outer('bottom', nRows - 1);

  const cellRect = (a) => ({ x0: colX[a.c0], y0: rowY[a.r0], x1: colX[a.c1] + colW[a.c1], y1: rowY[a.r1] + rowH[a.r1] });
  // Content-fit tiles: equalize a single-row tile to its row only when the difference is <= 20 units;
  // otherwise keep content height and center on the row midline so horizontal edges stay straight.
  const nodeRect = (a, block) => {
    const c = cellRect(a);
    if (a.r0 !== a.r1) return c;
    const ownH = Math.max(L.minH, block.height);
    if (c.y1 - c.y0 - ownH <= 20) return c;
    const y0 = Math.round(c.y0 + (c.y1 - c.y0 - ownH) / 2);
    return { x0: c.x0, y0, x1: c.x1, y1: y0 + ownH };
  };
  const nodes = new Map();
  for (const [id, a] of areas) {
    const block = blocks.get(id);
    nodes.set(id, { ...spec.nodes.get(id), rect: nodeRect(a, block), block });
  }
  const nodeList = [...spec.nodes.keys()].map((id) => nodes.get(id));

  // Fit each zone to its bottom-right label + 16 units. Inner zones first; a parent keeps 8 units
  // around each child; growth stays inside the canvas margin and splits between sides that have room.
  // Vertical frames use the member tiles, so content-fit tiles keep snug zones.
  const depth = (z) => zones.filter((p) => p !== z && inside(z.box, p.box)).length;
  const fitted = new Map();
  for (const z of [...zones].sort((a, b) => depth(b) - depth(a))) {
    const c = cellRect(z.box);
    let x0 = c.x0 - ext(z, 'left');
    let x1 = c.x1 + ext(z, 'right');
    for (const k of zones) {
      if (k === z || !inside(k.box, z.box) || !fitted.has(k.zi)) continue;
      x0 = Math.min(x0, fitted.get(k.zi).x0 - 8);
      x1 = Math.max(x1, fitted.get(k.zi).x1 + 8);
    }
    const lines = zoneLineTexts.get(z.zi);
    const lineW = Math.ceil(Math.max(...lines.map((line) => textWidth(line, L.fs.zone, '400'))));
    const needW = lineW + 2 * L.zoneLabelInset;
    if (x1 - x0 < needW) {
      const extra = needW - (x1 - x0);
      const roomL = Math.max(0, x0 - L.margin);
      const roomR = Math.max(0, W - L.margin - x1);
      let addL = Math.min(roomL, Math.ceil(extra / 2));
      const addR = Math.min(roomR, extra - addL);
      addL = Math.min(roomL, extra - addR);
      x0 -= addL;
      x1 += addR;
    }
    fitted.set(z.zi, { x0, x1, lines, lineW });
  }
  const placedZones = zones.map((z) => {
    const memberRects = z.nodes.map((id) => nodes.get(id).rect);
    const y0Min = Math.min(...memberRects.map((r) => r.y0));
    const y1Max = Math.max(...memberRects.map((r) => r.y1));
    const { x0, x1, lines, lineW } = fitted.get(z.zi);
    const rect = { x0, y0: y0Min - ext(z, 'top'), x1, y1: y1Max + ext(z, 'bottom') };
    const lx1 = rect.x1 - L.zoneLabelInset;
    const ly1 = rect.y1 - L.zoneLabelInset;
    const lhTotal = lines.length * L.lh.zone;
    const labelBox = {
      lines,
      align: 'end',
      rect: { x0: lx1 - lineW, y0: ly1 - lhTotal, x1: lx1, y1: ly1 },
    };
    return { zi: z.zi, label: z.label, kind: z.kind, rect, labelBox };
  });

  const xLanes = [];
  const yLanes = [];
  const colGaps = [];
  const rowGaps = [];
  let hasRightGutter = false;
  let hasLeftGutter = false;
  for (let c = 0; c < nCols; c++) {
    if (!usedCol[c]) {
      if (c === nCols - 1 && mode === 'narrow') {
        // Place outer right gutter lanes midway between the canvas edge and each overlapping container border.
        const borders = [...new Set(placedZones.map((z) => z.rect.x1).filter((x) => x <= W - 16))];
        if (borders.length) {
          for (const bx of borders) xLanes.push(Math.round((bx + W) / 2));
        } else {
          xLanes.push(Math.round(colX[c] + colW[c] / 2));
        }
        hasRightGutter = true;
      } else if (c === 0 && mode === 'narrow') {
        const borders = [...new Set(placedZones.map((z) => z.rect.x0).filter((x) => x >= 16))];
        if (borders.length) {
          for (const bx of borders) xLanes.push(Math.round(bx / 2));
        } else {
          xLanes.push(Math.round(colX[c] + colW[c] / 2));
        }
        hasLeftGutter = true;
      } else {
        xLanes.push(Math.round(colX[c] + colW[c] / 2));
      }
    }
    if (c + 1 < nCols) {
      colGaps.push({ index: c, lo: colX[c] + colW[c], hi: colX[c + 1] });
      if (usedCol[c] && usedCol[c + 1]) {
        xLanes.push(Math.round((colX[c] + colW[c] + outer('right', c) + colX[c + 1] - outer('left', c + 1)) / 2));
        if (mode === 'narrow' && cells.some((row) => row[c] === '.' && row[c + 1] !== '.')) {
          xLanes.push(Math.round(colX[c + 1] - 18));
        }
      }
    }
  }
  for (let r = 0; r < nRows; r++) {
    if (!usedRow[r]) yLanes.push(Math.round(rowY[r] + rowH[r] / 2));
    if (r + 1 < nRows) {
      rowGaps.push({ index: r, lo: rowY[r] + rowH[r], hi: rowY[r + 1] });
      if (usedRow[r] && usedRow[r + 1]) yLanes.push(Math.round((rowY[r] + rowH[r] + outer('bottom', r) + rowY[r + 1] - outer('top', r + 1)) / 2));
    }
  }

  for (const z of placedZones) {
    // Provide a routing lane just above and to the left of each bottom-right zone label so edges sidestep it cleanly.
    yLanes.push(Math.round(z.labelBox.rect.y0 - (mode === 'wide' ? 11 : 6)));
    xLanes.push(Math.round(z.labelBox.rect.x0 - (mode === 'wide' ? 12 : 6)));
  }
  const grown = (r, by) => ({ x0: r.x0 - by, y0: r.y0 - by, x1: r.x1 + by, y1: r.y1 + by });
  const far = 1e6;
  const zObstPad = mode === 'wide' ? 8 : 3;
  const frameL = hasLeftGutter ? 8 : L.margin;
  const frameR = hasRightGutter ? W - 8 : W - L.margin;
  const obstacles = [
    ...nodeList.map((n) => ({ id: n.id, ...grown(n.rect, L.stub - 2) })),
    ...placedZones.map((z) => ({ id: `zlabel-${z.zi}`, ...grown(z.labelBox.rect, zObstPad) })),
    { id: 'frame', x0: -far, y0: -far, x1: frameL, y1: far },
    { id: 'frame', x0: frameR, y0: -far, x1: far, y1: far },
    { id: 'frame', x0: -far, y0: -far, x1: far, y1: L.margin },
    { id: 'frame', x0: -far, y0: H - L.margin, x1: far, y1: far },
  ];
  return {
    W, H, colWidth, nodes, nodeList, zones: placedZones, xLanes, yLanes, colGaps, rowGaps, obstacles,
    edgeShift: state.edgeShift,
    colCentres: colX.map((x, c) => x + colW[c] / 2),
    rowCentres: rowY.map((y, r) => y + rowH[r] / 2),
  };
}

const LIMITS = { label: 3, sublabel: 2, item: 2 };

function nodeBlock(node, width, L, where) {
  const stackPad = node.stack ? L.stackOffset : 0;
  const boxW = width - stackPad;
  const rolePadTop = node.role === 'data' ? 2 * L.cylRy : node.role === 'control' ? 4 : 0;
  const rolePadBottom = node.role === 'data' ? L.cylRy : 0;
  const inner = boxW - 2 * L.padX;
  const fit = (text, size, weight, room, limit, what) => {
    const lines = balance(text, room, size, weight);
    const wide = lines.find((line) => textWidth(line, size, weight) > room);
    const problem = wide
      ? `has a word too wide for the box: "${wide}" needs ${Math.ceil(textWidth(wide, size, weight))} px and the box has ${Math.floor(room)} px`
      : lines.length > limit
        ? `needs ${lines.length} lines at ${Math.floor(room)} px wide, and the limit is ${limit}`
        : null;
    if (problem) throw new DiagramError(`${where}: node "${node.id}" ${what} "${text}" ${problem}. Shorten it, or give the node more grid columns.`);
    return lines;
  };
  const rows = [];
  let y = 0;
  const add = (text, cls, size, weight, lh, indent = 0, bullet = false) => {
    rows.push({ text, cls, size, weight, base: y + lh / 2 + size * 0.35, indent, bullet });
    y += lh;
  };
  // Measure node labels at weight 400 (regular Oxide typography).
  for (const line of fit(node.label, L.fs.label, '400', inner, LIMITS.label, 'label')) add(line, 'label', L.fs.label, '400', L.lh.label);
  const sub = node.sublabel.flatMap((s) => fit(s, L.fs.body, '400', inner, LIMITS.sublabel, 'sublabel'));
  if (sub.length > LIMITS.sublabel) {
    throw new DiagramError(`${where}: node "${node.id}" sublabel needs ${sub.length} lines, and the limit is ${LIMITS.sublabel}. Shorten it, or give the node more grid columns.`);
  }
  if (sub.length) y += 2;
  for (const line of sub) add(line, 'sub', L.fs.body, '400', L.lh.body);
  if (node.items.length) y += 6;
  for (const item of node.items) {
    fit(item, L.fs.body, '400', inner - L.bullet, LIMITS.item, 'item').forEach((line, k) => add(line, 'sub', L.fs.body, '400', L.lh.body, L.bullet, k === 0));
  }
  return {
    rows,
    text: y,
    rolePadTop,
    rolePadBottom,
    stackPad,
    height: y + 2 * L.padY + rolePadTop + rolePadBottom + stackPad,
    align: node.items.length ? 'start' : 'middle',
  };
}

const FRACTIONS = [0.5, 0.35, 0.65, 0.2, 0.8, 0.05, 0.95];
const FROM_SOURCE = [0, 0.2, 0.4, 0.6, 0.8, 1];
const NARROW_SCAN = [0.02, 0.08, 0.14, 0.2, 0.26, 0.32, 0.38, 0.44, 0.5, 0.56, 0.62, 0.68, 0.74, 0.8, 0.86, 0.92, 0.98];

function stepBadge(step, L) {
  const h = L.lh.edge + 1;
  const w = Math.max(h, Math.ceil(textWidth(String(step), L.fs.edge, '600')) + 8);
  return { w, h };
}

function labelShapes(label, L, badge, mode) {
  const badgeExtra = badge ? badge.w + L.badgeTextGap : 0;
  const shape = (lines) => {
    const textW = Math.ceil(Math.max(...lines.map((line) => textWidth(line, L.fs.edge, '400'))));
    const w = textW + badgeExtra + 2;
    const h = Math.max(lines.length * L.lh.edge, badge ? badge.h : 0);
    return { lines, w, h, textW, badgeExtra };
  };
  const shapes = [shape([label])];
  // Labels of 16 characters or fewer stay strictly one line in wide; in narrow (360px fixed),
  // try one line first and allow a 2-line fallback if fixed width cannot hold one line.
  if (mode === 'wide' && label.length <= 16) return shapes;
  const tokens = words(label);
  if (tokens.length >= 2) {
    let best2 = null;
    for (let k = 1; k < tokens.length; k++) {
      const lines = [tokens.slice(0, k).join(' '), tokens.slice(k).join(' ')];
      const w = Math.max(...lines.map((line) => textWidth(line, L.fs.edge, '400')));
      if (!best2 || w < best2.w) best2 = { lines, w };
    }
    if (best2) shapes.push(shape(best2.lines));
  }
  // Never wrap to 3 lines in wide layouts; allow 3 only in narrow when needed.
  if (mode === 'narrow' && tokens.length >= 3) {
    let best3 = null;
    for (let a = 1; a < tokens.length - 1; a++) {
      for (let b = a + 1; b < tokens.length; b++) {
        const lines = [tokens.slice(0, a).join(' '), tokens.slice(a, b).join(' '), tokens.slice(b).join(' ')];
        const w = Math.max(...lines.map((line) => textWidth(line, L.fs.edge, '400')));
        if (!best3 || w < best3.w) best3 = { lines, w };
      }
    }
    if (best3) shapes.push(shape(best3.lines));
  }
  return shapes;
}

const hits = (r, s) => (s.vertical ? r.x0 < s.at && s.at < r.x1 && s.lo < r.y1 && s.hi > r.y0 : r.y0 < s.at && s.at < r.y1 && s.lo < r.x1 && s.hi > r.x0);
const overlaps = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const grow = (r, by) => ({ x0: r.x0 - by, y0: r.y0 - by, x1: r.x1 + by, y1: r.y1 + by });

function placeLabels(spec, mode, geom, paths, L, where, state) {
  const blocks = [...geom.nodeList.map((n) => grow(n.rect, 4)), ...geom.zones.map((z) => grow(z.labelBox.rect, 6))];
  const segs = paths.map((path) => segments(path.points));
  const list = [];
  const badges = [];
  const placed = [];
  const growth = [];
  const stuck = [];

  // Place stepped edges in ascending step order first so narrow badges read top-to-bottom.
  const ordered = [
    ...spec.edges.filter((e) => e.step !== null).sort((a, b) => a.step - b.step),
    ...spec.edges.filter((e) => e.step === null),
  ];
  let prevStepY = -Infinity;

  for (const e of ordered) {
    if (!e.label && !e.step) continue;
    const badge = e.step ? stepBadge(e.step, L) : null;
    const badgeOnly = !e.label;
    const own = segs[e.i];
    const points = paths[e.i].points;
    const others = segs.flatMap((s, j) => (j === e.i ? [] : s));
    const shapes = badgeOnly ? [{ lines: [], w: badge.w, h: badge.h, textW: 0, badgeExtra: 0 }] : labelShapes(e.label, L, badge, mode);
    const free = (r, host) =>
      r.x0 >= 2 && r.y0 >= 2 && r.x1 <= geom.W - 2 && r.y1 <= geom.H - 2 &&
      !blocks.some((b) => overlaps(b, r)) &&
      !placed.some((p) => overlaps(grow(p, 16), r)) &&
      !geom.zones.some((z) => overlaps(grow(z.rect, 12), r) && !(r.x0 >= z.rect.x0 + 12 && r.x1 <= z.rect.x1 - 12 && r.y0 >= z.rect.y0 + 12 && r.y1 <= z.rect.y1 - 12)) &&
      !others.some((s) => hits(grow(r, 12), s)) &&
      !own.some((s) => s !== host && hits(grow(r, 12), s)) &&
      (badgeOnly || !hits(grow(r, 2), host));

    const ranges = own.map((s) => {
      const [p, q] = [points[s.k], points[s.k + 1]];
      const forward = s.vertical ? q[1] > p[1] : q[0] > p[0];
      const startClear = e.stopAt === 'from' ? L.stopFromOffset + 5 : L.dotR + 4;
      const endClear = e.stopAt === 'to' ? L.stopBarGap + 5 : L.arrow + 4;
      const head = s.k === 0 ? startClear : L.radius + 3;
      const tail = s.k === own.length - 1 ? endClear : L.radius + 3;
      return { s, forward, u0: s.lo + (forward ? head : tail), u1: s.hi - (forward ? tail : head) };
    }).sort((a, b) => (badgeOnly ? a.s.k - b.s.k : b.s.hi - b.s.lo - (a.s.hi - a.s.lo) || a.s.k - b.s.k));

    const foreignDist = (r, host) => {
      let d = Infinity;
      const cx = (r.x0 + r.x1) / 2;
      const cy = (r.y0 + r.y1) / 2;
      for (const s of [...others, ...own.filter((seg) => seg !== host)]) {
        const dx = s.vertical ? (s.at < r.x0 ? r.x0 - s.at : s.at > r.x1 ? s.at - r.x1 : 0) : (s.hi < r.x0 ? r.x0 - s.hi : s.lo > r.x1 ? s.lo - r.x1 : 0);
        const dy = s.vertical ? (s.hi < r.y0 ? r.y0 - s.hi : s.lo > r.y1 ? s.lo - r.y1 : 0) : (s.at < r.y0 ? r.y0 - s.at : s.at > r.y1 ? s.at - r.y1 : 0);
        d = Math.min(d, Math.hypot(dx, dy));
      }
      return d + Math.min(cx, geom.W - cx) * 0.001 + Math.min(cy, geom.H - cy) * 0.001;
    };

    const narrowStep = mode === 'narrow' && e.step !== null;
    const stepCandidates = [];
    let found = null;

    search: for (const shape of shapes) {
      for (const { s, forward, u0, u1 } of ranges) {
        const modes = badgeOnly ? ['on'] : s.vertical ? ['right', 'left'] : ['above', 'below'];
        const segCands = [];
        for (const side of modes) {
          const extent = s.vertical ? shape.h : shape.w;
          if (u1 - u0 < extent) continue;
          const fracs = badgeOnly ? FROM_SOURCE : narrowStep ? NARROW_SCAN : FRACTIONS;
          for (const f of fracs) {
            const t = f * (u1 - u0 - extent);
            const c = badgeOnly && !forward ? u1 - extent / 2 - t : u0 + extent / 2 + t;
            let x0;
            let y0;
            let align = 'middle';
            if (side === 'on') {
              x0 = s.vertical ? s.at - shape.w / 2 : c - shape.w / 2;
              y0 = s.vertical ? c - shape.h / 2 : s.at - shape.h / 2;
            } else if (side === 'right') {
              x0 = s.at + L.labelGap;
              y0 = c - shape.h / 2;
              align = 'start';
            } else if (side === 'left') {
              x0 = s.at - L.labelGap - shape.w;
              y0 = c - shape.h / 2;
              align = 'end';
            } else if (side === 'above') {
              x0 = c - shape.w / 2;
              y0 = s.at - L.labelGap - shape.h;
              align = 'middle';
            } else {
              x0 = c - shape.w / 2;
              y0 = s.at + L.labelGap;
              align = 'middle';
            }
            const r = { x0: Math.round(x0), y0: Math.round(y0), x1: Math.round(x0) + shape.w, y1: Math.round(y0) + shape.h };
            if (free(r, s)) {
              const cand = { shape, rect: r, align, cy: (r.y0 + r.y1) / 2, clear: foreignDist(r, s) };
              if (narrowStep) {
                stepCandidates.push(cand);
              } else {
                segCands.push(cand);
                break;
              }
            }
          }
        }
        if (!narrowStep && segCands.length) {
          // Prefer the side with noticeably more clearance into open whitespace (e.g. away from parallel lines).
          segCands.sort((a, b) => (b.clear - a.clear > 16 ? 1 : a.clear - b.clear > 16 ? -1 : 0));
          found = segCands[0];
          break search;
        }
      }
      if (narrowStep && stepCandidates.length) break;
    }
    if (narrowStep && stepCandidates.length) {
      stepCandidates.sort((a, b) => a.cy - b.cy);
      found = stepCandidates.find((c) => c.cy >= prevStepY + 16) ?? stepCandidates.at(-1);
    }

    if (found) {
      const r = found.rect;
      if (badgeOnly) {
        badges[e.i] = { rect: r };
      } else {
        const textX =
          found.align === 'start'
            ? r.x0 + found.shape.badgeExtra
            : found.align === 'end'
              ? r.x1
              : r.x0 + found.shape.badgeExtra + (r.x1 - r.x0 - found.shape.badgeExtra) / 2;
        list[e.i] = { lines: found.shape.lines, rect: r, align: found.align, textX };
        if (badge) {
          const bx = found.align === 'end' ? r.x1 - found.shape.textW - L.badgeTextGap - badge.w : r.x0;
          const by = r.y0 + (r.y1 - r.y0 - badge.h) / 2;
          badges[e.i] = { rect: { x0: Math.round(bx), y0: Math.round(by), x1: Math.round(bx) + badge.w, y1: Math.round(by) + badge.h } };
        }
      }
      if (e.step !== null) prevStepY = Math.max(prevStepY, (r.y0 + r.y1) / 2);
      placed.push(r);
      continue;
    }

    // Grow the tightest gap to give the label room beside its best segment (never fall back to on-line).
    const single = shapes[0];
    const compact = shapes[shapes.length - 1];
    const { s, u0, u1 } = ranges[0];
    if (s.vertical) {
      // If a straight vertical edge sits centered and neither side has horizontal room (e.g. inside a
      // 1-column zone or near an adjacent zone border), shift the edge left so its label fits to the right.
      const inZone = geom.zones.find((z) => s.at > z.rect.x0 && s.at < z.rect.x1 && s.lo >= z.rect.y0 && s.hi <= z.rect.y1);
      const rightLimit = inZone ? inZone.rect.x1 - 12 : geom.W - 2;
      const leftLimit = inZone ? inZone.rect.x0 + 12 : 2;
      if (!state.edgeShift[e.i] && (s.at + L.labelGap + compact.w > rightLimit || s.at - L.labelGap - compact.w < leftLimit)) {
        growth.push({ axis: 'edgeShift', index: e.i, amount: -1 });
        stuck.push(e);
        continue;
      }
      if (inZone && state.edgeShift[e.i] && s.at + L.labelGap + compact.w > inZone.rect.x1 - 12 && inZone.rect.x1 + 14 < geom.W - L.margin) {
        growth.push({ axis: 'zoneExtraRight', index: inZone.zi, amount: Math.ceil(s.at + L.labelGap + compact.w - (inZone.rect.x1 - 12)) + 4 });
        stuck.push(e);
        continue;
      }
      const crossesZoneY = geom.zones.some((z) => s.lo < z.rect.y1 && s.hi > z.rect.y0 && s.at >= z.rect.x0 && s.at <= z.rect.x1 && (s.lo < z.rect.y0 || s.hi > z.rect.y1));
      const shortY = compact.h - (u1 - u0);
      if (shortY > 0 || crossesZoneY) {
        const gaps = geom.rowGaps.filter((g) => g.hi > s.lo && g.lo < s.hi);
        if (gaps.length) {
          const amount = Math.ceil((shortY > 0 ? shortY + 10 : 12) / gaps.length);
          for (const g of gaps) growth.push({ axis: 'rowExtra', index: g.index, amount });
          stuck.push(e);
          continue;
        }
      }
      const nearCol = geom.colGaps.find((g) => g.lo <= s.at && s.at <= g.hi);
      const rowGapsAlong = geom.rowGaps.filter((g) => g.hi > s.lo && g.lo < s.hi);
      if (nearCol && mode === 'wide' && (geom.W < 856 || !rowGapsAlong.length)) {
        growth.push({ axis: 'colExtra', index: nearCol.index, amount: 14 });
      } else if (rowGapsAlong.length) {
        const amount = Math.ceil((compact.h + 16) / rowGapsAlong.length);
        for (const g of rowGapsAlong) growth.push({ axis: 'rowExtra', index: g.index, amount });
      } else if (nearCol && mode === 'wide') {
        growth.push({ axis: 'colExtra', index: nearCol.index, amount: 16 });
      } else {
        throw new DiagramError(`${where}: no room for ${what(e)}. Shorten the label or move the nodes apart.`);
      }
      stuck.push(e);
    } else {
      const crossesZone = geom.zones.some((z) => s.lo < z.rect.x1 && s.hi > z.rect.x0 && s.at >= z.rect.y0 && s.at <= z.rect.y1 && (s.lo < z.rect.x0 || s.hi > z.rect.x1));
      const targetW = badgeOnly ? single.w + (crossesZone ? 24 : 0) : e.label.length <= 16 ? single.w : mode === 'narrow' ? compact.w : Math.min(single.w, (shapes[1] ?? single).w + 4);
      const short1 = targetW - (u1 - u0);
      const canGrowCol = (mode === 'wide' && (short1 > 0 || (crossesZone && geom.W < 879))) || (mode === 'narrow' && geom.colWidth >= L.minNode + 16);
      if ((short1 > 0 || crossesZone) && canGrowCol) {
        const gaps = geom.colGaps.filter((g) => g.hi > s.lo && g.lo < s.hi);
        if (gaps.length) {
          const pad = mode === 'narrow' ? 6 : 4;
          const rawAmt = Math.ceil((short1 > 0 ? short1 + pad : 4) / gaps.length);
          const amount = mode === 'narrow' ? Math.min(rawAmt, Math.max(8, geom.colWidth - L.minNode - 8)) : rawAmt;
          for (const g of gaps) growth.push({ axis: 'colExtra', index: g.index, amount });
          stuck.push(e);
          continue;
        }
      }
      // If a horizontal segment sits inside a zone near its top border, give the zone top room for >= 12px clearance.
      const topTightZone = geom.zones.find((z) => s.lo >= z.rect.x0 && s.hi <= z.rect.x1 && s.at > z.rect.y0 && s.at - L.labelGap - compact.h < z.rect.y0 + 12);
      if (topTightZone && (state.zoneExtraTop[topTightZone.zi] ?? 0) < 36) {
        growth.push({ axis: 'zoneExtraTop', index: topTightZone.zi, amount: Math.ceil(zTopNeed(topTightZone, s, L, compact)) });
        stuck.push(e);
        continue;
      }
      const nearRow = geom.rowGaps.find((g) => g.lo <= s.at && s.at <= g.hi);
      if (nearRow) {
        growth.push({ axis: 'rowExtra', index: nearRow.index, amount: compact.h + L.labelGap + 12 });
      } else if (s.at - L.labelGap - single.h < 4) {
        growth.push({ axis: 'padTop', index: 0, amount: single.h + L.labelGap + 6 });
      } else if (s.at + L.labelGap + single.h > geom.H - 4) {
        growth.push({ axis: 'padBottom', index: 0, amount: single.h + L.labelGap + 6 });
      } else if (geom.rowGaps.length) {
        const closest = geom.rowGaps.reduce((a, b) => (Math.abs((b.lo + b.hi) / 2 - s.at) < Math.abs((a.lo + a.hi) / 2 - s.at) ? b : a));
        growth.push({ axis: 'rowExtra', index: closest.index, amount: compact.h + L.labelGap + 12 });
      } else {
        growth.push({ axis: 'padTop', index: 0, amount: single.h + L.labelGap + 6 });
      }
      stuck.push(e);
    }
  }
  return { list, badges, grow: growth, stuck };
}

const EDGE_LEGEND = [
  ['flow', 'Request'],
  ['control', 'Identity / control'],
  ['telemetry', 'Telemetry'],
  ['attack', 'Attack step'],
  ['blocked', 'Blocked'],
];
const ROLE_LEGEND = [
  ['control', 'Security control'],
  ['data', 'Data store'],
  ['attacker', 'Attacker / unapproved'],
  ['actor', 'Actor'],
];
const ZONE_LEGEND = [
  ['vnet', 'Virtual network'],
  ['subnet', 'Subnet'],
  ['trust', 'Trust boundary'],
  ['group', 'Logical group'],
];

function layoutLegend(spec, geom, L) {
  const usedKinds = new Set(spec.edges.map((e) => e.kind));
  const usedRoles = new Set([...spec.nodes.values()].map((n) => n.role));
  const usedZones = new Set(spec.zones.map((z) => z.kind));

  const rawItems = [];
  for (const [key, label] of EDGE_LEGEND) {
    if (usedKinds.has(key)) rawItems.push({ type: 'edge', key, label, swatchW: 22 });
  }
  for (const [key, label] of ROLE_LEGEND) {
    if (usedRoles.has(key)) rawItems.push({ type: 'role', key, label, swatchW: 16 });
  }
  const hasTypedZone = usedZones.has('vnet') || usedZones.has('subnet') || usedZones.has('trust');
  for (const [key, label] of ZONE_LEGEND) {
    if (!usedZones.has(key)) continue;
    if (key === 'group' && !hasTypedZone) continue;
    rawItems.push({ type: 'zone', key, label, swatchW: 16 });
  }
  if (!rawItems.length) return null;

  const rowGap = 6;
  const swatchGap = 6;
  const ruleY = geom.H + 4;
  let y = ruleY + 12;
  const items = [];

  if (L.flow === 'y') {
    // Narrow legend: fill the 2-column grid in reading order without empty intermediate right cells,
    // placing any full-width item cleanly on its own row after paired items.
    const col0 = L.margin;
    const col1 = Math.round(geom.W / 2);
    const colW = col1 - col0 - 6;
    const measured = rawItems.map((item) => {
      const textW = Math.ceil(textWidth(item.label, L.fs.legend, '400'));
      return { ...item, width: item.swatchW + swatchGap + textW };
    });
    const paired = measured.filter((it) => it.width <= colW);
    const fullRow = measured.filter((it) => it.width > colW);
    let col = 0;
    for (const item of paired) {
      const x = col === 0 ? col0 : col1;
      items.push({ ...item, x, y, textX: x + item.swatchW + swatchGap });
      if (col === 1) {
        col = 0;
        y += L.lh.legend + rowGap;
      } else {
        col = 1;
      }
    }
    if (col === 1) {
      col = 0;
      y += L.lh.legend + rowGap;
    }
    for (const item of fullRow) {
      items.push({ ...item, x: col0, y, textX: col0 + item.swatchW + swatchGap });
      y += L.lh.legend + rowGap;
    }
    const bottom = y - rowGap + L.margin;
    return { ruleY, items, bottom };
  }

  const itemGap = 18;
  const maxX = geom.W - L.margin;
  let x = L.margin;
  for (const item of rawItems) {
    const textW = Math.ceil(textWidth(item.label, L.fs.legend, '400'));
    const width = item.swatchW + swatchGap + textW;
    if (x > L.margin && x + width > maxX) {
      x = L.margin;
      y += L.lh.legend + rowGap;
    }
    items.push({ ...item, x, y, width, textX: x + item.swatchW + swatchGap });
    x += width + itemGap;
  }
  return { ruleY, items, bottom: y + L.lh.legend + L.margin };
}

const zTopNeed = (z, s, L, shape) => Math.max(6, (z.rect.y0 + 12) - (s.at - L.labelGap - shape.h) + 2);
const what = (e) => `${e.label ? `the label "${e.label}"` : `the step ${e.step} number`} on edge "${e.from}" -> "${e.to}"`;
