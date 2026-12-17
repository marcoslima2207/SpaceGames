import { mkdir, readFile, writeFile } from 'node:fs/promises';

const frontend = new URL('../', import.meta.url);
const fixtures = new URL('../Back-end/games/fixtures/', frontend);
const output = new URL('dist/space-games/browser/', frontend);
const read = (directory, name) => readFile(new URL(name, directory), 'utf8');

const [index, appRoutes, retroRoutes, catalog, showcase, platformSeed, pcBatch] = await Promise.all([
  read(output, 'index.html'),
  read(frontend, 'src/app/app.routes.ts'),
  read(frontend, 'src/app/features/retro/retro.routes.ts'),
  read(fixtures, 'initial_data.json'),
  read(fixtures, 'retro-showcase.json'),
  read(fixtures, '../migrations/0013_catalogo_retro.py'),
  read(fixtures, 'pc-december-2026.json'),
]);

const staticRoutes = (source, prefix = '') => Array.from(
  source.matchAll(/\bpath: '([a-z0-9/-]+)'/g),
  ([, route]) => prefix + route,
);
const routes = new Set([...staticRoutes(appRoutes), ...staticRoutes(retroRoutes, 'retro/')]);
const platformDefinitions = platformSeed.split('EMULATORS =', 1)[0];
for (const [, slug] of platformDefinitions.matchAll(/\('([a-z0-9-]+)',/g)) {
  routes.add(`retro/platform/${slug}`);
}
const games = JSON.parse(catalog.replace(/^\uFEFF/, ''))
  .filter(record => record.model === 'games.jogo')
  .map(({ pk, fields }) => [pk, fields.titulo]);

// This title was added directly to the published PC catalog after the initial seed.
games.push([26, 'Hotline Miami 2: Wrong Number']);
games.push(...JSON.parse(pcBatch).map(({ id, title }) => [id, title]));
for (const [id, title] of games) {
  const slug = title.normalize('NFKD').replace(/[^\x00-\x7F]/g, '').toLowerCase()
    .replace(/[^\w\s-]/g, '').trim().replace(/[-\s]+/g, '-').replace(/^[-_]+|[-_]+$/g, '');
  routes.add(`jogo/${id}`);
  routes.add(`pc/game/${slug || 'jogo'}-${id}`);
}

for (const [, game, platform] of JSON.parse(showcase)) {
  if (!/^[a-z0-9_-]+$/.test(game) || !/^[a-z0-9_-]+$/.test(platform)) {
    throw new Error('O catálogo Retro tem um endereço de página inválido.');
  }
  routes.add(`retro/game/${game}`);
  routes.add(`retro/platform/${platform}`);
}

await writeFile(new URL('404.html', output), index);
const paths = [...routes];
for (let start = 0; start < paths.length; start += 100) {
  await Promise.all(paths.slice(start, start + 100).map(async route => {
    const directory = new URL(`${route}/`, output);
    await mkdir(directory, { recursive: true });
    await writeFile(new URL('index.html', directory), index);
  }));
}
console.log(`${paths.length} endereços diretos preparados para o GitHub Pages.`);
