from north22 import *
from label import labels
from html import escape
import base64
import zipfile
def js(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
panels=''
for j,cn,en in [(0,'宁波大学','Ningbo University'),(1,'曼彻斯特大学','The University of Manchester')]:
    panels+=f"""<section class="panel" id="panel{j}">
    <div class="region"><div class="school"><h2>{cn}</h2><span class="en">{en}</span></div><div class="miniTools"><span class="place" id="place{j}"></span><button class="more" id="solo{j}">单独查看</button></div></div>
    <div id="map{j}" class="viewport active"><canvas id="canvas{j}" aria-label="{cn}三维校园模型"></canvas><canvas class="names" id="labels{j}"></canvas>
    <button class="north" id="north{j}" aria-label="正北朝上" title="恢复正北方向"><svg id="compass{j}" viewBox="0 0 40 40" aria-hidden="true"><text x="20" y="10" text-anchor="middle" fill="#173849" font-size="10" font-weight="bold">N</text><path d="M20 13L26.6 33L20 28L13.4 33Z" stroke="#123b51" stroke-width="1.4" fill="white"/><path d="M20 13V28L13.4 33Z" fill="#123b51"/></svg></button>
    <div class="scale"><i id="rule{j}"></i><span id="length{j}"></span></div></div>
    <div class="foot"><span id="caption{j}"></span><span id="range{j}"></span></div></section>"""
meta=load('meta')
refs='　'.join(f'<a target="_blank" rel="noreferrer" href="{escape(meta["urls"][k])}">{v}</a>' for k,v in [('s5.0','宁大通知'),('main','东区图'),('diagram','三区图转载'),('ms','梅山校区图'),('uom','曼大官方总图'),('engmap','曼大互动地图'),('osm','OpenStreetMap 署名')])
keys=''.join(f'<button aria-pressed="false" data-c="{c}"><i class="sw" style="--c:{a}"></i>{b}</button>' for c,(a,b) in cats.items())
rows=[]
for i,r in recs.items():
    q={k:r[k] for k in r if k not in ('official','shape','alt')}
    if q['site']:
        g=views[site(i)]['buildings'][i].simplify(1.1)
        q['simple']=[[[[round(x,1),round(z,1)] for x,z in list(l.coords)[:-1]] for l in [p.exterior,*p.interiors]] for p in sh.get_parts(g) if p.geom_type=='Polygon']
    rows.append(q)
rows.sort(key=lambda r:(r['id'][0]!='N',r['id']))
data={k:base64.b64encode((work/f'{k}.gz').read_bytes()).decode() for k in views}
jslib=Path('three.min.js').read_text()
jslib='/*'+Path('three.LICENSE').read_text()+'*/\n'+'!'+jslib[jslib.index('/**'):]
s=Path('view22.html').read_text()
for k,v in dict(KEYS=keys,PANELS=panels,LIB=jslib,JS=Path('scene22.js').read_text(),DATA=js(data),PAL=js(cats),TITLES=js({z[0]:z[1] for a in labels.values() for z in a}),ROWS=js(rows),FRAMES=js(frames),URLS=refs).items():
    s=s.replace('%%%'+k+'%%%',v)
assert '%%%' not in s
(dest/'两校三维校园对照.html').write_text(s)
print('Offline file',len(s),'Items',len(rows))

