from catalog import *
from label import back
maps={**mv,**pickle.load(open('cu.pkl','rb'))}
for k in maps: maps[k]['buildings']=GS[k]
recs.update(DATA)
refs['C']=[
 ('曼哈顿维尔',142,-940,'zone'),('晨边高地',-484,-50,'zone'),
 ('哈 德 逊 河',-753,-488,'water',-60),('Morningside Park',119,875,'land',-64),('Broadway',-34,-107,'road',-61),
 ('W 125th St',645,84,'road',29),('Amsterdam Ave',-264,897,'road',-61),
 ]
refs['H']=[('Broadway',144,51,'road',-60),('W 168th St',368,242,'road',27)]
refs['B']=[('Harlem River',61,-283,'water',19),('W 218th St',296,227,'road',30),('Inwood Hill Park',-320,120,'land',-48)]
labels['C']=[
('C53','Henry R. Kravis Hall',-99,-822,'L',1),('C52','Lenfest Center for the Arts',-88,-715,'L',0),('C78','560 Riverside Drive',-141,-613,'L',0),('C57','Prentis Hall',-137,-509,'L',0),
('C56','Nash Building',545,-822,'R',0),('C55','Studebaker Building',579,-737,'R',0),
('C54','David Geffen Hall',537,-651,'R',1),('C51','Greene Science Center',479,-553,'R',1),
('C50','Bollinger Forum',463,-472,'R',1),('C77','600 W. 125th Street',376,-367,'R',0),
('C48','Knox Hall',-282,29,'L',0),('C25','Northwest Corner Building',-477,113,'L',1),('C21','Dodge Fitness Center',-429,189,'L',0),
('C22','Havemeyer Hall',-584,261,'L',1),('C10','Mathematics Hall',-597,331,'L',0),
('C07','Dodge Hall',-620,410,'L',0),('C05','Pulitzer Hall',-687,552,'L',1),('C03','Alfred Lerner Hall',-607,645,'L',1),('C62','Broadway Hall',-601,740,'L',0),
('C67','Carlton Arms',-757,892,'L',0),('C68','Harmony Hall',-558,992,'L',0),
('C49','School of Social Work',463,211,'R',0),('C28','Mudd Building',435,286,'R',1),('C16','Schermerhorn Hall',421,361,'R',0),('C33','International Affairs Building',456,452,'R',1),('C38','East Campus',484,540,'R',0),('C34','Jerome Greene Hall',471,630,'R',1),('C04','Hamilton Hall',325,730,'R',0),
('C02','Butler Library',-308,796,'L',1),('C01','Low Memorial Library',-587,474,'L',1,[(-317,435),(-217,418)]),
('C26','Pupin Hall',105,-12,'R',0),('C18','Uris Hall',81,107,'R',0)]
labels['H']=[
('C79','Vagelos Center',-189,-312,'L',1),('C80','50 Haven Avenue',-212,-231,'L',0),('C81','Hammer Health Sciences',51,-163,'R',1),
('C82','Rosenfield Bldg',-243,-143,'L',0),('C83','William Black Building',146,-75,'R',0),('C91','Milstein Hospital',-207,190,'L',1),
('C86','School of Nursing',227,152,'R',0),('C88','Irving Cancer Ctr',199,347,'R',1),('C95','Children’s Hospital',-111,323,'L',0)]
labels['B']=[('C99','Milstein Tennis Center',-65,-265,'L',1),('C98','Campbell Sports Center',122,296,'L',1),('C100','Chrystie Field House',-29,238,'L',0),('C101','Boathouses',-236,-119,'L',0)]
def mapnotes(D,k,b,debug=0):
    from shapely.affinity import rotate
    bs=b['buildings'].copy();
    for i,t in DATA.items():
        if t['site']==k and i not in bs:bs[i]=sh.Point(t['pt']).buffer(4.3)
    maps=locs[k];W,H=maps[2:4]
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
        s=(4.52 if main else 3.95) if k in 'NMC' else (3.83 if main else 3.32)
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
        if uid in ['C01','C02','N01','N07','N13','M80','M81','M36','M31','M59','N36','N52','N61','N71','N64','M83','M84']:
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
        D.circle(*pts[-1],.73 if main else .61,'#173647',PAPER,.29) if DATA[uid]['val'] else D.circle(*pts[-1],.78,PAPER,c,.39)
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
