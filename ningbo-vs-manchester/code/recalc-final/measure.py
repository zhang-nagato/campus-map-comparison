from pathlib import Path
import json,re,collections,hashlib
from lxml import etree,html
import shapely as s
from collections import defaultdict,Counter
D=Path('/private/tmp/campus-recalc-final-2212')
f=Path('/Users/zhangqiyue/Desktop/room/两校校园平面地图对比_终版.html')
txt=f.read_text(encoding='utf-8')
a=json.loads(re.search(r'^const ITEMS = (.*?);\s*$',txt,re.M)[1]);items={r['id']:r for r in a}
roots={k:etree.fromstring(z.encode()) for (z,k) in re.findall(r'(<svg [^>]*class="campus-svg" data-site="(\w)"[\s\S]*?</svg>)',txt)}
for root in roots.values():
 for ele in root.iter():
  if isinstance(ele.tag,str):ele.tag=ele.tag.rsplit('}',1)[-1]

from shapely.ops import unary_union as union
def rings(path):
 d=path.get("d")
 assert not re.search("[a-zA-LN-Y]",d)
 seg=re.findall('M([^MZ]+)Z',d)
 assert len(seg)==d.count('M')==d.count('Z')
 ps=[]
 for one in seg:
  points=[tuple(map(float,p.split(','))) for p in one.strip().split()]
  if len(points)<3:continue
  poly=s.Polygon(points)
  if not poly.is_valid:poly=s.make_valid(poly)
  ps.extend(z for z in s.get_parts(poly) if z.geom_type=='Polygon' and z.area>0)
 return ps
def parts(x):
 return [p for p in s.get_parts(x) if p.geom_type=='Polygon' and p.area>0]
def trueShape(path):
 ps=rings(path)
 r=s.Polygon()
 for p in ps:r=r.symmetric_difference(p)
 return r
def mid(x):
 return tuple(round(v,1) for v in x.centroid.coords[0])
L={};BG={};BL={};EX={}
for k,root in roots.items():
 gp=root.xpath('.//g[@class="layer-ground"]/path[@fill="#FAF8F2"]')
 L[k]=union([trueShape(p) for p in gp])
 EX[k]={p.get('data-zone'):trueShape(p[0]) for p in root.xpath('.//g[@class="layer-context"]/g[@class="supp-areas"]')}
 BL[k]={p.getparent().get('data-id'):trueShape(p) for p in root.xpath('.//g[@class="campus-bld"]//path[@class="b-shape"]')}
 BG[k]=root.xpath('.//g[@class="layer-context"]/path')[0]
def base(k):
 return {i:t for i,t in BL[k].items() if (items[i]['type'] not in ['合作或邻近','历史建筑','场地','门廊'] or i=='M76')}

import math,statistics
from shapely.affinity import translate
from statistics import median
def rawrings(p):
 return [s.Polygon([tuple(map(float,w.split(','))) for w in dd.strip().split()]).buffer(0) for dd in re.findall('M([^MZ]+)Z',p.get('d'))]
def matching(k):
 seq=[rawrings(p) for p in roots[k].xpath(".//g[@class='layer-shadows']/path")[:3]]
 assert all(len(a)==len(seq[0]) for a in seq)
 return seq,s.STRtree(seq[0])
def bestfit(p,look):
 seq,tree=look
 if p.area<80:return None
 options=[]
 for i in tree.query(p.centroid,predicate='dwithin',distance=85):
  ys=[shadows[i] for shadows in seq]
  if not all(0.975<y.area/p.area<1.025 for y in ys):continue
  offsets=[(r.centroid.x-p.centroid.x,r.centroid.y-p.centroid.y) for r in ys]
  if any(t[0]<0 or t[1]>0 for t in offsets):continue
  dis=[math.hypot(dx,dy) for dx,dy in offsets]
  if not dis[0]>dis[1]>dis[2]>0:continue
  errs=[translate(p,dx,dy).symmetric_difference(y).area/p.area for y,(dx,dy) in zip(ys,offsets)]
  if max(errs)>.04:continue
  if max(abs(dx*offsets[0][1]-dy*offsets[0][0])/dis[0] for dx,dy in offsets)>.65:continue
  options.append((sum(errs),dis,int(i)))
 return min(options) if options else None
shmaps={k:matching(k) for k in roots}
fits={}
for k,ls in BL.items():
 for uid,p in ls.items():
  if not items[uid]['high'] or not uid in base(k): continue
  m=bestfit(p,shmaps[k])
  if m:fits[uid]=m[1]
trial=sorted(fits)
train=trial[::2]
valid=trial[1::2]
scale=[median(fits[uid][i]/items[uid]['high'] for uid in train) for i in range(3)]
def hp(ds):
 return sum(ds[i]*scale[i] for i in range(3))/sum(u*u for u in scale)
def maeh(keys):
 return sum(abs(hp(fits[i])-items[i]['high']) for i in keys)/len(keys)
def hmatch(p,k):
 r=bestfit(p,shmaps[k]);return (hp(r[1]),r[1]) if r else (None,None)
if __name__=='__main__':
 print('fit',len(fits),len(train),len(valid),scale,round(maeh(valid),3), 'height holdout max',max((abs(hp(fits[i])-items[i]['high']),i) for i in valid))
 print('validation largest',sorted([(round(abs(hp(v)-items[i]['high']),2),i) for i,v in fits.items()],reverse=True)[:8])
for k in 'NSA':
 ps=rings(roots[k].xpath(".//g[@class='layer-context']/g[@data-zone='生活']/path")[0])
 hs=[hmatch(p,k)[0] for p in ps]
 if __name__=='__main__':print(k,Counter(round(v,1) if v else 'MISS' for v in hs),[(j,round(p.area)) for j,(p,t) in enumerate(zip(ps,hs)) if not t])

from math import floor
hper=round(median([v['high']/v['floors'] for v in a if v['floors'] and v['sub']=='住宿']),3)
def rnd(x):return int(floor(x+.5))
def labelled(k):
 g=roots[k].xpath('.//g[@class="layer-ground"]/path[@fill="#FAF8F2"]')
 shapes=[p for tag in g for p in rings(tag)]
 holes=[p for p in shapes if any(t.area>p.area and t.covers(p) for t in shapes)]
 shells=[p for p in shapes if p not in holes];whole=union(shells)
 land=whole.difference(union(holes))
 return land,sum(p.area for p in shells),sum(p.area for p in shells)-whole.area,union(holes).area
regions=dict(N='宁大主校区',S='梅山校区',M='曼大主图',A='法洛菲尔德',R='丁斯盖特')
notes={'N36':'按终版矢量图计基底。单项报道的 5,100 ㎡与图形不符，另列影响。','N48':'图形已含北翼，补绘连廊见下一页。所列 46,000 ㎡对应更大楼群，未套用。','N52':'含科创中心规划面积，计入整项一次。交付状态未核。','N61':'四栋主体扣天井。总量含连廊，粉色底衬不计作实楼。','N44':'索引只有项目面积，无法确认是否对应补绘楼。单列备查。','N62':'缺少可靠单体边界及面积。','M76':'索引归到合作或邻近，按终版制图说明作为学校附属酒店计。','N100':'按终版新增宾馆计算。图示阴影与标高冲突，采用索引层数。','M72':'楼体仍在图内，按建筑存量计入。','N75':'两栋共 9,594 ㎡，按各自展开面积分配。','N76':'与 N75 共享同一笔项目面积，按比例分配。'}
bothamt=int(re.search(r'([0-9,]+) ㎡',items['N75']['notes'])[1].replace(',',''))
summary={};indexrows=[];addition=[];lands=[]
def mainorder(i):return int(i[1:])
for k,nm in regions.items():
 g,outer,dup,holes=labelled(k)
 coverage=s.Polygon();listed=base(k);mainrows=[];plus=[]
 for i in sorted(BL[k],key=mainorder):
  el=items[i];b=BL[k][i];ok=i in listed
  p=b.difference(coverage) if ok else s.Polygon()
  if ok:coverage=coverage.union(b)
  qty=el['floors']
  amt=el['gfa']
  source=('单体或项目' if amt and i!='N48' else ('合并面积' if i in ['N75','N76'] else '基底乘层数')) if ok else '不计 · '+el['type']
  rec=dict(uid=i,region=k,name=el['name'],ref=el['val'],gross=b.area,foot=p.area if ok else None,floors=qty,source=source,reported=amt,comment=notes.get(i,el['notes'] or el['hbasis']),model=p.area*qty if ok else 0,inc=ok,height=el['high'],shadow=hp(fits[i]) if i in fits else None,hb=el['hbasis'],usage=el['sub'])
  rec['total']=amt if amt and i!='N48' else rec['model']
  mainrows.append(rec)
 if k=='S':
  subs=[v for v in mainrows if v['uid'] in ('N75','N76')]
  for v in subs:v['total']=v['model']*bothamt/sum(t['model'] for t in subs)
 if k=='N':
  for i in ['N44','N62']:
   el=items[i]
   mainrows.append(dict(uid=i,region=k,name=el['name'],ref=None,gross=None,foot=None,floors=None,source='不计 · 无定位',reported=el['gfa'],comment=notes[i],model=0,total=0,inc=False,height=None,shadow=None,hb=el['hbasis'],usage=el['sub']))
 mainrows.sort(key=lambda v:mainorder(v['uid']))
 indexrows.extend(mainrows)
 assert abs(sum(v['foot'] or 0 for v in mainrows)-coverage.area)<.01
 mainA=coverage.area
 for zone,extra in EX[k].items():
  if zone=='生活':
   ps=rings(roots[k].xpath('.//g[@class="layer-context"]/g[@data-zone="生活"]/path')[0])
  else:ps=parts(extra)
  for j,p in enumerate(ps,1):
   net=p.difference(coverage);coverage=coverage.union(p)
   h,ds=hmatch(p,k) if zone=='生活' else (None,None)
   note=''
   x,y=mid(p)
   if zone=='生活':
    assert h is not None
    if k=='N' and y<-900:
     name='学生二村连廊';fl=3;method='连廊';note='索引明确连廊另绘，按三层有效连接计。'
    else:
     name='公寓或生活配套';method='图高折算'
     fl=max(1,rnd((rnd(h*2)/2)/hper));note='取图示高度至最近 0.5 米，按住宿类每层中位高度折算。'
     if k=='N' and x<-690 and p.area>4000:
      fl=3;method='餐厅';name='疑似西区餐厅';note='西侧最大生活类轮廓按餐厅估，参考 N38、N39、N40 和 N95。'
   if zone=='教学':
    if x<-350: name='潘天寿楼连接部分';fl=3;method='连廊'
    elif y>220:name='包玉书楼连接部分';fl=3;method='连廊'
    else:name='包玉刚楼公用部分';fl=2;method='平台';note='门厅、平台和连廊扣除六个分翼后，按两层有效楼面估。'
    if not note:note='已扣主体重叠，连廊按三层有效楼面估。'
   if zone=='医疗':
    name='医学楼群连廊';fl=None;method='已含';note='净投影计入建筑占地，楼面已含在 N61 项目总量。'
   row=dict(region=k,uid=k+'-'+dict(教学='T',医疗='H',生活='L')[zone]+('%02d'%j),name=name,x=x,y=y,gross=p.area,foot=net.area,ht=h,ds=ds,fl=fl,method=method,note=note,total=net.area*(fl or 0))
   plus.append(row);addition.append(row)
 outside=coverage.difference(g).area
 usite=coverage.union(g).area
 area=coverage.area
 supp=area-mainA
 mainGFA=sum(v['total'] for v in mainrows)
 extraGFA=sum(v['total'] for v in plus)
 checkgeom=union([*listed.values(),*EX[k].values()])
 assert abs(area-checkgeom.area)<.05
 assert abs(area-mainA-sum(v['foot'] for v in plus))<.01
 assert abs(outer-dup-holes+outside-usite)<.01
 data=dict(region=k,name=nm,outer=outer,dup=dup,holes=holes,site=g.area,outside=outside,land=usite,mainA=mainA,extraA=supp,foot=area,ixGFA=mainGFA,extraGFA=extraGFA,total=mainGFA+extraGFA,impact=sum(v['foot'] for v in plus if v['fl'] and v['fl']>1),included=len(listed),allidx=len(mainrows),shapes=len(plus),model=sum(v['model'] for v in mainrows),indexarea=sum(v['ref'] or 0 for v in mainrows),indexraw=sum((v['ref'] or 0)*(v['floors'] or 0) for v in mainrows))
 lands.append(data)
 print(k,'area,land,gfa,extra',*(round(data[q],1)for q in ('foot','land','total','extraA','extraGFA','outside')))
for group in ['NS','MAR']:
 rr=[t for t in lands if t['region'] in group]
 t={i:sum(r[i] for r in rr) for i in rr[0] if i not in ['name','region']}
 t['far']=t['total']/t['land'];t['cover']=t['foot']/t['land'];summary[group]=t
 print(group,{key:round(x,5 if x<2 else 1) for key,x in t.items()})
print('sum',len(indexrows),len(addition),Counter(v['method'] for v in addition))
assert len(indexrows)==len({r['uid'] for r in indexrows})==len(a)==184
(D/'revised.json').write_text(json.dumps(dict(areas=lands,main=indexrows,other=addition,regions=regions,summary=summary,scale=scale,hper=hper,pair=bothamt,digest=hashlib.sha256(f.read_bytes()).hexdigest(),totalfit=len(fits),goodfit=sum(abs(hp(fits[u])-items[u]['high'])<.2 for u in fits)),ensure_ascii=False))
