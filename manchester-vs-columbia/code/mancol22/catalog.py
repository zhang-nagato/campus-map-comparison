from points import *
from copy import deepcopy
UM='https://documents.manchester.ac.uk/display.aspx?DocID=6507#page=1'
MG='https://www.manchester.ac.uk/about/maps/interactive-map/buildings-geojson/'
CM='https://cufo.columbia.edu/sites/cufo.columbia.edu/files/content/morningsidemap_2015aug-7.pdf'
CV='https://visit.columbia.edu/sites/visit.columbia.edu/files/content/ManhattanvilleCampusMap.pdf'
CH='https://www.cuimc.columbia.edu/about-us/explore-cuimc/visiting-cuimc/campus-map-cuimc'
CB='https://gocolumbialions.com/facilities/baker-athletics-complex/24'
HM='https://www.cuimc.columbia.edu/about-us/explore-cuimc/visiting-cuimc/access-and-accessibility-cuimc'
NY='https://data.cityofnewyork.us/d/5zhs-2jue'
OU='https://www.openstreetmap.org/copyright'
CU='https://operations.cufo.columbia.edu/buildings'
MU='https://www.manchester.ac.uk/about/maps/'
morph='https://www.arch.columbia.edu/books/reader/1000-morningside-heights-br-self-guided-tour'
csite='https://neighbors.columbia.edu/content/explore-campus'
BL='https://www.housing.columbia.edu/'
def osm(a):return 'https://www.openstreetmap.org/'+('relation/'+a[1:] if a[0]=='r' else 'way/'+a)
def city(u):return 'https://data.cityofnewyork.us/resource/5zhs-2jue.geojson?doitt_id='+str(u)
def rounded(g):return round(g.area/10)*10
def setid(i):return f'C{i:02d}'
def anchor(g):return list(map(lambda x:round(x,2),sh.maximum_inscribed_circle(g,tolerance=.2).coords[0]))
def gridcode(k,pt):
    if k not in ('C','M'):return dict(H='医学中心',B='贝克体育区',A='法洛菲尔德',R='丁斯盖特')[k]
    return 'ABCDEF'[int((pt[0]+1080)/360)]+str(int((pt[1]+1080)/360)+1)
DATA={}
GS={k:p['buildings'].copy() for k,p in mv.items()}
for k in 'CHB':GS[k]={}
for i,row in mr.items():
    r=deepcopy(row);k=site(i);g=GS[k][i]
    r.update(cls=fcat(r),site=k,pt=anchor(g),sf=None)
    r['cell']=gridcode(k,r['pt'])
    if r['method']=='校图估算':
        r.update(method='曼大校图估算',edges=[MG],shape='校图要素 '+r['official'])
    else:r.update(method='开放地图估算',edges=[u for u in r['edges'] if 'openstreetmap' in u])
    if i=='M02':r['note']='酒店与会议中心合计。Weston Hall 独立列于 M01。'
    if i=='M80':r['note']='原北校区旧址，已划入创新区。着色表示原用途。'
    if i=='M81':r['note']='原北校区补充，已改作创新区科技企业空间。'
    if i=='M76':r['note']='酒店与公寓式酒店的合并轮廓，校图收录的合作设施。'
    if i=='M62':r['note']='校方互动地图的九块宿舍及配套轮廓合计。不含 Grove House。'
    if i=='M25':r['note']='只计算校图 44 号分区，连通展厅实际范围可能更大。'
    if i=='M19':r['note']='校图同号的沿街建筑合计。'
    if i in ('M60','M42'):r['note']=r['note'] or '按校方校园图确定功能。'
    r['val']=rounded(g)
    DATA[i]=r
uses={int(a):(b,c) for a,b,c in [t.split(' ',2) for t in Path('uses.txt').read_text().strip().splitlines()]}
ms='晨边高地';ma='曼哈顿维尔';he='欧文医学中心';ba='贝克体育区'
# The municipal outline for connected buildings is replaced by the more detailed university or OSM division.
# Use the main part only where underground space or connecting platforms are shown.
columns=[
(33,'551695'),(8,'913176'),(4,'397140'),(27,'42345'),(42,'586334'),(37,'512314'),(17,'510053'),(34,'77434'),(19,'517191'),(32,'824231'),(6,'292783'),(7,'816230'),(48,'593730'),(3,'165715'),(23,'526972'),(46,'765125'),(45,'532626'),
(53,'w274995776'),(51,'w274995773'),(14,'p407,351'),(18,'p383,292'),(29,'1264159'),(28,'p386,328'),(11,'66862'),(25,'1114434'),(43,'1273173'),(44,'1273174'),(31,'777076'),(20,'p534,289'),(15,'251922'),(22,'407921'),(10,'843872'),(30,'wr3660340'),(40,'671179'),(41,'p669,472'),(21,'w274995728'),(54,'w274995783'),(57,'w137327224'),(55,'865197'),(56,'996555'),(16,'1264341'),(9,'659697'),(36,'913107'),(52,'223610'),(13,'513221'),(5,'683185'),(12,'w271916906'),(38,'1299701'),(47,'w724049491'),
(50,'1290473'),(39,'w664547666'),(35,'w664903764'),(59,'w1025959314'),(58,'w1025959316'),(49,'706981'),(26,'724911'),(24,'795325')]
notes={
33:'历史名称沿用 Library，现以校级行政为主。',8:'地面基底与包含书库等楼层的馆舍总建筑面积分列。',6:'只计主楼，不计地下扩建部分。',53:'与 University Hall 相接，按地图分段。商学院已迁至曼哈顿维尔。',51:'按 Uris Hall 北侧半圆形地上部分估算，排除相连地下体育空间。',14:'地下机房，标出入口附近位置。地面不另计占地。',18:'主要在地下，与上方广场及相邻建筑重叠，按校方总建筑面积参考。',29:'市政轮廓含北侧扩建区，合计只记一次。',28:'与 Havemeyer Hall 共用地面轮廓，未拆分。单列校方建筑面积。',20:'与计算机楼及工程平台相接。位置按校园图，独立基底不明。',15:'按市政计算机楼地面轮廓估算，可能包含工程平台部分。',41:'与 Wien Hall 北端相连，独立边界不明。建筑面积单列。',54:'与教职工活动楼相接，按地图分段，可能包含北端法学院附楼。',21:'与 Wien Hall 共用市政轮廓，按相连分区估算。',30:'开放地图含相连基座和平台，仅作组合轮廓参考。',57:'按宿舍主要楼体估算，未包括所有联排住房与平台。',40:'含基座平台的地图轮廓，校方总建筑面积单列。',12:'与神学院建筑相连，取宗教学系所在部分。',38:'位于协和神学院地块，按哥大使用部分列示。',47:'与 Lenfest Hall 相连，采用分栋轮廓。',35:'与格林科学中心共用市政轮廓，分栋计地上部分。',39:'与艺术中心共用市政轮廓，分栋计地上部分。',58:'两栋商学院楼共 492,000 平方英尺，合计值仅记在 Kravis Hall。',59:'建筑面积为两栋商学院楼合计。此行占地仅为 Kravis Hall。',24:'校方详情页的坐标与 Nash Building 重合，位置以校区总图与门牌为准。',16:'按 420 W 116th 所在的西侧楼体估算。',56:'按 410 W 116th 所在的相邻东侧楼体估算。'}
ext={14:'https://www1.columbia.edu/cu/computinghistory/cucca.html',18:'https://www.gsas.columbia.edu/content/dodge-fitness-center',53:'https://visit.columbia.edu/',58:'https://business.columbia.edu/about-us/manhattanville',59:'https://business.columbia.edu/about-us/manhattanville',57:RES[23]['url'],54:RES[21]['url']}
def add(num,name,zone,cls,use,code,links,kind='主楼',note='',sf=None,fmt='',cnum=''):
    i=setid(num);k={ms:'C',ma:'C',he:'H',ba:'B'}[zone];m={ms:CM,ma:CV,he:CH,ba:CB}[zone]
    if code.startswith('p'):
        g=None;pt=[round(t,1) for t in pos(*map(float,code[1:].split(',')))]
        val=None;edges=[m];method='参见建筑面积';shapeid='校图位置';kind='位置标记'
    else:
        if code[0]=='w':
            opid=code[1:];g=og[opid];edges=[osm(opid)]
            method='开放地图估算';shapeid=('R'+opid[1:] if opid[0]=='r' else 'W'+opid)
            if overlap(opid):shapeid+=' · 对照 BIN '+ny[overlap(opid)[0][1]]['bin']
        else:
            gids=code.split('+');g=unary_union([nyg[j] for j in gids]);edges=[city(j) for j in gids]
            method='纽约市轮廓估算';shapeid='BIN '+' / '.join([ny[j]['bin'] for j in gids])+' · DoITT '+code
        GS[k][i]=g;pt=anchor(g);val=rounded(g)
    r=dict(id=i,name=name,school='哥伦比亚大学',zone=zone,site=k,cls=cls,cat=cls,use=use,number='',method=method,kind=kind,note=note,shape=shapeid,edges=edges,sources=list(dict.fromkeys(links+[m])),val=val,pt=pt,cell=gridcode(k,pt),sf=sf,gfa=round(sf*.09290304) if sf else None,gfat=fmt or ('校方总建筑面积' if sf else ''),tag=cnum)
    DATA[i]=r
for n,(idx,code) in enumerate(columns,1):
    d=OP[idx];clas,fn=uses[idx];name=d['name']
    if idx==33:name='Low Memorial Library'
    if idx==9:name='Casa Hispánica'
    if idx==44:name='Schapiro Center (CEPSR)'
    if idx==31:name='Seeley W. Mudd Building'
    if idx==30:name='International Affairs Building'
    if idx==32:name='Mathematics Hall'
    if idx==17:name='Dodge Hall / Miller Theatre'
    q=[d['url']]+([ext[idx]] if idx in ext else [])
    kind='相连分区' if idx in (53,51,47,21,54,16,56,39,35,58,59,12) else '合并轮廓' if idx in (29,15,30) else '主楼局部' if idx==57 else '主楼'
    add(n,name,ma if n>=50 else ms,clas,fn,code,q,kind,notes.get(idx,''),d['sf'] if idx!=58 else None,'两栋商学院楼合计' if idx==59 else '',idx)
resids=[
(20,'92109','一年级本科生双人间与楼层公共生活空间'),(10,'816386','本科生住宿，楼内设公共餐厅及健康服务'),(17,'552723','本科生宿舍，设公共起居室与共用厨房'),(7,'614968','校内本科生住宿、公共休息与学习空间'),(4,'869292','本科生走廊式宿舍及楼内公共活动空间'),(9,'840397','高年级本科生套间住宿，设共用厨房'),(16,'491773','本科生单人间和公共学习、社交空间'),(2,'548424','本科生合住公寓及公用厨房'),(3,'314454','本科生单人及双人宿舍，底层另有商业空间'),(5,'848804','本科生公寓式宿舍及共用起居空间'),(8,'355096','本科生宿舍，设楼层厨房与休息室'),(11,'134248','以双人间为主的本科生宿舍'),(12,'288757','褐石联排住宅改造的学生单间及双人公寓'),(13,'651178','学生单人宿舍和共用厨房'),(14,'807205','本科生合住套间，设客厅及厨房'),(18,'328116','学生公寓，含单间及合住户型'),(19,'292881','本科生公寓，含厨房及独立卫浴')]
for a,(j,code,fun) in enumerate(resids,58):
    r=RES[j];add(a,r['name'],ms,'生活',fun,code,[r['url']])
add(75,'Hartley Hall',ms,'生活','本科生宿舍及住宿服务空间，整体翻修中','116242',[BL+'news/hartley-hall-renovation-deliver-modernized-student-living-spaces-fall-2027'],note='校方计划 2027 年秋季重新投入住宿使用。')
add(76,'Lenfest Hall',ms,'生活','法学院学生公寓，与艺术中心分处两个校区','w724434734',['https://residential.columbia.edu/content/425-west-121st-street'],'相连分区','取与社会工作学院相接的住宅楼体。')
add(77,'600 W. 125th Street',ma,'生活','教师、博士后和学生住宅，底层配套商业空间','1304003',['https://residential.columbia.edu/content/600-west-125th-street'])
add(78,'560 Riverside Drive',ma,'生活','教师与研究生居住公寓','w271922203',['https://residential.columbia.edu/content/560-riverside-drive',csite],'主楼局部','采用地图中以该地址标出的临街楼体。')
halls=[
('Roy and Diana Vagelos Education Center','1280749','医学专业教学、临床技能模拟和小组学习','医疗'),
('50 Haven Avenue (Bard Hall)','517320','医学中心学生住宿，内设健身和游泳设施','生活'),
('Hammer Health Sciences Center','515909','健康科学图书馆、医学教学与学习中心','文博'),
('Allan Rosenfield Building','996540','梅尔曼公共卫生学院教学、研究与学术办公','教学'),
('William Black Building','769244','生物医学研究、医学院教学和行政支持','科研'),
('Vagelos College of Physicians and Surgeons Building','w275038430','医师与外科医师学院的医学教育和学术办公','医疗'),
('Vanderbilt Clinic / College of Dental Medicine','728294','牙科教育、口腔诊疗及临床实习','医疗'),
('Columbia University School of Nursing','1276856','护理课程、临床模拟训练和专业实践','教学'),
('Russ Berrie Medical Science Pavilion','439865','糖尿病等疾病研究及门诊服务','科研'),
('Irving Cancer Research Center','958241','癌症生物学、肿瘤机制及治疗转化研究','科研'),
('Mary Woodard Lasker Biomedical Research Building','82455','生物医学实验研究与科研配套','科研'),
('Neurological Institute of New York','664594','神经疾病诊疗、专科教学与临床研究','医疗'),
('Milstein Hospital Building','w275038475','纽约长老会医院的住院、手术及临床教学','医疗'),
('Herbert Irving Pavilion','w275038435','纽约长老会医院的专科门诊和患者服务','医疗'),
('Harkness Pavilion','w275038432','专科诊疗及医教合作用房','医疗'),
('Presbyterian Hospital Building','w275038494','教学医院的临床诊疗及住院服务','医疗'),
('Morgan Stanley Children’s Hospital','w275048181','儿童专科诊疗、住院照护及临床培训','医疗'),
('Herbert Pardes Building','354135','纽约州精神病学研究所的精神卫生研究与临床服务','科研'),
('Kolb Research Building','171164','纽约州精神病学研究所的科研与实验室','科研')]
for a,(name,num,fn,cl) in enumerate(halls,79):
    src=[HM]
    if a==79:src.insert(0,'https://www.cuimc.columbia.edu/news/columbia-university-medical-centers-new-roy-and-diana-vagelos-education-center-opens')
    if a==80:src.insert(0,'https://www.cuimc.columbia.edu/node/29511')
    kind='合作或邻近' if a>=90 else '相连分区' if num.startswith('w') else '主楼'
    note=('医学中心合作机构，按官方校图收录。' if a>=90 else '')+('相连设施依据开放地图分段估算。' if num.startswith('w') else '')
    add(a,name,he,cl,fn,num,src,kind,note,sf=100000 if a==79 else None,fmt='校方建筑面积（约）' if a==79 else '')
add(98,'Campbell Sports Center',ba,'体育','校队力量与体能训练、战术课程、队务办公','1255900',['https://designconstruct.cufo.columbia.edu/content/campbell-sports-center'],sf=47700,fmt='校方项目面积')
add(99,'Philip & Cheryl Milstein Family Tennis Center',ba,'体育','六片室内球场及屋顶网球场，兼有更衣及训练设施','1298703',['https://designconstruct.cufo.columbia.edu/tenniscenterreplacement','https://gocolumbialions.com/facilities/dick-savitt-tennis-center/38'],note='屋顶球场与室内场地使用同一基底，只计一次。')
add(100,'Chrystie Field House',ba,'体育','校队更衣、体育训练和运动员保障服务','855251',['https://gocolumbialions.com/sports/2020/5/25/athletic-training-facilities'])
add(101,'Baker Boathouses',ba,'体育','赛艇存放、划船机及运动员体能训练','996848+996543',['https://gocolumbialions.com/facilities/boathouses/25'],'合并轮廓','相邻两座船库地面轮廓合计，不计码头。')
DATA['C40']['sources'].insert(0,'https://finance-admin.law.columbia.edu/content/campus-buildings-and-map')
DATA['C41']['note']+=' 此楼也有学生公寓，另有法律学院地图注明住宅用途。'
DATA['C41']['sources'].insert(1,'https://www.law.columbia.edu/sites/default/files/2023-11/jd-self-guided-tour-2023-2024.pdf#page=2')
DATA['C41']['use']='德语语言文化活动及同址学生居住空间'
DATA['C78']['use']='教师、学生及博士后等校内人员公寓'
DATA['C78']['note']+=' 该楼见曼哈顿维尔分图，住宅官网归入晨边高地。'
DATA['M62']['kind']='合并轮廓'
for k,ids in GS.items():
    for a,b in itertools.combinations(ids,2):
        if not ids[a].intersects(ids[b]):continue
        cut=ids[a].intersection(ids[b]).area
        if cut<.001:continue
        edit,other=(a,b) if a=='C33' or ids[a].area>ids[b].area else (b,a)
        ids[edit]=ids[edit].difference(ids[other]).buffer(0)
        if cut>5:
            DATA[edit]['val']=rounded(ids[edit])
            DATA[edit]['note']='含相连基座和平台，扣除与 Casa Italiana 和法学院相交部分。'
for k in GS:
 for i,g in GS[k].items():
    assert g.is_valid and not g.is_empty
    assert rounded(g)==DATA[i]['val']
    assert sh.box(*[-n/2 for n in locs[k][2:4]],*[n/2 for n in locs[k][2:4]]).contains(g),(i,k,g.bounds)
 if __name__=='__main__':
    for a,b in itertools.combinations(GS[k],2):
        q=GS[k][a].intersection(GS[k][b]).area
        if q>1:print(k,a,b,round(q,1))
if __name__=='__main__':
    print(Counter(q['site'] for q in DATA.values()),Counter(q['method'] for q in DATA.values()))
    print([(r["id"],r["val"],r["name"]) for r in DATA.values() if r['name'].startswith(('Low ','Butler','Dodge ','Chrystie','Philip','Campbell','Nancy','Alfred','Hammer','John Owens','International','Pupin','National Graphe'))])
    print('area change',[(i,r['val'],DATA[i]['val']) for i,r in mr.items() if DATA[i]['val']!=r['val']])
