from atlas import *
from html import escape
carto=load('carto')
links=[('s5.0','2026 年校方通知'),('main','宁大东区原图'),('diagram','三区图转载'),('ms','宁大梅山地理图'),('r2.1','宁大冠名公告'),('uom','曼大官方总图'),('engmap','曼大互动地图')]
src='　'.join(f'<a rel="noreferrer" target="_blank" href="{escape(meta["urls"][k])}">{label}</a>' for k,label in links)
keys=''.join(f'<button aria-pressed="false" data-cat="{k}"><i class="key" style="--c:{c}"></i>{v}</button>' for k,(c,v) in cats.items())
def sect(k):
    school,zone,n={'N':('宁波大学','主校区 · 东区、西区、北区','Ningbo University'),'M':('曼彻斯特大学','牛津路 · 萨克维尔街','The University of Manchester'),'S':('宁大 · 梅山校区','宁波大学','Meishan'),'R':('曼大 · 丁斯盖特','特藏图书馆','Deansgate'),'A':('曼大 · 法洛菲尔德','阿米蒂奇体育中心','Fallowfield')}[k]
    short=' short' if k in 'RA' else ''
    return f'<article class="pane"><div class="school"><h2>{school}</h2><span>{zone}</span></div><div id="view{k}" class="map{short}" aria-label="{school}校园图">{carto["svgs"][k]}</div><div class="caption"><span class="distance"><i id="bar{k}" class="scale"></i><span id="len{k}"></span></span><span>{n}</span></div></article>'
shortnames={r[0]:r[1] for vals in labels.values() for r in vals}
items=[]
for r in ds:
    uid=r['id'];g=shapes[site(uid)]['buildings'].get(uid)
    if g is not None:
        pt=sh.maximum_inscribed_circle(g,tolerance=.4).coords[0]
        anchor=[round(s/8,3) for s in pt]
    else:anchor=[]
    item={k:r[k] for k in 'id school zone name cat use val method gfa gfat note sources edges'.split()}
    item.update(anchor=anchor,site=site(uid) if anchor else '',cls=fcat(r),short=shortnames.get(uid,''),bounds=[round(e/8,3) for e in g.bounds] if anchor else [],kind=r['kind'],number=r['number'])
    items.append(item)
def jsobj(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
h=open('browser.html').read()
for k,v in dict(ADAPTIVE=open("dynamic.js").read(),KEYS=keys,A=sect('N')+sect('M'),B=sect('S')+sect('R')+sect('A'),SRC=src,ITEMS=jsobj(items),PALETTE=jsobj(cats)).items():
    h=h.replace('%%%'+k+'%%%',v)
assert '%%%' not in h
(out/'两校校园平面图.html').write_text(h)
print(len(h),len(items))
