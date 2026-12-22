import json,math
n=json.load(open('ningbo.json'))
def ll(x,y):
    a=6378137;e2=0.00669437999014;l=math.radians(y);den=1-e2*math.sin(l)**2
    return (math.pi/180*a*math.cos(l)/math.sqrt(den),math.pi/180*a*(1-e2)/den**1.5)
def split(d,x,y,box,polys=None):
    kx,ky=ll(x,y)
    def clip(poly,c,b,sign):
        out=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            if (p[c]-b)*sign>=0:out.append(p)
            if (p[c]-b)*(q[c]-b)<0:
                ratio=(b-p[c])/(q[c]-p[c])
                out.append([v+(w-v)*ratio for v,w in zip(p,q)])
        return out
    def area(poly):
        poly=[[(i-x)*kx,(j-y)*ky] for i,j in poly[:-1]]
        for c,b in enumerate(box):poly=clip(poly,c//2,b,1 if c%2==0 else -1)
        if polys is not None and len(poly)>=3:polys.append(poly)
        return abs(sum(i*v-j*u for (i,j),(u,v) in zip(poly,poly[1:]+poly[:1]))*0.5)
    return sum(map(area,d['outer']))-sum(map(area,d['inner']))
# Each bounding window clips only the solid figure of the school wing. Voids are removed.
boxes=[[-120,-12,43,70],[13,120,44,70],[58,120,6,25], [12,120,-70,-40],[-120,-13,-70,-40],[-120,-57,-23,-5],[-120,0,41,70],[0,120,41,70],[0,120,-18,21],[0,120,-70,-43],[-120,0,-70,-43],[-120,0,-19,21]]
grp=['232142823','r10166766']
wings=[]
for h,u in enumerate(grp):
    origin=[121.63308,[29.91125,29.90718][h]]
    for b in boxes[h*6:h*6+6]:wings.append(split(n[u],*origin,b))
    if __name__=='__main__':print([round(v) for v in wings[-6:]],sum(wings[-6:]),n[u]['area'],n[u]['area']-sum(wings[-6:]))

