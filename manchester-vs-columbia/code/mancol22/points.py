from base import *
import numpy as np
adj=[(445,440,551695),(445,677,913176),(338,322,66862),(390,252,1273173),(339,404,824231),(371,444,517191),(338,482,77434),(361,525,510053),(360,570,586334),(485,466,816230),(340,609,614968),(506,405,292783),(532,441,593730),(391,326,1264159),(520,510,512314),(535,574,42345),(550,470,165715),(542,259,777076),(539,688,816386),(549,607,116242),(549,657,552723),(459,263,1273174),(510,299,407921)]
A=np.linalg.lstsq([[x,y,1] for x,y,i in adj],[[nyg[str(i)].centroid.x,nyg[str(i)].centroid.y] for x,y,i in adj],rcond=None)[0]
def pos(x,y):return tuple([float(u) for u in np.array([x,y,1])@A])
def inv(x,y):return tuple([round(float(u)) for u in np.array([x,y,1])@np.linalg.inv(np.column_stack([A,[0,0,1]]))][:2])
def near(x,y): 
    a,b=pos(x,y);p=sh.Point(a,b);print((x,y),round(a),round(b),[(i,round(nyg[i].area),inv(*nyg[i].centroid.coords[0])) for i in sorted(sites['C'],key=lambda d:nyg[d].distance(p))[:3]],[(i,om[i]['tags'].get('addr:housenumber'),om[i]['name'][:18],inv(*og[i].centroid.coords[0])) for i in sorted([u for u in om if osmSite(u)=='C'],key=lambda d:og[d].distance(p))[:2]])
if __name__=='__main__':
 print(A)
 for x,y in [(409,354),(393,278),(532,298),(376,326),(673,471),(656,567),(674,566),(267,815),(362,788),(605,395),(690,455),(617,122)]:near(x,y)
 for i in ['274995734','274995726','274995750','r3660340','137327224','274995773','274995776','r3660343','271922203']:
    print(i, [inv(x,y) for x,y in og[i].simplify(2.2).exterior.coords][:29])

