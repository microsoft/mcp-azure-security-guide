const DX = [1, 0, -1, 0];
const DY = [0, 1, 0, -1];
const opposite = (d) => (d + 2) % 4;
const centre = (r) => [(r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2];

let BUS_PAIRS = new Set();

// An unlabeled edge whose source has two or more unlabeled edges of the same kind is a bus tap.
const busKey = (e) => `${e.from}|${e.kind ?? 'flow'}`;
// Opposite edges between the same two nodes route as a parallel pair, not as a detour around each other.
const isReversePair = (a, b) => a.from === b.to && a.to === b.from;
// Only tiles that overlap across the line can carry a straight parallel pair.
const sharesLane = (geom, e) => { const a = geom.nodes.get(e.from).rect, b = geom.nodes.get(e.to).rect; return (a.x0 < b.x1 && b.x0 < a.x1) || (a.y0 < b.y1 && b.y0 < a.y1); };
const isBusMate = (a, b) => a.from === b.from && (a.kind ?? 'flow') === (b.kind ?? 'flow') && !a.label && !b.label;

export function routeEdges(geom, edges, L) {
  const unlabeled = new Map();
  for (const e of edges) if (!e.label) unlabeled.set(busKey(e), (unlabeled.get(busKey(e)) ?? 0) + 1);
  BUS_PAIRS = new Set(edges.filter((e) => !e.label && unlabeled.get(busKey(e)) >= 2).map((e) => `${e.from}|${e.to}`));
  const span = (e) => {
    const [ax, ay] = centre(geom.nodes.get(e.from).rect);
    const [bx, by] = centre(geom.nodes.get(e.to).rect);
    return Math.abs(ax - bx) + Math.abs(ay - by);
  };
  const order = edges.map((_, i) => i).sort((a, b) => span(edges[a]) - span(edges[b]) || a - b);
  const alone = [];
  const done = [];
  for (const i of order) {
    const e = edges[i];
    const others = done.map((d) => ({ segs: d.segs, mate: isBusMate(edges[d.i], e) || (L.flow === 'x' && isReversePair(edges[d.i], e) && sharesLane(geom, e)) }));
    const p = search(geom, sidePorts(geom, e.from, e.to, L, true, i), sidePorts(geom, e.to, e.from, L, false, i), others, L);
    alone[i] = p;
    if (!p) return alone;
    done.push({ i, segs: segments(p.points) });
  }
  return routeTogether(geom, edges, L, assignPorts(geom, edges, alone, L));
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

function routeTogether(geom, edges, L, ports) {
  const span = (e) => {
    const [ax, ay] = centre(geom.nodes.get(e.from).rect);
    const [bx, by] = centre(geom.nodes.get(e.to).rect);
    return Math.abs(ax - bx) + Math.abs(ay - by);
  };
  const order = edges.map((_, i) => i).sort((a, b) => span(edges[a]) - span(edges[b]) || a - b);
  const done = [];
  const paths = [];
  for (const i of order) {
    const mate = (j) => ['from', 'to'].some((end) => ports[i][end].bundle !== null && ports[i][end].bundle === ports[j][end].bundle);
    const others = done.map((d) => ({ segs: d.segs, mate: mate(d.i) }));
    paths[i] = search(geom, [ports[i].from], [ports[i].to], others, L);
    if (paths[i]) done.push({ i, segs: segments(paths[i].points) });
  }
  return paths;
}

function makePort(rect, side, t, L, cost, bundle) {
  const x = side === 0 ? rect.x1 : side === 2 ? rect.x0 : t;
  const y = side === 1 ? rect.y1 : side === 3 ? rect.y0 : t;
  return { side, x, y, sx: x + DX[side] * L.stub, sy: y + DY[side] * L.stub, cost, bundle };
}

function sidePorts(geom, id, otherId, L, leaving, edgeIndex = -1) {
  const rect = geom.nodes.get(id).rect;
  const other = geom.nodes.get(otherId).rect;
  const [cx, cy] = centre(rect);
  const [ox, oy] = centre(other);
  const apartAlongFlow = L.flow === 'x' ? rect.x1 <= other.x0 || other.x1 <= rect.x0 : rect.y1 <= other.y0 || other.y1 <= rect.y0;
  const apartY = rect.y1 <= other.y0 || other.y1 <= rect.y0;
  const hasSameRowNeighbor = (s) =>
    geom.nodeList.some((n) => {
      if (n.id === id) return false;
      const r = n.rect;
      if (r.y1 <= rect.y0 || r.y0 >= rect.y1) return false;
      // Only a neighbor in the adjacent cell (facing edge within 60 units) makes a side port awkward.
      return s === 0 ? r.x0 >= rect.x1 && r.x0 - rect.x1 <= 60 : s === 2 ? r.x1 <= rect.x0 && rect.x0 - r.x1 <= 60 : false;
    });
  const isBusTapTarget = !leaving && BUS_PAIRS.has(`${otherId}|${id}`);
  return [0, 1, 2, 3].flatMap((side) => {
    const toward = DX[side] * (ox - cx) + DY[side] * (oy - cy);
    const leavesAcrossFlow = leaving && apartAlongFlow && toward > 0 && (side % 2 === 0) !== (L.flow === 'x');
    const entersSideFromOtherRow = !leaving && L.flow === 'x' && apartY && side % 2 === 0 && hasSameRowNeighbor(side) && !isBusTapTarget;
    const cost =
      (toward < 0 ? L.detour.wrongSide : 0) +
      (leavesAcrossFlow ? L.detour.wrongSide : 0) +
      (entersSideFromOtherRow ? 140 : 0);
    const straight = straightPref(geom, id, rect, side, otherId, other, opposite(side), L, edgeIndex);
    if (straight !== null) return [makePort(rect, side, Math.round(straight), L, cost, null)];
    const alongY = side % 2 === 0;
    const mid = alongY ? cy : cx;
    const [lo, hi] = alongY ? [rect.y0 + L.inset, rect.y1 - L.inset] : [rect.x0 + L.inset, rect.x1 - L.inset];
    // Bus taps enter their target's facing side at its exact center (must-fix 1c).
    if (isBusTapTarget && ((L.flow === 'x' && alongY) || (L.flow === 'y' && !alongY))) {
      return [makePort(rect, side, Math.round(mid), L, cost, null)];
    }
    const spots = [...new Set([mid, lo, hi, ...(alongY ? geom.rowCentres : geom.colCentres).filter((t) => t >= lo && t <= hi)].map(Math.round))];
    return spots.map((t) => {
      let extra = 0.05 * Math.abs(t - mid);
      if (side === 1) {
        for (const z of geom.zones) {
          if (z.labelBox && Math.abs(z.rect.y1 - rect.y1) <= 45 && t >= z.labelBox.rect.x0 - 12 && t <= z.labelBox.rect.x1 + 12) {
            extra += L.detour.zoneBorder * 3;
          }
        }
      }
      return makePort(rect, side, t, L, cost + extra, null);
    });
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
  const bendCrampsArrowhead = (up, q) => {
    if (up < 0 || (up & 3) === opposite(q.side)) return false;
    const v = up >> 2;
    return Math.abs(xs[v % nx] - q.x) + Math.abs(ys[Math.floor(v / nx)] - q.y) < L.arrow + 8;
  };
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
      let turn = d === opposite(q.side) ? 0 : L.detour.bend + L.detour.tightBend;
      if (!turn && bendCrampsArrowhead(parent.get(key), q)) turn = 2 * L.detour.tightBend;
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
      let turn = nd === d ? 0 : L.detour.bend;
      if (turn && parent.get(key) < 0) turn += L.detour.tightBend;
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
        if (apart < 1) cost += other.mate ? -0.3 * shared : L.detour.overlapPerPx * shared;
        else if (apart < L.crowdingGap && !other.mate) cost += (shared > 24 ? L.detour.overlapPerPx : L.detour.overlapPerPx / 2) * shared;
      } else if (s.at > lo && s.at < hi && at > s.lo && at < s.hi) {
        cost += L.detour.crossing;
      }
    }
  }
  for (const z of zones) {
    const r = z.rect;
    if (vertical ? r.x0 < at && at < r.x1 : r.y0 < at && at < r.y1) {
      const [e0, e1] = vertical ? [r.y0, r.y1] : [r.x0, r.x1];
      if (lo < e0 && e0 < hi) cost += L.detour.zoneBorder;
      if (lo < e1 && e1 < hi) cost += L.detour.zoneBorder;
    }
    // Penalize hugging a container border closer than 12 units for more than 24 units.
    const overlapAlong = vertical ? Math.min(hi, r.y1) - Math.max(lo, r.y0) : Math.min(hi, r.x1) - Math.max(lo, r.x0);
    if (overlapAlong > 24) {
      const dist = vertical ? Math.min(Math.abs(at - r.x0), Math.abs(at - r.x1)) : Math.min(Math.abs(at - r.y0), Math.abs(at - r.y1));
      if (dist < 12) cost += 12 * overlapAlong;
    }
    // Strongly avoid passing within 12 units of a fixed bottom-right container label.
    if (z.labelBox) {
      const lb = z.labelBox.rect;
      const hitLabel = vertical
        ? at > lb.x0 - 12 && at < lb.x1 + 12 && lo < lb.y1 + 12 && hi > lb.y0 - 12
        : at > lb.y0 - 12 && at < lb.y1 + 12 && lo < lb.x1 + 12 && hi > lb.x0 - 12;
      if (hitLabel) cost += L.detour.zoneBorder * 6;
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
      const straight = straightPref(geom, end.node, rect, side, end.other, other, end.otherSide, L, end.i);
      end.strong = straight !== null;
      end.pref = straight ?? end.at[alongY ? 1 : 0];
      end.toward = centre(other)[alongY ? 1 : 0];
      end.canSharePort = !end.e.label;
    }
    const aim = (u) => (u.strong ? u.pref : u.members.reduce((s, m) => s + m.toward, 0) / u.members.length);
    group.sort((a, b) => a.pref - b.pref || a.toward - b.toward || a.i - b.i);
    const units = [];
    for (const end of group) {
      const tol = end.end === 'from' ? 60 : 1;
      const unit =
        end.canSharePort && units.find((u) => u.canSharePort && u.kind === end.e.kind && u.end === end.end && Math.abs(u.pref - end.pref) <= tol);
      if (unit) {
        unit.members.push(end);
        if (end.strong) Object.assign(unit, { strong: true, pref: end.pref });
      } else {
        units.push({ members: [end], canSharePort: end.canSharePort, kind: end.e.kind, end: end.end, strong: end.strong, pref: end.pref });
      }
    }
    units.sort((a, b) => aim(a) - aim(b) || a.pref - b.pref || a.members[0].i - b.members[0].i);
    const pos = spread(units, lo, hi, L.pitch);
    units.forEach((u, k) => {
      const bundle = u.members.length > 1 ? `${key}|${k}` : null;
      for (const m of u.members) ports[m.i][m.end] = makePort(rect, side, Math.round(pos[k]), L, 0, bundle);
    });
  }
  // Align nearly-straight facing ports (<= 6 units apart) to eliminate 1-to-6-unit jogs.
  for (let i = 0; i < edges.length; i++) {
    const pf = ports[i].from;
    const pt = ports[i].to;
    if (pf.side !== opposite(pt.side) || pf.bundle || pt.bundle) continue;
    const alongY = pf.side % 2 === 0;
    const a = alongY ? pf.y : pf.x;
    const b = alongY ? pt.y : pt.x;
    if (a === b || Math.abs(a - b) > 6) continue;
    const rFrom = geom.nodes.get(edges[i].from).rect;
    const rTo = geom.nodes.get(edges[i].to).rect;
    const lo = Math.max(alongY ? rFrom.y0 : rFrom.x0, alongY ? rTo.y0 : rTo.x0) + L.inset;
    const hi = Math.min(alongY ? rFrom.y1 : rFrom.x1, alongY ? rTo.y1 : rTo.x1) - L.inset;
    const mid = Math.round((a + b) / 2);
    if (mid < lo || mid > hi) continue;
    const siblingTooClose = (nodeId, side, target) =>
      edges.some((e2, j) => {
        if (j === i) return false;
        for (const end of ['from', 'to']) {
          if (e2[end] === nodeId && ports[j][end].side === side) {
            const v = alongY ? ports[j][end].y : ports[j][end].x;
            if (Math.abs(v - target) < 10) return true;
          }
        }
        return false;
      });
    if (siblingTooClose(edges[i].from, pf.side, mid) || siblingTooClose(edges[i].to, pt.side, mid)) continue;
    ports[i].from = makePort(rFrom, pf.side, mid, L, 0, null);
    ports[i].to = makePort(rTo, pt.side, mid, L, 0, null);
  }
  return ports;
}

function straightPref(geom, aId, a, side, bId, b, otherSide, L, edgeIndex = -1) {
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
  // Exclude bottom-right container label spans when a vertical edge crosses a zone bottom edge.
  if (!alongY) {
    let avoidLabel = free;
    for (const z of geom.zones) {
      if (!z.labelBox) continue;
      if (z.rect.y1 > g0 && z.rect.y1 < g1) {
        const lx0 = z.labelBox.rect.x0 - 12;
        const lx1 = z.labelBox.rect.x1 + 12;
        avoidLabel = avoidLabel.flatMap(([s, t]) => [[s, Math.min(t, lx0)], [Math.max(s, lx1), t]]).filter(([s, t]) => t - s >= 0);
      }
    }
    if (!avoidLabel.length) return null;
    free = avoidLabel;
  }
  const narrower = (alongY ? a.y1 - a.y0 : a.x1 - a.x0) <= (alongY ? b.y1 - b.y0 : b.x1 - b.x0) ? a : b;
  const shift = geom.edgeShift?.[edgeIndex] ?? 0;
  let want = shift < 0 ? lo : shift > 0 ? hi : centre(narrower)[alongY ? 1 : 0];
  if (free.some(([s, t]) => want >= s && want <= t)) return want;
  const nearest = free.reduce((p, q) => (Math.abs((q[0] + q[1]) / 2 - want) < Math.abs((p[0] + p[1]) / 2 - want) ? q : p));
  return (nearest[0] + nearest[1]) / 2;
}

function spread(units, lo, hi, pitch) {
  const n = units.length;
  const strong = units.filter((u) => u.strong);
  const room = (count) => (count > 1 ? Math.min(pitch, (hi - lo) / (count - 1)) : 0);
  const anchors = settle(strong.map((u) => ({ pref: u.pref, fixed: false })), lo, hi, room(strong.length));
  const pinned = units.map((u) => ({ pref: u.strong ? anchors[strong.indexOf(u)] : u.pref, fixed: u.strong }));
  for (let step = room(n); ; step *= 0.85) {
    const pos = settle(pinned, lo, hi, step);
    if (step < 10 || pinned.every((u, k) => !u.fixed || Math.abs(pos[k] - u.pref) < 0.5)) return pos;
  }
}

function settle(units, lo, hi, step) {
  const n = units.length;
  const pos = units.map((u) => Math.min(hi, Math.max(lo, u.pref)));
  const fixed = units.map((u) => u.fixed);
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
