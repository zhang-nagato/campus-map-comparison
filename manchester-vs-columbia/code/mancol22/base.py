from pathlib import Path
import os,json,pickle,sys,itertools,math
here=Path(__file__).resolve().parent
dest=Path(os.getenv('dest'))
old=here.parent/'campus21'
os.chdir(old)
from label import *
from shapely.affinity import translate,rotate,scale,affine_transform
from shapely.geometry import shape
mv={k:b for k,b in material().items() if k in 'MRA'}
mr={i:r for i,r in recs.items() if i.startswith('M')}
os.chdir(here)
locs.update(C=(-73.96035,40.81157,2160,2160,['c1','c2','c3','c4']),H=(-73.94132,40.84208,1000,800,['ch']),B=(-73.9165,40.87278,1000,800,['cb']))
def tr(k):
    x,y=locs[k][:2];kx,ky=ll(x,y);return [kx,0,0,-ky,-kx*x,ky*y]
def project(k,g):return affine_transform(g,tr(k))
def site2(lon,lat):return 'B' if lat>40.86 else 'H' if lat>40.831 else 'C'
def jread(file):return json.load(open(file))
OP={i['i']:i for i in jread('o.json')}
RES={i['i']:i for i in jread('res.json')}
def build():
    om={};og={};ny={};nyg={}
    for k in 'CHB':
        for z in ('c1','c2') if k=='C' else ['c'+k.lower()]:
            for uid,t in load(z).items():
                if not t['tags'].get('building') and not t['tags'].get('building:part'):continue
                om[uid]=t
                og[uid]=polyof(k)(t['outer']+t['inner'])
        for f in jread('ny'+k.lower()+'.geojson')['features']:
            t=f['properties'];id=t['doitt_id']
            if not f['geometry']:continue
            g=project(k,shape(f['geometry'])).buffer(0)
            ny[id]=dict(t,k=k)
            nyg[id]=g
    pickle.dump((om,og,ny,nyg),open('t.pkl','wb'))
if not Path('t.pkl').exists():build()
om,og,ny,nyg=pickle.load(open('t.pkl','rb'))
sites={k:[id for id in ny if ny[id]['k']==k] for k in 'CHB'}
trees={k:sh.STRtree([nyg[id] for id in v]) for k,v in sites.items()}
def osmSite(id):return site2(om[id]['x'],om[id]['y'])
def overlap(id):
    g=og[id];k=osmSite(id)
    b=[]
    for j in trees[k].query(g):
        i=sites[k][j];q=nyg[i];a=g.intersection(q).area
        if a>g.area*.015:b.append((round(a/g.union(q).area,3),i,round(q.area),ny[i]['bin'],ny[i]['name']))
    return sorted(b,reverse=True)
if __name__=='__main__':
    print(Counter(ny[d]['feature_code'] for d in ny))
    print('Area check', [(ny[i]['shape_area'],round(nyg[i].area,2)) for i in list(ny)[:5]])
    for k in ['C','H','B']:
     for id in om:
        t=om[id];name=t['name']
        if not name or k!=osmSite(id):continue
        if k=='C' and 'Hall' not in name and t['tags'].get('building')!='university' and not any(d in name for d in ('Watson','Northwest','Kraft','Corner','Italian','Butler','Chapel','Columbia','Hisp','International','Mudd','Claremont','Lerner','Forum','Social Work','Science','Lenfest','Kravis','Arts','Carlton')):continue
        if k=='H' and t['tags'].get('building') not in ('university','hospital') and not any(d in name for d in ('Haven','Pavilion','Education','Nursing')):continue
        print(id,name[:32],round(og[id].area),[(t[1],t[2],t[0]) for t in overlap(id)][:3])

