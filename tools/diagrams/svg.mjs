const PALETTE = {
  fg: { light: '#3b4356', dark: '#b3bac7' },
  muted: { light: '#5b6477', dark: '#8d96a8' },
  'flow-label': { light: '#4b5466', dark: '#a3abbb' },
  surface: { light: '#f5f6fa', dark: '#141821' },
  'surface-border': { light: '#dce0ec', dark: '#222938' },
  'data-line': { light: '#7d879b', dark: '#6c7790' },
  line: { light: '#848da0', dark: '#5f6a80' },
  zone: { light: '#f9fafd', dark: '#0d1018' },
  'zone-line': { light: '#7b859c', dark: '#5d677c' },
  'vnet-fill': { light: '#f4f6fd', dark: '#0d1122' },
  'vnet-line': { light: '#7280cc', dark: '#4e5fb8' },
  accent: { light: '#3949ab', dark: '#8c9eff' },
  'accent-sub': { light: '#47559e', dark: '#7f90e8' },
  'accent-surface': { light: '#eef0fb', dark: '#131933' },
  'accent-border': { light: '#d0d6f0', dark: '#212b54' },
  'accent-line': { light: '#6f7cc9', dark: '#5266c4' },
  'grad-from': { light: '#0f1b3d', dark: '#5c6fd6' },
  'grad-to': { light: '#3949ab', dark: '#8c9eff' },
  amber: { light: '#7d4e00', dark: '#e5b04a' },
  'amber-line': { light: '#b07d1f', dark: '#85642a' },
  risk: { light: '#cf222e', dark: '#ff7b72' },
  'risk-surface': { light: '#fff0ef', dark: '#291316' },
  'risk-strong': { light: '#cf222e', dark: '#da3633' },
  'on-risk': { light: '#ffffff', dark: '#ffffff' },
  canvas: { light: '#ffffff', dark: '#0a0a0a' },
};

const SHORT = Object.fromEntries(Object.keys(PALETTE).map((k, i) => [k, `--_${i.toString(36)}`]));

const DASHES = {
  control: [6, 4],
  telemetry: [3.5, 3.5],
  blocked: [7, 3.5, 2, 3.5],
  subnet: [4, 3],
  trust: [4, 3],
};

const KIND_CODE = { flow: 'f', control: 'c', telemetry: 't', attack: 'a', blocked: 'b' };

function buildStyle(scene) {
  const roles = new Set(scene.nodes.map((n) => n.role));
  const kinds = new Set(scene.edges.map((e) => e.kind));
  const zKinds = new Set(scene.zones.map((z) => z.kind));
  const hasStack = scene.nodes.some((n) => n.stack);
  const hasSteps = scene.edges.some((e) => e.step !== null);
  const hasLegend = Boolean(scene.legend);
  const narrow = scene.mode === 'narrow';

  const shapes = [
    'svg:root{color-scheme:light dark}',
    '.dg-root{font-family:var(--dg-font,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif)}',
    narrow
      ? '.dg-narrow .dg-label{font-size:15.5px;font-weight:400}.dg-narrow .dg-sub,.dg-narrow .dg-edge-label text,.dg-narrow .dg-zone-label text,.dg-narrow .dg-legend text,.dg-narrow .dg-step-text{font-size:15px}'
      : '.dg-label{font-size:14.5px;font-weight:400}.dg-sub,.dg-edge-label text,.dg-zone-label text,.dg-legend text,.dg-step-text{font-size:13.5px}',
    '.dg-tc{text-anchor:middle}.dg-te{text-anchor:end}',
    '.dg-box{stroke-width:1}',
    narrow
      ? '.dg-edge{fill:none;stroke-width:1.4;stroke-linejoin:round;stroke-linecap:round}.dg-narrow .dg-edge{stroke-width:1.5}'
      : '.dg-edge{fill:none;stroke-width:1.4;stroke-linejoin:round;stroke-linecap:round}',
  ];
  if (hasStack) shapes.push('.dg-stack-1,.dg-stack-2{stroke-width:1}');
  if (zKinds.size) shapes.push('.dg-zone{stroke-width:1}');
  if (roles.has('data')) shapes.push('.dg-cyl{stroke-width:1}.dg-cyl-lid{fill:none;stroke-width:1}');
  if (roles.has('attacker')) shapes.push('.dg-role-attacker .dg-box{stroke-width:1.25;stroke-dasharray:4 3}');
  if (kinds.has('attack') || kinds.has('blocked')) {
    shapes.push('.dg-root .dg-edge.dg-edge-attack,.dg-root .dg-edge.dg-edge-blocked{stroke-width:1.75}');
  }
  if (hasSteps) shapes.push('.dg-step-text{font-weight:600}');
  if (hasLegend) shapes.push('.dg-legend-rule{stroke-width:1}');

  // Collect only color rules used by this diagram (keeping identical selectors/values page-wide).
  const rules = [
    ['.dg-box', 'fill', 'surface'],
    ['.dg-box', 'stroke', 'surface-border'],
    ['.dg-label', 'fill', 'fg'],
    ['.dg-sub,.dg-dot', 'fill', 'muted'],
  ];
  if (hasStack) {
    rules.push(['.dg-stack-1', 'fill', 'surface'], ['.dg-stack-2', 'fill', 'zone'], ['.dg-stack-1,.dg-stack-2', 'stroke', 'surface-border']);
  }
  if (zKinds.has('group') || zKinds.has('trust')) {
    rules.push(['.dg-zone-group,.dg-zone-trust', 'fill', 'zone'], ['.dg-zone-group,.dg-zone-trust', 'stroke', 'zone-line'], ['.dg-zlabel-group,.dg-zlabel-trust', 'fill', 'muted']);
  }
  if (zKinds.has('vnet') || zKinds.has('subnet')) {
    rules.push(['.dg-zone-vnet', 'fill', 'vnet-fill'], ['.dg-zone-subnet', 'fill', 'none'], ['.dg-zone-vnet,.dg-zone-subnet', 'stroke', 'vnet-line'], ['.dg-zlabel-vnet,.dg-zlabel-subnet', 'fill', 'accent-sub']);
  }
  if (roles.has('control')) {
    rules.push(
      ['.dg-role-control .dg-box', 'fill', 'accent-surface'],
      ['.dg-role-control .dg-box', 'stroke', 'accent-border'],
      ['.dg-role-control .dg-label', 'fill', 'accent'],
      ['.dg-role-control .dg-sub,.dg-role-control .dg-dot', 'fill', 'accent-sub'],
      ['.dg-grad-s0', 'stop-color', 'grad-from'],
      ['.dg-grad-s1', 'stop-color', 'grad-to'],
    );
  }
  if (roles.has('data')) {
    rules.push(['.dg-cyl', 'fill', 'surface'], ['.dg-cyl,.dg-cyl-lid', 'stroke', 'data-line']);
  }
  if (roles.has('actor')) {
    rules.push(['.dg-role-actor .dg-box', 'stroke', 'data-line']);
  }
  if (roles.has('attacker')) {
    rules.push(
      ['.dg-role-attacker .dg-box', 'fill', 'risk-surface'],
      ['.dg-role-attacker .dg-box', 'stroke', 'risk'],
      ['.dg-role-attacker .dg-label,.dg-role-attacker .dg-sub,.dg-role-attacker .dg-dot', 'fill', 'risk'],
    );
  }
  if (kinds.has('flow')) {
    rules.push(['.dg-edge-flow', 'stroke', 'line'], ['.dg-ah-flow,.dg-edot-flow', 'fill', 'line'], ['.dg-elabel-flow', 'fill', 'flow-label']);
  }
  if (kinds.has('control')) {
    rules.push(['.dg-edge-control', 'stroke', 'accent-line'], ['.dg-ah-control,.dg-edot-control', 'fill', 'accent-line'], ['.dg-elabel-control', 'fill', 'accent']);
  }
  if (kinds.has('telemetry')) {
    rules.push(['.dg-edge-telemetry', 'stroke', 'amber-line'], ['.dg-ah-telemetry,.dg-edot-telemetry', 'fill', 'amber-line'], ['.dg-elabel-telemetry', 'fill', 'amber']);
  }
  if (kinds.has('attack') || kinds.has('blocked')) {
    rules.push(
      ['.dg-edge-attack,.dg-edge-blocked', 'stroke', 'risk'],
      ['.dg-ah-attack,.dg-edot-attack,.dg-edot-blocked,.dg-stop,.dg-elabel-attack,.dg-elabel-blocked', 'fill', 'risk'],
    );
  }
  if (hasSteps) {
    rules.push(['.dg-step-dot', 'fill', 'risk-strong'], ['.dg-step-text', 'fill', 'on-risk']);
  }
  if (hasLegend) {
    rules.push(['.dg-legend-rule', 'stroke', 'surface-border'], ['.dg-legend text', 'fill', 'muted']);
  }

  const usedTokens = [...new Set(rules.map(([, , name]) => name).filter((n) => n !== 'none'))];
  const tokenVars = (scheme) =>
    `.dg-root{${usedTokens.map((name) => `${SHORT[name]}:var(--dg-${name},${PALETTE[name][scheme]})`).join(';')}}`;
  const bySelector = new Map();
  for (const [sel, prop, name] of rules) {
    const val = name === 'none' ? 'none' : `var(${SHORT[name]})`;
    bySelector.set(sel, [...(bySelector.get(sel) ?? []), `${prop}:${val}`]);
  }
  const selCss = [...bySelector].map(([sel, decls]) => `${sel}{${decls.join(';')}}`).join('');
  return `${shapes.join('')}${tokenVars('light')}${selCss}@media (prefers-color-scheme:dark){svg:root{background:${PALETTE.canvas.dark}}${tokenVars('dark')}}`;
}

const num = (v) => {
  const r = Math.round(v * 10) / 10;
  return Object.is(r, -0) ? '0' : String(r);
};
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function renderSvg(spec, scene) {
  const layoutShort = scene.mode === 'wide' ? 'w' : 'n';
  const id = `dg-${spec.name}-${layoutShort}`;
  const { L } = scene;
  const out = [
    `<svg xmlns="http://www.w3.org/2000/svg" class="dg-root dg-${scene.mode}" viewBox="0 0 ${num(scene.W)} ${num(scene.H)}" width="${num(scene.W)}" height="${num(scene.H)}" role="img" aria-labelledby="${id}-title ${id}-desc">`,
    `<title id="${id}-title">${esc(spec.title)}</title>`,
    `<desc id="${id}-desc">${esc(spec.description)}</desc>`,
    `<style>${buildStyle(scene)}</style>`,
  ];

  const defs = [];
  const hasControlNode = scene.nodes.some((n) => n.role === 'control') || scene.legend?.items.some((i) => i.type === 'role' && i.key === 'control');
  if (hasControlNode) {
    defs.push(
      `<linearGradient id="${id}-cb" x1="0" y1="0" x2="1" y2="0"><stop class="dg-grad-s0" offset="0%"/><stop class="dg-grad-s1" offset="100%"/></linearGradient>`,
    );
  }
  const kinds = [...new Set(scene.edges.map((e) => e.kind))].sort();
  const aw = L.arrow;
  const ah = Math.round(L.arrow * 0.8 * 10) / 10;
  const dr = L.dotR;
  const dbox = dr * 2 + 1;
  const barH = 14;
  const needStopTo = scene.edges.some((e) => e.kind === 'blocked' && e.stopAt === 'to');
  const needStopFrom = scene.edges.some((e) => e.kind === 'blocked' && e.stopAt === 'from');

  for (const k of kinds) {
    if (k !== 'blocked') {
      const kc = KIND_CODE[k];
      defs.push(
        `<marker id="${id}-d${kc}" viewBox="0 0 ${num(dbox)} ${num(dbox)}" refX="${num(dbox / 2)}" refY="${num(dbox / 2)}" markerWidth="${num(dbox)}" markerHeight="${num(dbox)}" markerUnits="userSpaceOnUse"><circle class="dg-edot-${k}" cx="${num(dbox / 2)}" cy="${num(dbox / 2)}" r="${num(dr)}"/></marker>`,
      );
      defs.push(
        `<marker id="${id}-a${kc}" viewBox="0 0 ${num(aw)} ${num(ah)}" refX="${num(aw)}" refY="${num(ah / 2)}" markerWidth="${num(aw)}" markerHeight="${num(ah)}" markerUnits="userSpaceOnUse" orient="auto"><path class="dg-ah-${k}" d="M0 0L${num(aw)} ${num(ah / 2)}L0 ${num(ah)}Z"/></marker>`,
      );
    }
  }
  if (needStopTo) {
    defs.push(
      `<marker id="${id}-db" viewBox="0 0 ${num(dbox)} ${num(dbox)}" refX="${num(dbox / 2)}" refY="${num(dbox / 2)}" markerWidth="${num(dbox)}" markerHeight="${num(dbox)}" markerUnits="userSpaceOnUse"><circle class="dg-edot-blocked" cx="${num(dbox / 2)}" cy="${num(dbox / 2)}" r="${num(dr)}"/></marker>`,
    );
    defs.push(
      `<marker id="${id}-s" viewBox="0 0 2 ${barH}" refX="1" refY="${num(barH / 2)}" markerWidth="2" markerHeight="${barH}" markerUnits="userSpaceOnUse" orient="auto"><rect class="dg-stop" width="2" height="${barH}" rx=".8"/></marker>`,
    );
  }
  if (needStopFrom) {
    // T-shape stop bar (14 x 2) placed 3 units from the enforcing control border, no dot.
    defs.push(
      `<marker id="${id}-sf" viewBox="0 0 2 ${barH}" refX="1" refY="${num(barH / 2)}" markerWidth="2" markerHeight="${barH}" markerUnits="userSpaceOnUse" orient="auto"><rect class="dg-stop" width="2" height="${barH}" rx=".8"/></marker>`,
    );
  }
  out.push(`<defs>${defs.join('')}</defs>`);

  // Containers (zones) with fixed bottom-right Oxide labels
  for (const z of scene.zones) {
    const r = z.rect;
    const rad = z.kind === 'subnet' ? 6 : 10;
    const baseTag = `<path class="dg-zone dg-zone-${z.kind}" d="${roundRect(r, rad)}"`;
    out.push((DASHES[z.kind] ? dashed(baseTag, roundRectLength(r, rad), DASHES[z.kind]) : baseTag) + '/>');
    const lb = z.labelBox;
    const texts = lb.lines
      .map((line, k) => `<text x="${num(lb.rect.x1)}" y="${num(lb.rect.y0 + k * L.lh.zone + L.lh.zone / 2 + L.fs.zone * 0.35)}">${esc(line)}</text>`)
      .join('');
    out.push(
      `<g class="dg-zone-label dg-zlabel-${z.kind} dg-te" data-b="${num(lb.rect.x0)},${num(lb.rect.y0)},${num(lb.rect.x1)},${num(lb.rect.y1)}" data-z="${num(r.x0)},${num(r.y0)},${num(r.x1)},${num(r.y1)}">${texts}</g>`,
    );
  }

  // Edges (dim thin lines with small endpoint dots and small arrowheads or T stop bars)
  for (const e of scene.edges) {
    const blocked = e.kind === 'blocked';
    let points = e.points;
    if (blocked && e.stopAt === 'from') points = trimEnd(trimStart(points, L.stopFromOffset), L.stopBarGap);
    else if (blocked) points = trimEnd(points, L.stopBarGap);
    const { d, length } = roundedPath(points, L.radius, blocked ? 0 : L.arrow, 0);
    let tag = `<path class="dg-edge dg-edge-${e.kind}" data-from="${e.from}" data-to="${e.to}"`;
    if (e.stopAt) tag += ` data-stop-at="${e.stopAt}"`;
    tag += ` d="${d}"`;
    if (DASHES[e.kind]) tag = dashed(tag, length, DASHES[e.kind]);
    if (blocked && e.stopAt === 'from') {
      tag += ` marker-start="url(#${id}-sf)"`;
    } else if (blocked) {
      tag += ` marker-start="url(#${id}-db)" marker-end="url(#${id}-s)"`;
    } else {
      const kc = KIND_CODE[e.kind];
      tag += ` marker-start="url(#${id}-d${kc})" marker-end="url(#${id}-a${kc})"`;
    }
    out.push(`${tag}/>`);
  }

  // Nodes (quiet tiles, radius 3; rounded actor; top gradient bar on control; true cylinder on data)
  for (const n of scene.nodes) {
    const r = n.rect;
    const sp = n.block.stackPad;
    const bw = r.x1 - r.x0 - sp;
    const bh = r.y1 - r.y0 - sp;
    const b = n.block;
    const middle = b.align === 'middle';
    const parts = [`<g class="dg-node dg-role-${n.role}${n.stack ? ' dg-stacked' : ''}${middle ? ' dg-tc' : ''}">`];
    if (n.role === 'data') {
      const rx = bw / 2;
      const ry = L.cylRy;
      const x0 = r.x0;
      const y0 = r.y0;
      const x1 = x0 + bw;
      const y1 = y0 + bh;
      const bodyD = `M${num(x0)} ${num(y0 + ry)}A${num(rx)} ${num(ry)} 0 0 1 ${num(x1)} ${num(y0 + ry)}V${num(y1 - ry)}A${num(rx)} ${num(ry)} 0 0 1 ${num(x0)} ${num(y1 - ry)}Z`;
      const lidD = `M${num(x0)} ${num(y0 + ry)}A${num(rx)} ${num(ry)} 0 0 0 ${num(x1)} ${num(y0 + ry)}`;
      parts.push(`<path class="dg-cyl" data-node="${n.id}" data-box="${num(x0)},${num(y0)},${num(x1)},${num(y1)}" d="${bodyD}"/>`);
      parts.push(`<path class="dg-cyl-lid" d="${lidD}"/>`);
    } else {
      const rad = n.role === 'actor' ? L.actorR : 3;
      if (n.stack) {
        parts.push(`<rect class="dg-stack-2" x="${num(r.x0 + sp)}" y="${num(r.y0 + sp)}" width="${num(bw)}" height="${num(bh)}" rx="${rad}"/>`);
        parts.push(`<rect class="dg-stack-1" x="${num(r.x0 + sp / 2)}" y="${num(r.y0 + sp / 2)}" width="${num(bw)}" height="${num(bh)}" rx="${rad}"/>`);
      }
      parts.push(`<rect class="dg-box" data-node="${n.id}" x="${num(r.x0)}" y="${num(r.y0)}" width="${num(bw)}" height="${num(bh)}" rx="${rad}"/>`);
      if (n.role === 'control') {
        parts.push(`<rect x="${num(r.x0 + 1)}" y="${num(r.y0 + 1)}" width="${num(bw - 2)}" height="2" rx="1" fill="url(#${id}-cb)"/>`);
      }
    }

    const top = r.y0 + b.rolePadTop + (bh - b.rolePadTop - b.rolePadBottom - b.text) / 2;
    for (const row of b.rows) {
      const x = middle ? r.x0 + bw / 2 : r.x0 + L.padX + row.indent;
      const y = top + row.base;
      if (row.bullet) parts.push(`<circle class="dg-dot" cx="${num(x - L.bullet + 3)}" cy="${num(y - row.size * 0.33)}" r="1.8"/>`);
      parts.push(`<text class="dg-${row.cls}" x="${num(x)}" y="${num(y)}">${esc(row.text)}</text>`);
    }
    parts.push('</g>');
    out.push(parts.join(''));
  }

  // Edge labels (bright regular text beside dim lines -- never pills, never on-line) and step badges
  for (const e of scene.edges) {
    if (e.labelBox) {
      const lb = e.labelBox;
      const r = lb.rect;
      const alignCls = lb.align === 'start' ? '' : lb.align === 'end' ? ' dg-te' : ' dg-tc';
      const totalTextH = lb.lines.length * L.lh.edge;
      const textTop = r.y0 + (r.y1 - r.y0 - totalTextH) / 2;
      const texts = lb.lines
        .map((line, k) => `<text x="${num(lb.textX)}" y="${num(textTop + k * L.lh.edge + L.lh.edge / 2 + L.fs.edge * 0.35)}">${esc(line)}</text>`)
        .join('');
      out.push(`<g class="dg-edge-label dg-elabel-${e.kind}${alignCls}" data-from="${e.from}" data-to="${e.to}" data-b="${num(r.x0)},${num(r.y0)},${num(r.x1)},${num(r.y1)}">${texts}</g>`);
    }
    if (e.badge) {
      const r = e.badge.rect;
      const h = r.y1 - r.y0;
      out.push(`<g class="dg-step" data-from="${e.from}" data-to="${e.to}"><rect class="dg-step-dot" x="${num(r.x0)}" y="${num(r.y0)}" width="${num(r.x1 - r.x0)}" height="${num(h)}" rx="${num(h / 2)}"/><text class="dg-step-text dg-tc" x="${num((r.x0 + r.x1) / 2)}" y="${num(r.y0 + h / 2 + L.fs.edge * 0.35)}">${e.step}</text></g>`);
    }
  }

  // Compact footer legend (only items used in this diagram)
  if (scene.legend) {
    const lp = [`<g class="dg-legend"><line class="dg-legend-rule" x1="${num(L.margin)}" y1="${num(scene.legend.ruleY)}" x2="${num(scene.W - L.margin)}" y2="${num(scene.legend.ruleY)}"/>`];
    for (const item of scene.legend.items) {
      const midY = item.y + L.lh.legend / 2;
      const textY = midY + L.fs.legend * 0.35;
      if (item.type === 'edge') {
        const x1 = item.x + 2;
        const x2 = item.x + item.swatchW - 2;
        const dash = DASHES[item.key] ? ` stroke-dasharray="${DASHES[item.key].join(' ')}"` : '';
        if (item.key === 'blocked') {
          lp.push(`<rect class="dg-stop" x="${num(x1)}" y="${num(midY - 5)}" width="2" height="10" rx=".8"/><line class="dg-edge dg-edge-blocked" x1="${num(x1 + 2)}" y1="${num(midY)}" x2="${num(x2)}" y2="${num(midY)}"${dash}/>`);
        } else {
          lp.push(`<circle class="dg-edot-${item.key}" cx="${num(x1)}" cy="${num(midY)}" r="2"/><line class="dg-edge dg-edge-${item.key}" x1="${num(x1)}" y1="${num(midY)}" x2="${num(x2 - 4)}" y2="${num(midY)}"${dash}/><path class="dg-ah-${item.key}" d="M${num(x2 - 5)} ${num(midY - 3)}L${num(x2 + 1)} ${num(midY)}L${num(x2 - 5)} ${num(midY + 3)}Z"/>`);
        }
      } else if (item.type === 'role') {
        const sy = midY - 6;
        if (item.key === 'data') {
          const x0 = item.x;
          const x1 = item.x + 16;
          const y0 = sy;
          const y1 = sy + 12;
          const rx = 8;
          const ry = 2.4;
          lp.push(`<path class="dg-cyl" d="M${num(x0)} ${num(y0 + ry)}A${rx} ${ry} 0 0 1 ${num(x1)} ${num(y0 + ry)}V${num(y1 - ry)}A${rx} ${ry} 0 0 1 ${num(x0)} ${num(y1 - ry)}Z"/><path class="dg-cyl-lid" d="M${num(x0)} ${num(y0 + ry)}A${rx} ${ry} 0 0 0 ${num(x1)} ${num(y0 + ry)}"/>`);
        } else {
          const rad = item.key === 'actor' ? 5.5 : 2;
          lp.push(`<g class="dg-role-${item.key}"><rect class="dg-box" x="${num(item.x)}" y="${num(sy + 0.5)}" width="${item.swatchW}" height="11" rx="${rad}"/>`);
          if (item.key === 'control') {
            lp.push(`<rect x="${num(item.x + 1)}" y="${num(sy + 1.5)}" width="${item.swatchW - 2}" height="2" rx="1" fill="url(#${id}-cb)"/>`);
          }
          lp.push('</g>');
        }
      } else if (item.type === 'zone') {
        const sy = midY - 5.5;
        const dash = DASHES[item.key] ? ` stroke-dasharray="${DASHES[item.key].join(' ')}"` : '';
        lp.push(`<rect class="dg-zone dg-zone-${item.key}" x="${num(item.x)}" y="${num(sy)}" width="${item.swatchW}" height="11" rx="3"${dash}/>`);
      }
      lp.push(`<text x="${num(item.textX)}" y="${num(textY)}">${esc(item.label)}</text>`);
    }
    lp.push('</g>');
    out.push(lp.join(''));
  }

  out.push('</svg>');
  return `${out.join('\n')}\n`;
}

function dashed(tag, length, pattern) {
  const period = pattern.reduce((sum, v) => sum + v, 0);
  const periods = Math.max(1, Math.round((length - pattern[0]) / period));
  return `${tag} pathLength="${num(periods * period + pattern[0])}" stroke-dasharray="${pattern.join(' ')}"`;
}

function trimStart(points, by) {
  const [p, q] = points.slice(0, 2);
  return [[p[0] + Math.sign(q[0] - p[0]) * by, p[1] + Math.sign(q[1] - p[1]) * by], ...points.slice(1)];
}

function trimEnd(points, by) {
  const [p, q] = points.slice(-2);
  return [...points.slice(0, -1), [q[0] - Math.sign(q[0] - p[0]) * by, q[1] - Math.sign(q[1] - p[1]) * by]];
}

function roundedPath(points, radius, arrow, startArrow) {
  let d = `M${num(points[0][0])} ${num(points[0][1])}`;
  let length = 0;
  let from = points[0];
  for (let k = 1; k < points.length - 1; k++) {
    const [p, c, q] = [points[k - 1], points[k], points[k + 1]];
    const inLen = Math.abs(c[0] - p[0]) + Math.abs(c[1] - p[1]);
    const outLen = Math.abs(q[0] - c[0]) + Math.abs(q[1] - c[1]);
    const inRoom = k === 1 ? inLen - startArrow - 2 : inLen / 2;
    const outRoom = k === points.length - 2 ? Math.max(outLen - arrow - 2, Math.min(radius, outLen - 6)) : outLen / 2;
    const rawR = Math.min(radius, inRoom, outRoom);
    const r = rawR >= 2 ? rawR : 0;
    const ux = Math.sign(c[0] - p[0]);
    const uy = Math.sign(c[1] - p[1]);
    const vx = Math.sign(q[0] - c[0]);
    const vy = Math.sign(q[1] - c[1]);
    const a = [c[0] - ux * r, c[1] - uy * r];
    const b = [c[0] + vx * r, c[1] + vy * r];
    length += Math.abs(a[0] - from[0]) + Math.abs(a[1] - from[1]) + (Math.PI * r) / 2;
    d += `L${num(a[0])} ${num(a[1])}`;
    if (r >= 2) d += `A${num(r)} ${num(r)} 0 0 ${ux * vy - uy * vx > 0 ? 1 : 0} ${num(b[0])} ${num(b[1])}`;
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
