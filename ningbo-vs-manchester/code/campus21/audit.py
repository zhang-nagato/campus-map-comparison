import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):from assemble import *
def bins(p):
    kx,ky=ll(0,53.467 if p['x']<0 else 29.90)
    from collections import defaultdict
    def raster(r):
        d=defaultdict(list)
        for (x,y),(u,v) in zip(r,r[1:]+r[:1]):
            if y>v:x,y,u,v=u,v,x,y
            for j in range(math.ceil(y*ky*2),math.ceil(v*ky*2)):
                d[j].append(math.ceil((x+(u-x)*(j/ky/2-y)/(v-y))*kx*2))
        result=set()
        for j,a in d.items():
            a.sort()
            for st,end in zip(a[::2],a[1::2]):result.update((i,j) for i in range(st,end))
        return result
    out=set()
    for z in p['outer']:out.update(raster(z))
    for z in p['inner']:out-=raster(z)
    return out
def testcity(ch):
    existing={}
    for r in allrows:
        if ch!=r["id"][0] or not r["val"]:continue
        polys=[allosm[q.split('/')[-1] if '/way/' in q else 'r'+q.split('/')[-1]] for q in r['edges'] if 'openstreetmap' in q]
        if r['method']=='校图估算':polys=[official[q] for q in ids(r['official'])]
        for p in polys:
            if p['id'] in existing:continue
            b=bins(p)
            for k,(z,v) in existing.items():
                overlap=len(v&b)/4
                if overlap>35:print("overlap",z,r['id'],round(overlap))
            existing[p['id']]=(r['id'],b)
            if abs(len(b)/4-p['area'])>p['area']*.05:print('Area diff',r['id'],round(len(b)/4),p['area'])
testcity('N')
testcity('M')
