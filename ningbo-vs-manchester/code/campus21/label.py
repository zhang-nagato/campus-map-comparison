from art import *
from shapely.ops import nearest_points
# Offsets in ground metres, east and south positive. Label anchors fall on the selected footprint.
labels={
'N':[
 ('N56','慎思楼',-770,-897,'T',0),
 ('N57','笃行楼',-587,-897,'T',0),
 ('N60','忻元甫楼',-385,-802,'R',0),
 ('N59','杨咏曼楼',-393,-679,'R',0),
 ('N54','静虚楼',-836,-523,'L',1),
 ('N61','雅戈尔医学楼群',-366,-496,'R',1),
 ('N52','科技创新中心',-376,-279,'R',1),
 ('N51','西区体育中心',-951,-92,'B',0),
 ('N45','邵逸夫教学楼',-739,-133,'T',0),
 ('N47','教育楼',-578,-69,'T',0),
 ('N48','潘天寿艺术楼',-627,190,'B',1),
 ('N46','邵逸夫图书馆楼',-860,120,'B',0),
 ('N17','林杏琴会堂',-45,-265,'T',0,[(-111,-237),(-115,-171)]),
 ('N01','包玉刚教学楼群',66,-170,'T',1),
 ('N35','东区体育中心',540,-246,'R',1),
 ('N37','校医院',605,-132,'R',0),
 ('N15','安中大楼',478,-36,'R',1),
 ('N38','第一餐厅',536,94,'R',0),
 ('N14','包玉刚图书馆',114,131,'B',0),
 ('N22','思禹建工楼',-307,177,'L',0),
 ('N20','李达三外语楼',-310,282,'L',0),
 ('N26','龙赛理科楼',-305,366,'L',0),
 ('N19','锦绣学生活动中心',120,301,'B',0),
 ('N07','包玉书科学楼群',-132,576,'B',1),
 ('N30','王明康楼',60,739,'B',0),
 ('N13','真诚图书馆',331,682,'B',1),
 ('N39','第二餐厅',649,174,'T',0),
 ('N40','甬江餐厅',911,158,'T',0),
 ('N43','研究生公寓 2 号楼',536,881,'B',0,[(520,633)]),
 ('N36','周亦卿综合体育馆',836,755,'B',1)
],
'M':[
 ('M80','Sackville Street Building',-339,-932,'L',1),
 ('M81','Renold Building',52,-767,'R',0),
 ('M01','Weston Hall',-405,-710,'L',0),
 ('M03','John Garside Building',-411,-549,'L',0),
 ('M05','Masdar Building',54,-570,'R',1),
 ('M06','Sugden Sports Centre',-517,-461,'L',0),
 ('M08','Nancy Rothwell Building',-438,-195,'L',1),
 ('M82','Manchester Aquatics Centre',-483,-133,'L',0),
 ('M12','Alliance Manchester Business School',-443,5,'L',1),
 ('M17','Arthur Lewis Building',-536,105,'L',0),
 ('M25','Manchester Museum',-525,194,'L',1),
 ('M29','John Owens Building',-521,295,'L',0),
 ('M36','Main Library',-528,407,'L',1),
 ('M47','Samuel Alexander Building',-484,580,'L',0),
 ('M62','Whitworth Park 宿舍',-262,723,'L',0),
 ('M64','The Whitworth',-103,924,'L',1),
 ('M09','Engineering Building B',39,-310,'R',0),
 ('M69','National Graphene Institute',120,-165,'R',1),
 ('M27','Alan Turing Building',259,-53,'R',0),
 ('M35','Schuster Building',326,51,'R',0),
 ('M18','University Place',338,135,'R',1),
 ('M41','Chemistry Building',477,210,'R',0),
 ('M31','Whitworth Hall',502,300,'R',1),
 ('M48','Students’ Union',531,386,'R',0),
 ('M59','Stopford Building',497,486,'R',1),
 ('M74','Brook Hall',711,1000,'B',0)
],
'S':[
 ('N71','甬港同心楼',-80,-374,'L',1),
 ('N70','船模拖曳水池实验室',350,-288,'R',0),
 ('N79','西侧体育馆',-282,-214,'L',0),
 ('N78','叶傅体育馆',57,-259,'T',0),
 ('N69','水艺楼',396,-175,'R',0),
 ('N68','海运楼',395,-67,'R',0),
 ('N66','海洋楼',326,10,'R',0),
 ('N63','周月琴楼',-36,-84,'L',0),
 ('N82','留学生宿舍',-387,-79,'L',0),
 ('N83','研究生宿舍',-374,87,'L',0),
 ('N64','刘浩清孔爱菊图书馆',330,210,'R',1),
 ('N77','国际会议中心',380,125,'R',0),
 ('N76','叶袁玉卿会堂',167,304,'R',0),
 ('N74','李本俊楼',-164,372,'L',0)
],
'R':[('M83','John Rylands Library',-138,-24,'T',1)],
'A':[('M84','Armitage Sports Centre',-70,114,'B',1)]}
labels['N']=[(t[0],'王明康楼',*t[2:]) if t[0]=='N30' else t for t in labels['N']]
# Ground names, road centre lines and district names.
refs={
'N':[('北  区',-586,-1001,'zone'),('西  区',-418,-67,'zone'),('东  区',196,-318,'zone'),
     ('甬  江',-432,724,'water',42),('风 华 路',-565,-360,'road',1.5),('风 华 路',669,-540,'road',-27),
     ('庄 市 大 道',-20,-770,'road',86.5),('宁波大学站',-266,-403,'ref'),('大草坪',20,206,'land'),('甬江生活区',788,47,'ref')],
'M':[('萨克维尔街片区',109,-905,'zone'),('牛津路片区',329,-415,'zone'),('维多利亚公园',774,738,'zone'),
     ('Oxford Road',-428,-331,'road',61),('Oxford Road',164,704,'road',64),('Mancunian Way',-840,-263,'road',-8),
     ('Upper Brook Street',552,698,'road',55),('Whitworth Park',111,991,'land'),('Oxford Road 站',-754,-644,'ref'),('曼彻斯特皇家医院',339,650,'ref')],
'S':[('梅山港',-501,-321,'water',-43),('生活区',-314,230,'ref')],
'R':[('Deansgate',117,-168,'road',-68),('River Irwell',-272,-169,'water',-35)],
'A':[('Moseley Road',157,210,'road',1),('学生公寓',-281,-223,'ref'),('运动场',209,6,'ref')]}
def back(D,x,y,t,s,c,f=0,angle=0,pad=1.1,h=None,spread=0,op=.91):
    w=width(t,s,f);h=s*1.48 if not h else h
    D.p.saveState();D.p.translate(x,y);D.p.rotate(angle);D.add(f'<g transform="translate({ab(x)} {ab(y)}) rotate({angle})">')
    D.rect(-w/2-pad,-h/2,w+2*pad,h,PAPER,rad=.9,op=op)
    D.txt(0,0,t,s,c,f,'c')
    D.add('</g>');D.p.restoreState()
def mapnotes(D,k,b,debug=0):
    from shapely.affinity import rotate
    bs=b['buildings'];maps=locs[k];W,H=maps[2:4]
    bounds=sh.box(-W/2,-H/2,W/2,H/2)
    textareas={};lines={};tops=[];runs=[]
    D.add('<g class="place">')
    for text,x,y,style,*a in refs[k]:
        angle=a[0] if a else 0
        s,c,f={'zone':(5.2,'#385364',1),'road':(3.1,'#536F7E',1),'land':(3.2,'#4D785D',1),'ref':(3.45,'#536D7D',1),'water':(4.4,'#3F849F',1)}[style]
        if style in ['water']:
            D.txt(x/8,y/8,text,s,c,f,'c',angle)
        else:
            back(D,x/8,y/8,text,s,c,f,angle,pad=1.25 if style=='zone' else .75,op=.86 if style=='zone' else .81)
        w=width(text,s,f)*8
        textareas[text+str(y)]=rotate(sh.box(x-w/2-5,y-s*5.4,x+w/2+5,y+s*5.4),angle)
    D.add('</g><g class="labelLayer">')
    for uid,title,x,y,side,main,*via in labels[k]:
        g=bs[uid];cat=fcat(recs[uid]);c=col(cat)
        ft='ce' if cn(title) else ('ee' if main else 'em')
        s=(4.52 if main else 3.95) if k in 'NM' else (4.08 if main else 3.56)
        if not cn(title) and len(title)>30:s=4.08
        w=width(title,s,ft);h=s*1.49
        x0=x/8;y0=y/8
        dx=(w/2+1.37)*{'L':-1,'R':1}.get(side,0)
        dy=(h/2)*{'T':-1,'B':1}.get(side,0)
        cx=x0+dx;cy=y0+dy
        start=(x,y)
        pts=[start]
        if side=='R':pts.append((x-27,y))
        if side=='L':pts.append((x+27,y))
        if side=='T':pts.append((x,y+14))
        if side=='B':pts.append((x,y-14))
        if via:pts.extend(via[0])
        core=g.buffer(-8)
        if core.is_empty:core=g.buffer(-3)
        if core.is_empty:core=g
        pt=nearest_points(core,sh.Point(pts[-1]))[0]
        if uid in ['N01','N07','N13','M80','M81','M36','M31','M59','N36','N52','N61','N71','N64','M83','M84']:
            pt=sh.Point(sh.maximum_inscribed_circle(g,tolerance=.4).coords[0])
        pts.append((pt.x,pt.y))
        lines[uid]=sh.LineString(pts)
        poly=sh.box((cx-w/2-1.24)*8,(cy-h/2)*8,(cx+w/2+1.24)*8,(cy+h/2)*8)
        textareas[uid]=poly
        if not bounds.contains(poly):print('outside',uid,title)
        pts=[(a/8,b/8) for a,b in pts]
        runs.append((pts,c,cat,uid,main))
        tops.append((cx,cy,title,s,ft,c,cat,uid,main))
    for pts,c,cat,uid,main in runs:
        D.add(f'<g data-zone="{cat}" data-ref="{uid}">')
        D.line(pts,PAPER,.73 if main else .6);D.line(pts,'#425D6A',.29 if main else .23)
        D.circle(*pts[-1],.73 if main else .61,'#173647',PAPER,.29)
        D.add('</g>')
    for x,y,t,s,ft,c,cat,uid,main in tops:
        D.add(f'<g class="mapname" data-ref="{uid}" data-zone="{cat}">')
        back(D,x,y,t,s,INK if main else '#233E4E',ft,pad=1.35,op=.96)
        D.add('</g>')
    D.add('</g>')
    if debug:
        for i,a in textareas.items():
            bad=[]
            for j,g in bs.items():
                v=a.intersection(g).area
                if v>85:bad.append((j,round(v/g.area,2)))
            for j,l in lines.items():
                if i!=j and l.intersection(a).length>1:bad.append(('leader'+j,'')) 
            for j,c in textareas.items():
                if j>i and a.intersection(c).area>1:bad.append(('label'+j,''))
            if bad:print(i,'overlap',bad)
        for i,g in lines.items():
            for j,c in lines.items():
                if j>i and g.intersects(c):print('cross leaders',i,j)
    return [(i,round(g.bounds[0]),round(g.bounds[1]),round(g.bounds[2]),round(g.bounds[3])) for i,g in textareas.items()]

