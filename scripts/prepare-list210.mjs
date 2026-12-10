import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const root=new URL('../',import.meta.url),source=JSON.parse(await readFile(new URL('catalog/source-20261208.json',root),'utf8'));
async function get(url){const response=await fetch(url,{headers:{'Cache-Control':'no-cache'},signal:AbortSignal.timeout(90000)});if(!response.ok)throw Error('HTTP '+response.status+' '+url);return response;}
let pdf,error;
for(const url of ['https://drive.usercontent.google.com/download?id=17gWIAFsr9DP608ZEzF3JTSw4nQcr-ywK&export=download&confirm=t','https://drive.google.com/uc?export=download&id=17gWIAFsr9DP608ZEzF3JTSw4nQcr-ywK&confirm=t']){
 try{const bytes=Buffer.from(await (await get(url)).arrayBuffer());if(bytes.length!==source.pdf_bytes||createHash('sha256').update(bytes).digest('hex')!==source.pdf_sha256)throw Error('Commercial PDF checksum mismatch');pdf=bytes;break;}catch(e){error=e;}
}
if(!pdf)throw error;await mkdir(new URL('public/',root),{recursive:true});await writeFile(new URL('public/'+source.pdf_filename,root),pdf);
const products=[];const first=await (await get('https://gm-electronics-api.onrender.com/api/v1/products?limit=100&page=1')).json();products.push(...first.data);
for(let page=2;page<=first.pagination.pages;page++){const result=await (await get('https://gm-electronics-api.onrender.com/api/v1/products?limit=100&page='+page)).json();products.push(...result.data);}
if(products.length!==source.products||products.length!==first.pagination.total)throw Error('Product count mismatch');
const variants=Object.fromEntries(products.flatMap(p=>p.variantes.map(v=>[v.codigo,v]))),expected=new Map(source.rows.map(r=>[r.code,r]));
if(Object.keys(variants).length!==source.codes)throw Error('Code count mismatch');
for(const [code,v]of Object.entries(variants)){const e=expected.get(code);if(!e||Number(v.precio_pesos)!==e.price_ars||Number(v.precio_usd)!==e.price_usd||v.stock_disponible!==e.available||v.fecha_lista!==source.source_date)throw Error('API/source mismatch: '+code);}
const json=JSON.stringify(products);await mkdir(new URL('src/data/',root),{recursive:true});for(const path of ['public/productos.json','src/data/productos.json'])await writeFile(new URL(path,root),json);
const report={task:'TAR-0050',list:210,products:products.length,codes:source.codes,available:source.available,unavailable:source.unavailable,source_date:source.source_date,pdf_pages:source.pdf_pages,pdf_sha256:source.pdf_sha256,pdf_bytes:pdf.length,price_stock_mismatches:0,real_orders_sent:0};await writeFile(new URL('public/catalog-verification-210.json',root),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
