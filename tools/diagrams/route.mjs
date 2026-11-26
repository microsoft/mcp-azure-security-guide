// Orthogonal edge routing.
//
// Edges travel along lanes (the free channels between grid cells, and empty
// columns and rows) and along their own port lines. Each edge is a shortest path
// on that grid of candidate lines, found with Dijkstra. The cost counts length,
// bends, crossings, lines shared with or crowding other edges, and zone borders
// crossed.
//
// Two passes: the first routes each edge on its own to pick the node sides it
// leaves and enters; then ports are spread along each side so straight edges
// stay straight, and edges that fan out from one side share a trunk; the second
// pass routes every edge again between those fixed ports, avoiding the others.

const DX = [1, 0, -1, 0];
const DY = [0, 1, 0, -1];
const opposite = (d) => (d + 2) % 4;
const centre = (r) => [(r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2];

export function routeEdges(geom, edges, L) {
  const free = routeAll(geom, edges, L, null);
  if (free.some((path) => !path)) return free;
  return routeAll(geom, edges, L, assignPorts(geom, edges, free, L));
}

export function segments(points) {
  const out = [];
  for (let k = 0; k + 1 < points.length; k++) {
    const [ax, ay] = points[k];
    const [bx, by] = points[k + 1];
    const vertical = ax === bx;
    out.push({
      k,
      vertical,
      at: vertical ? ax : ay,
      lo: vertical ? Math.min(ay, by) : Math.min(ax, bx),
      hi: vertical ? Math.max(ay, by) : Math.max(ax, bx),
    });
  }
  return out;
}

function routeAll(geom, edges, L, ports) {
  const span = (e) => {
    const [ax, ay] = centre(geom.nodes.get(e.from).rect);
    const [bx, by] = centre(geom.nodes.get(e.to).rect);
    return Math.abs(ax - bx) + Math.abs(ay - by);
  };
  const order = edges.map((_, i) => i).sort((a, b) => span(edges[a]) - span(edges[b]) || a - b);
  const done = [];
  const paths = [];
  for (const i of order) {
    const e = edges[i];
    const starts = ports ? [ports[i].from] : sidePorts(geom, e.from, e.to, L, true);
    const ends = ports ? [ports[i].to] : sidePorts(geom, e.to, e.from, L, false);
    const mate = (j) =>
      Boolean(ports) && ['from', 'to'].some((end) => ports[i][end].bundle !== null && ports[i][end].bundle === ports[j][end].bundle);
    const others = ports ? done.map((d) => ({ segs: d.segs, mate: mate(d.i) })) : [];
    paths[i] = search(geom, starts, ends, others, L);
    if (paths[i]) done.push({ i, segs: segments(paths[i].points) });
  }
  return paths;
}

function makePort(rect, side, t, L, cost, bundle) {
  const x = side === 0 ? rect.x1 : side === 2 ? rect.x0 : t;
  const y = side === 1 ? rect.y1 : side === 3 ? rect.y0 : t;
  return { side, x, y, sx: x + DX[side] * L.stub, sy: y + DY[side] * L.stub, cost, bundle };
}

// First pass: candidate ports at the straight-line position when a side faces
// the other node, and otherwise at the centre of each grid column (or row) the
// side spans, the side centre winning ties. Sides facing away cost extra. So
// does leaving across the reading direction (left to right in the wide layout,
// top to bottom in the narrow one) when the two nodes are apart along it, which
// keeps a fan-out on one side, where it shares a trunk.
function sidePorts(geom, id, otherId, L, leaving) {
  const rect = geom.nodes.get(id).rect;
  const other = geom.nodes.get(otherId).rect;
  const [cx, cy] = centre(rect);
  const [ox, oy] = centre(other);
  const apart = L.flow === 'x' ? rect.x1 <= other.x0 || other.x1 <= rect.x0 : rect.y1 <= other.y0 || other.y1 <= rect.y0;
  return [0, 1, 2, 3].flatMap((side) => {
    const toward = DX[side] * (ox - cx) + DY[side] * (oy - cy);
    const across = leaving && apart && toward > 0 && (side % 2 === 0) !== (L.flow === 'x');
    const cost = (toward < 0 ? L.away : 0) + (across ? L.away : 0);
    const straight = straightPref(geom, id, rect, side, otherId, other, opposite(side), L);
    if (straight !== null) return [makePort(rect, side, Math.round(straight), L, cost, null)];
    const alongY = side % 2 === 0;
    const mid = alongY ? cy : cx;
    const [lo, hi] = alongY ? [rect.y0 + L.inset, rect.y1 - L.inset] : [rect.x0 + L.inset, rect.x1 - L.inset];
    const spots = [...new Set([mid, ...(alongY ? geom.rowCentres : geom.colCentres).filter((t) => t >= lo && t <= hi)].map(Math.round))];
    return spots.map((t) => makePort(rect, side, t, L, cost + 0.05 * Math.abs(t - mid), null));
  });
}

function search(geom, starts, ends, others, L) {
  const obstacles = geom.obstacles;
  const xs = [...new Set([...geom.xLanes, ...starts.map((p) => p.sx), ...ends.map((p) => p.sx)])].sort((a, b) => a - b);
  const ys = [...new Set([...geom.yLanes, ...starts.map((p) => p.sy), ...ends.map((p) => p.sy)])].sort((a, b) => a - b);
  const nx = xs.length;
  const ny = ys.length;
  const blocked = new Uint8Array(nx * ny);
  for (let yi = 0; yi < ny; yi++) {
    for (let xi = 0; xi < nx; xi++) {
      const x = xs[xi];
      const y = ys[yi];
      blocked[yi * nx + xi] = obstacles.some((o) => o.x0 < x && x < o.x1 && o.y0 < y && y < o.y1) ? 1 : 0;
    }
  }
  const TERMINAL = nx * ny * 4;
  const best = new Map();
  const parent = new Map();
  const heap = new Heap();
  let seq = 0;
  const relax = (cost, key, from) => {
    if (cost >= (best.get(key) ?? Infinity)) return;
    best.set(key, cost);
    parent.set(key, from);
    heap.push([cost, seq++, key]);
  };
  const vertex = (x, y) => ys.indexOf(y) * nx + xs.indexOf(x);
  starts.forEach((p, si) => {
    const v = vertex(p.sx, p.sy);
    if (!blocked[v]) relax(p.cost + L.stub, v * 4 + p.side, -1 - si);
  });
  const goals = new Map();
  ends.forEach((q, ei) => {
    const v = vertex(q.sx, q.sy);
    if (!blocked[v]) goals.set(v, [...(goals.get(v) ?? []), ei]);
  });
  const cache = new Map();
  while (heap.size) {
    const [cost, , key] = heap.pop();
    if (cost > best.get(key)) continue;
    if (key >= TERMINAL) return trace(key - TERMINAL);
    const v = key >> 2;
    const d = key & 3;
    const xi = v % nx;
    const yi = (v - xi) / nx;
    for (const ei of goals.get(v) ?? []) {
      const q = ends[ei];
      const inward = opposite(q.side);
      let turn = d === inward ? 0 : L.bend + L.tight;
      // A bend just before the port leaves too little straight line for the arrowhead.
      const up = parent.get(key);
      if (!turn && up >= 0 && (up & 3) !== inward) {
        const pv = up >> 2;
        if (Math.abs(xs[pv % nx] - q.x) + Math.abs(ys[Math.floor(pv / nx)] - q.y) < L.arrow + 8) turn = 2 * L.tight;
      }
      relax(cost + L.stub + q.cost + turn, TERMINAL + ei, key);
    }
    for (let nd = 0; nd < 4; nd++) {
      if (nd === opposite(d)) continue;
      const nxi = xi + DX[nd];
      const nyi = yi + DY[nd];
      if (nxi < 0 || nyi < 0 || nxi >= nx || nyi >= ny) continue;
      const nv = nyi * nx + nxi;
      if (blocked[nv]) continue;
      const ck = v * 4 + nd;
      let step = cache.get(ck);
      if (step === undefined) {
        step = segmentCost(xs[xi], ys[yi], xs[nxi], ys[nyi], obstacles, others, geom.zones, L);
        cache.set(ck, step);
      }
      if (step === Infinity) continue;
      let turn = nd === d ? 0 : L.bend;
      if (turn && parent.get(key) < 0) turn += L.tight;
      relax(cost + step + turn, nv * 4 + nd, key);
    }
  }
  return null;

  function trace(ei) {
    const q = ends[ei];
    const points = [[q.x, q.y]];
    let key = parent.get(TERMINAL + ei);
    let si = 0;
    while (key >= 0) {
      const v = key >> 2;
      points.push([xs[v % nx], ys[Math.floor(v / nx)]]);
      const up = parent.get(key);
      if (up < 0) si = -1 - up;
      key = up;
    }
    const p = starts[si];
    points.push([p.x, p.y]);
    points.reverse();
    return { points: simplify(points), fromSide: p.side, toSide: q.side };
  }
}

function segmentCost(ax, ay, bx, by, obstacles, others, zones, L) {
  const vertical = ax === bx;
  const at = vertical ? ax : ay;
  const lo = vertical ? Math.min(ay, by) : Math.min(ax, bx);
  const hi = vertical ? Math.max(ay, by) : Math.max(ax, bx);
  for (const o of obstacles) {
    const hit = vertical
      ? o.x0 < at && at < o.x1 && lo < o.y1 && hi > o.y0
      : o.y0 < at && at < o.y1 && lo < o.x1 && hi > o.x0;
    if (hit) return Infinity;
  }
  let cost = hi - lo;
  for (const other of others) {
    for (const s of other.segs) {
      if (s.vertical === vertical) {
        const shared = Math.min(hi, s.hi) - Math.max(lo, s.lo);
        if (shared <= 0) continue;
        const apart = Math.abs(s.at - at);
        if (apart < 1) cost += other.mate ? -0.3 * shared : L.overlap * shared;
        else if (apart < L.near && !other.mate) cost += (L.overlap / 2) * shared;
      } else if (s.at > lo && s.at < hi && at > s.lo && at < s.hi) {
        cost += L.cross;
      }
    }
  }
  for (const z of zones) {
    const r = z.rect;
    if (vertical ? r.x0 < at && at < r.x1 : r.y0 < at && at < r.y1) {
      const [e0, e1] = vertical ? [r.y0, r.y1] : [r.x0, r.x1];
      if (lo < e0 && e0 < hi) cost += L.zoneCross;
      if (lo < e1 && e1 < hi) cost += L.zoneCross;
    }
  }
  return cost;
}

function simplify(points) {
  const out = [];
  for (const p of points) {
    const last = out[out.length - 1];
    if (last && last[0] === p[0] && last[1] === p[1]) continue;
    const prev = out[out.length - 2];
    if (prev && ((prev[0] === last[0] && last[0] === p[0]) || (prev[1] === last[1] && last[1] === p[1]))) out.pop();
    out.push(p);
  }
  return out;
}

// Spread the ports on each node side. An end that can run straight to the facing
// side of its other node is strong: it keeps its position and the rest move
// around it. A weak end starts where the first pass put it. Unlabelled ends of
// the same kind that want the same spot, leaving (or entering) the same side,
// share one port, so a fan-out draws as a trunk that splits.
function assignPorts(geom, edges, paths, L) {
  const ends = edges.flatMap((e, i) => [
    { i, end: 'from', node: e.from, other: e.to, side: paths[i].fromSide, otherSide: paths[i].toSide, at: paths[i].points[0], e },
    { i, end: 'to', node: e.to, other: e.from, side: paths[i].toSide, otherSide: paths[i].fromSide, at: paths[i].points.at(-1), e },
  ]);
  const groups = new Map();
  for (const end of ends) {
    const key = `${end.node}|${end.side}`;
    groups.set(key, [...(groups.get(key) ?? []), end]);
  }
  const ports = edges.map(() => ({}));
  for (const [key, group] of groups) {
    const rect = geom.nodes.get(group[0].node).rect;
    const side = group[0].side;
    const alongY = side % 2 === 0;
    const lo = (alongY ? rect.y0 : rect.x0) + L.inset;
    const hi = (alongY ? rect.y1 : rect.x1) - L.inset;
    for (const end of group) {
      const other = geom.nodes.get(end.other).rect;
      const straight = straightPref(geom, end.node, rect, side, end.other, other, end.otherSide, L);
      end.strong = straight !== null;
      end.pref = straight ?? end.at[alongY ? 1 : 0];
      end.toward = centre(other)[alongY ? 1 : 0];
      end.plain = !end.e.label && !end.e.twoWay;
    }
    // One numeric order: a straight end by its position, any other end by where
    // it heads, so branches leave a side without crossing a straight neighbour.
    const key = (u) => (u.strong ? u.pref : u.members.reduce((s, m) => s + m.toward, 0) / u.members.length);
    group.sort((a, b) => a.pref - b.pref || a.toward - b.toward || a.i - b.i);
    const units = [];
    for (const end of group) {
      const unit = end.plain && units.find((u) => u.plain && u.kind === end.e.kind && u.end === end.end && Math.abs(u.pref - end.pref) <= 1);
      if (unit) {
        unit.members.push(end);
        if (end.strong) Object.assign(unit, { strong: true, pref: end.pref });
      } else {
        units.push({ members: [end], plain: end.plain, kind: end.e.kind, end: end.end, strong: end.strong, pref: end.pref });
      }
    }
    units.sort((a, b) => key(a) - key(b) || a.pref - b.pref || a.members[0].i - b.members[0].i);
    const pos = spread(units, lo, hi, L.pitch);
    units.forEach((u, k) => {
      const bundle = u.members.length > 1 ? `${key}|${k}` : null;
      for (const m of u.members) ports[m.i][m.end] = makePort(rect, side, Math.round(pos[k]), L, 0, bundle);
    });
  }
  return ports;
}

// Where a straight edge between two facing sides can run, or null when it cannot.
function straightPref(geom, aId, a, side, bId, b, otherSide, L) {
  if (otherSide !== opposite(side)) return null;
  const alongY = side % 2 === 0;
  const [g0, g1] = side === 0 ? [a.x1, b.x0] : side === 2 ? [b.x1, a.x0] : side === 1 ? [a.y1, b.y0] : [b.y1, a.y0];
  if (g0 > g1) return null;
  const lo = Math.max(alongY ? a.y0 : a.x0, alongY ? b.y0 : b.x0) + L.inset;
  const hi = Math.min(alongY ? a.y1 : a.x1, alongY ? b.y1 : b.x1) - L.inset;
  if (lo > hi) return null;
  let free = [[lo, hi]];
  for (const o of geom.obstacles) {
    if (o.id === aId || o.id === bId || o.id === 'frame') continue;
    const [m0, m1] = alongY ? [o.x0, o.x1] : [o.y0, o.y1];
    if (m1 <= g0 || m0 >= g1) continue;
    const [c0, c1] = alongY ? [o.y0, o.y1] : [o.x0, o.x1];
    free = free.flatMap(([s, t]) => [[s, Math.min(t, c0)], [Math.max(s, c1), t]]).filter(([s, t]) => t - s >= 0);
  }
  if (!free.length) return null;
  const narrower = (alongY ? a.y1 - a.y0 : a.x1 - a.x0) <= (alongY ? b.y1 - b.y0 : b.x1 - b.x0) ? a : b;
  let want = centre(narrower)[alongY ? 1 : 0];
  // A wide straight edge that enters a zone through its top edge runs right of
  // centre, leaving the top-left corner to the zone's label tab.
  const entersZone = geom.zones.some((z) => z.rect.y0 > g0 && z.rect.y0 < g1 && z.rect.x0 <= lo && z.rect.x1 >= hi);
  if (!alongY && entersZone && hi - lo + 2 * L.inset >= L.spineMin) want = lo - L.inset + L.spine * (hi - lo + 2 * L.inset);
  if (free.some(([s, t]) => want >= s && want <= t)) return want;
  const nearest = free.reduce((p, q) => (Math.abs((q[0] + q[1]) / 2 - want) < Math.abs((p[0] + p[1]) / 2 - want) ? q : p));
  return (nearest[0] + nearest[1]) / 2;
}

// Keep ports in order inside [lo, hi], `pitch` apart where the side has room.
// Strong ports first settle among themselves (two that want the same spot split
// evenly), then weak ports fit around them; on a short side the pitch shrinks
// before a strong port gives way.
function spread(units, lo, hi, pitch) {
  const n = units.length;
  const strong = units.filter((u) => u.strong);
  const room = (count) => (count > 1 ? Math.min(pitch, (hi - lo) / (count - 1)) : 0);
  const anchors = settle(strong.map((u) => ({ pref: u.pref, strong: false })), lo, hi, room(strong.length));
  const pinned = units.map((u) => (u.strong ? { pref: anchors[strong.indexOf(u)], strong: true } : u));
  for (let step = room(n); ; step *= 0.85) {
    const pos = settle(pinned, lo, hi, step);
    if (step < 10 || pinned.every((u, k) => !u.strong || Math.abs(pos[k] - u.pref) < 0.5)) return pos;
  }
}

function settle(units, lo, hi, step) {
  const n = units.length;
  const pos = units.map((u) => Math.min(hi, Math.max(lo, u.pref)));
  const fixed = units.map((u) => u.strong);
  for (let round = 0; round < 200; round++) {
    let moved = false;
    for (let k = 1; k < n; k++) {
      const need = step - (pos[k] - pos[k - 1]);
      if (need <= 0.01) continue;
      moved = true;
      if (fixed[k - 1] && !fixed[k]) pos[k] += need;
      else if (!fixed[k - 1] && fixed[k]) pos[k - 1] -= need;
      else {
        pos[k - 1] -= need / 2;
        pos[k] += need / 2;
      }
    }
    for (let k = 0; k < n; k++) {
      if (pos[k] < lo || pos[k] > hi) {
        pos[k] = Math.min(hi, Math.max(lo, pos[k]));
        fixed[k] = true;
      }
    }
    if (!moved) break;
  }
  return pos;
}

class Heap {
  items = [];
  get size() {
    return this.items.length;
  }
  push(item) {
    const a = this.items;
    a.push(item);
    let i = a.length - 1;
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (before(a[up], a[i])) break;
      [a[up], a[i]] = [a[i], a[up]];
      i = up;
    }
  }
  pop() {
    const a = this.items;
    const top = a[0];
    const last = a.pop();
    if (a.length) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        const r = l + 1;
        let m = i;
        if (l < a.length && before(a[l], a[m])) m = l;
        if (r < a.length && before(a[r], a[m])) m = r;
        if (m === i) break;
        [a[m], a[i]] = [a[i], a[m]];
        i = m;
      }
    }
    return top;
  }
}

const before = (p, q) => p[0] < q[0] || (p[0] === q[0] && p[1] < q[1]);
