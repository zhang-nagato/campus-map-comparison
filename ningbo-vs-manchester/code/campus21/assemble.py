from split import *
from collections import Counter
import re, os
def getfile(name):return json.load(open(name+'.json'))
urls={**getfile("urls2"),**getfile("addurl")}
allosm={**n,**getfile('meishan'),**getfile("manc"),**getfile("brook")}
official=getfile("official")
def link(k):return urls[k if k in urls else k+'.0']
def refs(s):
    return list(dict.fromkeys([link(k) for k in s.split()]))
def url(i):
    return 'https://www.openstreetmap.org/'+('relation/'+i[1:] if i.startswith('r') else 'way/'+i)
def num(x,q=10):return int(math.floor(x/q+0.5)*q)
def ids(s):return s.split("+") if s!="-" else []
def geoinfo(ids):
    ds=[allosm[i] for i in ids]
    if not ds:return None,[],''
    return sum(i["area"] for i in ds),[url(i) for i in ids],'、'.join([('R'+i[1:] if i[0]=='r' else 'W'+i)+' v'+allosm[i]['v']+' · '+allosm[i]['date'] for i in ids])
def lines(f):return [s.split('|') for s in open(f+'.txt').read().splitlines() if s]
allrows=[]
zones={'东':'主校区东区','西':'主校区西区','北':'主校区北区','主':'主校区','梅':'梅山校区'}
nlabels={'东':'东区','西':'西区','北':'北区','主':'主校区','梅':'梅山'}
for j,r in enumerate(lines('n'),1):
    assert len(r) in (7,9), (r,len(r))
    zone,name,cat,fn,v,src,note,gfa,gfat=(r+['',''])[:9]
    iswing=j<=12
    oid=grp[(j-1)//6] if iswing else v
    aa,ss,txt=geoinfo(ids(oid))
    method='开放图估算'; val=num(aa) if aa!=None else None
    alt=None; kind='主楼'
    if iswing:
        method="分翼估算"
        kind="楼翼"
        val=num(wings[j-1],50)
        note=note+'。仅计主体，连廊等共用部分另见「面积口径」。'
        src+=' main'
    if name.startswith("周亦卿"):
        method="报道占地";val=5100;alt=num(aa)
    if v in ['1557632962','r21214102']:method='施工期轮廓估算';kind='楼群'
    if v=='1548742523':method='局部估算';kind='主楼局部'
    if v=="-":method='仅有项目建筑面积' if gfa else '暂无可靠值'
    if v in ['232142818','1030614456','1548687795','1030614538']:src+=' diagram'
    if zone=='梅' and 'ms' not in src.split():src+=' ms'
    no=str(j) if j<=12 else ''
    xx=refs(src)
    allrows.append(dict(id='N%02d'%j,school='宁波大学',zone=zones[zone],cat=cat,number=no,name=name,use=fn,val=val,method=method,gfa=int(gfa) if gfa else None,gfat=gfat,note=note,alt=alt,shape=txt,official='',sources=xx,edges=ss,kind=kind))
ms=lines('m')+lines('more')
def morder(r):
    s=r[0]
    return int(s) if s.isnumeric() and s!='120' else dict(附北=201,附体=202,附城=203).get(s,204)
for j,r in enumerate(sorted(ms,key=morder),1):
    assert len(r) in (8,10), (r,len(r))
    sn,name,cat,fn,g,oid,src,note,gfa,gfat=(r+['',''])[:10]
    aa,ss,txt=geoinfo(ids(oid))
    manids=ids(g)
    man=sum(official[i]['area'] for i in manids) if manids else None
    ov=num(man) if man!=None else None
    if aa!=None and man!=None:
        p=allosm[ids(oid)[0]];q=official[manids[0]]
        dist=math.hypot((p["x"]-q["x"])*66400,(p["y"]-q["y"])*111300)
        if dist>35:print("dist",sn,name,round(dist))
    val=num(aa) if aa!=None else ov
    method='开放图估算' if aa!=None else '校图估算'
    alt=ov if aa!=None else None
    kind='主楼'
    if sn in ('11','38','42','47','82','124') and not name.startswith("Weston"):kind='合并轮廓'
    if sn in ('42','43','44','45','48','49','57','31','33'):kind='相连分区'
    if sn=='46':kind='两翼合计'
    if sn in ['22','74','76','123','124','附体']:kind='合作或邻近'
    if sn=='附北':kind='历史建筑'
    zone='牛津路'
    if sn in ['11','16','17','19','附北']:zone='萨克维尔街'
    if sn in ['120','121','附城']:zone={'120':'法洛菲尔德','121':'维多利亚公园','附城':'丁斯盖特'}[sn]
    nr=sn if sn.isnumeric() else ''
    xx=refs(src)
    if nr and sn!='120':xx+=refs('uom')
    elif sn=='120':xx+=[urls['uom'].replace('page=1','page=2')]
    if manids:ss.append(link('geo'))
    if sn in ['11','49','50','51','58','125'] and aa is not None:
        method='校图估算'
        val=ov
        alt=num(aa)
        if sn in ['49','50','51','58']:kind='相连分区'
    if alt and abs(alt-val)>val*.20:
        print('diff',sn,name,val,ov)
    allrows.append(dict(id='M%02d'%j,school='曼彻斯特大学',zone=zone,cat=cat,number=nr,name=name,use=fn,val=val,method=method,gfa=int(gfa) if gfa else None,gfat=gfat,note=note,alt=alt,shape=txt,official=g if g!='-' else '',sources=list(dict.fromkeys(xx)),edges=ss,kind=kind))
for row in allrows:
 assert row['sources'] and all(x.startswith('http') for x in row['sources']+row['edges'])
 assert row['edges'] or not row['val']
 if len(row['sources'])>3 or len(row['edges'])>3:print(row['id'],'nrefs',len(row['sources']),len(row['edges']))
 if any(len(x)>252 for x in row['sources']+row['edges']):print(row['id'],'(long)')
print(len(allrows),Counter(i['school'] for i in allrows), Counter(i['method'] for i in allrows),Counter(i['zone'] for i in allrows))
print(len(set(q for row in allrows for q in row["sources"]+row["edges"])))
print([(i,c) for i,c in Counter(x for r in allrows for x in r["edges"] if "openstreetmap" in x).items() if c>1])
json.dump(allrows,open('data.json','w'),ensure_ascii=False,indent=1)
for r in allrows:
 print(r['id'],r['number'],r['name'][:17],r['val'],r['alt'],r['gfa'],sep='\t',file=open('vals.txt','w' if r['id']=='N01' else 'a'))

