// Usage : npm ci --ignore-scripts && npm run build
import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';

const sortie = '../../shorts2brain/web/vendor/cerveau-libs.js';
await build({
  entryPoints: ['entree.js'], bundle: true, minify: true, format: 'iife', target: 'es2020',
  outfile: sortie, legalComments: 'external', logLevel: 'info',
});
const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
const versions = Object.entries(pkg.dependencies).map(([n, v]) => `| ${n} | ${v} |`).join('\n');
const sha = (f) => createHash('sha256').update(readFileSync(f)).digest('hex');
writeFileSync('../../shorts2brain/web/vendor/VERSIONS.md', `# Bibliothèques du cerveau visuel

Fichier généré par \`outils/vendor/build.mjs\` (npm ci --ignore-scripts, puis esbuild). Ne pas modifier à la main.
Licences : \`THIRD_PARTY_NOTICES.txt\` (texte complet de chaque paquet inclus : MIT, ISC, BSD-3-Clause; DOMPurify : MPL-2.0 ou Apache-2.0), généré par \`node notices.mjs\`.

| Paquet | Version |
|---|---|
${versions}

SHA-256 de \`cerveau-libs.js\` : \`${sha(sortie)}\`
`);
console.log('SHA-256', sha(sortie));
await import('./notices.mjs');
