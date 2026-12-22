from north22 import *
from shapely.ops import nearest_points
from random import Random
from shapely import affinity
from art import rings
from collections import defaultdict
import json,math,os,subprocess
def subparts(g):return [p for p in sh.get_parts(g) if p.geom_type=='Polygon' and p.area>.7]
def context(k,b):
    fs=b['feats']
    out=[]
    for typ in ('bld','dorm','extras','links2','links3'):
        for g in fs[typ]:
            if g.area<27:continue
            p=g.representative_point();x,z=p.x,p.y
            # Context drawn with lower contrast than listed buildings.
            h=5.4 if g.area<145 else 8.5 if g.area<410 else 11.5 if g.area<1450 else 14.
            if k=='N':
                if -455<x<-305 and -887<z<-590:h=48 if g.area>750 else 32
                if -442<x<-395 and -1240<z<-903:h=9
                if -815<x<-725 and -1080<z<-903:h=17
                if -397<x<-110 and -1240<z<-927:h=16
            if k=='M':h*=.81
            if typ=='dorm':h=(19.5 if k=='N' else 22 if k=='S' else 12)
            if typ=='extras':h=4.2 if g.area<170 else 7.2
            if typ=='links2':h=16.9
            if typ=='links3':h=16.0
            out.append((g,h,typ))
    return out
def greener(k,fs,bs):
    rng=Random(22023+ord(k))
    x,z,w,h=frames[k]
    frame=sh.box(x-w/2+5,z-h/2+5,x+w/2-5,z+h/2-5)
    land=unary_union(fs['campus']);sh.prepare(land)
    forbidden=[g.buffer(3,quad_segs=2) for g in list(bs.values())+sum([fs[a] for a in ['bld','dorm','extras','links','links2','links3','pitch','water','canal']],[])]
    for key,buffer in [('road',6),('bigroad',9),('axis',11),('drive',3.9),('path',2),('rail',4)]:
        forbidden.extend([g.buffer(buffer,quad_segs=2) for g in fs[key]])
    tree=sh.STRtree(forbidden);out=[];bins=defaultdict(list)
    def plant(x,y,t=1):
        p=sh.Point(x,y)
        if not frame.contains(p) or tree.query(p,predicate='within').size:return
        i,j=math.floor(x/9),math.floor(y/9)
        radius=rng.uniform(2.2,4.75)*t
        for a in range(i-1,i+2):
            for b in range(j-1,j+2):
                for u,v,c in bins[a,b]:
                    if math.hypot(x-u,y-v)<(c+radius)*1.1:return
        bins[i,j].append((x,y,radius))
        out.append([round(x,1),round(y,1),round(radius,2),rng.randint(0,4)])
    if k=='N':
        def alley(x,z,u,v,n):
            for j in range(n):
                t=j/max(1,n-1)
                plant(x+t*(u-x),z+t*(v-z),.95)
        for xx in [-807,-742,-699,-648,-605,-447]:alley(xx,-858,xx,-437,28)
        for zz in [-876,-909,-800,-703,-651,-618,-404]:alley(-803,zz,-450,zz,23)
        alley(-724,-1040,-479,-1192,20);alley(-460,-1167,-444,-959,15)
        alley(-58,57,-57,334,21);alley(15,60,14,341,23);alley(92,62,96,341,23)
        alley(249,488,250,716,18);alley(330,510,326,716,18)
    for key,shift in [('axis',11.7),('road',8),('drive',5.3),('path',3.75)]:
        for l in fs[key]:
            if l.geom_type!='LineString' or l.length<33:continue
            cp=land.intersects(l)
            if not cp and rng.random()>.24:continue
            for side in [-1,1]:
                if rng.random()>(.7 if cp else .3):continue
                for j in range(6,int(l.length-1),rng.choice([14,16,18,21,24])):
                    a,b=l.interpolate(j).coords[0];u,v=l.interpolate(j+1).coords[0];r=side*shift
                    plant(a+(v-b)*r,b-(u-a)*r,.84)
    for g in fs['park']:
        if g.area<180:continue
        a,b,c,d=g.bounds
        count=min(60,int(g.area/(165 if land.intersects(g) else 330)))
        for i in range(count):
            x=rng.uniform(a,c);y=rng.uniform(b,d)
            if g.contains(sh.Point(x,y)):plant(x,y)
    if k in 'NS':
        for _ in range(3200 if k=='N' else 1200):
            x=rng.uniform(-815,-451) if k=='N' and _<800 else rng.uniform(*([ -950,945 ] if k=='N' else [-400,310]))
            y=rng.uniform(-1190,-404) if k=='N' and _<800 else rng.uniform(*([-403,685] if k=='N' else [-387,370]))
            if -55<x<180 and 52<y<318 and k=='N':continue
            if land.contains(sh.Point(x,y)) and rng.random()<.245:plant(x,y)
    return out
def bake(k,b,trees):
    fs=b['feats'];bs=b['buildings']
    x,y,width,height=frames[k];w,h=width,height
    W=4096 if k in 'NM' else 2400 if k=='S' else 1440
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{round(W*height/width)}" viewBox="{x-w/2} {y-h/2} {width} {height}" preserveAspectRatio="none" stroke-linecap="round" stroke-linejoin="round">']
    def path(a,fc='none',sc='none',sw=1,op=1,add=''):
        if not a:return
        for g in a:
            d=''
            for pts,c in rings(g):
                if len(pts)<2:continue
                d+='M'+' '.join(f'{i:.1f},{j:.1f}' for i,j in pts)+('Z' if c else '')
            if d:out.append(f'<path d="{d}" fill="{fc}" fill-rule="evenodd" stroke="{sc}" stroke-width="{sw}" opacity="{op}" {add}/>')
    def rect(u,v,w,h,col,rx=0):
        out.append(f'<rect x="{u}" y="{v}" width="{w}" height="{h}" fill="{col}" rx="{rx}"/>')
    rect(x-w/2,y-h/2,width,height,'#E7EAEB')
    path(fs['campus'],'#DAE7D8','#C9DECD',2.1)
    path(fs['park'],'#BDD9BD')
    path(fs['water'],'#89C5D9','#94C2CE',2)
    path(fs['canal'],'none','#86C7DF',5.8)
    path(fs['rail'],'none','#C0CAD2',5)
    path(fs['rail'],'none','#F7FCFD',2.1,1,'stroke-dasharray="6,6"')
    for tag,w1,line in [('path',2.65,'#F9F6E9'),('drive',4.8,'#FCFCF9'),('road',8.4,'#FEFDF9'),('bigroad',12.8,'#FFFFFF'),('axis',14.2,'#FFFFFF')]:
        path(fs[tag],'none','#CFD6D2',w1+1.6)
        path(fs[tag],'none',line,w1)
    path(fs['axis'],'none','#98ABB4',.95,1,'stroke-dasharray="9,9"')
    if k=='N':
        path([sh.LineString([(-707,-348),(98,-343)])],'none','#AAC2CB',2.2)
        path([sh.LineString([(-272,-357),(-218,-358)])],'none','#B2BFC7',13)
        rect(-649,-584,6,122,'#FFF7E7')
        rect(-47,69,79,260,'#B4D2AE')
        path([sh.LineString([(7,49),(7,352)])],'none','#F7F1E7',8)
        path([sh.LineString([(270,500),(270,690)])],'none','#F9F4E8',12)
        path([sh.LineString([(309,495),(309,690)])],'none','#F9F4E8',12)
    if k=='M':
        out.append('<ellipse cx="-165" cy="263" rx="19" ry="25" fill="#B9DDBA" stroke="#FCF7EC" stroke-width="3" transform="rotate(-25 -165 263)"/>')
    for g in fs['pitch']:
        if k=='N' and g.centroid.y<-600:continue
        a,z,u,v=g.bounds
        fc='#8ABC72' if g.area<5600 else '#78B368'
        path([g],fc,'#EEF7E3',.85)
        path([g.buffer(-2.6,quad_segs=4)],'none','#E3F0D8',1)
        if g.area>2600:
            path([sh.LineString([(a,(z+v)/2),(u,(z+v)/2)]).intersection(g)],'none','#E3F0D8',.9)
            path([g.representative_point().buffer(6.7)],'none','#E6F3E1',.8)
    for col,curves in [(None,bs)]:
        path([g.buffer(2.4,quad_segs=2) for g in curves.values()],'#F3F0E8')
    if k=='N':
        for u,v in [(306,-188),(-853,-238)]:rect(u-41,v-77,82,154,'#C97C65',40);rect(u-33,v-69,66,138,'#81B773',32)
        for u,v in [(306,-188),(-853,-238)]:
            path([sh.box(u-27,v-47,u+27,v+47)],'none','#F3F2CF',.85)
            path([sh.Point(u,v).buffer(8)],'none','#F3F2CF',.7)
            rect(u-27,v-.4,54,.8,'#F3F2CF')
        for l in [22,28,35]:path([sh.Point(-661,-778).buffer(l)],'none','#F9F9F2',1.1)
        path([sh.LineString([(-569,-950),(-573,-891)]),sh.LineString([(-687,-910),(-688,-849)])],'none','#FAF9F0',5)
    shadctx=context(k,b)
    shadows=[]
    for i,g in bs.items():
        if i in ('N99','N98'):continue
        h=recs[i]['high'] if i!='N61' else 37
        shadows.append((g,h))
    shadows += [(g,h) for g,h,_ in shadctx]
    for g,h in shadows:
        # A softly stepped cast shadow and contact shadow in map space.
        for ratio,alpha in [(.56,.095),(.38,.088),(.18,.072)]:
            sg=translate(g,h*ratio,-h*ratio*.74)
            path([sg],'#29415D',op=alpha)
        if h>9:path([g.buffer(1.25,quad_segs=1)],'#253D57',op=.11)
    for a,z,r,t in trees:
        out.append(f'<ellipse cx="{a+r*.78:.1f}" cy="{z-r*.7:.1f}" rx="{r*1.34:.1f}" ry="{r*.91:.1f}" fill="#355653" opacity=".19"/>')
    out.append('</svg>')
    (work/f'{k}.svg').write_text(''.join(out))
if __name__=='__main__':
    for k,b in views.items():
        trees=greener(k,b['feats'],b['buildings'])
        json.dump(trees,open(work/f'{k}.trees','w'))
        bake(k,b,trees)
        print(k,'trees',len(trees))

