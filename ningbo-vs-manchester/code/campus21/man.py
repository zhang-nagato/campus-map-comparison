import json,math
x=json.load(open('manofficial.geojson'))['features'];data={}
for f in x:
 g=f['geometry']
 if g['type'] not in ('Polygon','MultiPolygon'):print(g['type']);continue
 rings=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
 ors=[q[0] for q in rings]; ins=[m for q in rings for m in q[1:]]
 xs,ys=zip(*[n[:2] for r in ors for n in r])
 ox=(min(xs)+max(xs))/2;oy=(min(ys)+max(ys))/2
 lat=math.radians(oy)
 a=6378137; e2=0.00669437999014
 den=1-e2*math.sin(lat)**2
 kx=math.pi/180*a*math.cos(lat)/math.sqrt(den)
 ky=math.pi/180*a*(1-e2)/den**1.5
 def area(r):
    return abs(sum((x-ox)*(v-oy)-(u-ox)*(y-oy) for (x,y),(u,v) in zip(r,r[1:]+r[:1]))*.5*kx*ky)
 area2=sum(map(area,ors))-sum(map(area,ins))
 name=f['properties']['name'];uid=f['id']
 if uid in data:print("duplicate",uid)
 data[uid]=dict(id=uid,area=round(area2,3),x=ox,y=oy,name=name,tags=f['properties'],outer=ors,inner=ins)
 print(f'{uid:>5} {f["properties"].get("entityid",""):>4} {area2:>6.0f} {len(ors)} {len(ins)} {name}')
json.dump(data,open('official.json','w'),ensure_ascii=False)
