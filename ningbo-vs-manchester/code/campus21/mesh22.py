from terrain22 import *
from functools import lru_cache
from shapely.geometry.polygon import orient
import struct,gzip,zlib,base64,sys
from math import sin,cos,pi,radians
@lru_cache(None)
def linear(c):
    return tuple(max(0,min(255,round((((v/255+.055)/1.055)**2.4 if v>=11 else v/3294.6)*255))) for v in bytes.fromhex(c[1:]))+(255,)
@lru_cache(None)
def tint(c,q):
    return '#'+''.join('%02x'%int(min(255,max(0,x*q))) for x in bytes.fromhex(c[1:]))
def white(c,t):return mix(c,'#FFFFFF',t)
def xl(c,rgb):
    return tint(c,round(rgb,2))
def elevations(v):return [tuple([x,y]) for x,y in v]
class Chunk:
    def __init__(self,name):
        self.name=name;self.pr=[];self.cl=[];self.ix=[]
    def face(self,points,c,flip=True):
        n=len(self.pr);self.pr.extend(points);self.cl.extend([linear(c)]*len(points))
        for j in range(1,len(points)-1):self.ix.extend((n,n+j+1,n+j) if flip else (n,n+j,n+j+1))
    def surface(self,g,y,c,top=True):
        if g.is_empty:return
        for q in sh.get_parts(sh.constrained_delaunay_triangles(g)):
            vs=list(q.exterior.coords)
            self.face([(x,y,z) for x,z in vs[:3]],c,q.exterior.is_ccw==top)
    def block(self,g,lo,hi,c,stories=0,mode='',cap=None,details=True):
        # Every perimeter and courtyard is meshed independently.
        if g.is_empty or hi<=lo:return
        if not g.is_valid:g=g.buffer(0)
        for q in subparts(g):
            q=orient(q,sign=1)
            self.surface(q,hi,cap or c)
            if lo>.35:self.surface(q,lo,tint(c,.69),False)
            wall=white(c,.22 if stories else .04)
            for ring in [q.exterior,*q.interiors]:
                vs=list(ring.coords)
                for (ax,az),(bx,bz) in zip(vs,vs[1:]):
                    dx,dz=bx-ax,bz-az;le=math.hypot(dx,dz)
                    if le<.04:continue
                    nx,nz=dz/le,-dx/le
                    sun=(-.77*nx+.64*nz)
                    scale=.82+.14*sun
                    base=xl(wall,scale)
                    self.face([(ax,lo,az),(bx,lo,bz),(bx,hi,bz),(ax,hi,az)],base)
                    if stories<1 or le<2.45:continue
                    def band(a,b,l,u,off,co):
                        ox,oz=nx*off,nz*off
                        self.face([(ax+a*dx+ox,l,az+a*dz+oz),(ax+b*dx+ox,l,az+b*dz+oz),(ax+b*dx+ox,u,az+b*dz+oz),(ax+a*dx+ox,u,az+a*dz+oz)],co)
                    dh=(hi-lo)/stories
                    glass=xl(mix(c,'#203F56',.65 if mode!='glass' else .54),.99+.19*sun)
                    edge=min(.12,.45/le)
                    if mode=='hall':
                        for fl in range(stories):
                            z0=lo+dh*fl
                            band(edge,1-edge,z0+dh*.23,z0+dh*.71,.11,glass)
                    elif mode=='glass':
                        for fl in range(stories):
                            z0=lo+fl*dh
                            band(edge,1-edge,z0+dh*.1,z0+dh*.88,.11,glass if fl%3 else tint(glass,1.13))
                            band(0,1,z0+dh*.91,z0+dh*.97,.17,white(c,.44))
                    else:
                        for fl in range(stories):
                            z0=lo+fl*dh
                            band(edge,1-edge,z0+dh*(.17 if fl==0 else .23),z0+dh*.73,.09,glass)
                    if details and le>4.1:
                        n=max(1,min(55,round(le/({'glass':3.1,'dorm':3.5,'hall':5.8,'old':3.65,'block':4.3}.get(mode,4.2)))))
                        thick={'glass':.23,'dorm':1.30,'old':1.04,'hall':1.5}.get(mode,.66)
                        for j in range(1,n):
                            f=j/n
                            band(f-thick/le*.5,f+thick/le*.5,lo+.05,hi-.05,.20,base if mode!='glass' else white(c,.27))
                        if mode=='dorm' and stories>2 and le>11:
                            for fl in range(1,stories):band(.005,.995,lo+dh*fl-.055,lo+dh*fl+.09,.26,white(c,.65))
                    if le>4:band(0,1,hi-.26,hi,.17,white(c,.53))
    def box(self,x,z,w,d,b,h,c,angle=0,stories=0,mode='',cap=None):
        g=sh.box(x-w/2,z-d/2,x+w/2,z+d/2)
        if angle:g=rotate(g,angle,origin=(x,z))
        self.block(g,b,h,c,stories,mode,cap)
    def roof(self,x,z,w,d,base,ht,ang,c,hip=0):
        a=radians(ang)
        def pos(u,v,y):return (x+u*cos(a)-v*sin(a),y,z+v*cos(a)+u*sin(a))
        ns=[pos(-w/2,-d/2,base),pos(w/2,-d/2,base),pos(w/2,d/2,base),pos(-w/2,d/2,base)]
        v=pos(-w/2+hip,0,ht);u=pos(w/2-hip,0,ht)
        self.face([ns[0],ns[1],u,v],tint(c,.89));self.face([ns[1],ns[2],u],tint(c,.72));self.face([ns[2],ns[3],v,u],tint(c,1.1));self.face([ns[3],ns[0],v],tint(c,.90))
    def cone(self,x,z,r,y,h,c,n=8):
        for i in range(n):
            u=i*2*pi/n;v=u+2*pi/n
            self.face([(x+r*cos(u),y,z+r*sin(u)),(x+r*cos(v),y,z+r*sin(v)),(x,h,z)],xl(c,.95+.15*sin(u)))
def simple(g):
    q=g.simplify(.48)
    return q if q.is_valid else g
def build_normal(m,g,H,F,C,mode='block',inset=True):
    g=simple(g)
    if H<8:inset=False
    m.block(g,.05,H,C,F,mode,white(C,.38) if inset else C)
    if inset:
        u=g.buffer(-.78,join_style='mitre',mitre_limit=1.4)
        if not u.is_empty:m.surface(u,H+.065,C)
def hut(m,g,H,c,sub=.10):
    for z in subparts(g):
        if z.area<260:continue
        x,y=sh.maximum_inscribed_circle(z,tolerance=.45).coords[0]
        d=z.boundary.distance(sh.Point(x,y))
        a=min(11,d*.95);b=min(7,d*.58)
        if b<2:continue
        m.box(x,y,a,b,H-.04,H+max(.55,min(1.9,H*sub)),tint(c,.72),cap=white(c,.32))
def tower(m,x,z,w,d,l,h,c,a):
    m.box(x,z,w,d,l,h-7,c,a,2,'old',white(c,.37))
    m.box(x,z,w+.52,d+.52,h-7.8,h-6.7,white(c,.44),a)
    m.roof(x,z,w+.35,d+.35,h-6.7,h,a,tint(c,.93),min(w/2-.1,d/2))
def one(k,i,g):
    r=recs[i];F,H=r['stories'],r['high'];c=col(r['cls']);m=Chunk(i)
    mode='dorm' if r['cat']=='住宿' else ('glass' if i in ['N13','N15','N30','N42','N43','N64','M05','M08','M09','M43','M69','M76','M78','M55','M72','M65'] else 'hall' if r['cat'] in ('体育','文化') else 'block')
    if i in ('N98','N99'):
        m.block(g,.01,.18,'#70A05D',cap='#83B367')
        def tennis(x,z,w,d,ten):
            m.box(x,z,w,d,.19,.22,'#4B9283' if ten else '#C58B5B')
            line='#F8F8E4'
            for s in [-1,1]:
                m.box(x+((w-1.3)/2)*s,z,.25,d-1.3,.23,.27,line)
                m.box(x,z+((d-1.3)/2)*s,w-1.3,.25,.23,.26,line)
                if ten:m.box(x,z+((d-4.3)/2)*s,w-1.3,.18,.23,.27,line)
            m.box(x,z,.20,d-.85,.23,1.10 if ten else .27,line)
            if ten:
                m.box(x,z,w*.55,.20,.23,.26,line)
                for u in [-1,1]:m.box(x+u*w*.275,z,.19,d-4.2,.23,.26,line)
            else:
                pts=sh.Point(x,z).buffer(1.9,quad_segs=9)
                for sign in [-1,1]:
                    side=x+sign*(w/2-3.1)
                    m.box(side,z,4.85,4.7,.22,.245,'#A85840')
                    for b in [-1,1]:m.box(side,z+b*2.37,4.85,.17,.24,.27,line)
                    pts=pts.union(sh.Point(x+sign*(w/2-5.5),z).buffer(1.81,quad_segs=9))
                    m.box(x+sign*(w/2-5.47),z,.16,4.74,.24,.26,line)
                    m.box(x+sign*(w/2-.12),z,.26,.26,.23,3.7,'#537680')
                    m.box(x+sign*(w/2-.70),z,.17,1.8,2.95,4.0,'#F3F0DA')
                m.surface(pts.difference(pts.buffer(-.18)),.27,line)
        if i=='N98':
            for u in (-517,-484):
                for z in (-660,-642):tennis(u,z,29,15,True)
        else:
            for x in (-501,-471):
                for z in (-819,-837):tennis(x,z,26,15,False)
            m.box(-475,-856,39,17,.20,.27,'#6DA251')
        return m
    if i=='N97':
        m.block(g,5.4,H,c,cap=white(c,.22))
        for a,z in [(-596,-925),(-588,-928),(-568,-928),(-558,-925)]:m.box(a,z,1.8,3.5,0,5.6,'#ECE7DC')
        m.box(-596,-925,5.6,4,0,4.8,c,0,1)
        return m
    if i=='N61':
        # Four masses around a glazed link; project plan used to separate the wings.
        northwest=g.intersection(sh.box(-596,-523,-543,-467)).difference(sh.box(-583,-507,-555,-480))
        southeast=g.intersection(sh.box(-521,-455,-470,-397)).difference(sh.box(-510,-443,-485,-416))
        northeast=g.intersection(sh.box(-528,-523,-470,-468))
        southwest=g.intersection(sh.box(-590,-455,-535,-419)).difference(sh.box(-578,-448,-544,-439))
        for poly0,top,num in [(northwest,74.95,16),(southeast,53.4,12),(northeast,19.7,4),(southwest,18.9,4)]:
            build_normal(m,poly0,top,num,c,'glass' if num>5 else 'block')
        rest=g.difference(unary_union([northwest,southeast,northeast,southwest]))
        rest=rest.intersection(unary_union([sh.box(-543,-520,-528,-483),sh.box(-587,-468,-570,-454),sh.box(-535,-455,-521,-442),sh.box(-520,-469,-475,-454)]))
        m.block(rest,4.9,13.2,white(c,.35),2,'glass')
        return m
    if i=='N52':
        # High north side, lower courtyard wings. No component name is inferred.
        q=g.intersection(sh.box(-590,-331,-374,-264))
        low=g.difference(q)
        build_normal(m,low,23.9,5,c)
        for j,t in enumerate(subparts(q)):
            build_normal(m,t,41 if j%2==0 else 36.5,9 if j%2==0 else 8,c,'glass')
        return m
    if i=='N13':
        e=g.intersection(sh.box(280,429,343.7,493))
        a=g.difference(e)
        build_normal(m,a,25,5,c,'glass')
        build_normal(m,e,H,5,c,'glass')
        for x,z,radius,base in [(267,420,17,25),(312,462,14,26)]:
            m.box(x,z,radius*1.56,radius,.01+base,base+1,white(c,.53),cap='#8FB2C8')
            for u in range(-2,3):m.box(x+u*4,z,.28,radius,base+1,base+1.18,'#EBE7F3')
        return m
    if i=='N36':
        base=g.intersection(sh.box(641,546,711,660))
        build_normal(m,g.difference(base),12.6,2,c,'hall')
        build_normal(m,base,H-5.5,3,c,'hall')
        m.roof(678.8,602.17,109,64,H-5.48,H,90,white(c,.04),3)
        return m
    if i=='M18':
        m.block(g,.04,21.4,c,5,'block',c)
        tower0=sh.Point(-144.6,144.1).buffer(16.45,quad_segs=12)
        m.block(tower0,0,H,white(c,.15),4,'glass',c)
        for j in range(1,5):m.block(tower0.buffer(.5,quad_segs=4),j*5.3,j*5.3+.44,white(c,.62))
        return m
    if i in ['M31','M32','M29','M30','M38','M25','M54','M83']:
        hh={'M31':18,'M32':20,'M29':17,'M30':17,'M38':16,'M25':19,'M54':15,'M83':20}[i]
        build_normal(m,g,hh,F,c,'old')
        if i=='M31':
            m.roof(-124.3,296.1,48,19,18,27.2,62,c)
            for x,z in [(-108,309),(-121.8,316)]:tower(m,x,z,5,5,10,33.5,c,-27)
        if i=='M32':
            m.roof(-153,248.5,51,17,20,27.4,62,c)
            a=-27;tc=white(c,.04)
            m.box(-141.2,258.7,10.8,11.4,12,33.2,tc,a,3,'old')
            m.box(-141.2,258.7,11.6,12,32.7,33.55,white(c,.50),a)
            m.roof(-141.2,258.7,11.5,12.0,33.5,42.65,a,c,5.5)
            for u,v in [(-146.6,256.8),(-138.6,251.6),(-134,260.3),(-144,265.5)]:
               m.box(u,v,1.35,1.35,28,34.8,white(c,.37),a);m.cone(u,v,1.1,34.8,38,c,4)
            m.cone(-141.2,258.7,.45,42,44.2,tint(c,.70),6)
        if i=='M29':
            for x,z,w,d,a in [(-202,299,88,13,63),(-226,267,33,11,-27),(-177,337,18,10,-27)]:m.roof(x,z,w,d,hh,hh+5.9,a,c,3)
        if i in ('M38','M30','M25','M83'):
            v=g.oriented_envelope.exterior.coords
            a,b,d=v[0],v[1],v[2];l=math.dist(a,b);wid=math.dist(b,d)
            x=(a[0]+d[0])/2;z=(a[1]+d[1])/2;ang=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
            if l<wid:l,wid=wid,l;ang+=90
            m.roof(x,z,l*.87,min(18,wid*.65),hh,H-1,ang,c,2)
            if i=='M83':
                for u in [-1,1]:tower(m,x+u*.33*l*cos(radians(ang)),z+u*.33*l*sin(radians(ang)),7,7,hh-4,31,c,ang)
        if i=='M54':
            m.roof(30,398,49,22,15,25,-34,c,2)
            tower(m,10.4,406,12,12,11,40,c,-33)
        return m
    if i=='M80':
        q=g.difference(rotate(sh.box(-235,-910,-164,-865),-21,origin=(-199,-888)))
        build_normal(m,q,25,F,c,'old')
        m.roof(-211.3,-916.8,113,18,25,31,-21,c,5)
        m.roof(-187,-856,111,18,25,31,-21,c,5)
        for x,z in [(-258,-900),(-162,-936),(-145,-877),(-239,-843)]:tower(m,x,z,12.5,12.5,15,38,c,-21)
        return m
    if i=='M59':
        high=g.intersection(rotate(sh.box(55,412,184,440),-28,origin=(115,431)))
        build_normal(m,g.difference(high),18,4,c)
        build_normal(m,high,H,5,c,'glass')
        return m
    if i=='M08':
        build_normal(m,g,H,8,c,'glass')
        for x,z in [(-227,-262),(-202,-213),(-179,-170)]:
            m.box(x,z,27,25,H+.07,H+.8,tint(c,.75),-28,cap='#AFCEDB')
            for j in range(-2,3):
                m.box(x+4*j*.883,z-4*j*.47,.28,25,H+.8,H+1,'#DEEAF6',-28)
        return m
    if i=='N72':
        build_normal(m,g,8.25,2,c)
        x,z=r['anchor']
        for j in range(6):m.block(sh.Point(x,z).buffer(6*math.cos(j*pi/13),quad_segs=5),8.28+j*.85,9.13+j*.85,white(c,.4))
        return m
    build_normal(m,g,H,F,c,mode)
    if i in ('N01','N02','N03','N04','N05','N06'):
        return m
    if g.area>960 and r['cat'] not in ('文化','体育','住宿','餐饮'):hut(m,g,H+.08,c)
    if i in ('M82','N78','N79','N70','N35','M84','M06','N17','N95'):
        rect=g.oriented_envelope;v=rect.exterior.coords
        a,b,d=v[0],v[1],v[2];l=math.dist(a,b);wid=math.dist(b,d)
        x=(a[0]+d[0])/2;z=(a[1]+d[1])/2;ang=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        if l<wid:l,wid=wid,l;ang+=90
        for j in (-.23,0,.23):m.box(x-sin(radians(ang))*wid*j,z+cos(radians(ang))*wid*j,l*.62,1.55,H+.1,H+.43,white(c,.6),ang)
    return m

