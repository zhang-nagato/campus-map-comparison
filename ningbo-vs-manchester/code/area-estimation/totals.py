from district import *
# Sum one union per fixed metric reference system. Only M and V share one origin.
def isbuilding(t):
    return t.get('building') not in (None,'no','roof','shed','carport','garages','bridge','canopy') and t.get('bridge')!='yes'
vv=vscan()
vkeys=['193678826','193934901','916552242','916552251']
vsites=[vv[i][0] for i in vkeys]
V=merge(vsites)
Vb=merge([b for u,(b,x) in vv.items() if isbuilding(x) and V.covers(b.representative_point())])
assert abs(V.intersection(land['M']).area)<.1
old=geom['M']['campus'][0]
office=merge(geom['M']['campus'][1:])
Aclosed=merge([g for i,g,t in scan(['armitage'],'A') if i in ('1063311188','1063311191')])
nh=merge([g for i,g,t in scan(['ningbo'],'N') if t.get('name','').startswith(('文萃新村','云创1986'))])
np=[g for g in extra['N'] if tagname('N',g) in ('文苑派出所','商贸房','甬江商业区') or nh.covers(g.representative_point()) and tagname('N',g) not in ('外教宿舍','智善楼')]
main={};extraOK={};new={};other={};excl={};tot={};pre={};sup={};amount={};raw={};one={}
for k in 'NSMAR':
    main[k]={i:g for i,g in bld[k].items() if idx[i]['type'] not in ('合作或邻近','历史建筑')}
    pre[k]=merge(list(main[k].values()))
    one[k]=pre[k].union(merge(geom[k]['links']))
    extraOK[k]=extra[k]
    if k=='A':extraOK[k]=[g for g in extra[k] if not Aclosed.covers(g.representative_point())]
    if k=='M':extraOK[k]=[g for g in extra[k] if office.covers(g.representative_point()) and tagname(k,g) not in ('Aquatics Centre Car Park','Bicycle Shelter','Basement Escape Shaft')]
    if k=='N':extraOK[k]=[g for g in extra[k] if g not in np]
    new[k]=[]
    if k in 'NM':
        z=merge([*bld[k].values(),*geom[k]['links'],*extra[k]])
        pitch=merge(geom[k]['pitch'])
        for i,g,t in scan(locs[k][-1],k):
            if not isbuilding(t) or t.get('layer')=='2' or not land[k].covers(g.representative_point()) or g.area<100 or g.intersection(pitch).area>0.5*g.area: continue
            if k=='M' and old.covers(g.representative_point()):continue
            dif=g.difference(z).area
            if dif/g.area>.70:
                new[k].append(g)
                if __name__=='__main__':print(k,i,t.get('name',''),round(dif))
    other[k]=merge(extraOK[k]+new[k]).difference(one[k])
    sup[k]=other[k].union(one[k].difference(pre[k]))
    tot[k]=one[k].union(other[k])
    excl[k]=merge([*bld[k].values(),*extra[k]]).difference(tot[k])
    amount[k]=tot[k].area
    raw[k]=sum(idx[i]['refFootprintM2'] for i in bld[k])
    if k=='N':amount[k]+=5100-bld[k]['N36'].area
    if __name__=='__main__':print('raw, retained, wing, extra net, total, land, outside',k,raw[k],round(pre[k].area),round(one[k].difference(pre[k]).area),round(other[k].area),round(amount[k]),round(land[k].area),round(pre[k].difference(land[k]).area))
msite=merge([land['M'],V,pre['M']]).area+land['A'].area+amount['R']
msite1=msite-80000
mbld=amount['M']+amount['A']+amount['R']+Vb.area
nsum=amount['N']+amount['S']+2200
nland=3117*2000/3
mold=merge([bld['M']['M80'],bld['M']['M81']]+[g for g in extra['M'] if old.covers(g.representative_point()) and 'ibis' not in tagname('M',g)]).difference(tot['M'])
if __name__=='__main__':
 print('Manchester', msite1, msite,mbld,mbld/msite1,mold.area,mbld+mold.area)
 print('Ningbo',nland,nsum,nsum/nland,'ratio',nland/msite1,nsum/mbld)
 print('North + East + West',amount['N']+2200,'Meishan',amount['S'])
 print('V',V.area,Vb.area,'A',land['A'].area,amount['A'])
 print('OX',office.area,tot['M'].intersection(office).area,pre['M'].intersection(office).area,'Sack',old.area,tot['M'].intersection(old).area)
 print('aux',msite-land['M'].area-land['A'].area-V.area)
 print('overlap', [(k, pre[k].intersection(sup[k]).area) for k in 'NSMAR'])
 print('Other N, based on addl residential homes',merge(np).area,'M add in V before supplements',nsum,mbld)
 print('N total full',sum(merge([*bld[k].values(),*geom[k]['links'],*extra[k]]).area for k in 'NS'))
 print('A closed',merge(extra['A']).area-merge(extraOK['A']).area)
