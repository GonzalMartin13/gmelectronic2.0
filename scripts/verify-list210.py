import json,pathlib,hashlib,re,sys,time
import requests,fitz
R=pathlib.Path(__file__).resolve().parents[1];source=json.loads((R/'catalog/source-20261208.json').read_text());expected={r['code']:r for r in source['rows']}
public='--public'in sys.argv;origin='https://gmelectronic2-0.vercel.app';out=R/'qa/list210';out.mkdir(parents=True,exist_ok=True)
def get(url):
 r=requests.get(url,timeout=90,headers={'Cache-Control':'no-cache'});r.raise_for_status();return r
if public:
 for i in range(30):
  try:
   r=get(origin+'/catalog-verification-210.json');a=r.json();assert a['pdf_sha256']==source['pdf_sha256'];break
  except Exception:
   if i==29:raise
   time.sleep(10)
 data=get(origin+'/'+source['pdf_filename']).content
else:data=(R/'public'/source['pdf_filename']).read_bytes()
assert len(data)==source['pdf_bytes'] and hashlib.sha256(data).hexdigest()==source['pdf_sha256']
doc=fitz.open(stream=data,filetype='pdf');codes=[];prices=[]
for i,p in enumerate(doc):
 t=p.get_text();cs=re.findall(r'C[oó]d[.:\\s]*([0-9]{1,4})',t,re.I);assert len(cs)<=16;codes.extend(cs);prices.extend(int(v.replace('.',''))for v in re.findall(r'\\$\\s*([\\d.]+)',t));assert ('APARTADO FINAL'in t)==(i>=50)
assert len(doc)==63 and codes==source['pdf_ordered_codes']and len(set(codes))==795
assert all(p==expected[c]['price_ars']for c,p in zip(codes,prices))and len(prices)==795
api='https://gm-electronics-api.onrender.com';first=get(api+'/api/v1/products?limit=100&page=1').json();products=first['data']
for page in range(2,first['pagination']['pages']+1):products.extend(get(api+'/api/v1/products?limit=100&page='+str(page)).json()['data'])
variants={v['codigo']:v for p in products for v in p['variantes']};assert len(products)==692 and set(variants)==set(expected)
for c,v in variants.items():
 e=expected[c];assert float(v['precio_pesos'])==e['price_ars'] and float(v['precio_usd'])==e['price_usd']and v['stock_disponible']==e['available']and v['fecha_lista']=='2026-12-08'
assets=json.loads((R/'catalog/list210-new-assets.json').read_text())
for asset in assets:
 b=get(api+'/'+asset['path']).content;assert len(b)==asset['size']and hashlib.sha256(b).hexdigest()==asset['sha']
if public:
 export=get(origin+'/productos.json').json();assert len(export)==692;ev={v['codigo']:v for p in export for v in p['variantes']};assert ev==variants
 html=get(origin).text;scripts=re.findall(r'<script[^>]+src="([^"]+)"',html);assert any(source['pdf_filename']in get(origin+p).text for p in scripts if p.startswith('/'))
report={'passed':True,'public':public,'products':692,'codes':795,'available':684,'unavailable':111,'pdf_pages':63,'new_images_verified':len(assets),'pdf_sha256':source['pdf_sha256'],'pdf_bytes':len(data),'price_stock_mismatches':0,'real_orders_sent':0}
(out/('public-report.json'if public else'preview-report.json')).write_text(json.dumps(report,indent=2));print(json.dumps(report))
