from notes import *
from art import base as ground
out=Path("/Users/zhangqiyue/Desktop/room/output/pdf");out.mkdir(exist_ok=True,parents=True)
pdfout=str(out/'曼大与哥大校园平面及建筑对照.pdf')
shapes=maps;svgs={};cells={};nlabels={}
def grid(D,k):
    w,h=(z/8 for z in locs[k][2:4]); L,T=-w/2,-h/2
    D.rect(L,T,w,h,None,'#A8BBBF',.22)
    if k not in 'NMCS':return
    m=6 if k!='S' else 4
    for j in range(m):
        x=L+w*(j+.5)/m;y=T+h*(j+.5)/m
        for sign in [-1,1]:
            D.txt(x,sign*(h/2+2.65),'ABCDEF'[j],2.84,QUIET,'em','c')
            D.txt(sign*(w/2+2.65),y,str(j+1),2.84,QUIET,'em','c')
            if j>0:
                a=L+w*j/m;b=T+h*j/m
                D.line([(a,sign*h/2),(a,sign*(h/2-1.3))],QUIET,.25)
                D.line([(sign*w/2,b),(sign*(w/2-1.3),b)],QUIET,.25)
def gridcenters(D,k):
    if k not in 'NMCS':return
    w,h=(z/8 for z in locs[k][2:4]); L,T=-w/2,-h/2
    m=6 if k!='S' else 4
    for i in range(1,m):
        for j in range(1,m):
            a=L+w*i/m;b=T+h*j/m
            for u,v in [(.78,0),(0,.78)]:D.line([(a-u,b-v),(a+u,b+v)],'#9AAFB5',.145)
def url(D,x,y,txt,href,size=3.05):
    D.txt(x,y,txt,size,'#226175',0)
    w=width(txt,size)
    D.line([(x,y+size*.68),(x+w,y+size*.68)],'#AAC0C9',.125)
    D.p.linkURL(href,(x,y-size*.61,x+w,y+size*.7),relative=1,thickness=0)
    return w
def header(D,no):
    title='校园平面与功能分区' if no==1 else '分校区与功能对照' if no==2 else '主要建筑清单'
    D.txt(18,19,title,11.2,INK,1)
    t=width(title,11.2,1)+25
    D.line([(t,14.8),(t,23.1)],RULE,.38)
    D.txt(t+7,19.7,'曼彻斯特大学   /   哥伦比亚大学',5.35,SUB,1)
    if no<3:
        D.txt(389,15.3,'A2 横向原尺寸',3.22,QUIET,0)
        D.txt(389,22.1,'1 : 8 000',6.25,INK,'ee')
        x=443.5;y=21
        for i in range(5):
            D.rect(x+i*12.5,y,12.5,1.65,INK if i%2==0 else '#FAFCFC',INK,.22)
        for i in (0,1,2,3,4,5):
            D.txt(x+i*12.5,16.7,str(i*100) if i!=5 else '500 m',3.05,SUB,'em','c')
        x=531
        D.txt(x,11.8,'N',3.8,INK,'ee','c')
        D.line([(x,14.9),(x+4,25.3),(x,22.88),(x-4,25.3)],INK,.33,INK)
        D.line([(x,15.65),(x+3.5,24.75),(x,22.54)],PAPER,.08,PAPER)
    else:
        D.txt(539,16,'单位为平方米    /    约为地面轮廓估算值',3.7,INK,1,'r')
        D.txt(539,23,'建面为各层建筑面积，仅供参考。点按英文楼名查看来源。',3.28,SUB,0,'r')
    D.line([(548,12),(548,26)],RULE,.3)
    D.txt(557,19.3,'0'+str(no),7.1,TEAL,'ee')
    D.txt(576,20.4,'/ 06',3.6,QUIET,'em','r')
    D.line([(18,31),(576,31)],INK,.41)
def legend(D,y):
    x=18
    items=[(v[0],v[1]) for v in cats.values()]+[('#D9DFE0','其他建筑'),('#DEEBDF','绿地'),('#C3DEE9','水域'),('hatch','原北校区旧址')]
    ws=[width(t,4,1)+8 for c,t in items];gap=(558-sum(ws))/(len(ws)-1)
    for i,(c,t) in enumerate(items):
        if c=='hatch':
            D.rect(x,y-2.23,5.5,4.46,'#8A98A0')
            D.clip(x,y-2.23,5.5,4.46)
            for j in range(-4,7,2):D.line([(x+j,y+2.23),(x+j+4.46,y-2.23)],PAPER,.32)
            D.unclip()
        else:D.rect(x,y-2.23,5.5,4.46,c,rad=.38)
        D.txt(x+8,y,t,4,INK if i<7 else SUB,1)
        x+=ws[i]+gap
def mast(D,x,y,cnm,enm,desc):
    D.txt(x,y,cnm,7.45,INK,1)
    if enm:D.txt(x+width(cnm,7.45,1)+5,y+.88,enm,4.12,SUB,'em')
    D.txt(x+270,y+.9,desc,3.68,TEAL,1,'r')
def putmap(D,k,x,y):
    b=shapes[k]
    w,h=[n/8 for n in locs[k][2:4]]
    ps=D.p;ps.saveState();ps.translate(x,y)
    D.clip(-w/2,-h/2,w,h)
    D.svg=[]
    D.add(f'<svg xmlns="http://www.w3.org/2000/svg" data-site="{k}" viewBox="{-w/2} {-h/2} {w} {h}" stroke-linejoin="round" stroke-linecap="round" fill-rule="evenodd" preserveAspectRatio="xMidYMid meet">')
    ground(D,k,b)
    for i,r in DATA.items():
        if r['site']!=k or r['val']!=None:continue
        D.add(f'<g class="building" data-id="{i}" data-zone="{r["cls"]}"><title>'+escape(r['name'])+'</title>')
        D.circle(*(u/8 for u in r['pt']),1.06,PAPER,col(r['cls']),.48)
        D.add('</g>')
    cache=D.svg;D.svg=None;gridcenters(D,k);D.svg=cache
    mapnotes(D,k,b,1)
    D.add('</svg>')
    svgs[k]=''.join(D.svg);D.svg=None
    D.unclip();grid(D,k);ps.restoreState()
    for i,g in b['buildings'].items():cells[i]=DATA[i]['cell']
    nlabels[k]=len(labels[k])
def note(D,x,y,heading,desc):
    D.line([(x,y-3.3),(x,y+3.5)],TEAL,1.13)
    D.txt(x+4,y,heading,5.25,INK,1)
    D.txt(x,y+10.1,desc,3.97,SUB,0)
    if width(desc,3.97)>270:print('long',desc)
def footer(D,y=400):
    D.line([(18,y),(576,y)],RULE,.33)
    x=18;y+=6.5
    D.txt(x,y,'图源与索引',3.2,INK,1)
    x+=21
    for title,href in [('曼大校园图',UM),('互动地图',MG),('晨边高地',CM),('曼哈顿维尔',CV),('医学中心',CH),('贝克体育区',CB),('哥大楼宇目录',CU),('纽约市建筑轮廓',NY)]:
        x+=url(D,x,y,title,href,3.12)+5.1
    url(D,315,y,'© OpenStreetMap contributors  ·  ODbL   /   www.openstreetmap.org/copyright',OU,3.12)
    D.txt(576,y,'2026.12.22',3.25,SUB,'em','r')
def tip(d,x,y,short,desc):
    d.txt(x,y,short,3.62,TEAL,1)
    d.txt(x+23,y,desc,3.52,INK)
    if width(desc,3.52)>247:print('wide',desc)
def page1(p):
    d=startpage(p);header(d,1);legend(d,41.1)
    mast(d,18,56.6,'曼彻斯特大学','The University of Manchester','牛津路与萨克维尔街')
    mast(d,306,56.6,'哥伦比亚大学','Columbia University','晨边高地与曼哈顿维尔')
    putmap(d,'M',153,205.6);putmap(d,'C',441,205.6)
    note(d,18.65,354.2,'牛津路串联教学、研究与学生服务','北段以工程教学和实验楼为主。沿路向南经过博物馆和老四方院，主图书馆、学生会与医学楼分布在道路两侧。')
    note(d,306.65,354.2,'晨边高地围绕广场组织，北侧另有新校区','洛氏纪念图书馆与巴特勒图书馆隔着广场和草坪相望。向北跨过第 125 街，商学院、脑科学与艺术设施集聚在曼哈顿维尔。')
    d.line([(18,373.2),(576,373.2)],RULE,.24)
    tip(d,18,382.3,'图幅定位','正北朝上。每幅图覆盖 2.16 公里见方，每格 360 米。两图可按相同长度直接比较，图框不表示校界。')
    tip(d,306,382.3,'颜色说明','按主要用途着色。浅色表示同类功能集中区域或配套场地。灰色为周边及未列入清单的建筑。')
    tip(d,18,391.2,'收录范围','本页为曼大 82 项和哥大 78 项。四幅分图及七类功能对照见第 2 页，逐项名称、用途与面积见第 3 至 6 页。')
    tip(d,306,391.2,'特殊符号','空心彩圈标出 5 处地下或连体设施的位置。斜线标出曼大原北校区两座旧楼。清单另标合作设施与楼群。')
    footer(d);p.showPage()
def copyfit(d,x,y,txt,s,ink,b,w,a='l',low=2.93):
    adj=min(s,s*w/max(width(txt,s,b),.01))
    if adj<low:print('small',round(adj,1),txt)
    d.txt(x,y,txt,adj,ink,b,a)
def page2(p):
    d=startpage(p);header(d,2);legend(d,41.1)
    for k,x,cnm,ref in [('R',83,'曼大   /   丁斯盖特','M83'),('A',221,'曼大   /   法洛菲尔德','M84'),('H',368.5,'哥大   /   欧文医学中心','C79–C97'),('B',513.5,'哥大   /   贝克体育区','C98–C101')]:
        w=locs[k][2]/16
        d.txt(x-w,54.3,cnm,4.97,INK,1);d.txt(x+w,54.4,ref,3.77,TEAL,'ee','r')
        putmap(d,k,x,111)
    d.line([(297,51),(297,160.9)],RULE,.26)
    d.txt(18,171,'四幅分图沿用主图比例尺与朝向。图框各自居中，分图间距不代表真实距离。曼大两图宽 896 米，哥大两图宽 1,000 米。',3.64,SUB)
    d.txt(576,171,'绿色场地包含室外运动场，清单只估算建筑轮廓。',3.64,SUB,0,'r')
    d.line([(18,179),(576,179)],INK,.33)
    d.txt(18,191,'同类建筑对照',6.68,INK,1)
    d.txt(576,191,'各取一例，同类楼宇的功能组合可能不同。面积为估算占地，单位为平方米。',3.74,SUB,0,'r')
    d.rect(18,200,558,11,INK)
    d.txt(22,205.2,'主要功能',3.83,PAPER,1)
    for x,n in [(58,'曼彻斯特大学'),(320,'哥伦比亚大学')]:
        d.txt(x,205.2,n,3.85,PAPER,1);d.txt(x+96,205.2,'具体用途',3.85,PAPER,1);d.txt(x+251.5,205.2,'估算占地',3.85,PAPER,1,'r')
    for ix,(a,b) in enumerate([('M08','C28'),('M69','C26'),('M29','C01'),('M48','C03'),('M84','C98'),('M36','C02'),('M59','C79')]):
        cat=DATA[a]['cls'];assert cat==DATA[b]['cls']
        y=218.7+ix*15.4
        if ix%2==1:d.rect(18,y-7.7,558,15.4,'#F3F7F7')
        d.rect(22,y-2.05,4.1,4.1,col(cat),rad=.35);d.txt(29,y,cats[cat][1],3.83,INK,1)
        for x,i in [(58,a),(320,b)]:
            r=DATA[i];d.txt(x,y,i,3.6,TEAL,'ee')
            copyfit(d,x+11,y,r['name'],4.18,INK,'ee',82)
            copyfit(d,x+96,y,r['use'],3.83,INK,0,126)
            d.txt(x+251.5,y,'约 '+format(r['val'],','),4.04,INK,1,'r')
        d.line([(18,y+7.7),(576,y+7.7)],RULE,.17)
    d.line([(315,211),(315,318.8)],RULE,.22)
    note(d,18.65,333,'从中心街道向外延伸','曼大的特藏阅览空间设在市中心丁斯盖特。法洛菲尔德的阿米蒂奇体育中心与室外场地组成独立运动片区。')
    note(d,306.65,333,'按专业和活动类型设置远端校区','哥大的医学教学、实验室和合作医院集中在华盛顿高地。更北的贝克体育区承接校队训练、球类项目与水上运动。')
    d.line([(18,353),(576,353)],RULE,.22)
    tip(d,18,361,'面积来源','使用曼大官方地图、纽约市建筑轮廓及 OpenStreetMap，分别估算 30、76 和 74 项，均取整至约 10 平方米。')
    tip(d,306,361,'轮廓边界','同一市政轮廓内有多栋楼时，参照校图和开放地图分区。地面投影可能包含雨棚或平台，不能代替测绘。')
    tip(d,18,372,'计算方法','按各图中心的经纬度换算为局部米制坐标，计算外轮廓包围面积，扣除轮廓内已标出的天井、内院和重复部分。')
    tip(d,306,372,'建筑面积','地下或接入邻楼且缺少独立轮廓的 5 项只列校方建筑面积。平方英尺按 0.09290304 折算为平方米。')
    tip(d,18,383,'收录原则','以主要教学及公共设施为主，另选有代表性的学生公寓、校外楼宇及合作设施。项目数不能作为两校楼宇总数。')
    tip(d,306,383,'资料版本','晨边高地以校方平面图核对位置，用设施目录更新名称和功能。曼哈顿维尔按独立校图核对。图源均可点按。')
    footer(d);p.showPage()
def wraptext(d,x,y,t,b,w,s=3.58,ink=INK):
    if width(t,s,b)<w:d.txt(x,y,t,s,ink,b);return
    splits=[i for i in range(1,len(t)) if t[i]==' ' or cn(t[i]) and t[i] not in '，、。）及和']
    if not splits:copyfit(d,x,y,t,s,ink,b,w);return
    m=min(splits,key=lambda i:max(width(t[:i],s,b),width(t[i:],s,b)))
    for dy,st in [(-2.21,t[:m].strip()),(2.21,t[m:].strip())]:copyfit(d,x,y+dy,st,s,ink,b,w)
def panel(d,x,n,rows,rh):
    d.txt(x,42.5,'曼彻斯特大学' if x==18 else '哥伦比亚大学',6.48,INK,1)
    d.txt(x+270,43,'  /  '.join([rows[0]['id']+' – '+rows[-1]['id'],str(len(rows))+' 项']),4.3,TEAL,1,'r')
    d.rect(x,50,270,10.3,INK)
    for off,t in [(3,'索引'),(20,'图格'),(35,'功能'),(51,'建筑名称'),(134,'具体用途')]:
        d.txt(x+off,55,t,3.6,PAPER,1)
    d.txt(x+267,55,'面积（㎡）',3.58,PAPER,1,'r')
    for j,r in enumerate(rows):
        y=60.3+rh*(j+.5)
        i=r['id'];t=r['cls']
        if j%2==1:d.rect(x,y-rh/2,270,rh,'#F4F7F7')
        d.rect(x,y-rh/2+.12,1.15,rh-.24,col(t))
        d.txt(x+3,y,i,3.57,INK,'ee')
        d.txt(x+20,y,dict(H='医学',B='贝克',A='法洛',R='丁斯').get(r['site'],r['cell']),3.5,SUB,1)
        d.rect(x+35,y-1.72,2.85,3.44,col(t),rad=.24)
        d.txt(x+39.5,y,t,3.34,INK,1)
        wraptext(d,x+51,y,r['name'],'em',80,3.77,'#185372')
        d.p.linkURL(r['sources'][0],(x+50,y-rh/2+1,x+132,y+rh/2-1),relative=1,thickness=0)
        wraptext(d,x+134,y,r['use'],0,103.5,3.52)
        kind=r['kind']
        spec={'合作或邻近':'合作或邻近','合并轮廓':'合并轮廓','两翼合计':'两翼合计','相连分区':'相连分区','主楼局部':'局部轮廓','历史建筑':'旧址','位置标记':'仅供参考'}.get(kind,'')
        a='约 '+format(r['val'],',') if r['val'] else '建面 '+format(r['gfa'],',')
        copyfit(d,x+267,y-(1.92 if spec else 0),a,3.74,INK if r['val'] else '#8D4626',1,27,'r')
        if spec:d.txt(x+267,y+2.72,spec,2.9,SUB,0,'r')
        d.line([(x,y+rh/2),(x+270,y+rh/2)],RULE,.135)
def pageN(p,n):
    d=startpage(p);header(d,n)
    m=[r for r in DATA.values() if r['id'][0]=='M']; c=[r for r in DATA.values() if r['id'][0]=='C']
    j=n-3
    panel(d,18,n,m[21*j:21*j+21],323/21)
    panel(d,306,n,c[26*j:26*j+26],323/len(c[26*j:26*j+26]))
    tip(d,18,392,'索引说明','M、C 是本表编号。字母加数字对应第 1 页图格，中文简称对应第 2 页分图。左右分别按编号排序。')
    tip(d,306,392,'面积说明','连体楼与楼群按所列分区或合并范围估算。逐项轮廓来源、校图原编号、参考建筑面积及备注见配套表格。')
    footer(d);p.showPage()
ps=canvas.Canvas(pdfout,pagesize=landscape(A2),pageCompression=1)
ps.setTitle('曼彻斯特大学与哥伦比亚大学 | 校园平面与主要建筑对照')
ps.setAuthor('校园空间对照图集')
ps.setSubject('A2 横向 1:8000 同比例校园平面图与建筑清单')
def tab(name,num):
    ps.bookmarkPage(str(num));ps.addOutlineEntry(name,str(num))
tab('主校区平面与功能分区',1);page1(ps)
tab('分校区与同类建筑对照',2);page2(ps)
for n,row in enumerate(['M01–M21   /   C01–C26','M22–M42   /   C27–C52','M43–M63   /   C53–C78','M64–M84   /   C79–C101'],3):
    tab('建筑清单     '+row,n);pageN(ps,n)
ps.save()
print(nlabels)
json.dump(svgs,open('svgs.json','w'),ensure_ascii=False)
json.dump(list(DATA.values()),open('rows.json','w'),ensure_ascii=False)
json.dump(cats,open('cats.json','w'),ensure_ascii=False)
json.dump(dict(M=UM,C=CM,V=CV,H=CH,B=CB,U=CU,N=NY,O=OU,G=MG),open('sources.json','w'),ensure_ascii=False)

