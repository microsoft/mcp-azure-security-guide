// Spec parsing and layout: grid placement, text wrapping, zone label tabs, and
// edge label pills. The result is a scene of plain numbers that svg.mjs draws.

import { routeEdges, segments } from './route.mjs';

export class DiagramError extends Error {
  name = 'DiagramError';
}

export const ROLES = ['actor', 'attacker', 'component', 'control', 'data', 'boundary-note'];
export const KINDS = ['flow', 'attack', 'blocked', 'control', 'telemetry'];
// Attack steps: these kinds carry a step number.
const STEP_KINDS = ['attack', 'blocked'];

// Values both layouts share; each layout below lists only what differs.
const SHARED = {
  padX: 12, minH: 48, lid: 8, zonePad: 12, lane: 10,
  tabPadX: 7, tabPadY: 3, tabGap: 10, tabClear: 10, pillPadX: 8, pillPadY: 3,
  // a step number's gap to its label text, and a blocked edge's gap to its target
  stepGap: 6, stopGap: 6,
  // routing: port stub, corner radius, port inset from corners, port pitch, and
  // where a wide straight edge into a zone's top runs (fraction of its width)
  stub: 14, radius: 10, inset: 14, pitch: 28, spine: 0.75, spineMin: 200,
  // routing costs, in px of path length
  bend: 60, tight: 30, cross: 60, overlap: 8, near: 10, zoneCross: 40, away: 80,
};

const LAYOUTS = {
  wide: {
    ...SHARED, flow: 'x', target: 800, minNode: 120, maxNode: 220,
    fs: { label: 15, body: 14, tab: 13 }, lh: { label: 19, body: 18, tab: 16 },
    padY: 11, bullet: 12, margin: 14, gap: 36, rowGap: 32, corridor: 28, tabInset: 7, arrow: 10,
  },
  narrow: {
    ...SHARED, flow: 'y', width: 360, minNode: 96,
    fs: { label: 15, body: 15, tab: 15 }, lh: { label: 19, body: 19, tab: 18 },
    padY: 10, bullet: 13, margin: 8, gap: 24, rowGap: 30, corridor: 24, tabInset: 6, arrow: 11,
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

// A character outside the table counts as a full em.
export function textWidth(text, size, weight) {
  let em = 0;
  for (const ch of text) em += EM[weight].get(ch) ?? 1;
  return em * size * 1.04;
}

// Words split on spaces; a lone "/", "&", "-", or dash stays with the word before
// it, so no line starts with one.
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

// Wrap to the fewest lines that fit `width`, evening out the line lengths (the
// narrowest width that keeps that many lines), unless the plain wrap breaks
// after punctuation more often, which keeps phrases such as "MCP Server –" whole.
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
  const clean = (ls) => ls.slice(0, -1).filter((line) => /[,;:)/&\u2013\u2014-]$/.test(line)).length;
  return clean(lines) > clean(even) ? lines : even;
}

// ---------------------------------------------------------------- spec parsing

const SPEC_KEYS = ['title', 'description', 'grid', 'narrow', 'nodes', 'zones', 'edges'];
const NODE_KEYS = ['id', 'label', 'sublabel', 'items', 'role'];
const ZONE_KEYS = ['label', 'nodes'];
const EDGE_KEYS = ['from', 'to', 'label', 'kind', 'twoWay', 'step'];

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
    const sublabel = n.sublabel === undefined ? [] : Array.isArray(n.sublabel) ? n.sublabel : [n.sublabel];
    nodes.set(n.id, {
      id: n.id,
      role,
      label: text(n.label, `node "${n.id}" label`),
      sublabel: sublabel.map((s) => text(s, `node "${n.id}" sublabel`)),
      items: list(n.items, `node "${n.id}" items`).map((s) => text(s, `node "${n.id}" item`)),
    });
  }
  if (!nodes.size) fail('nodes must be a non-empty array');

  const zones = list(raw.zones, 'zones').map((z, zi) => {
    keys(z, ZONE_KEYS, `zone ${zi + 1}`);
    const label = text(z.label, `zone ${zi + 1} label`);
    const members = list(z.nodes, `zone "${label}" nodes`);
    for (const id of members) if (!nodes.has(id)) fail(`zone "${label}" lists "${id}", which is not a node id`);
    if (new Set(members).size !== members.length) fail(`zone "${label}" lists a node twice`);
    return { zi, label, nodes: members };
  });

  let steps = 0;
  const edges = list(raw.edges, 'edges').map((e, i) => {
    keys(e, EDGE_KEYS, `edge ${i + 1}`);
    for (const end of ['from', 'to']) if (!nodes.has(e[end])) fail(`edge ${i + 1} ${end} "${e[end]}" is not a node id`);
    if (e.from === e.to) fail(`edge ${i + 1} starts and ends at "${e.from}"`);
    const kind = e.kind ?? 'flow';
    if (!KINDS.includes(kind)) fail(`edge ${i + 1} has kind "${kind}"; use ${KINDS.join(', ')}`);
    if (e.twoWay !== undefined && typeof e.twoWay !== 'boolean') fail(`edge ${i + 1} twoWay must be true or false`);
    if (kind === 'blocked' && e.twoWay) fail(`edge ${i + 1} is blocked, so it cannot be twoWay`);
    const numbered = STEP_KINDS.includes(kind);
    if (e.step !== undefined && !numbered) fail(`edge ${i + 1} has a step, but only attack and blocked edges carry step numbers`);
    if (e.step !== undefined && !(Number.isInteger(e.step) && e.step > 0)) fail(`edge ${i + 1} step must be a whole number from 1`);
    if (numbered) steps += 1;
    return {
      i,
      from: e.from,
      to: e.to,
      kind,
      label: e.label === undefined ? '' : text(e.label, `edge ${i + 1} label`),
      twoWay: e.twoWay === true,
      // An explicit step, else the edge's position among the attack steps.
      step: numbered ? (e.step ?? steps) : null,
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

// --------------------------------------------------------------------- layout

export function layoutDiagram(spec, mode) {
  const L = LAYOUTS[mode];
  const where = `${spec.name}, ${mode} layout`;
  const state = { colExtra: [], rowExtra: [], tabLines: [], tabFixed: [] };
  let stuck = [];
  for (let pass = 0; pass < 16; pass++) {
    const geom = place(spec, mode, L, state, where);
    const paths = routeEdges(geom, spec.edges, L);
    const lost = paths.findIndex((path) => !path);
    if (lost >= 0) {
      const e = spec.edges[lost];
      throw new DiagramError(`${where}: no route for edge "${e.from}" -> "${e.to}". Leave an empty grid cell between the nodes, or move them.`);
    }
    const tabs = placeTabs(geom, paths, L, state);
    if (tabs.request) {
      state.tabLines[tabs.request.zi] = tabs.request.lines;
      if (tabs.request.fixed) state.tabFixed[tabs.request.zi] = true;
      continue;
    }
    const pills = placePills(spec, geom, paths, tabs.list, L, where);
    if (pills.stuck.length) {
      // Grow each gap once per pass, by the largest amount any label asked for.
      const most = { colExtra: [], rowExtra: [] };
      for (const g of pills.grow) most[g.axis][g.index] = Math.max(most[g.axis][g.index] ?? 0, g.amount);
      for (const axis of Object.keys(most)) most[axis].forEach((amount, index) => (state[axis][index] = (state[axis][index] ?? 0) + amount));
      stuck = pills.stuck;
      continue;
    }
    return {
      mode,
      L,
      W: geom.W,
      H: geom.H,
      nodes: geom.nodeList,
      zones: geom.zones.map((z, k) => ({ label: z.label, rect: z.rect, tab: tabs.list[k] })),
      edges: spec.edges.map((e, i) => ({ ...e, points: paths[i].points, pill: pills.list[i] ?? null, badge: pills.badges[i] ?? null })),
    };
  }
  const names = stuck.map(what).join(', ');
  throw new DiagramError(`${where}: no room for ${names} after 16 layout passes. Shorten the labels or leave more empty grid cells.`);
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
    return { ...z, box };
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
  const tabHeight = (z) => (state.tabLines[z.zi] ?? 1) * L.lh.tab + 2 * L.tabPadY;
  const edgeOf = { left: 'c0', right: 'c1', top: 'r0', bottom: 'r1' };
  const ext = (z, side) => {
    const own = side === 'top' ? L.tabInset + tabHeight(z) + L.tabGap : L.zonePad;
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

  // Columns: node columns share one width; empty columns are narrow corridors.
  const gapsX = Array.from({ length: nCols - 1 }, (_, i) => gapX(i));
  let left = L.margin + outer('left', 0);
  const right = L.margin + outer('right', nCols - 1);
  const nodeCols = usedCol.filter(Boolean).length;
  const fixed = left + right + gapsX.reduce((s, g) => s + g, 0) + (nCols - nodeCols) * L.corridor;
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
    x += colW[c] + (gapsX[c] ?? 0);
  }
  const W = L.width ?? colX[nCols - 1] + colW[nCols - 1] + right;

  // Rows: a row is as tall as its tallest node; a node fills its rows.
  const blocks = new Map();
  for (const [id, a] of areas) blocks.set(id, nodeBlock(spec.nodes.get(id), colX[a.c1] + colW[a.c1] - colX[a.c0], L, where));
  const gapsY = Array.from({ length: nRows - 1 }, (_, j) => gapY(j));
  const rowH = usedRow.map((u) => (u ? L.minH : L.corridor));
  for (const [id, a] of areas) if (a.r0 === a.r1) rowH[a.r0] = Math.max(rowH[a.r0], blocks.get(id).height);
  for (const [id, a] of areas) {
    if (a.r0 === a.r1) continue;
    let total = 0;
    for (let r = a.r0; r <= a.r1; r++) total += rowH[r] + (r < a.r1 ? gapsY[r] : 0);
    if (blocks.get(id).height > total) rowH[a.r1] += blocks.get(id).height - total;
  }
  const top = L.margin + outer('top', 0);
  const rowY = [];
  for (let r = 0, y = top; r < nRows; r++) {
    rowY[r] = y;
    y += rowH[r] + (gapsY[r] ?? 0);
  }
  const H = rowY[nRows - 1] + rowH[nRows - 1] + L.margin + outer('bottom', nRows - 1);

  const cellRect = (a) => ({ x0: colX[a.c0], y0: rowY[a.r0], x1: colX[a.c1] + colW[a.c1], y1: rowY[a.r1] + rowH[a.r1] });
  const nodes = new Map();
  for (const [id, a] of areas) nodes.set(id, { ...spec.nodes.get(id), rect: cellRect(a), block: blocks.get(id) });
  const nodeList = [...spec.nodes.keys()].map((id) => nodes.get(id));
  const placedZones = zones.map((z) => {
    const r = cellRect(z.box);
    return { zi: z.zi, label: z.label, rect: { x0: r.x0 - ext(z, 'left'), y0: r.y0 - ext(z, 'top'), x1: r.x1 + ext(z, 'right'), y1: r.y1 + ext(z, 'bottom') } };
  });

  // Lanes run through the middle of the free channel between cells and through
  // corridors (empty columns and rows). Routes stay inside the grid.
  const xLanes = [];
  const yLanes = [];
  const colGaps = [];
  const rowGaps = [];
  for (let c = 0; c < nCols; c++) {
    if (!usedCol[c]) xLanes.push(Math.round(colX[c] + colW[c] / 2));
    if (c + 1 < nCols) {
      colGaps.push({ index: c, lo: colX[c] + colW[c], hi: colX[c + 1] });
      if (usedCol[c] && usedCol[c + 1]) xLanes.push(Math.round((colX[c] + colW[c] + outer('right', c) + colX[c + 1] - outer('left', c + 1)) / 2));
    }
  }
  for (let r = 0; r < nRows; r++) {
    if (!usedRow[r]) yLanes.push(Math.round(rowY[r] + rowH[r] / 2));
    if (r + 1 < nRows) {
      rowGaps.push({ index: r, lo: rowY[r] + rowH[r], hi: rowY[r + 1] });
      if (usedRow[r] && usedRow[r + 1]) yLanes.push(Math.round((rowY[r] + rowH[r] + outer('bottom', r) + rowY[r + 1] - outer('top', r + 1)) / 2));
    }
  }

  const grown = (r, by) => ({ x0: r.x0 - by, y0: r.y0 - by, x1: r.x1 + by, y1: r.y1 + by });
  const far = 1e6;
  const obstacles = [
    ...nodeList.map((n) => ({ id: n.id, ...grown(n.rect, L.stub - 2) })),
    { id: 'frame', x0: -far, y0: -far, x1: L.margin, y1: far },
    { id: 'frame', x0: W - L.margin, y0: -far, x1: far, y1: far },
    { id: 'frame', x0: -far, y0: -far, x1: far, y1: L.margin },
    { id: 'frame', x0: -far, y0: H - L.margin, x1: far, y1: far },
  ];
  for (const z of placedZones) {
    if (state.tabFixed[z.zi]) obstacles.push({ id: `tab-${z.zi}`, ...grown(fixedTab(z, L).rect, 4) });
  }
  return {
    W, H, nodes, nodeList, zones: placedZones, xLanes, yLanes, colGaps, rowGaps, obstacles,
    colCentres: colX.map((x, c) => x + colW[c] / 2),
    rowCentres: rowY.map((y, r) => y + rowH[r] / 2),
  };
}

const LIMITS = { label: 3, sublabel: 4, item: 2 };

function nodeBlock(node, width, L, where) {
  const inner = width - 2 * L.padX;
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
  for (const line of fit(node.label, L.fs.label, '600', inner, LIMITS.label, 'label')) add(line, 'label', L.fs.label, '600', L.lh.label);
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
  const lid = node.role === 'data' ? L.lid : 0;
  return { rows, text: y, lid, height: y + 2 * L.padY + lid, align: node.items.length ? 'start' : 'middle' };
}

// ----------------------------------------------------------------------- tabs

// A zone's label tab sits inside its top-left corner. When edges cross that
// corner, the tab moves to the leftmost stretch of the top edge they leave free,
// wrapping to at most one more line than the label needs across the whole zone.
// If nothing fits, the tab stays in the corner and the next pass routes edges
// around it.
function fixedTab(z, L) {
  const room = z.rect.x1 - z.rect.x0 - 2 * L.tabInset - 2 * L.tabPadX;
  return tabAt(z, z.rect.x0 + L.tabInset, balance(z.label, room, L.fs.tab, '600'), L);
}

function tabAt(z, x, lines, L) {
  const w = Math.ceil(Math.max(...lines.map((line) => textWidth(line, L.fs.tab, '600'))) + 2 * L.tabPadX);
  const h = lines.length * L.lh.tab + 2 * L.tabPadY;
  const y = z.rect.y0 + L.tabInset;
  return { lines, rect: { x0: x, y0: y, x1: x + w, y1: y + h } };
}

function placeTabs(geom, paths, L, state) {
  const segs = paths.flatMap((path) => segments(path.points));
  const list = [];
  for (const z of geom.zones) {
    if (state.tabFixed[z.zi]) {
      const tab = fixedTab(z, L);
      if (tab.lines.length > state.tabLines[z.zi]) return { request: { zi: z.zi, lines: tab.lines.length } };
      list.push(tab);
      continue;
    }
    const x0 = z.rect.x0 + L.tabInset;
    const x1 = z.rect.x1 - L.tabInset;
    const y0 = z.rect.y0 + L.tabInset;
    const most = Math.min(3, fixedTab(z, L).lines.length + 1);
    let tab = null;
    for (let n = 1; n <= most && !tab; n++) {
      const y1 = y0 + n * L.lh.tab + 2 * L.tabPadY;
      const cuts = segs
        .filter((s) => (s.vertical ? s.at > x0 - L.tabClear && s.at < x1 + L.tabClear && s.lo < y1 + 2 && s.hi > y0 - 2 : s.at > y0 - L.tabClear && s.at < y1 + L.tabClear && s.lo < x1 && s.hi > x0))
        .map((s) => (s.vertical ? [s.at - L.tabClear, s.at + L.tabClear] : [s.lo - L.tabClear, s.hi + L.tabClear]))
        .sort((a, b) => a[0] - b[0]);
      let from = x0;
      for (const [a, b] of [...cuts, [x1, x1]]) {
        const room = Math.min(a, x1) - from - 2 * L.tabPadX;
        const lines = room > 0 ? balance(z.label, room, L.fs.tab, '600') : [];
        if (lines.length && lines.length <= n && lines.every((line) => textWidth(line, L.fs.tab, '600') <= room)) {
          tab = tabAt(z, from, lines, L);
          break;
        }
        from = Math.max(from, b);
      }
    }
    if (!tab) return { request: { zi: z.zi, lines: fixedTab(z, L).lines.length, fixed: true } };
    if (tab.lines.length > (state.tabLines[z.zi] ?? 1)) return { request: { zi: z.zi, lines: tab.lines.length } };
    list.push(tab);
  }
  return { list };
}

// ---------------------------------------------------------------------- pills

const FRACTIONS = [0.5, 0.35, 0.65, 0.2, 0.8, 0.05, 0.95];
const FROM_SOURCE = [0, 0.2, 0.4, 0.6, 0.8, 1];

// A step number sits in a filled circle as tall as a line of label text. A
// number of two or more digits widens the circle into a pill.
function stepBadge(step, L) {
  const h = L.lh.body + 2;
  const w = Math.max(h, Math.ceil(textWidth(String(step), L.fs.body, '600')) + 8);
  return { w, h, inset: (L.lh.body + 2 * L.pillPadY - h) / 2 };
}

// Pill sizes for a label on one line and on two. A step number takes the left
// end of the pill and pushes the text right; textX is the text's centre.
function pillShapes(label, L, badge) {
  const left = badge ? badge.inset + badge.w + L.stepGap : L.pillPadX;
  const shape = (lines) => {
    const w = Math.ceil(left + Math.max(...lines.map((line) => textWidth(line, L.fs.body, '400'))) + L.pillPadX);
    return { lines, w, h: lines.length * L.lh.body + 2 * L.pillPadY, textX: left + (w - left - L.pillPadX) / 2 };
  };
  const shapes = [shape([label])];
  const tokens = words(label);
  let best = null;
  for (let k = 1; k < tokens.length; k++) {
    const lines = [tokens.slice(0, k).join(' '), tokens.slice(k).join(' ')];
    const w = Math.max(...lines.map((line) => textWidth(line, L.fs.body, '400')));
    if (!best || w < best.w) best = { lines, w };
  }
  if (best) shapes.push(shape(best.lines));
  return shapes;
}

const hits = (r, s) => (s.vertical ? r.x0 < s.at && s.at < r.x1 && s.lo < r.y1 && s.hi > r.y0 : r.y0 < s.at && s.at < r.y1 && s.lo < r.x1 && s.hi > r.x0);
const overlaps = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const grow = (r, by) => ({ x0: r.x0 - by, y0: r.y0 - by, x1: r.x1 + by, y1: r.y1 + by });

// An edge label sits on a pill centred on its line, on the edge's longest
// straight segment first, clear of arrowheads and bends. On a vertical segment
// the pill may sit beside the line instead, which suits a pair of parallel
// edges. An attack step's number sits at the left end of its label pill. With
// no label, the number sits on the line, as near the source as it fits. Neither
// covers a node, a tab, another pill or number, another edge, or a zone border.
function placePills(spec, geom, paths, tabs, L, where) {
  const blocks = [...geom.nodeList.map((n) => grow(n.rect, 4)), ...tabs.map((t) => grow(t.rect, 4))];
  const segs = paths.map((path) => segments(path.points));
  const list = [];
  const badges = [];
  const placed = [];
  const growth = [];
  const stuck = [];
  for (const e of spec.edges) {
    if (!e.label && !e.step) continue;
    const badge = e.step ? stepBadge(e.step, L) : null;
    const near = !e.label;
    const own = segs[e.i];
    const points = paths[e.i].points;
    const others = segs.flatMap((s, j) => (j === e.i ? [] : s));
    const shapes = near ? [{ lines: [], w: badge.w, h: badge.h }] : pillShapes(e.label, L, badge);
    const free = (r, host) =>
      r.x0 >= 2 && r.y0 >= 2 && r.x1 <= geom.W - 2 && r.y1 <= geom.H - 2 &&
      !blocks.some((b) => overlaps(b, r)) &&
      !placed.some((p) => overlaps(grow(p, 4), r)) &&
      !geom.zones.some((z) => overlaps(z.rect, r) && !(r.x0 >= z.rect.x0 + 3 && r.x1 <= z.rect.x1 - 3 && r.y0 >= z.rect.y0 + 3 && r.y1 <= z.rect.y1 - 3)) &&
      !others.some((s) => hits(grow(r, 2), s)) &&
      !own.some((s) => s !== host && hits(grow(r, 2), s));
    const ranges = own.map((s) => {
      const [p, q] = [points[s.k], points[s.k + 1]];
      const forward = s.vertical ? q[1] > p[1] : q[0] > p[0];
      const head = s.k === 0 ? (e.twoWay ? L.arrow : 0) + 12 : L.radius + 6;
      const tail = s.k === own.length - 1 ? L.arrow + 12 : L.radius + 6;
      return { s, forward, u0: s.lo + (forward ? head : tail), u1: s.hi - (forward ? tail : head) };
    }).sort((a, b) => (near ? a.s.k - b.s.k : b.s.hi - b.s.lo - (a.s.hi - a.s.lo) || a.s.k - b.s.k));
    let found = null;
    search: for (const shape of shapes) {
      for (const mode of near ? ['on'] : ['on', 'right', 'left']) {
        for (const { s, forward, u0, u1 } of ranges) {
          if (mode !== 'on' && !s.vertical) continue;
          const extent = s.vertical ? shape.h : shape.w;
          if (u1 - u0 < extent) continue;
          for (const f of near ? FROM_SOURCE : FRACTIONS) {
            const t = f * (u1 - u0 - extent);
            const c = near && !forward ? u1 - extent / 2 - t : u0 + extent / 2 + t;
            const x0 = s.vertical ? (mode === 'on' ? s.at - shape.w / 2 : mode === 'right' ? s.at + 6 : s.at - 6 - shape.w) : c - shape.w / 2;
            const y0 = s.vertical ? c - shape.h / 2 : s.at - shape.h / 2;
            const r = { x0: Math.round(x0), y0: Math.round(y0), x1: Math.round(x0) + shape.w, y1: Math.round(y0) + shape.h };
            if (free(r, mode === 'on' ? s : null)) {
              found = { shape, rect: r };
              break search;
            }
          }
        }
      }
    }
    if (found) {
      const r = found.rect;
      if (near) {
        badges[e.i] = { rect: r };
      } else {
        list[e.i] = { lines: found.shape.lines, rect: r, textX: r.x0 + found.shape.textX };
        if (badge) {
          const y0 = (r.y0 + r.y1 - badge.h) / 2;
          badges[e.i] = { rect: { x0: r.x0 + badge.inset, y0, x1: r.x0 + badge.inset + badge.w, y1: y0 + badge.h } };
        }
      }
      placed.push(r);
      continue;
    }
    // No room: lengthen the gaps that the edge's longest segment crosses, or its
    // first segment for a step number with no label.
    const { s, u0, u1 } = ranges[0];
    const extent = s.vertical ? shapes[0].h : shapes[0].w;
    const short = extent - (u1 - u0);
    const gaps = (s.vertical ? geom.rowGaps : geom.colGaps).filter((g) => g.hi > s.lo && g.lo < s.hi);
    if (!gaps.length) throw new DiagramError(`${where}: no room for ${what(e)}. Shorten the label or move the nodes apart.`);
    const amount = Math.ceil((short > 0 ? short : extent + 8) / gaps.length);
    for (const g of gaps) growth.push({ axis: s.vertical ? 'rowExtra' : 'colExtra', index: g.index, amount });
    stuck.push(e);
  }
  return { list, badges, grow: growth, stuck };
}

const what = (e) => `${e.label ? `the label "${e.label}"` : `the step ${e.step} number`} on edge "${e.from}" -> "${e.to}"`;
