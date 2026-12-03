import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';

const parts = await Promise.all([0, 1, 2].map(i =>
  readFile(new URL(`../catalog/assets/catalogo-203.pdf.part${i}`, import.meta.url))
));
const pdf = Buffer.concat(parts);
const sha = createHash('sha256').update(pdf).digest('hex');
if (pdf.length !== 16712829 || sha !== '059d510dda7e61096ed51c5a8f6a1f18e867d15488312546d51a41ed3aa65a88') {
  throw new Error('El PDF de la Lista 203 no coincide con el archivo validado.');
}
await writeFile(new URL('../public/Catalogo_GM_Electronics_4x4_30Nov2026.pdf', import.meta.url), pdf);
