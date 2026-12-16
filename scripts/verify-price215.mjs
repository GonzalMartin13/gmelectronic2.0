import assert from 'node:assert/strict';
import {chromium} from 'playwright';
const api='https://gm-electronics-api.onrender.com';
async function get(path){const r=await fetch(api+path);assert.equal(r.status,200);return r.json()}
const quantities=[['7006',1],['2047',20],['1538',6],['1612',2],['1986',1],['1775',5],['1776',3],['0223',10],['7045',1],['0971',1],['1812',2]];
const items=[];
for(const[code,quantity]of quantities){const res=await get('/api/v1/products?q='+code+'&limit=10');const v=res.data.flatMap(p=>p.variantes).find(v=>v.codigo===code);assert(v,code);assert.equal(v.fecha_lista,'2026-12-15');if(code==='2047')assert.equal(Number(v.precio_pesos),4182);items.push({variant_id:v.api_id,quantity});}
const r=await fetch(api+'/api/v1/orders/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,invoice:false})});assert.equal(r.status,200);const quote=(await r.json()).data;assert.equal(Number(quote.total),368669);
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
try{for(const width of [1440,390]){const page=await browser.newPage({viewport:{width,height:900}});await page.goto((process.env.SITE||'http://127.0.0.1:4173')+'/?q=2047',{waitUntil:'domcontentloaded'});const button=page.getByRole('button',{name:'Agregar al pedido',exact:true}).first();await button.waitFor({timeout:120000});await button.click();await page.getByRole('button',{name:'Pedido',exact:true}).click();const dialog=page.getByRole('dialog',{name:'Tu pedido',exact:true});await dialog.waitFor();assert((await dialog.innerText()).includes('4.182'));await page.close();}}
finally{await browser.close()}
console.log(JSON.stringify({passed:true,total:368669,units:52,api_price_date:'2026-12-15',desktop_mobile:true,real_orders_created:0}));
