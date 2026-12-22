from catalog import *
def fetch(k):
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
        if t.get('amenity')=='university' and ('Columbia University' in t.get('name','')) and 'building' not in t:return 'campus'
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
    coast=[]
    for i,t in ways.items():
        if i in skip:continue
        v=paths[i];nam=t.get('name','')
        if t.get("natural")=="coastline":coast.append(sh.LineString(v))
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
                if nam in ['Broadway','Amsterdam Avenue','West 125th Street','West 168th Street','West 218th Street','Fort Washington Avenue','West 116th Street','Morningside Drive','Riverside Drive'] and tt not in ['footway','cycleway','path','steps']:s='axis'
                add(s,sh.LineString(v),nam,2.5)
            elif t.get('railway') in ['rail','subway','light_rail'] and not t.get('tunnel'):add('rail',sh.LineString(v),nam)
            elif t.get('waterway') in ['canal','stream'] and not t.get('tunnel') and nam!='甬江':add('canal',sh.LineString(v),nam)
    for key,g in feats.items():
        if key in ('bld','park','water','pitch','dorm','campus'):
            feats[key]=list(sh.get_parts(unary_union(g)))
        else:feats[key]=list(sh.get_parts(sh.line_merge(sh.MultiLineString([piece for l in g for piece in sh.get_parts(l) if piece.geom_type=='LineString']))))

    sz=sh.box(-w/2,-h/2,w/2,h/2)
    parts=[a for a in polygonize(unary_union([sz.boundary]+coast)) if sz.covers(a.representative_point())]
    if parts:feats['water'].append(sorted(parts,key=lambda p:p.area,reverse=True)[1].simplify(1.7))
    primary=unary_union(list(GS[k].values()))
    mids=[('C',[(0,-800,310,-554),(-325,210,12,610)]),('H',[(-205,-100,98,235)]),('B',[])]
    retained=[]
    for g in feats['pitch']:
        if k=='B' and g.distance(primary)<230 and g.area>300 and g.intersection(primary).area<g.area*.3:retained.append(g)
        else:feats['park'].append(g)
    feats['pitch']=retained
    prim=primary.buffer(1)
    blocks=[]
    for n in sites[k]:
        q=nyg[n]
        if not sz.intersects(q) or q.area<30 or ny[n]['feature_code']!='2100':continue
        if k=='B' and q.area>2800 and q.distance(primary)<125:continue
        if ny[n].get('last_status_type') in ('Demolished','Demolition'):continue
        if prim.intersects(q):
            if q.intersection(prim).area>q.area*.15:continue
            q=q.difference(prim)
        blocks.append(q.simplify(.78))
    feats['bld']=list(sh.get_parts(unary_union(blocks)))
    feats['dorm']=[]
    feats['campus']=[p for p in feats['campus'] if p.area>30000]
    print(k,'shores',[(round(p.area)) for p in parts],'polygons',len(feats['bld']),len(feats['pitch']))
    for t in cats:
        shapes=[g for uid,g in GS[k].items() if DATA[uid]['cls']==t]
        if t=='体育':shapes+=retained
        if not shapes:continue
        filled=unary_union([g.buffer(17,quad_segs=3) for g in shapes]).buffer(-8,quad_segs=3)
        feats['halo'+t]=[g.simplify(2.5) for g in sh.get_parts(filled) if g.area>=3500]
    return dict(feats=feats,buildings=GS[k],named=named)
if __name__=='__main__':
    d={}
    for k in 'CHB':d[k]=fetch(k)
    pickle.dump(d,open('cu.pkl','wb'))

