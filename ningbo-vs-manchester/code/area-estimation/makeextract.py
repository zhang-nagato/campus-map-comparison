from spatial import *
from pathlib import Path
import numpy as np
import contextlib
import zipfile
outdir=Path('/private/tmp/uni-area-20261222')
root=Path('/Users/zhangqiyue/Desktop/room')
rs=json.loads(zipfile.ZipFile(next((root/'output').glob('*/*.zip'))).read('建筑索引.json'))['records']
views={}
for k in locs:
    lon,lat,ww,hh,files=locs[k]
    if k=='N':locs[k]=(lon,lat,ww,2640,files+['northmore'])
    if k=='M':locs[k]=(lon,lat,ww,hh,files)
    views[k]=collect(k)
    locs[k]=(lon,lat,ww,hh,files)
frames={'N':(0,-180,2160,2160),'M':(0,0,2160,2160),'S':(0,0,1344,928),'R':(0,0,896,768),'A':(0,0,896,768)}
nf=views['N']['feats'];nb=views['N']['buildings']
def poly(i):return polyof('N')(O[i]['outer']+O[i]['inner'])
def osm(i):return 'https://www.openstreetmap.org/way/'+i
oids=['1557632976','769687418','1557632974','769687416','1557632972','769687413','769695903','1557632970','1557632968','769695902']
lookup=oids+['r10676319','r10676320','r10676321','1557632966','770248564','770248562','r21239024','770248563']
src=[(238,238),(225,215),(222,192),(219,173),(260,141),(270,156),(318,168),(317,185),(315,209),(314,232),(184,475),(183,445),(185,413),(186,315),(268,316),(229,365),(318,332),(175,364)]
proj=toM(*locs['N'][:2])
xy=[proj(O[i]['x'],O[i]['y']) for i in lookup]
X=np.c_[src,np.ones(len(src))]
A=np.linalg.lstsq(X,xy,rcond=None)[0]
residual=float(np.sqrt(np.sum((X@A-xy)**2,axis=1).mean()))
def mapped(pts):
    return sh.Polygon([tuple(np.r_[x,y,1]@A) for x,y in pts]).buffer(0)
def hold(g):
    return abs(g.area-0)>1
s_diet='https://hqbzc.cug.edu.cn/info/1055/3129.htm'
s_nbu='https://www.sohu.com/a/237661853_695615'
s_med=['https://news.cnnb.com.cn/system/2024/03/22/030573457.shtml','https://news.cnnb.com.cn/system/2023/07/31/030510686.shtml']
def put(i,name,g,cat,use,note,links,wayids,kind='建筑'):
    uid=f'N{i:02}'
    r=dict(id=uid,school='宁波大学',zone='主校区北区',cat=cat,number='',name=name,use=use,val=round(g.area/10)*10 if kind=='建筑' else None,
           method=('开放图估算' if wayids else '参考图估算') if kind=='建筑' else '场地或构筑物',gfa=None,gfat='',note=note,shape=' / '.join(wayids),official='',sources=links,edges=[osm(a) for a in wayids],kind=kind,new=True)
    nb[uid]=g
    recs[uid]=r
    return r
bridges=['1557632975','769887456','1557632973','1557632971','1557632969','1557632967']
for j,i in enumerate(oids,1):
    put(84+j,f'学生二村 {j} 号楼',poly(i),'住宿','北区学生公寓，供学生住宿与日常起居。','楼号按两张参考图与建筑轮廓匹配，附属连廊另绘。楼层与高度按同类公寓估算。',[s_nbu],[i])
dining=mapped([(294.5,112),(319,97.4),(324,102),(327,110),(327,119),(325,126),(327,130),(312,139.5),(307,135),(304,130),(300,132),(295,123),(299,120)])
put(95,'第五餐厅',dining,'餐饮','学生二村东北侧的北区学生餐厅。','外轮廓取自所给两张总图，依据中官西路与宿舍楼位置校准。模型按两层用餐空间推定。',[s_diet,'https://m.bendibao.com/wangdian/dian/5448272.shtm'],[])
put(96,'琴房',poly('770248563'),'教学','音乐练习及排练空间。','对应图上杨咏曼楼西侧的琴房。',[],['770248563'])
gate=sh.Polygon([(-599,-928),(-593,-931),(-579,-933),(-568,-932),(-555,-928),(-555,-921),(-563,-924),(-578,-926),(-593,-924),(-599,-921)])
put(97,'学生二村大门',gate,'生活','毓秀路北侧的宿舍区入口。','依据参考图概括门廊与通道，未计入建筑占地。',[],[],'门廊')
put(98,'北区网球场',poly('770248360'),'体育','忻元甫楼以南的网球运动场。','两份参考图都示意为球场。开放地图带有体育馆标签，按图示保留运动场地，不推定封闭屋盖。',[],['770248360'],'场地')
put(99,'北区综合球场',unary_union([poly(i) for i in ['1550279566','1550279562','1550279563']]),'体育','毓秀路南侧的球类活动区。','参考图中可见篮球场，结合开放地图补绘运动区域。屋盖情况未核。',[],['1550279566','1550279562','1550279563'],'场地')
ncampus=mapped([(200,177.3),(333,89),(340,140),(343,239),(337,246),(203,248)])
nf['campus'].append(ncampus)
nf['dorm']=[g for g in nf['dorm'] if not g.intersects(ncampus)]
nf['links2']=[poly(i) for i in bridges]
nf['links3']=[poly(i) for i in ['1557632963','1557632964','1557632965']]
nf['pitch']=[g for g in nf['pitch'] if g.centroid.y>-800]
nf['pitch'].extend([nb['N98'],nb['N99']])
nf['halo生活'].append(ncampus.buffer(-5))
nf['park'].append(sh.Polygon([(-615,-1008),(-556,-1057),(-569,-974),(-580,-961)]))
nf['park'].append(sh.box(-753,-855,-543,-818))
for path in [[(-574,-889),(-574,-929),(-576,-953)], [(-682,-902),(-647,-903),(-579,-906),(-462,-908)],[(-549,-1063),(-578,-959)], [(-679,-1090),(-618,-1126),(-550,-1167),(-489,-1202)],[(-533,-1092),(-546,-1118),(-571,-1152)],[(-533,-1090),(-525,-1090),(-455,-1094)],[(-536,-1112),(-471,-1152)]]:
    nf['path'].append(sh.LineString(path))
# The grey site east of north campus belongs to the surrounding development.
grey=[]
for x,y,w,h in [(348,275,15,9),(367,278,29,8),(402,274,14,12),(346,300,14,8),(396,299,18,9),(345,329,15,8),(392,334,16,8),(346,356,15,9),(382,354,21,10),(349,382,14,8),(374,380,17,10),(348,398,17,8),(373,397,18,8)]:
    grey.append(mapped([(x,y),(x+w,y),(x+w,y+h),(x,y+h)]))
nf['streetExtra']=grey
nf['bld'].extend(grey)
nf['extras']=[poly(i) for i in ['770248539','770248543','769687417']]
nf['extras'].append(mapped([(162,375),(170,375),(170,380),(167,380),(167,389),(162,389)]))
# West rows of the student living neighbourhood and sport/gate service structures.
nf['extras']+= [mapped([(280,138),(290,131),(299,144),(288,150)]),mapped([(248,496),(252,496),(252,501),(248,501)]),sh.box(-769,-422,-748,-415),sh.box(-668,-863,-659,-857)]
# Project cleanup keeps all prior records and removes grey duplicate traces.
allg=unary_union([*nb.values(),*nf['links2'],*nf['links3'],*nf['extras']]).buffer(.65)
nf['bld']=[p for g in nf['bld'] for p in sh.get_parts(g.difference(allg)) if p.geom_type=='Polygon' and p.area>20 and p.area>g.area*.25]
for k,b in views.items():
    x,z,w,h=frames[k]
    lim=sh.box(x-w/2,z-h/2,x+w/2,z+h/2)
    for key,arr in list(b['feats'].items()):
        b['feats'][key]=[q for g in arr if g.intersects(lim) for q in sh.get_parts(g if lim.contains(g) else g.intersection(lim)) if q.geom_type in ('LineString','Polygon') and not q.is_empty]
    for i,g in b['buildings'].items():
        assert lim.contains(g) and g.is_valid,(i,lim.bounds,g.bounds)
    for i,j in itertools.combinations(b['buildings'],2):
        if i<'N85' and j<'N85':continue
        gi=b['buildings'][i];gj=b['buildings'][j]
        if gi.intersection(gj).area>3:print('Overlap',i,j,gi.intersection(gj).area)
# Heights are in metres. Values marked as estimates use building type and known floors.
assert all(recs[r['id']]['val']==r['refFootprintM2'] for r in rs)
assert {r['id'] for r in rs if r['scene']} == {uid for v in views.values() for uid in v['buildings']}
for k,b in views.items():
    item={name:{i:sh.to_wkb(g,hex=True) if name=='buildings' else [sh.to_wkb(p,hex=True) for p in g] for i,g in gs.items()} for name,gs in b.items()}
    (outdir/(k+'.json')).write_text(json.dumps(item,ensure_ascii=False))
(outdir/'index.json').write_text(json.dumps(rs,ensure_ascii=False))
