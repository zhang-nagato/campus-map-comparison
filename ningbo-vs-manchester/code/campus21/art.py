from spatial import *
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as pf
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A2,landscape
from math import sin,cos,radians
from html import escape
import re
INK='#153348';SUB='#456075';QUIET='#5C7484';RULE='#BFCDD0';TEAL='#087B73';MUTED='#82949F';PAPER='#FFFFFF'
cats={'教学':('#386FC7','教学'),'科研':('#06958B','科研'),'行政':('#D45F40','行政'),'生活':('#EFA630','生活及活动'),'体育':('#73A73E','体育'),'文博':('#875AB7','图书及文化'),'医疗':('#D04680','医疗及医学')}
def col(t):return cats[t][0]
def mix(a,b,k):
    aa,bb=bytes.fromhex(a[1:]),bytes.fromhex(b[1:])
    return '#'+''.join('%02x'%round(x+(y-x)*k) for x,y in zip(aa,bb))
for fm,fn,i in [('ce','STHeiti Medium',1),('cl','STHeiti Light',1),('ee','Avenir Next',0),('er','Avenir Next',5),('em','Avenir Next',2)]:
    pf.registerFont(TTFont(fm,'/System/Library/Fonts/'+fn+'.ttc',subfontIndex=i))
def cn(t):return bool(re.search('[^\u0020-\u007E\u00A0-\u00FF\u2018-\u201D]',t))
def font(t,f):
    if f in ('cl','ce','em','er','ee'):return f
    if cn(t):return 'ce' if f else 'cl'
    return 'em' if f else 'er'
def width(t,s,b=0):return pf.stringWidth(t,font(t,b),s)
def ab(x):return ('%.2f'%x).rstrip('0').rstrip('.')
def rings(g):
    if g.is_empty:return
    if g.geom_type in ['MultiPolygon','MultiLineString','GeometryCollection']:
        for p in g.geoms:yield from rings(p)
    elif g.geom_type=='Polygon':
        yield list(g.exterior.coords)[:-1],True
        for p in g.interiors:yield list(p.coords)[:-1],True
    elif g.geom_type in ('LineString','LinearRing'):yield list(g.coords),False
def joinstyle(d):return '' if not d else ' stroke-dasharray="'+' '.join(map(ab,d))+'"'
class Drawing:
    def __init__(self,page):
        self.p=page;self.svg=None
    def stroke(self,line=None,sw=.1,fill=None):
        if line:self.p.setStrokeColor(HexColor(line));self.p.setLineWidth(sw)
        if fill:self.p.setFillColor(HexColor(fill))
    def ss(self,line,sw,fill,dash=None,op=1):
        return f' fill="{fill or "none"}"'+(f' stroke="{line}" stroke-width="{ab(sw)}"' if line else '')+joinstyle(dash)+(f' opacity="{op}"' if op!=1 else '')
    def add(self,l):
        if self.svg is not None:self.svg.append(l)
    def txt(self,x,y,t,s=3.4,c=INK,f=0,a='l',ang=0):
        ps=self.p; ft=font(t,f);w=width(t,s,f);dx={'c':-w/2,'l':0,'r':-w}[a]
        off=s*({'ce':.362,'cl':.362}.get(ft,.333))
        ps.saveState();ps.translate(x,y);ps.rotate(ang);ps.scale(1,-1);ps.setFillColor(HexColor(c));ps.setFont(ft,s)
        ps.drawString(dx,-off,t);ps.restoreState()
        if self.svg is not None:
            attr=f' transform="translate({ab(x)},{ab(y)}) rotate({ab(ang)})"'
            self.add(f'<text{attr} x="{ab(dx)}" y="{ab(off)}" fill="{c}" font-size="{ab(s)}" font-weight="{600 if ft in ("em","ce","ee") else 450}" textLength="{ab(w)}" lengthAdjust="spacingAndGlyphs">{escape(t)}</text>')
    def rect(self,x,y,w,h,fill=None,line=None,sw=.16,rad=0,op=1):
        p=self.p;p.saveState();self.stroke(line,sw,fill)
        if op<1:p.setFillAlpha(op)
        if rad:p.roundRect(x,y,w,h,rad,stroke=int(bool(line)),fill=int(bool(fill)))
        else:p.rect(x,y,w,h,stroke=int(bool(line)),fill=int(bool(fill)))
        p.restoreState()
        if self.svg is not None:self.add(f'<rect x="{ab(x)}" y="{ab(y)}" width="{ab(w)}" height="{ab(h)}" rx="{ab(rad)}"'+self.ss(line,sw,fill,op=op)+'/>')
    def circle(self,x,y,r,fill=None,line=None,sw=.15):
        p=self.p;self.stroke(line,sw,fill);p.circle(x,y,r,stroke=int(bool(line)),fill=int(bool(fill)))
        if self.svg is not None:self.add(f'<circle cx="{ab(x)}" cy="{ab(y)}" r="{ab(r)}"'+self.ss(line,sw,fill)+'/>')
    def draw(self,paths,fill=None,line=None,sw=.17,scale=1,dash=None):
        ps=self.p
        path=ps.beginPath()
        svg=[]
        for coords,close in paths:
            if len(coords)<2:continue
            vals=[(x*scale,y*scale) for x,y in coords]
            path.moveTo(*vals[0])
            for x,y in vals[1:]:path.lineTo(x,y)
            if close:path.close()
            if self.svg is not None:svg.append('M'+' '.join(ab(x)+','+ab(y) for x,y in vals)+('Z' if close else ''))
        self.stroke(line,sw,fill)
        if dash:ps.setDash(dash)
        ps.drawPath(path,stroke=int(bool(line)),fill=int(bool(fill)),fillMode=0)
        if dash:ps.setDash([])
        if self.svg is not None:self.add('<path d="'+''.join(svg)+'"'+self.ss(line,sw,fill,dash) + '/>')
    def geom(self,g,fill=None,line=None,sw=.17,dash=None):self.draw(rings(g),fill,line,sw,.125,dash=dash)
    def line(self,coords,c=RULE,sw=.2,fill=None,dash=None):
        self.draw([(coords,bool(fill))],fill,c,sw,1,dash)
    def many(self,geoms,fill=None,line=None,sw=.14,dash=None):
        if not geoms:return
        # Non-overlapping groups, clipped to the viewport.
        for start in range(0,len(geoms),300):
           self.draw((r for g in geoms[start:start+300] for r in rings(g)),fill,line,sw,.125,dash)
    def clip(self,x,y,w,h):
        ps=self.p;ps.saveState();pp=ps.beginPath();pp.rect(x,y,w,h);ps.clipPath(pp,stroke=0,fill=0)
    def unclip(self):self.p.restoreState()
def nativepdf(path):
    ps=canvas.Canvas(path,pagesize=landscape(A2),pageCompression=1)
    ps.setTitle('宁波大学与曼彻斯特大学 | 校园平面与功能分区')
    ps.setAuthor('校园空间对照图集')
    ps.setSubject('A2 图纸 1:8000 · 同比例校园总平面及建筑索引')
    return ps
def startpage(p):
    p.translate(0,420*mm);p.scale(mm,-mm);p.setLineJoin(1);p.setLineCap(1);return Drawing(p)
def base(D,k,b):
    fs=b['feats'];bs=b['buildings']
    w,h=[s/8 for s in locs[k][2:4]]
    D.add('<g class="ground">')
    D.rect(-w/2,-h/2,w,h,'#F3F2ED')
    D.many(fs['campus'],'#FFFDF7','#C8D3CE',.17)
    D.many(fs['park'],'#DEEBDF')
    for t in cats:
        D.add(f'<g class="areas" data-zone="{t}">')
        D.many(fs['halo'+t],mix('#FFFDFA',col(t),.185))
        D.add('</g>')
    D.many(fs['water'],'#C3DEE9','#9FC8DB',.16)
    D.many(fs['canal'],None,'#B9DCE9',.69)
    D.many(fs['path'],None,'#DDDEDA',.24)
    D.many(fs['rail'],None,'#CDD1D3',.5)
    D.many(fs['rail'],None,'#F6F5F4',.19,[.9,.85])
    for tag,sw,outer,inner in [('drive',.53,'#DFDFD9','#FEFDFB'),('road',.95,'#D9DAD5','#FFFFFF'),('bigroad',1.4,'#D4D6D5','#FFFFFF'),('axis',1.62,'#ACBECB','#FFFFFF')]:
        D.many(fs[tag],None,outer,sw+.28)
        D.many(fs[tag],None,inner,sw)
    D.many(fs['bld'],'#DBDEDE','#C9CECF',.10)
    D.add('</g>')
    for key,cat in [('pitch','体育'),('dorm','生活'),('links','教学')]:
        D.add(f'<g class="areas" data-zone="{cat}">')
        for g in fs[key]:
            fc=mix(col(cat),'#FFFFFF',.46 if key=='pitch' else .44)
            D.geom(g,fc,mix(col(cat),'#FFFFFF',.1),.14)
            if key=='pitch' and g.area>300:
                z=g.buffer(-2.4,quad_segs=3)
                if not z.is_empty:D.geom(z,None,'#FBFFEE',.12)
        D.add('</g>')
    D.add('<g class="campus-bld">')
    for uid,g in bs.items():
        r=recs[uid];c=col(fcat(r));t=fcat(r)
        fg=mix(c,INK,.24)
        D.add(f'<g class="building" data-id="{uid}" data-zone="{t}"><title>'+escape(r['name'])+'</title>')
        D.geom(g,c,fg,.145)
        if uid in ('M80','M81','N61','N52','N48'):
            D.clip(-w/2,-h/2,w,h)
            from shapely.affinity import translate
            xmin,ymin,xmax,ymax=g.bounds;dist=9
            lines=[sh.LineString([(u,ymax+1),(u+ymax-ymin+2,ymin-1)]).intersection(g) for u in range(int(xmin-ymax+ymin)-3,int(xmax)+1,dist)]
            D.many(lines,None,mix(c,'#FFFFFF',.55),.17)
            D.unclip()
        D.add('</g>')
    D.add('</g>')
def grid(D,k):
    w,h=(z/8 for z in locs[k][2:4]); L,T=-w/2,-h/2
    D.rect(L,T,w,h,None,'#A8BBBF',.22)
    if k not in 'NMS':return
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
    if k not in 'NMS':return
    w,h=(z/8 for z in locs[k][2:4]); L,T=-w/2,-h/2
    m=6 if k!='S' else 4
    for i in range(1,m):
        for j in range(1,m):
            a=L+w*i/m;b=T+h*j/m
            for u,v in [(.78,0),(0,.78)]:D.line([(a-u,b-v),(a+u,b+v)],'#9AAFB5',.145)
def cell(k,g):
    if k in 'RA':return '丁斯盖特' if k=='R' else '法洛菲尔德'
    w,h=locs[k][2:4];m=4 if k=='S' else 6
    pt=sh.maximum_inscribed_circle(g,tolerance=.4).coords[0]
    return 'ABCDEF'[int((pt[0]/w+.5)*m)]+str(1+int((pt[1]/h+.5)*m))

