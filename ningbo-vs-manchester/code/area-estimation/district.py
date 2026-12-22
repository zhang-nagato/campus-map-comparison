from analyze import *
from spatial import toM,locs
from lxml import etree as e
def scan(files,k):
    files=list(files)
    p=toM(*locs[k][:2])
    coord={};ways={};rs={};ts={}
    for file in files:
        t=e.parse(file+'.osm')
        coord.update({n.get('id'):p(float(n.get('lon')),float(n.get('lat'))) for n in t.iter('node')})
        for el in t.iter('way'):
            i=el.get('id')
            ways[i]=[n.get('ref') for n in el.findall('nd')]
            ts[i]={i.get('k'):i.get('v') for i in el.findall('tag')}
        for el in t.iter('relation'):
            i='r'+el.get('id')
            rs[i]=[(m.get('ref'),m.get('role')) for m in el.findall('member') if m.get('type')=='way']
            ts[i]={i.get('k'):i.get('v') for i in el.findall('tag')}
    seen=set()
    for i,ls in rs.items():
        t=ts[i]
        if t.get('type')!='multipolygon' or not any(tag in t for tag in ['building','landuse','amenity']) or not all(x in ways for x,r in ls):continue
        geoms=[]
        for role in ['outer','inner']:
            lines=[sh.LineString([coord[n] for n in ways[x]]) for x,r in ls if r==role]
            geoms.append(merge(list(sh.get_parts(sh.polygonize(lines)))))
        g=geoms[0].difference(geoms[1])
        if g.is_empty:continue
        if 'building' in t:seen.update(x for x,r in ls if r=='outer')
        yield i,g,t
    for i,ns in ways.items():
        tags=ts[i]
        if not any(x in tags for x in ['building','landuse','amenity','leisure']) or i in seen:continue
        if len(ns)<4 or ns[0]!=ns[-1]:continue
        g=sh.Polygon([coord[n] for n in ns]).buffer(0)
        if g.area>0:yield i,g,tags
def vscan():
    return {i:(g,t) for i,g,t in scan(['brook','southeast',str(D/'victoria-east')],'M') if g.centroid.y>805 and g.centroid.x>200}
if __name__=='__main__':
 import re
 v=vscan()
 for i,(g,t) in v.items():
    if t.get('building')=='dormitory' or re.search('Hall|Anselm|Canterbury|^University|Victoria Park|Residence|Denmark|Linton|Grove House|Birley|Burkhardt',t.get('name','')) or 'University of Manchester' in t.get('operator','') or ('building' not in t and t.get('landuse')=='residential' and 7000<g.area<33000 and g.centroid.x>1050):
        print(i,round(g.area),round(g.centroid.x),round(g.centroid.y),t.get('name',''),t.get('building',t.get('landuse')),t.get('operator',''))
