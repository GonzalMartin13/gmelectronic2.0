import os,json,pathlib,re,hashlib,base64,gzip,io,collections,requests,fitz
from PIL import Image,ImageDraw
R=pathlib.Path(__file__).resolve().parents[1]; expected=json.loads((R/'catalog/expected-list215.json').read_text()); wanted={r['code']:r for r in expected['rows']}
local=os.environ.get('GM_CATALOG_SOURCE_PATH')
if local:
 data=pathlib.Path(local).read_bytes()
else:
 resp=requests.get('https://www.fastec.com.ar/importacion.pdf',timeout=120,headers={'User-Agent':'GM-Electronics-Catalog/215','Cache-Control':'no-cache'});resp.raise_for_status();data=resp.content
assert hashlib.sha256(data).hexdigest()=='7ff092079ed762e0df81acdbdf9101c35bcd03b0e6e464a7cc25d715a2cfe6fa','Original source checksum differs from verified attachment backup'
assert data.startswith(b'%PDF-'),'Supplier did not return PDF'
doc=fitz.open(stream=data,filetype='pdf');cover=doc[0].get_text()
assert re.search(r'LISTA:\s*215\b',cover) and re.search(r'15\s*/\s*12\s*/\s*26',cover),'Supplier online version differs from attachment'
assert len(data)==expected['attachment_bytes'] and len(doc)==117,('Supplier PDF size/version changed',len(data),len(doc))
rows=[];extra_photos={};photos={};issues=[]
num=lambda s:float(re.sub(r'[^\d,.]','',s).replace('.','').replace(',','.'))
colors={(196,215,155):True,(255,255,102):False,(255,255,0):False}
for p in doc:
 spans=[s for b in p.get_text('dict')['blocks']if b['type']==0 for l in b['lines']for s in l['spans']]
 codes=sorted([s for s in spans if re.fullmatch(r'\d{1,4}',s['text'].strip()) and 450<s['bbox'][0]<520 and s['bbox'][2]<555],key=lambda s:s['bbox'][1])
 if not codes:continue
 draws=[d for d in p.get_drawings()if d.get('fill')and tuple(round(v*255)for v in d['fill'])in colors];raster=p.get_pixmap(alpha=False)
 for i,s in enumerate(codes):
  code=s['text'].strip().zfill(4);rect=fitz.Rect(s['bbox']);cy=(rect.y0+rect.y1)/2;cx=(rect.x0+rect.x1)/2;y=rect.y0
  cells=[d for d in draws if d['rect'].contains(fitz.Point(cx,cy)) and d['rect'].width<140 and d['rect'].height<40]
  assert cells,('Missing stock cell',code,p.number+1)
  cell=min(cells,key=lambda d:d['rect'].get_area());color=tuple(round(v*255)for v in cell['fill']);available=colors[color]
  px=min((raster.pixel(x,int(cy)+dy)for x in[440,445,450,455,460]for dy in[-3,0,3]),key=lambda z:max(abs(a-b)for a,b in zip(z,color)))
  assert max(abs(a-b)for a,b in zip(px,color))<25,('Rendered stock mismatch',code,px,color)
  bottom=codes[i+1]['bbox'][1]-5 if i+1<len(codes)else min(y+143,p.rect.height)
  prices=sorted([a for a in spans if 435<a['bbox'][0]<556 and y<a['bbox'][1]<min(y+100,bottom)and a['text'].strip().startswith('$')],key=lambda a:a['bbox'][1]);assert len(prices)>=2,code
  if code not in wanted:continue
  e=wanted[code];ars=num(prices[0]['text']);usd=num(prices[1]['text'])
  assert ars==e['price_ars']and usd==e['price_usd'],('Attachment/online prices disagree',code,ars,usd,e)
  row={'code':code,'name':e['name'],'price_ars':ars,'price_usd':usd,'available':available,'page':p.number+1,'bbox':list(rect),'color':color}
  if code in expected['additional']:
   row['description']=p.get_text('text',clip=fitz.Rect(557,y-6,835,bottom)).strip()
   row['packaging']=' '.join(a['text']for a in spans if 435<a['bbox'][0]<556 and y+99<a['bbox'][1]<y+133)
   candidates=[im for im in p.get_image_info(xrefs=True)if im['xref']and fitz.Rect(im['bbox']).x0<310 and y+3<(fitz.Rect(im['bbox']).y0+fitz.Rect(im['bbox']).y1)/2<bottom and fitz.Rect(im['bbox']).height>30 and fitz.Rect(im['bbox']).width>30]
   if candidates:
    im=max(candidates,key=lambda im:fitz.Rect(im['bbox']).get_area());image=Image.open(io.BytesIO(doc.extract_image(im['xref'])['image'])).convert('RGB')
   else:
    pix=p.get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(8,y+12,305,bottom-5));image=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
   image.thumbnail((1000,850));buf=io.BytesIO();image.save(buf,format='JPEG',quality=88,optimize=True);b=buf.getvalue();sha=hashlib.sha256(b).hexdigest();path=f'images/f215-{code}-{sha[:10]}.jpg'
   extra_photos[path]=base64.b64encode(b).decode();row['new_image']={'path':path,'sha256':sha,'bytes':len(b)};photos[code]=b
  rows.append(row)
assert len(rows)==823 and len({r['code']for r in rows})==823 and set(wanted)=={r['code']for r in rows}
assert not [r['code']for r in rows if r['available']!=wanted[r['code']]['catalog_available']],'Earlier same-day catalog stock differs'
summary={'task':'TAR-0051','list':215,'date':'2026-12-15','source_url':'https://www.fastec.com.ar/importacion.pdf','source_bytes':len(data),'source_sha256':hashlib.sha256(data).hexdigest(),'source_pages':len(doc),'codes':823,'available':sum(r['available']for r in rows),'unavailable':sum(not r['available']for r in rows),'price_mismatches':0,'catalog_stock_mismatches':0,'new_images':len(extra_photos)}
(R/'catalog/validated-list215.json').write_text(json.dumps({'summary':summary,'rows':rows},ensure_ascii=False,separators=(',',':')))
(R/'catalog/list215-new-images.json.gz.b64').write_text(base64.b64encode(gzip.compress(json.dumps(extra_photos).encode())).decode())
thumbs=Image.new('RGB',(1000,180*((len(photos)+4)//5)),'white');draw=ImageDraw.Draw(thumbs)
for i,(code,b)in enumerate(photos.items()):
 im=Image.open(io.BytesIO(b));im.thumbnail((190,145));x=(i%5)*200;y=(i//5)*180;thumbs.paste(im,(x,y));draw.text((x+4,y+148),code,fill='black')
buf=io.BytesIO();thumbs.save(buf,format='JPEG',quality=80);print('GM215_CONTACT:'+base64.b64encode(buf.getvalue()).decode())
print('GM215_REPORT:'+json.dumps(summary),flush=True)
