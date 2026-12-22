from label import *
import os
from pathlib import Path
out=Path("/Users/zhangqiyue/Desktop/room/output/pdf")
pdfout=str(out/'两校校园平面与功能分区.pdf')
shapes=material()
meta=load("meta")
svgs={};cells={};nlabels={}
def url(D,x,y,txt,href,size=3.05):
    D.txt(x,y,txt,size,'#226175',0)
    w=width(txt,size)
    D.line([(x,y+size*.68),(x+w,y+size*.68)],'#AAC0C9',.125)
    D.p.linkURL(href,(x,y-size*.61,x+w,y+size*.7),relative=1,thickness=0)
    return w
def header(D,no):
    title='校园平面与功能分区' if no==1 else '分图与建筑索引'
    D.txt(18,19,title,11.2,INK,1)
    t=width(title,11.2,1)+25
    D.line([(t,14.8),(t,23.1)],RULE,.38)
    D.txt(t+7,19.7,'宁波大学   /   曼彻斯特大学',5.35,SUB,1)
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
    D.line([(548,12),(548,26)],RULE,.3)
    D.txt(557,19.3,'0'+str(no),7.1,TEAL,'ee')
    D.txt(576,20.4,'/ 02',3.6,QUIET,'em','r')
    D.line([(18,31),(576,31)],INK,.41)
def legend(D,y):
    x=18
    items=[(v[0],v[1]) for v in cats.values()]+[('#D9DFE0','其他建筑'),('#DEEBDF','绿地'),('#C3DEE9','水域'),('hatch','特殊范围或旧址')]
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
    base(D,k,b)
    cache=D.svg;D.svg=None;gridcenters(D,k);D.svg=cache
    mapnotes(D,k,b,1)
    D.add('</svg>')
    svgs[k]=''.join(D.svg);D.svg=None
    D.unclip();grid(D,k);ps.restoreState()
    for i,g in b['buildings'].items():cells[i]=cell(k,g)
    nlabels[k]=len(labels[k])
def note(D,x,y,heading,desc):
    D.line([(x,y-3.3),(x,y+3.5)],TEAL,1.13)
    D.txt(x+4,y,heading,5.25,INK,1)
    D.txt(x,y+10.1,desc,3.97,SUB,0)
    if width(desc,3.97)>270:print('long',desc)
def footer(D,y,links=False):
    D.line([(18,y),(576,y)],RULE,.33)
    x=18;y+=6.5
    D.txt(x,y,'资料来源',3.2,INK,1)
    x+=17
    for key,title in [('main','宁大东区图'),('diagram','三区图转载'),('ms','梅山校区图'),('r2.1','宁大冠名公告'),('uom','曼大校园总图 10.26'),('engmap','曼大互动地图')]:
        x+=url(D,x,y,title,meta['urls'][key],3.08)+5.1
    url(D,311,y,'© OpenStreetMap contributors  ·  ODbL   /   www.openstreetmap.org/copyright',meta["urls"]["osm"],3.12)
    D.txt(576,y,'2026.12.21',3.25,SUB,'em','r')
def page1(p):
    d=startpage(p);header(d,1);legend(d,41.1)
    mast(d,18,56.6,'宁波大学','Ningbo University','主校区   /   东区、西区与北区')
    mast(d,306,56.6,'曼彻斯特大学','The University of Manchester','牛津路与萨克维尔街片区')
    putmap(d,'N',153,205.6);putmap(d,'M',441,205.6)
    note(d,18.65,354.2,'沿江展开的三个片区','风华路以北是公共教学与医学实验楼。路南的西区集中艺术和教育楼，东区由教学楼群延伸至甬江生活区。')
    note(d,306.65,354.2,'沿牛津路串联的教学与研究设施','工程教学楼集中在北段。向南经过博物馆和老四方院，主图书馆、学生会与医学楼分布在牛津路两侧。')
    d.line([(18,373.2),(576,373.2)],RULE,.24)
    d.txt(18,382.3,'如何读图',3.62,TEAL,1)
    d.txt(41,382.3,'两图均为正北朝上，图框各宽、高 2.16 公里。每格 360 米，建筑索引及远端校区见第 2 页。',3.52,INK,0)
    d.txt(306,382.3,'颜色说明',3.62,TEAL,1)
    d.txt(329,382.3,'按主要用途着色。浅色块提示同类设施的集中位置，浅橙和浅绿楼体或场地为补充的宿舍、餐厅及运动场。',3.52,INK)
    d.txt(18,391.2,'资料范围',3.62,TEAL,1)
    d.txt(41,391.2,'主图含宁大 60 项、曼大 82 项，含楼翼、楼群及共享设施。周亦卿综合体育馆按地图轮廓绘制，与报道占地有差异。',3.52,INK)
    d.txt(306,391.2,'斜线说明',3.62,TEAL,1)
    d.txt(329,391.2,'宁大斜线表示施工期或局部轮廓，曼大斜线标出原北校区的两座楼。图示供布局比较，不代表法定校界或产权。',3.52,INK)
    footer(d,400)
    p.showPage()
def heading(d,x,y,title,t,s):
    d.txt(x,y,title,5.2,INK,1)
    d.txt(x+s,y+.3,t,3.45,TEAL,1,'r')
def infobox(d):
    x=449
    d.line([(x-7,42),(x-7,170)],RULE,.22)
    d.txt(x,44,'图幅与定位',5.16,INK,1)
    notes=[
    (58,'读图','主图按 A 至 F 列、1 至 6 行定位。梅山校区','单独按 A 至 D 列、1 至 4 行定位。'),
    (87,'距离','分图保持 1 : 8 000，各图独立取景。距离按','两校各自主图书馆至分图目标建筑的直线估算。'),
    (116,'底图','宁大 2026 年通知所附主校区图需验证码，未核实','最新版本。采用公开校图、近期公告和开放地图。'),
    (145,'缺项','甬江研究生公寓 3 号楼和蒙民伟伉俪楼缺可靠边界，','保留清单编号，图中不标位置。')]
    for y,head,a,b in notes:
        d.txt(x,y,head,3.85,TEAL,1)
        for j,l in enumerate([a,b]):
            d.txt(x,y+7.4+6.2*j,l,3.42,SUB)
def listdata(d):
    headerY=186;rowY=199;step=7.01
    for j,x in enumerate((18,306)):
        heading(d,x,headerY,['宁波大学建筑索引','曼彻斯特大学建筑索引'][j],['N01 至 N62 查主图，N63 至 N84 查梅山分图','M01 至 M82 查主图，M83 与 M84 查对应分图'][j],270)
        sub=ds[j*84:j*84+84]
        for ci in range(3):
            xx=x+ci*92.2;total=85.6
            d.line([(xx,193.1),(xx+total,193.1)],TEAL,.46)
            for kk,r in enumerate(sub[28*ci:28*(ci+1)]):
                i=r['id'];y=rowY+kk*step
                if kk and kk%7==0:d.line([(xx,y-step*.5),(xx+total,y-step*.5)],RULE,.16)
                d.rect(xx,y-1.23,2.45,2.45,col(fcat(r)),rad=.3)
                d.txt(xx+4.3,y,i,3.1,QUIET,'em')
                c=cells.get(i,'未定位')
                if i=='M83':c='分图 1'
                if i=='M84':c='分图 2'
                if i in ('N44','N62'):c='待核'
                d.txt(xx+total,y,c,3.07 if len(c)<3 else 2.82,TEAL if i not in ('N44','N62') else '#A04527',1,'r')
                title=r['name']
                if i in ('M05','M53','M58'):title=title.split('（')[0]
                if i=='M77':title='AMBS Executive Education Centre'
                if i=='M02':title='Manchester Conference Centre & Pendulum Hotel'
                if i=='M75':title='NIHR / Wellcome Clinical Research Facility'
                wt=width(title,1)
                size=min(3.32,62.6/wt)
                if size<2.68:print('index small',i,size,title)
                d.txt(xx+12.45,y,title,size,INK,0)
                yy=420-y
                d.p.linkURL(r['sources'][0],(xx+12,y-2.8,xx+total-7.5,y+2.8),relative=1,thickness=0)
def page2(p):
    d=startpage(p);header(d,2)
    heading(d,18,44,'宁波大学  /  梅山校区','梅山图书馆位于真诚图书馆东南约 33.7 公里',168)
    heading(d,201,44,'曼大分图 1  /  丁斯盖特','Deansgate',112)
    heading(d,324,44,'曼大分图 2  /  法洛菲尔德','Fallowfield',112)
    putmap(d,'S',102,113);putmap(d,'R',257,103);putmap(d,'A',380,103)
    d.txt(201,159,'约翰·赖兰兹图书馆',3.96,INK,1)
    d.txt(201,167.5,'收藏珍本及手稿，位于主馆西北约 2.0 公里。',3.42,SUB)
    d.txt(324,159,'阿米蒂奇体育中心',3.96,INK,1)
    d.txt(324,167.5,'球类运动和健身场馆，位于主馆东南约 2.8 公里。',3.42,SUB)
    infobox(d);listdata(d)
    d.p.linkURL(meta['urls']['s5.0'],(449,120.0,533,127.0),relative=1,thickness=0)
    d.txt(18,395.6,'索引沿用建筑清单编号，色块与第 1 页图例一致。点击建筑名可打开相关资料。',3.16,SUB)
    d.txt(306,395.6,'网格按楼内代表点确定。跨格建筑可能延伸到相邻格，部分长名称使用简称。',3.16,SUB)
    footer(d,400)
    p.showPage()
if __name__=='__main__':
    p=nativepdf(pdfout)
    page1(p);page2(p);p.save()
    print('Saved',os.path.getsize(pdfout),'bytes',len(cells),nlabels,'svg',[(q,len(s)) for q,s in svgs.items()])
    json.dump(dict(svgs=svgs,cells=cells),open('carto.json','w'),ensure_ascii=False)

