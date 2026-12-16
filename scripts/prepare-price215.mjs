import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const root=new URL('../',import.meta.url),source=JSON.parse(await readFile(new URL('catalog/source-20261208.json',root),'utf8'));
Object.assign(source,{pdf_bytes:13209991,pdf_sha256:'2ccf9cf7edeccf51d442d73be95dffc09c34e5ccd954d0cc10b4601aaf194db1',pdf_filename:'Catalogo_GM_Electronics_4x4_15Dic2026.pdf'});
async function get(url){const response=await fetch(url,{headers:{'Cache-Control':'no-cache'},signal:AbortSignal.timeout(90000)});if(!response.ok)throw Error('HTTP '+response.status+' '+url);return response;}
let pdf,error;
for(const url of ['https://drive.usercontent.google.com/download?id=17gWIAFsr9DP608ZEzF3JTSw4nQcr-ywK&export=download&confirm=t','https://drive.google.com/uc?export=download&id=17gWIAFsr9DP608ZEzF3JTSw4nQcr-ywK&confirm=t']){
 try{const bytes=Buffer.from(await (await get(url)).arrayBuffer());if(bytes.length!==source.pdf_bytes||createHash('sha256').update(bytes).digest('hex')!==source.pdf_sha256)throw Error('Commercial PDF checksum mismatch');pdf=bytes;break;}catch(e){error=e;}
}
if(!pdf)throw error;await mkdir(new URL('public/',root),{recursive:true});await writeFile(new URL('public/'+source.pdf_filename,root),pdf);

const expected=new Map(JSON.parse(await readFile(new URL('catalog/prices-20261215.json',root),'utf8')).rows.map(r=>[r.code,r]));
const products=[];const first=await(await get('https://gm-electronics-api.onrender.com/api/v1/products?limit=100&page=1')).json();products.push(...first.data);
for(let page=2;page<=first.pagination.pages;page++)products.push(...(await(await get('https://gm-electronics-api.onrender.com/api/v1/products?limit=100&page='+page)).json()).data);
const variants=products.flatMap(p=>p.variantes);if(variants.length!==823)throw Error('Unexpected active universe: '+variants.length);
for(const v of variants){const e=expected.get(v.codigo);if(!e||Number(v.precio_pesos)!==e.price_ars||Number(v.precio_usd)!==e.price_usd||v.fecha_lista!=='2026-12-15'||v.stock_disponible!==e.catalog_available)throw Error('Price/date mismatch '+v.codigo);}
const json=JSON.stringify(products);for(const path of ['public/productos.json','src/data/productos.json'])await writeFile(new URL(path,root),json);
const report={task:'TAR-0051',price_date:'2026-12-15',codes:823,price_mismatches:0,stock_source_date:'2026-12-15',full_stock_import_pending:false,stock_evidence:'Commercial catalog215; original vector audit pending',new_codes_pending:0,pdf_date:'2026-12-15',real_orders_created:0};
await writeFile(new URL('public/price-verification-215.json',root),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
