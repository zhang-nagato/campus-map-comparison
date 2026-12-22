import json,io,contextlib,os
with contextlib.redirect_stdout(io.StringIO()):
 from assemble import *
meta=getfile("meta")
output="/Users/zhangqiyue/Desktop/room/outputs/01a29797-56b9-7711-aedb-661aed6d4f61"
for row in allrows:
    c=int(row['id'][1:])-1
    polys=[]
    if row['method']=="分翼估算":
        grpidx=c//6
        center=[121.63308,[29.91125,29.90718][grpidx]]
        res=split(n[grp[grpidx]],*center,boxes[c],polys=polys)
    elif row['val'] and row['method']!='报道占地':
        ds=([official[i] for i in ids(row['official'])] if row['method']=='校图估算' else [allosm[q.split('/')[-1] if '/way/' in q else 'r'+q.split('/')[-1]] for q in row['edges'] if 'openstreetmap' in q])
        cx,cy=ds[0]['x'],ds[0]['y'];kx,ky=ll(cx,cy)
        polys=[[(kx*(x-cx),ky*(y-cy)) for x,y in ro] for ds0 in ds for ro in ds0['outer']+ds0['inner']]
    if polys:
        xs,ys=zip(*sum(polys,[])); cx=(max(xs)+min(xs))/2;cy=(max(ys)+min(ys))/2
        row['bbox']=[round(max(xs)-min(xs),1),round(max(ys)-min(ys),1)]
        row['path']=''.join(['M'+'L'.join(f'{round(x-cx,1):g},{round(cy-y,1):g}' for x,y in p)+'Z' for p in polys])
    else:row['path']=None
def jsobj(o):
 return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
html=open('report.html').read().replace('%%%DATA%%%',jsobj(allrows)).replace('%%%META%%%',jsobj(meta))
open(output+'/两校建筑检索与对照.html','w').write(html)
print(len(html),len(allrows))

