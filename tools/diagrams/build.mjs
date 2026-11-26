// Builds every diagram in specs/ into docs/diagrams/.
//
//   node tools/diagrams/build.mjs          write <name>.svg, <name>.narrow.svg, manifest.json
//   node tools/diagrams/build.mjs --check  exit 1 if the committed files differ from a fresh build

import { readdir, readFile, writeFile } from 'node:fs/promises';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { DiagramError, layoutDiagram, parseSpec } from './layout.mjs';
import { renderSvg } from './svg.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
export const SPECS_DIR = join(HERE, 'specs');
export const OUT_DIR = join(HERE, '..', '..', 'docs', 'diagrams');

export function renderDiagram(name, raw) {
  const spec = parseSpec(raw, name);
  const wide = layoutDiagram(spec, 'wide');
  const narrow = layoutDiagram(spec, 'narrow');
  return {
    files: { [`${name}.svg`]: renderSvg(spec, wide), [`${name}.narrow.svg`]: renderSvg(spec, narrow) },
    entry: {
      title: spec.title,
      description: spec.description,
      wide: { width: wide.W, height: wide.H },
      narrow: { width: narrow.W, height: narrow.H },
    },
  };
}

export async function renderAll(dir = SPECS_DIR) {
  const files = {};
  const manifest = {};
  for (const file of (await readdir(dir)).filter((f) => f.endsWith('.mjs')).sort()) {
    const name = basename(file, '.mjs');
    const { default: raw } = await import(pathToFileURL(join(dir, file)).href);
    const built = renderDiagram(name, raw);
    Object.assign(files, built.files);
    manifest[name] = built.entry;
  }
  files['manifest.json'] = `${JSON.stringify(manifest, null, 2)}\n`;
  return files;
}

async function main(args) {
  const files = await renderAll();
  if (!args.includes('--check')) {
    for (const [file, text] of Object.entries(files)) await writeFile(join(OUT_DIR, file), text);
    console.log(`diagrams: wrote ${Object.keys(files).length} files to docs/diagrams`);
    return;
  }
  const problems = [];
  for (const [file, text] of Object.entries(files)) {
    const current = await readFile(join(OUT_DIR, file), 'utf8').catch(() => null);
    if (current === null) problems.push(`${file} is missing`);
    else if (current !== text) problems.push(`${file} is out of date`);
  }
  for (const file of await readdir(OUT_DIR)) {
    if (file.endsWith('.svg') && !(file in files)) problems.push(`${file} has no spec in tools/diagrams/specs`);
  }
  if (problems.length) {
    console.error(`diagrams: run "node tools/diagrams/build.mjs" and commit the result.\n  ${problems.join('\n  ')}`);
    process.exitCode = 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv.slice(2)).catch((error) => {
    if (!(error instanceof DiagramError)) throw error;
    console.error(`diagrams: ${error.message}`);
    process.exitCode = 1;
  });
}
