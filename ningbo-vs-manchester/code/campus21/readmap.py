import math,sys,json
from lxml import etree
def process(city):
 root=etree.parse(city+'.osm')
 nodes={n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in root.iter('node')}
 ways={e.get('id'):[n.get('ref') for n in e.findall('nd')] for e in root.iter('way')}
 data={}
 for elem in [*root.iter('way'),*root.iter('relation')]:
    tags={n.get('k'):n.get('v') for n in elem.findall('tag')}
    if not ('building' in tags or 'building:part' in tags or tags.get("amenity") in ['university','college'] or tags.get('leisure') in ['pitch','swimming_pool','stadium','track']):continue
    uid=elem.get('id')
    if elem.tag=='way':out=[uid];inner=[]
    else:
        out=[m.get('ref') for m in elem.iter('member') if m.get('role')=='outer']
        inner=[m.get('ref') for m in elem.iter('member') if m.get('role')=='inner']
        uid='r'+uid
    if not out or any(i not in ways for i in out+inner):continue
    def join(arr):
        ls=[ways[w][:] for w in arr]; rings=[]
        while ls:
            r=ls.pop()
            while r[0]!=r[-1]:
                for k,v in enumerate(ls):
                    if r[-1]==v[0]:r+=v[1:]
                    elif r[-1]==v[-1]:r+=v[-2::-1]
                    elif r[0]==v[-1]:r=v[:-1]+r
                    elif r[0]==v[0]:r=v[:0:-1]+r
                    else:continue
                    del ls[k];break
                else:break
            rings.append([nodes.get(i) for i in r])
        return rings
    ors=join(out); ins=join(inner)
    if any(not n for r in ors+ins for n in r):continue
    if any(r[0]!=r[-1] for r in ors+ins):continue
    xs,ys=zip(*[n for r in ors for n in r])
    ox=(min(xs)+max(xs))/2;oy=(min(ys)+max(ys))/2
    lat=math.radians(oy)
    a=6378137; e2=0.00669437999014
    den=1-e2*math.sin(lat)**2
    kx=math.pi/180*a*math.cos(lat)/math.sqrt(den)
    ky=math.pi/180*a*(1-e2)/den**1.5
    def area(r):
        return abs(sum((x-ox)*(v-oy)-(u-ox)*(y-oy) for (x,y),(u,v) in zip(r,r[1:]))*.5*kx*ky)
    area2=sum(map(area,ors))-sum(map(area,ins))
    name=tags.get('name',tags.get('name:zh',''))
    data[uid]=dict(id=uid,area=round(area2,3),x=ox,y=oy,name=name,tags=tags,date=elem.get("timestamp")[:10],v=elem.get('version'),outer=ors,inner=ins,out=out,ins=inner)
 json.dump(data,open(city+'.json','w'),ensure_ascii=False)
def show(city,unnamed=False):
 for u,d in sorted(json.load(open(city+'.json')).items(),key=lambda i: -i[1]['y']):
    t=d['tags']
    if not d['name'] and (not unnamed or d['area']<280):continue
    print(f"{u:>12} {d['x']:.5f} {d['y']:.5f} {d['area']:7.0f} {t.get('building',t.get('leisure',t.get('amenity',''))):12} {d['name']}",'*'+str(len(d['inner'])) if d['inner'] else '')
if __name__=='__main__':
 for c in sys.argv[1:]:
    process(c);show(c)
