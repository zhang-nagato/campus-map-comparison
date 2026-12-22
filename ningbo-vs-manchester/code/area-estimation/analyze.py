import json,shapely as sh
from pathlib import Path
from shapely.ops import unary_union as merge
from collections import defaultdict
D=Path('/private/tmp/uni-area-20261222')
idx={r['id']:r for r in json.loads((D/'index.json').read_text())}
bld,geom,extra,names,land={},{},{},{},{}
for k in 'NMSAR':
    data=json.loads((D/(k+'.json')).read_text())
    bld[k]={i:sh.from_wkb(g) for i,g in data['buildings'].items() if idx[i]['refFootprintM2']}
    geom[k]=defaultdict(list,{i:[sh.from_wkb(g) for g in gs] for i,gs in data['feats'].items()})
    names[k]={i:[sh.from_wkb(g) for g in gs] for i,gs in data['named'].items()}
    land[k]=merge(geom[k]['campus'])
    extra[k]=[x for tag in ['bld','dorm','extras','links2','links3'] for x in geom[k][tag] if land[k].covers(x.representative_point())]
def tagname(k,g):
    return ','.join(i for i,xs in names[k].items() if any(x.geom_type=='Polygon' and x.intersection(g).area>0.5*max(x.area,g.area) for x in xs))
if __name__=='__main__':
 for k in 'NSMAR':
    l=land[k]
    print(k,'campus land', l.area, [(round(g.area),tuple(round(t) for t in g.bounds)) for g in geom[k]['campus']])
    B=merge(list(bld[k].values())+geom[k]['links'])
    print('primary, gross, net, outside, grey, full, in',round(sum(p.area for p in bld[k].values())),round(B.area),round(B.difference(l).area),round(merge(extra[k]).area),round(B.union(merge(extra[k])).area),round(B.union(merge(extra[k])).intersection(l).area))
    print('out',[(i,round(g.difference(l).area)) for i,g in bld[k].items() if g.difference(l).area>3])
    for tag in ['bld','dorm','links2','links3','extras']:
        ps=[x for x in geom[k][tag] if land[k].covers(x.representative_point())];print(tag,len(ps),round(merge(ps).area))
        if not ps:continue
        for n,g in enumerate(ps):
            if g.area<250:continue
            print('%3d %5.0f %4d %5d'%(n,g.area,round(g.centroid.x),round(g.centroid.y)),tagname(k,g))
