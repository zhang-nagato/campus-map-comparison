import json,math,os,collections
from split import *
def load(name):return json.load(open(name+'.json'))
O={**n,**load('meishan'),**load('manc'),**load('brook')}
U=load('official')
ds=load('data')
def getd(r):
    if r['method']=='校图估算':return [U[i] for i in r['official'].split('+')]
    return [O[('r' if 'relation/' in u else '')+u.split('/')[-1]] for u in r['edges'] if 'openstreetmap' in u]
def polygons(r):
    i=int(r['id'][1:])-1
    if r['method']=='分翼估算':
        gx=i//6
        cx,cy=121.63308,[29.91125,29.90718][gx];kx,ky=ll(cx,cy)
        polys=[];split(n[grp[gx]],cx,cy,boxes[i],polys=polys)
        return [[(cx+x/kx,cy+y/ky) for x,y in q] for q in polys if len(q)>2]
    return [l for d in getd(r) for l in d["outer"]+d["inner"]]
def box(poly):
    a,b=zip(*[p for l in poly for p in l])
    return min(a),min(b),max(a),max(b)
def center(bb):return [(bb[i]+bb[i+2])/2 for i in (0,1)]
def toM(lon,lat):
    kx,ky=ll(lon,lat)
    return lambda x,y:((x-lon)*kx,(lat-y)*ky)
if __name__=='__main__':
 print(collections.Counter(r['cat'] for r in ds))
 for key,test in [('NE',lambda i:i.startswith('N') and int(i[1:])<=62),('MU',lambda i:i.startswith('M') and i not in ('M83','M84')),('ME',lambda i:i.startswith('N') and int(i[1:])>62),('OT',lambda i:i in ('M83','M84'))]:
    sel={r['id']:polygons(r) for r in ds if test(r['id']) and r['edges']}
    bb=box([l for p in sel.values() for l in p]);x,y=center(bb);pr=toM(x,y)
    print(key,'Box',bb,(x,y),pr(*bb[:2]),pr(*bb[2:]))
    for r in ds:
        id=r['id']
        if id not in sel:continue
        x,y=center(box(sel[id]))
        print('%3s %9.5f %8.5f %5d %5d %s %s'%(id,x,y,*pr(x,y),r['cat'],r['name'][:28]))

