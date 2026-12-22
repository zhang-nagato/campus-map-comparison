from totals import *
def rawscan(k):
 return [(u,b,t) for u,(b,t) in vv.items()] if k=='V' else list(scan(locs[k][-1],k))
def shapes(k,rem):
 raw=rawscan(k)
 d=merge(geom[k]['dorm']) if k!='V' else Vb
 for u,b,t in sorted(raw,key=lambda o:('building:levels' not in o[2], -o[1].area)):
  if not isbuilding(t) or not rem.intersects(b):continue
  x=rem.intersection(b)
  if x.area<0.15:continue
  rem=rem.difference(b)
  yield u,x,t,d.covers(x.representative_point())
 if rem.area>0.00001: yield '',rem,{},False

from shapely.affinity import rotate
from collections import Counter
T='https://pure.manchester.ac.uk/ws/portalfiles/portal/248985957/FULL_TEXT.PDF#page=145'
W='https://news.cnnb.com.cn/system/2022/12/08/030423852.shtml'
P='https://www.accessable.co.uk/the-university-of-manchester/access-guides/car-park-d-booth-street-west-multi-storey'
msu='https://www.manchester.ac.uk/about/news/'
zones=dict(M='牛津路等',A='法洛菲尔德',V='维多利亚公园',R='丁斯盖特',N='宁大主校区',S='梅山校区')
projs=[]
key={}
def proj(group,members,name,amt,base,desc,url,url2=''):
 projs.append(dict(key=group,name=name,total=amt,under=base,why=desc,url=url,url2=url2))
 for v in members.split():key[v]=group
for i in ('M01','M04','M05'):
 r=idx[i]
 proj(i,i,r['name'],r['grossFloorAreaM2'],None,('曼大学位论文表 5.5 的内部总面积，作为同楼面积代理。' if i!='M05' else '校方披露的楼宇面积约数。'),T if i!='M05' else r['sources'][0])
proj('MECD','M07 M08 M09 M11 M68','工程校园五栋合计',85000,13000,'校方约 8.5 万㎡。施工方披露地下结构超过 1.3 万㎡，暂扣 1.3 万㎡。M10 独立计算。','https://blogs.manchester.ac.uk/viewpoint/2023/05/02/steve-jordan-bringing-our-people-and-estate-closer-than-ever-before/','https://laintonservices.com/case_study/manchester-engineering-campus-development-m-e-c-d/')
proj('M12','M12','曼彻斯特联盟商学院',37500,None,'设计方列出改造项目面积。按主体两栋合计处理，M77 高管教育中心另计。','https://www.bdp.com/uk/projects/alliance-manchester-business-school')
proj('M43','M43','Alan Gilbert Learning Commons',5697,None,'曼大学位论文表 5.5 的内部总面积，作为同楼面积代理。',T)
proj('M51','M51','Michael Smith Building',10000,None,'建筑资料描述围绕内院的四翼，按楼宇整体面积估算。','https://manchesterhistory.net/architecture/2000/michaelsmith.html')
proj('M55','M55','AV Hill Building',6000,None,'曼大启用报道给出的楼宇面积。',msu+'39m-research-centre-honours-manchester-nobel-laureate/')
proj('M69','M69','National Graphene Institute',7825,None,'校方五层建筑面积。设计方确认有地下洁净室，未查到完整地下面积。',idx['M69']['sources'][0],'https://www.jesticowhiles.com/project/national-graphene-institute-2/')
proj('M78','M78','Royce Hub Building',16000,None,'校方早期方案面积，接近原模型估算，尚无竣工实测。',msu+'first-picture-of-universitys-henry-royce-institute-building/')
proj('N13','N13','真诚图书馆',40000,None,'落成报道总建筑面积约 4 万㎡。','https://zjnews.zjol.com.cn/zjnews/nbnews/201711/t20171120_5749670.shtml')
proj('N36','N36','周亦卿综合体育馆',14500,None,'沿用索引的报道值，占地用 5,100 ㎡。两、三层分区按图上相对比例折算。',idx['N36']['sources'][1])
proj('N44','N44','甬江研究生公寓 3 号楼',35400,None,'含配电房，主体为 16 层。沿用上次反推基底 2,200 ㎡，与普通甬江公寓 3 号楼分列。',W)
proj('西区','1548742549 819318077 1548742569','西区研究生公寓及综合生活中心',40000,None,'按校方启用记录推定西区 3、4 号公寓及西区餐厅对应此项目。两栋宿舍各 8 层，位置匹配有不确定性。',W,'https://www.nbu.edu.cn/info/1072/55290.htm')
proj('N52','N52','科技创新中心',119809.68,16830,'招标口径，地上 102,979.68 ㎡，地下 16,830 ㎡。沿用项目建成规模，交付进度未核。','https://www.kuaituo6688.com/index.php?a=index&aid=39073&c=View&m=home',idx['N52']['sources'][0])
proj('N61','N61','雅戈尔医学楼群',75863,13000,'总量取校方落成报道。地下按开工资料约 1.3 万㎡扣除，两个阶段数据略有差异。',idx['N61']['sources'][0],'https://news.nbu.edu.cn/info/1005/47522.htm')
proj('梅山','S','梅山校区全区',222000,None,'设计院列明 22.2 万㎡，校方称超过 22 万㎡。全区合计一次，逐楼分配只用于核算。','https://www.nbjzy.com/wOPRsxe/products/pJ0t8/62','https://meishan.nbu.edu.cn/xqgk.htm')
pieces=[]
def part(i,n,g,f,scale=1):
 pieces.append(dict(uid=i,name=n,area=g.area*scale,stories=f))
def split(i,g):
 box=sh.box
 if i=='M59':
  h=g.intersection(rotate(box(55,412,184,440),-28,origin=(115,431)))
  part(i,'主楼标准段',g.difference(h),4)
  part(i,'局部加高段',h,5)
 if i=='N36':
  h=g.intersection(box(641,546,711,660))
  part(i,'主馆',h,3,5100/g.area)
  part(i,'附属段',g.difference(h),2,5100/g.area)
 if i=='N52':
  q=g.intersection(box(-590,-331,-374,-264))
  part(i,'南部低层体块',g.difference(q),5)
  for j,h in enumerate(x for x in sh.get_parts(q) if x.geom_type=='Polygon' and x.area>.7):
   part(i,'北部体块 '+str(j+1),h,9 if j%2==0 else 8)
 if i=='N61':
  nw=g.intersection(box(-596,-523,-543,-467)).difference(box(-583,-507,-555,-480))
  se=g.intersection(box(-521,-455,-470,-397)).difference(box(-510,-443,-485,-416))
  ne=g.intersection(box(-528,-523,-470,-468))
  sw=g.intersection(box(-590,-455,-535,-419)).difference(box(-578,-448,-544,-439))
  for n,p,l in [('西北塔楼',nw,16),('东南塔楼',se,12),('东北翼',ne,4),('西南翼',sw,4)]:part(i,n,p,l)
  rest=g.difference(merge([nw,se,ne,sw]))
  bridges=rest.intersection(merge([box(-543,-520,-528,-483),box(-587,-468,-570,-454),box(-535,-455,-521,-442),box(-520,-469,-475,-454)]))
  part(i,'楼间架空连接',bridges,2)
  part(i,'施工外框内留空部分',rest.difference(bridges),0)
 return sum(p['area']*p['stories'] for p in pieces if p['uid']==i)

rows=[]
def add(k,i,name,foot,stories,basis,why='',src='',fromID=None,calc=None):
 gr='梅山' if k=='S' else key.get(fromID or i,'')
 rows.append(dict(school='曼彻斯特大学' if k in 'MAVR' else '宁波大学',k=k,zone=zones[k],uid=i,name=name,foot=foot,stories=stories,basis=basis,note=why,source=src,group=gr,model=calc if calc else foot*stories))
def ctx(k,x,t,d):
 u=t.get('name','')
 if k=='V': return (3 if x.area>115 else 1,'参照邻近宿舍' if x.area>115 else '小型配套假设')
 if k=='A':
  if u in ('Ashburne Hall','Sheavyn House','Behrens House') or d:return 3,'宿舍模型约 12 米，按三层估'
  if any(a in u for a in ('Pavilion','Greenhouse')):return 1,'场馆或温室按一层估'
 if k=='N':
  if u in ('西区公寓3#','西区公寓4#'):return 8,'公寓项目报道'
  if u=='西区餐厅':return 4,'按模型体量估计'
  if d or t.get('building') in ['apartments','dormitory']:return 5,'公寓参照模型与同类楼'
  if u=='体育场司令部':return 1,'场地配套按一层估'
 if t.get('building') in ('greenhouse','warehouse','garage','service','kiosk'):return 1,'仓库及设备用房按一层估'
 a=x.area
 h=5.4 if a<145 else 8.5 if a<410 else 11.5 if a<1450 else 14
 if k=='M':h*=.81
 if k=='N':
  px,pz=x.representative_point().coords[0]
  if -455<px<-305 and -887<pz<-590:h=48 if a>750 else 32
  if -442<px<-395 and -1240<pz<-903:h=9
  if -815<px<-725 and -1080<pz<-903:h=17
  if -397<px<-110 and -1240<pz<-927:h=16
 if k=='S' and d:h=22
 if any(g.covers(x.representative_point()) for g in geom[k]['extras']):h=4.2 if a<170 else 7.2
 return max(1,int(h/3.3)),'模型高度折层' if a>=145 else '小型配套假设'
for k in 'MAVRNS':
 occupied=sh.Polygon()
 if k!='V':
  items=sorted(main[k].items())
  if k=='N':items=sorted(items+[('N44',None)])
  for i,g in items:
   a=idx[i]
   if i=='N44':
    add(k,i,a['name'],2200,16,'项目报道','无单体模型。沿用上轮反推基底。',W);continue
   net=g.difference(occupied)
   occupied=occupied.union(g)
   foot=net.area if i!='N36' else 5100
   stories=a['modelStoreys']
   model=split(i,net)
   tag=a['heightBasis']
   basis='分层体量' if model else '地图楼层' if '取自开放地图' in tag else '项目资料' if i in ('N13','M08','M69','M78') else '模型估层'
   note=tag
   if i=='N48':note='仅计图上潘天寿艺术楼。伉俪楼群总面积 4.6 万㎡未整体套用。'
   if i=='M59':note='原索引 4 层。模型中局部 5 层，分段计入。'
   if i=='N52':note='原索引列最高层数。先分别计算低层与北部，再按项目总面积校准。'
   if i=='N36':note='地图外框较大。按 5,100 ㎡基底等比缩放主馆和附属段。'
   if i in ['N17','N35','M31','M84','M58','M64']:note+=' 场馆或展厅可能存在挑空。'
   if i=='N61':note='四栋主体、连廊和外框内留空部分按三维模型分别处理。'
   if k=='S':note='全区采用合计面积，分摊数仅供核算。'+note
   srclist=a['geometryReferences'] or a['sources']
   add(k,i,a['name'],foot,stories,basis,note,srclist[0] if srclist else '',calc=model)
 rem=Vb if k=='V' else other[k]
 if k=='N':
  baoshi=one[k].difference(pre[k])
  platform=baoshi.intersection(sh.box(-9,-98,27,55))
  add(k,'连廊01','包氏楼群中庭与门厅平台',platform.area,1,'平台折算','模型中庭有桥及平台，基底内按一层折算。')
  add(k,'连廊02','包氏楼群其他连接部分',baoshi.difference(platform).area,3,'模型分层','按校园三维模型中的三层连接体，已扣与主楼的重叠。')
  for j,tp in enumerate(['links2','links3']):
   part0=rem.intersection(merge(geom[k][tp]))
   rem=rem.difference(part0)
   add(k,'连廊0'+str(j+3),['学生二村架空连廊','北区教学楼间连廊'][j],part0.area,3,'模型分层','架空部分底标高约 4.3 米。按模型三层楼板估算，实测计容口径可能有差异。')
 if rem.area<.01: continue
 pools=defaultdict(list);aux=[]
 for u,x,t,d in shapes(k,rem):
  n=t.get('name','')
  l=t.get('building:levels')
  if u=='172068745': f,b=6,'无障碍指南'
  elif not u: f,b=1,'零星剩余轮廓'
  elif l=='3;1':f,b=2,'地图混合 1、3 层'
  elif l: f,b=max(1,float(l)),'地图楼层' if l!='0.75' else '低层附属用房'
  else:f,b=ctx(k,x,t,d)
  source=P if u=='172068745' else ('https://www.openstreetmap.org/'+('relation/'+u[1:] if u.startswith('r') else 'way/'+u)) if u else ''
  cat='公寓' if d or t.get('building') in ('dormitory','apartments') else '配套'
  if n=='西区餐厅':cat='餐饮'
  tag=['Dalton-Ellis','Hulme','Saint Anselm','Canterbury'][next((j for j,h in enumerate(vsites) if h.covers(x.representative_point())),0)]+' · ' if k=='V' else ''
  if (n and x.area>150) or x.area>=950 and u:
   if not n:n=('未具名'+cat+' '+u)
   aux.append((tag+n,x.area,f,b,'补入上次占地范围内的独立轮廓。' if u!='172068745' else '按指南列出的六个停车层估算，未核实屋顶车位的计容方式。',source,u))
  else:pools[(tag+cat,b,f)].append((x.area,u,source))
 for (lab,b,f),ls in pools.items():
  if len(ls)==1:
   nm=lab+'附楼';desc='索引外轮廓，已剔除与其他轮廓的重叠。' if ls[0][1] else '未与底图精确匹配的碎片，暂按一层。'
  else:
   nm=lab+'合并 · '+str(len(ls))+' 处';desc='按相同层数合并。地图编号 '+', '.join(p[1] for p in ls)
  aux.append((nm,sum(p[0] for p in ls),f,b,desc,ls[0][2] if len(ls)==1 else 'https://www.openstreetmap.org/copyright',''))
 for j,(n,a,f,b,desc,src,u) in enumerate(sorted(aux,key=lambda e:-e[1]),1):
  add(k,k+'+'+str(j).zfill(2),n,a,f,b,desc,src,fromID=u)
 goal=Vb.area if k=='V' else amount[k]+(2200 if k=='N' else 0)
 assert abs(sum(r['foot'] for r in rows if r['k']==k)-goal)<.02,(k,goal)
bykey={p['key']:p for p in projs}
for r in rows:
 m=r['model'];g=r['group']
 if g:
  gfa=sum(v['model'] for v in rows if v['group']==g)
  r['gfa']=m*bykey[g]['total']/gfa
  r['below']=m*(bykey[g]['under'] or 0)/gfa
 else:r['gfa']=m;r['below']=0
 r['above']=r['gfa']-r['below']
def stats(L):
 R=[r for r in rows if r['k'] in L]
 sub={z:sum(r[z] for r in R) for z in ('foot','model','gfa','below','above')}
 sub['uncal']=sum(r['model'] for r in R if not r['group'])
 sub['simple']=sum(r['foot']*r['stories'] for r in R)
 assert abs(sum(p['total'] for p in projs if p['key'] in {x['group'] for x in R})+sub['uncal']-sub['gfa'])<.02
 return sub
out={'rows':rows,'projects':projs,'pieces':pieces,'areas':[msite,80000,3117,528],'zones':zones,'stats':{z:stats(z) for z in ['MAVR','NS',*zones]}}
(D/'gfa.json').write_text(json.dumps(out,ensure_ascii=False))
for tag,nums in out['stats'].items():print(tag,' '.join(k+' '+str(round(v)) for k,v in nums.items()))
print('rows',len(rows),'parts',len(pieces))
for t,area in [('MAVR',msite1),('NS',nland),('N',1726000),('S',352000)]:
 st=stats(t);print(t,st['above']/area,st['above']/st['foot'],(st['above']-.1*st['uncal'])/area,(st['above']+.1*st['uncal'])/area)
for i in ('N61','N52','M59','N36'):
 print(i,round(sum(x['area']*x['stories'] for x in pieces if x['uid']==i)),[(round(x['area']),x['stories']) for x in pieces if x['uid']==i])
