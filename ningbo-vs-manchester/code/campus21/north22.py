from spatial import *
from art import cats,col,mix
from shapely.affinity import translate,rotate
import numpy as np
from pathlib import Path
import math
dest=Path('/Users/zhangqiyue/Desktop/room/output/校园三维对照_北区增补版')
work=Path('v2work')
site0=site
def site(i):return 'N' if i.startswith('N') and int(i[1:])>=85 else site0(i)
def rawN():
    orig=locs['N']
    locs['N']=(*orig[:3],2640,orig[-1]+['northmore'])
    b=collect('N')
    locs['N']=orig
    pickle.dump(b,open(work/'north.pkl','wb'))
if not (work/'north.pkl').exists():rawN()
views=material();views['N']=pickle.load(open(work/'north.pkl','rb'))
# Keep the original local metre coordinate system, extending the north edge 180 m.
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
refM8='https://www.manchester.ac.uk/about/news/construction-completed-on-uks-largest-engineering-campus-at-the-university-of-manchester/'
refM69='https://documents.manchester.ac.uk/display.aspx?DocID=20049#page=3'
refM78='https://www.manchester.ac.uk/about/news/first-picture-of-universitys-henry-royce-institute-building/'
refM78b='https://www.manchester.ac.uk/about/magazine/features/turning-science-into-big-business/'
refN13='https://liuxue.xdf.cn/blog/zhangyidan18/blog/5068520.shtml?from=wapshare'
nfloors=[5]*6+[5]*6+[5,3,10,5,3,1,5,5,5,6,5,6,5,5,5,6,5,7,3,5,5,4,3,3,4,3,2,3,4,12,12,0,5,4,5,5,4,2,2,9,5,5,5,6,6,5,6,4,16,0,5,5,6,6,5,5,4,2,5,2,3,6,5,2,5,2,2,3,3,12,11,11]+[6]*10+[2,3,1,0,0]
mfloors=[4,6,6,3,3,3,3,8,5,5,5,7,6,2,4,2,3,5,4,3,4,5,3,4,4,4,4,4,4,4,2,4,5,4,5,4,3,3,8,4,8,2,4,2,4,2,4,3,3,4,4,4,3,1,5,5,5,2,4,6,5,4,3,3,6,4,5,5,5,3,6,15,6,6,3,19,5,9,4,5,7,2,4,2]
assert len(nfloors)==99 and len(mfloors)==84
specific={'N13':26,'N15':42,'N17':18,'N18':9.5,'N19':22.5,'N31':15,'N35':19,'N36':23.5,'N37':16,'N42':39,'N43':39,'N50':13,'N51':14,'N52':41,'N59':26,'N60':21,'N61':74.95,'N70':13.6,'N72':13.5,'N76':16,'N78':16,'N79':15,'N95':10.8,'N97':6.7,'N98':0.18,'N99':0.18,'M05':16,'M06':18.5,'M08':39,'M12':32,'M18':27,'M23':20,'M25':26,'M29':23.8,'M30':22,'M31':33.5,'M32':44.2,'M36':22,'M38':21,'M43':19,'M54':40,'M58':15,'M59':25.4,'M64':17.5,'M69':24,'M72':48,'M76':61,'M78':46,'M80':38,'M82':18,'M83':31,'M84':14.5}
for uid,r in recs.items():
    j=int(uid[1:])
    k=site(uid)
    r['cls']=fcat(r);r['site']=k
    r['new']=j>84
    if uid not in views[k]['buildings']:
        r.update(stories=0,high=0,anchor=[],site='',origin='无可靠独立轮廓，未生成模型。',verified=False);continue
    g=views[k]['buildings'][uid]
    pt=sh.maximum_inscribed_circle(g,tolerance=.36).coords[0]
    f=(nfloors if uid[0]=='N' else mfloors)[j-1]
    h=specific.get(uid,round(f*dict(住宿=3.1,科研=4.25,活动=3.9,体育=5.1,教学=3.9,医疗=4.3,行政=3.84,餐饮=4.5,文化=4.4,图书=4.3).get(r['cat'],3.75)+1.2,1))
    tagged=[O[('r' if 'relation/' in u else '')+u.split('/')[-1]]['tags'].get('building:levels') for u in r['edges'] if 'openstreetmap' in u]
    confirmed=str(f) in tagged
    origin='层数取自开放地图，米制高度按建筑用途估算。' if confirmed else '层数与高度按建筑类型及体量估算。'
    if uid in ('N17','N31','N35','N37'):origin='地图楼层标签与场馆或楼体特征存在疑义，层数和高度为建模估算。'
    if uid in ('N13','N36','M08','M69','M78','N61'):
        confirmed=True
        if uid=='N13':r['sources']+=[refN13];origin='参考馆舍资料按地上五层建模，高度估算。开放地图标记六层。'
        if uid=='N36':origin='落成报道标明最高三层，屋顶高度估算。轮廓范围以地图为准。'
        if uid=='M08':r['sources']+=[refM8];origin='校方工程报道为八层，高度按层高估算。'
        if uid=='M69':r['sources']+=[refM69];origin='校方资料记载共五层，米制高度估算。'
        if uid=='M78':r['sources']+=[refM78,refM78b];origin='九层，校方早期方案高 46 米。实际竣工标高未核。'
        if uid=='N61':
            r['sources']+=s_med
            origin='报道为科研实验楼 16 层、规划高 74.95 米，教学实验楼 12 层。其余体块与连接层高度估算，塔楼位置按所给图推定。'
    if uid.startswith('N') and j<=6:
        h=22.7;origin='依据开放地图楼层和本地包氏模型尺寸。屋顶约 22.7 米，南北门楼最高约 31.1 米。'
    if uid=='M32':origin='采用本地四方院模型的塔尖高度约 44.2 米。层数为主体估算。'
    if uid in ['N98','N99']:origin='按参考图表示为露天场地，未估建筑层高。'
    if uid=='N97':origin='入村门廊按比例图概括，净高与顶部均为估算。'
    if uid=='N95':origin='据餐饮资料按两层处理，轮廓和高度估算。'
    if r['new'] and j<=94:origin='按同类公寓估为六层。两张参考图均为平面图，没有逐楼实测高度。'
    if uid in ['M80','M81']:origin+=' 此处列入原北校区历史建筑。'
    r.update(stories=f,high=h,anchor=[round(v,2) for v in pt],origin=origin,verified=confirmed,box=[round(x,1) for x in g.bounds])
for i,r in recs.items():
    if 'new' not in r:r['new']=False
if __name__=='__main__':
    print('control RMS',residual)
    print('Models:',{k:len(v['buildings']) for k,v in views.items()})
    for uid,r in recs.items():
        if r['new'] or uid in ('N60','N61','M31','M76'):print(uid,r['name'],r['anchor'],r['stories'],r['high'])
    print('Heights per building',sum(r['verified'] for r in recs.values()))

