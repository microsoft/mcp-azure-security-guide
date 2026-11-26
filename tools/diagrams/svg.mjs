// Draws a laid-out scene as SVG. Every colour is a CSS variable with a light
// fallback, and a dark fallback inside a prefers-color-scheme block, so the file
// works inline on the site (which sets the variables) and as a plain image.

// [variable, light fallback, dark fallback]
const PALETTE = [
  ['fg', '#1f2328', '#f0f6fc'],
  ['muted', '#59636e', '#9198a1'],
  ['line', '#6e7781', '#8b949e'],
  ['surface', '#ffffff', '#151b23'],
  ['chip', '#eef1f4', '#262c36'],
  ['zone', '#f6f8fa', '#10151c'],
  ['zone-line', '#818b98', '#5d6570'],
  ['accent', '#3949ab', '#8c9eff'],
  ['accent-surface', '#eef0fb', '#1c2245'],
  ['risk', '#cf222e', '#ff7b72'],
  ['risk-surface', '#ffebe9', '#3a1a1d'],
  // step number circles: a deeper red in dark mode keeps the white numeral at 4.5:1
  ['risk-strong', '#cf222e', '#da3633'],
  ['on-risk', '#ffffff', '#ffffff'],
];

// [selector, property, variable]
const COLOURS = [
  ['.dg-zone', 'fill', 'zone'],
  ['.dg-zone', 'stroke', 'zone-line'],
  ['.dg-tab', 'fill', 'chip'],
  ['.dg-tab-text', 'fill', 'muted'],
  ['.dg-box', 'fill', 'surface'],
  ['.dg-box', 'stroke', 'line'],
  ['.dg-lid', 'stroke', 'line'],
  ['.dg-role-control .dg-box', 'fill', 'accent-surface'],
  ['.dg-role-control .dg-box', 'stroke', 'accent'],
  ['.dg-role-attacker .dg-box', 'fill', 'risk-surface'],
  ['.dg-role-attacker .dg-box', 'stroke', 'risk'],
  ['.dg-role-boundary-note .dg-box', 'fill', 'chip'],
  ['.dg-role-boundary-note .dg-box', 'stroke', 'chip'],
  ['.dg-label', 'fill', 'fg'],
  ['.dg-sub', 'fill', 'muted'],
  ['.dg-dot', 'fill', 'muted'],
  ['.dg-edge-flow', 'stroke', 'line'],
  ['.dg-ah-flow', 'fill', 'line'],
  ['.dg-edge-attack', 'stroke', 'risk'],
  ['.dg-ah-attack', 'fill', 'risk'],
  ['.dg-edge-blocked', 'stroke', 'risk'],
  ['.dg-stop', 'fill', 'risk'],
  ['.dg-edge-control', 'stroke', 'accent'],
  ['.dg-ah-control', 'fill', 'accent'],
  ['.dg-edge-telemetry', 'stroke', 'muted'],
  ['.dg-ah-telemetry', 'fill', 'muted'],
  ['.dg-pill-flow', 'fill', 'chip'],
  ['.dg-pill-telemetry', 'fill', 'chip'],
  ['.dg-pill-attack', 'fill', 'risk-surface'],
  ['.dg-pill-blocked', 'fill', 'risk-surface'],
  ['.dg-pill-control', 'fill', 'accent-surface'],
  ['.dg-pill-text', 'fill', 'fg'],
  ['.dg-step-dot', 'fill', 'risk-strong'],
  ['.dg-step-text', 'fill', 'on-risk'],
];

const SHAPES =
  '.dg-root{font-family:var(--dg-font,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif)}' +
  '.dg-zone{stroke-width:1.5}.dg-box{stroke-width:2}.dg-lid{fill:none;stroke-width:1.5}' +
  '.dg-edge{fill:none;stroke-width:2;stroke-linejoin:round}.dg-edge-telemetry{stroke-linecap:round}';

// Dash patterns, each a list of dash and gap lengths. Blocked edges use dash-dot,
// so they differ from control edges by shape as well as colour.
const DASHES = { control: [7, 5], blocked: [10, 4, 2, 4], telemetry: [0, 5.5], zone: [6, 5] };

function colourRules(column) {
  const bySelector = new Map();
  for (const [selector, property, name] of COLOURS) {
    const hex = PALETTE.find((p) => p[0] === name)[column];
    bySelector.set(selector, [...(bySelector.get(selector) ?? []), `${property}:var(--dg-${name},${hex})`]);
  }
  return [...bySelector].map(([selector, decls]) => `${selector}{${decls.join(';')}}`).join('');
}

const STYLE = `${SHAPES}${colourRules(1)}@media (prefers-color-scheme:dark){${colourRules(2)}}`;

const num = (v) => {
  const r = Math.round(v * 10) / 10;
  return Object.is(r, -0) ? '0' : String(r);
};
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function renderSvg(spec, scene) {
  const id = `dg-${spec.name}-${scene.mode === 'wide' ? 'w' : 'n'}`;
  const { L } = scene;
  const out = [
    `<svg xmlns="http://www.w3.org/2000/svg" class="dg-root dg-${scene.mode}" viewBox="0 0 ${num(scene.W)} ${num(scene.H)}" width="${num(scene.W)}" height="${num(scene.H)}" role="img" aria-labelledby="${id}-title ${id}-desc">`,
    `<title id="${id}-title">${esc(spec.title)}</title>`,
    `<desc id="${id}-desc">${esc(spec.description)}</desc>`,
    `<style>${STYLE}</style>`,
  ];
  const kinds = [...new Set(scene.edges.map((e) => e.kind))].sort();
  const w = L.arrow;
  const bar = L.arrow + 4;
  const marker = (k) =>
    k === 'blocked'
      ? `<marker id="${id}-stop" viewBox="0 0 3 ${bar}" refX="1.5" refY="${bar / 2}" markerWidth="3" markerHeight="${bar}" markerUnits="userSpaceOnUse" orient="auto"><rect class="dg-stop" width="3" height="${bar}" rx="1"/></marker>`
      : `<marker id="${id}-arrow-${k}" viewBox="0 0 ${w} ${w}" refX="${w}" refY="${w / 2}" markerWidth="${w}" markerHeight="${w}" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="dg-ah-${k}" d="M0 ${num(w * 0.05)}L${w} ${w / 2}L0 ${num(w * 0.95)}Z"/></marker>`;
  out.push(`<defs>${kinds.map(marker).join('')}</defs>`);

  for (const z of scene.zones) {
    const r = z.rect;
    out.push(`<g class="dg-zone-group">`);
    out.push(dashed(`<path class="dg-zone" d="${roundRect(r, 12)}"`, roundRectLength(r, 12), DASHES.zone) + '/>');
    const t = z.tab.rect;
    out.push(`<rect class="dg-tab" x="${num(t.x0)}" y="${num(t.y0)}" width="${num(t.x1 - t.x0)}" height="${num(t.y1 - t.y0)}" rx="5"/>`);
    z.tab.lines.forEach((line, k) => {
      const y = t.y0 + L.tabPadY + k * L.lh.tab + L.lh.tab / 2 + L.fs.tab * 0.35;
      out.push(`<text class="dg-tab-text" x="${num(t.x0 + L.tabPadX)}" y="${num(y)}" font-size="${L.fs.tab}" font-weight="600">${esc(line)}</text>`);
    });
    out.push('</g>');
  }

  for (const e of scene.edges) {
    const blocked = e.kind === 'blocked';
    const points = blocked ? trimEnd(e.points, L.stopGap) : e.points;
    const { d, length } = roundedPath(points, L.radius, L.arrow, e.twoWay ? L.arrow : 0);
    let tag = `<path class="dg-edge dg-edge-${e.kind}" data-from="${e.from}" data-to="${e.to}" d="${d}"`;
    if (DASHES[e.kind]) tag = dashed(tag, length, DASHES[e.kind]);
    if (e.twoWay) tag += ` marker-start="url(#${id}-arrow-${e.kind})"`;
    out.push(`${tag} marker-end="url(#${id}-${blocked ? 'stop' : `arrow-${e.kind}`})"/>`);
  }

  for (const n of scene.nodes) {
    const r = n.rect;
    const radius = n.role === 'actor' || n.role === 'attacker' ? 18 : 10;
    out.push(`<g class="dg-node dg-role-${n.role}" data-node="${n.id}">`);
    out.push(`<rect class="dg-box" data-node="${n.id}" x="${num(r.x0)}" y="${num(r.y0)}" width="${num(r.x1 - r.x0)}" height="${num(r.y1 - r.y0)}" rx="${radius}"/>`);
    if (n.role === 'data') {
      const y = r.y0 + L.lid;
      out.push(`<path class="dg-lid" d="M${num(r.x0 + 1)} ${num(y - 3)}Q${num((r.x0 + r.x1) / 2)} ${num(y + 5)} ${num(r.x1 - 1)} ${num(y - 3)}"/>`);
    }
    const b = n.block;
    const top = r.y0 + b.lid + (r.y1 - r.y0 - b.lid - b.text) / 2;
    const middle = b.align === 'middle';
    for (const row of b.rows) {
      const x = middle ? (r.x0 + r.x1) / 2 : r.x0 + L.padX + row.indent;
      const y = top + row.base;
      if (row.bullet) out.push(`<circle class="dg-dot" cx="${num(x - L.bullet + 3)}" cy="${num(y - row.size * 0.33)}" r="2"/>`);
      const anchor = middle ? ' text-anchor="middle"' : '';
      out.push(`<text class="dg-${row.cls}" x="${num(x)}" y="${num(y)}" font-size="${row.size}" font-weight="${row.weight}"${anchor}>${esc(row.text)}</text>`);
    }
    out.push('</g>');
  }

  for (const e of scene.edges) {
    if (e.pill) {
      const r = e.pill.rect;
      const h = r.y1 - r.y0;
      out.push(`<g class="dg-pill" data-from="${e.from}" data-to="${e.to}">`);
      out.push(`<rect class="dg-pill-${e.kind}" x="${num(r.x0)}" y="${num(r.y0)}" width="${num(r.x1 - r.x0)}" height="${num(h)}" rx="${num(Math.min(h / 2, 11))}"/>`);
      e.pill.lines.forEach((line, k) => {
        const y = r.y0 + L.pillPadY + k * L.lh.body + L.lh.body / 2 + L.fs.body * 0.35;
        out.push(`<text class="dg-pill-text" x="${num(e.pill.textX)}" y="${num(y)}" font-size="${L.fs.body}" font-weight="400" text-anchor="middle">${esc(line)}</text>`);
      });
      out.push('</g>');
    }
    if (e.badge) {
      const r = e.badge.rect;
      const h = r.y1 - r.y0;
      out.push(`<g class="dg-step" data-from="${e.from}" data-to="${e.to}">`);
      out.push(`<rect class="dg-step-dot" x="${num(r.x0)}" y="${num(r.y0)}" width="${num(r.x1 - r.x0)}" height="${num(h)}" rx="${num(h / 2)}"/>`);
      out.push(`<text class="dg-step-text" x="${num((r.x0 + r.x1) / 2)}" y="${num(r.y0 + h / 2 + L.fs.body * 0.35)}" font-size="${L.fs.body}" font-weight="600" text-anchor="middle">${e.step}</text>`);
      out.push('</g>');
    }
  }
  out.push('</svg>');
  return `${out.join('\n')}\n`;
}

// Scale the dash pattern so the line starts and ends on its first dash: whole
// periods plus that dash fill the path exactly.
function dashed(tag, length, pattern) {
  const period = pattern.reduce((sum, v) => sum + v, 0);
  const periods = Math.max(1, Math.round((length - pattern[0]) / period));
  return `${tag} pathLength="${num(periods * period + pattern[0])}" stroke-dasharray="${pattern.join(' ')}"`;
}

// A blocked edge stops short of its target, so its stop bar stands clear of the node.
function trimEnd(points, by) {
  const [p, q] = points.slice(-2);
  return [...points.slice(0, -1), [q[0] - Math.sign(q[0] - p[0]) * by, q[1] - Math.sign(q[1] - p[1]) * by]];
}

// Orthogonal polyline with a circular arc at each bend. The last segment keeps
// room for the arrowhead.
function roundedPath(points, radius, arrow, startArrow) {
  let d = `M${num(points[0][0])} ${num(points[0][1])}`;
  let length = 0;
  let from = points[0];
  for (let k = 1; k < points.length - 1; k++) {
    const [p, c, q] = [points[k - 1], points[k], points[k + 1]];
    const inLen = Math.abs(c[0] - p[0]) + Math.abs(c[1] - p[1]);
    const outLen = Math.abs(q[0] - c[0]) + Math.abs(q[1] - c[1]);
    const inRoom = k === 1 ? inLen - startArrow - 2 : inLen / 2;
    const outRoom = k === points.length - 2 ? outLen - arrow - 2 : outLen / 2;
    const r = Math.max(0, Math.min(radius, inRoom, outRoom));
    const ux = Math.sign(c[0] - p[0]);
    const uy = Math.sign(c[1] - p[1]);
    const vx = Math.sign(q[0] - c[0]);
    const vy = Math.sign(q[1] - c[1]);
    const a = [c[0] - ux * r, c[1] - uy * r];
    const b = [c[0] + vx * r, c[1] + vy * r];
    length += Math.abs(a[0] - from[0]) + Math.abs(a[1] - from[1]) + (Math.PI * r) / 2;
    d += `L${num(a[0])} ${num(a[1])}`;
    if (r > 0) d += `A${num(r)} ${num(r)} 0 0 ${ux * vy - uy * vx > 0 ? 1 : 0} ${num(b[0])} ${num(b[1])}`;
    from = b;
  }
  const last = points[points.length - 1];
  length += Math.abs(last[0] - from[0]) + Math.abs(last[1] - from[1]);
  d += `L${num(last[0])} ${num(last[1])}`;
  return { d, length };
}

function roundRect(r, radius) {
  const { x0, y0, x1, y1 } = r;
  return (
    `M${num(x0 + radius)} ${num(y0)}H${num(x1 - radius)}A${radius} ${radius} 0 0 1 ${num(x1)} ${num(y0 + radius)}` +
    `V${num(y1 - radius)}A${radius} ${radius} 0 0 1 ${num(x1 - radius)} ${num(y1)}` +
    `H${num(x0 + radius)}A${radius} ${radius} 0 0 1 ${num(x0)} ${num(y1 - radius)}` +
    `V${num(y0 + radius)}A${radius} ${radius} 0 0 1 ${num(x0 + radius)} ${num(y0)}Z`
  );
}

const roundRectLength = (r, radius) => 2 * (r.x1 - r.x0 + r.y1 - r.y0) - 8 * radius + 2 * Math.PI * radius;
