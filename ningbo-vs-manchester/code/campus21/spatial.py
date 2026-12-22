from sheetgeo import *
import shapely as sh
from shapely.ops import polygonize,unary_union
from lxml import etree
import pickle,itertools
from collections import defaultdict,Counter
locs={
'N':(121.633,29.91100,2160,2160,['ningbo','r2181140']),
'M':(-2.23152,53.46807,2160,2160,['manc','brook','west','east','south','southeast','r14322640']),
'S':(121.95013,29.77550,1344,928,['meishan','r21382876']),
'R':(-2.24885,53.48069,896,768,['rylands']),
'A':(-2.21164,53.44387,896,768,['armitage'])}
def site(i):
    if i[0]=='N':return 'N' if int(i[1:])<63 else 'S'
    return 'R' if i=='M83' else ('A' if i=='M84' else 'M')
def fcat(r):
    return {'住宿':'生活','餐饮':'生活','活动':'生活','文化':'文博','图书':'文博'}.get(r['cat'],r['cat'])
recs={r['id']:r for r in ds}
def extractshape(ls):
    g=sh.Polygon()
    for poly in ls:
        if len(poly)<3: continue
        p=sh.Polygon(poly)
        if not p.is_valid:p=p.buffer(0)
        if p.area<.01:continue
        g=g.symmetric_difference(p)
    return g
def polyof(k):
    pr=toM(*locs[k][:2])
    return lambda rings:extractshape([[pr(*v) for v in l] for l in rings])
def collect(k):
    lon,lat,w,h,files=locs[k]
    p=toM(lon,lat);mkp=polyof(k)
    bb=sh.box(-w/2-10,-h/2-10,w/2+10,h/2+10)
    tags=lambda e:{t.get('k'):t.get("v") for t in e.findall('tag')}
    ways,rels,paths,named={},{},{},{}
    for f in files:
        root=etree.parse(f+'.osm')
        points={n.get('id'):p(float(n.get('lon')),float(n.get('lat'))) for n in root.iter('node')}
        for el in root.iter('way'):
            i=el.get('id')
            if i in ways:continue
            v=[points.get(nd.get('ref')) for nd in el.findall('nd')]
            if len(v)<2 or None in v:continue
            ways[i]=tags(el)
            paths[i]=v
        for el in root.iter('relation'):
            t=tags(el)
            if t.get('type')!='multipolygon':continue
            rels[el.get('id')]=t,[(m.get('ref'),m.get('role')) for m in el.findall('member') if m.get('type')=='way']
        del root
    feats=defaultdict(list); named=defaultdict(list)
    def add(key,g,nam=None,small=0):
        if g.is_empty or not bb.intersects(g):return
        geom=g if bb.contains(g) else g.intersection(bb)
        if geom.is_empty or geom.length<small:return
        geom=geom.simplify(.75)
        feats[key].append(geom)
        if nam:named[nam].append(geom)
    def what(t):
        if t.get('amenity')=='university' and (t.get('name','').startswith('宁波大学') or t.get('name','').startswith('University of Manchester')) and 'building' not in t:return 'campus'
        if 'building' in t and t['building'] not in ('no','roof','bridge','carport','shed','garages','canopy'):
            return 'dorm' if t.get('building')=='dormitory' or (k in ('N','S') and ('餐厅' in t.get('name','') or t.get('name')=='留学生公寓')) else 'bld'
        if t.get('natural')=='water' or t.get('waterway')=='riverbank':return 'water'
        if t.get('leisure') in ['pitch','track']:return 'pitch'
        if t.get('leisure') in ['park','garden','nature_reserve','golf_course','playground','common'] or t.get('landuse') in ['grass','forest','village_green','meadow','recreation_ground','cemetery','flowerbed'] or t.get('natural') in ['wood','grassland','wetland','scrub']:return 'park'
        return None
    skip=set()
    for i,(t,members) in rels.items():
        name=what(t)
        if not name:continue
        parts=[]
        for role in ['outer','inner']:
            wids=[m for m,r in members if r==role and m in paths]
            ls=[sh.LineString(paths[m]) for m in wids]
            if not ls:continue
            rings=[g for g in polygonize(ls) if g.area>0]
            if not rings:continue
            skip.update(m for m in wids if what(ways[m])==name)
            parts.extend([l for l in rings if l.is_valid])
        if not parts:continue
        r=parts[0]
        for s in parts[1:]:r=r.symmetric_difference(s)
        if r.is_valid:add(name,r,t.get('name'))
    for i,t in ways.items():
        if i in skip:continue
        v=paths[i];nam=t.get('name','')
        s=what(t)
        if s and v[0]==v[-1] and len(v)>3:
            poly=sh.Polygon(v)
            if not poly.is_valid:poly=poly.buffer(0)
            if s=='park' and poly.area<100:continue
            if s in ('bld','dorm') and poly.area<23:continue
            add(s,poly,nam)
            if s=='bld' and t.get('leisure')=='pitch':add('pitch',poly)
        elif t.get('area')!='yes':
            tt=t.get('highway','')
            if tt and not t.get('indoor'):
                if tt in ['motorway','primary','trunk','primary_link','motorway_link','trunk_link','secondary']:s='bigroad'
                elif tt in ['tertiary','secondary_link','unclassified','tertiary_link','residential','living_street','road']:s='road'
                elif tt in ['pedestrian','service','busway','bus_guideway']:s='drive'
                elif tt in ['footway','cycleway','path','steps','bridleway'] and t.get('footway')!='sidewalk':s='path'
                else:continue
                if nam in ['Oxford Road','风华路','Deansgate','Moseley Road','庄市大道','Sackville Street'] and tt not in ['footway','cycleway','path','steps']:s='axis'
                add(s,sh.LineString(v),nam,2.5)
            elif t.get('railway') in ['rail','subway','light_rail'] and not t.get('tunnel'):add('rail',sh.LineString(v),nam)
            elif t.get('waterway') in ['canal','river','stream'] and not t.get('tunnel') and nam!='甬江':add('canal',sh.LineString(v),nam)
    for key,g in feats.items():
        if key in ('bld','park','water','pitch','dorm','campus'):
            feats[key]=list(sh.get_parts(unary_union(g)))
        else:feats[key]=list(sh.get_parts(sh.line_merge(sh.MultiLineString([piece for l in g for piece in sh.get_parts(l) if piece.geom_type=='LineString']))))
    buildings={r['id']:mkp(polygons(r)) for r in ds if site(r['id'])==k and r['edges']}
    assert all(not g.is_empty and bb.contains(g) for g in buildings.values())
    # Suppress traces of alternate surveys around connected buildings and leave courtyards open.
    group=[mkp(n[uid]['outer']+n[uid]['inner']) for uid in grp] if k=='N' else []
    primary=unary_union([*buildings.values(),*group])
    campus=unary_union(feats['campus']).buffer(2)
    if k=='A':
        sport=unary_union(named['Armitage Sports Centre'])
        if not sport.is_empty:campus=campus.union(sport)
    for key in ['pitch','dorm']:
        subset=[]
        for g in feats[key]:
            if not g.is_valid:continue
            if key=='dorm' and g.intersection(primary).area>g.area*.03: continue
            if key=='pitch' and (g.area>63000 or g.area<20):continue
            if campus.covers(g.representative_point()) or (k=='A' and g.distance(primary)<320):
                subset.append(g)
            elif key=='dorm':feats['bld'].append(g)
            else:feats['park'].append(g)
        feats[key]=subset
    prim=primary.union(unary_union(feats['pitch']))
    out=[]
    for g in feats['bld']:
        if prim.intersects(g):
            if g.intersection(prim).area>g.area*.32:continue
            g=g.difference(prim.buffer(1.1))
        if g.area>16:out.append(g)
    feats['bld']=out
    if k=='N':feats['links']=group
    shades=defaultdict(list)
    for i,g in buildings.items():shades[fcat(recs[i])].append(g)
    shades['生活'].extend(feats['dorm']);shades['体育'].extend(feats['pitch'])
    for cat,shapes in shades.items():
        if not shapes:continue
        filled=unary_union([g.buffer(22,quad_segs=3,join_style='round') for g in shapes]).buffer(-9,quad_segs=3)
        feats['halo'+cat]=[g.simplify(2.5) for g in sh.get_parts(filled) if g.area>=5500]
    for i,g in buildings.items():
        if recs[i]['val'] and i!='N36' and abs(g.area-recs[i]['val'])>30:print('Area delta',i,g.area,recs[i]['val'])
    print(k,len(buildings),'Features', {t:len(v) for t,v in feats.items()},'campus',round(campus.area),'water',sum(g.area for g in feats['water']))
    return dict(feats=feats,buildings=buildings,named=named)
def material():
    return pickle.load(open('base.pkl','rb'))
if __name__=='__main__':
    b={k:collect(k) for k in locs}
    pickle.dump(b,open('base.pkl','wb'))

