import fitz,requests,re,pathlib,json,hashlib,base64,gzip,io
from PIL import Image,ImageDraw
R=pathlib.Path('.');d=requests.get('https://drive.usercontent.google.com/download?id=17gWIAFsr9DP608ZEzF3JTSw4nQcr-ywK&export=download&confirm=t',timeout=120).content
assert hashlib.sha256(d).hexdigest()=='2ccf9cf7edeccf51d442d73be95dffc09c34e5ccd954d0cc10b4601aaf194db1'
doc=fitz.open(stream=d,filetype='pdf');expected=json.loads((R/'catalog/prices-20261215.json').read_text()); wanted=set(["2094","3161","3162","3163","3164","3165","2126","2127","2132","2133","2136","2137","3062","3169","0665","0666","7124","7125","7126","7127","0124","1264","1265","1268","0615"]);images={};manifest={}
for page in doc:
 words=page.get_text('words');codes=[]
 for i,w in enumerate(words):
  if w[4].startswith('Cód') and i+1<len(words) and re.fullmatch(r'\d{4}',words[i+1][4]): codes.append((words[i+1][4],fitz.Rect(w[:4])))
 if not codes: continue
 xs=sorted(set(round(r.x0,1) for c,r in codes));ys=sorted(set(round(r.y0,1) for c,r in codes))
 for code,rect in codes:
  if code not in wanted:continue
  col=min(range(len(xs)),key=lambda i:abs(xs[i]-rect.x0));row=min(range(len(ys)),key=lambda i:abs(ys[i]-rect.y0))
  x0=0 if col==0 else (xs[col-1]+xs[col])/2+25
  x1=page.rect.width if col+1==len(xs) else (xs[col]+xs[col+1])/2+25
  y0=45 if row==0 else ys[row-1]+30
  ims=[im for im in page.get_image_info(xrefs=True)if im['xref'] and x0<(im['bbox'][0]+im['bbox'][2])/2<x1 and y0<(im['bbox'][1]+im['bbox'][3])/2<rect.y0 and (im['bbox'][3]-im['bbox'][1])>15]
  assert ims,('No matching photo',code,rect,xs,ys)
  im=max(ims,key=lambda a:(a['bbox'][2]-a['bbox'][0])*(a['bbox'][3]-a['bbox'][1])); b=doc.extract_image(im['xref'])['image'];image=Image.open(io.BytesIO(b)).convert('RGB');image.thumbnail((1000,850));buf=io.BytesIO();image.save(buf,format='JPEG',quality=90,optimize=True);b=buf.getvalue();sha=hashlib.sha256(b).hexdigest();path='images/f215-'+code+'-'+sha[:10]+'.jpg'
  images[path]=base64.b64encode(b).decode();manifest[code]={'path':path,'sha256':sha,'bytes':len(b),'catalog_page':page.number+1}
assert set(manifest)==wanted,(len(manifest),wanted-set(manifest))
(R/'catalog/list215-images.json.gz.b64').write_text(base64.b64encode(gzip.compress(json.dumps(images).encode())).decode());(R/'catalog/list215-image-manifest.json').write_text(json.dumps(manifest,indent=2))
sheet=Image.new('RGB',(1000,180*((len(manifest)+4)//5)),'white');draw=ImageDraw.Draw(sheet)
for i,(code,m)in enumerate(manifest.items()):
 im=Image.open(io.BytesIO(base64.b64decode(images[m['path']])));im.thumbnail((190,145));x=i%5*200;y=i//5*180;sheet.paste(im,(x,y));draw.text((x+3,y+150),code,fill='black')
buf=io.BytesIO();sheet.save(buf,format='JPEG',quality=80);print('CONTACT215:'+base64.b64encode(buf.getvalue()).decode())
print('PHOTOS215:'+json.dumps(manifest))
