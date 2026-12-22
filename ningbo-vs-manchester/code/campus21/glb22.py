from mesh22 import *
def common(k,b):
    m=Chunk('context')
    for g,H,t in context(k,b):
        if t=='bld':
            g=g.simplify(1.8)
            C='#DFE3E6' if H<19 else '#D6DBDE'
            m.block(g,0,H,C,cap='#E1E5E6')
        else:
            c='#F2BD6B' if t in ('dorm','links2') else '#8CACDF' if t=='links3' else '#E7D4B4'
            m.block(g,.08 if not t.startswith('links') else 4.3,H,c,int(max(1,H/3.3)) if not t.startswith('links') else 3,'dorm' if t=='dorm' else 'block',details=False)
    if k=='N':
        # Courtyard links modelled separately from the principal wings.
        c=col('教学')
        for j,g in enumerate(b['feats']['links']):
            main=g.difference(unary_union([nb[f'N{i:02}'] for i in range(1+j*6,7+j*6)]))
            if j==0:main=main.difference(sh.box(-9,-98,27,55))
            m.block(main,3.9,16,c,3,'glass',white(c,.32))
        for z in (-79,20):
            for x in (-7,23):
                m.box(x,z,3.5,6.4,0,27,c,0,5,'glass')
            m.box(8,z,35.1,6.4,21.9,26.7,'#719BBF',0,1,'glass')
            m.roof(8,z,35.1,6.4,26.7,31.1,0,'#7BA8D6')
        m.box(8,-30,6.6,97,6.8,7.5,'#DFE4E7')
        for z in (-61,-38,-15,4):m.box(8,z,1.5,2.2,0,7.0,'#DEE0DD')
        for x in (-685,-654):m.box(x,-864,2.4,2.4,0,5.6,'#8B949A')
        m.box(-670,-864,33.5,5.8,5.35,6.1,'#CCB088')
        for x in (-710,-672):m.box(x,-418,3.1,3.5,0,6.6,'#CBBCA4')
        m.box(-691,-418,42,5,6.2,7.1,'#C1BBB0')
    return m
def vegetation(k):
    m=Chunk('parks')
    for x,z,r,j in json.load(open(work/f'{k}.trees')):
        color=['#6CA272','#7AAF7F','#82B382','#6B9764','#92B781'][j]
        y=r*1.05;z0=.05
        e=2*pi/5
        ring=[(x+r*cos(j*.2+u*e),y,z+r*sin(j*.2+u*e)) for u in range(5)]
        low=(x,.01,z);hi=(x,y+r*(1.65 if j==1 else 1.15),z)
        for n in range(5):
            a=ring[n];b=ring[(n+1)%5]
            m.face([a,b,hi],xl(color,.985+.13*sin(n*e+j*.2)))
            m.face([a,b,low],xl(color,.78+.12*sin(n*e+j*.2)),False)
    return m
def pads(k):
    x,y,w,h=frames[k];a=x-w/2;b=y-h/2
    m=Chunk('terrain')
    m.face([(a,0,b),(a+w,0,b),(a+w,0,b+h),(a,0,b+h)],'#FFFFFF')
    s=Chunk('base')
    s.block(sh.box(a,b,a+w,b+h),-9,-.18,'#B8C5CD',cap='#CFDADC')
    return m,s
def export(k,b):
    binary=bytearray()
    gm={'asset':{'version':'2.0','generator':'Campus model / 2026.12.22','copyright':'Map data © OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright ; The University of Manchester · Ningbo University'},
        'extensionsUsed':['KHR_materials_unlit'],'buffers':[],'bufferViews':[],'accessors':[],'meshes':[],'nodes':[],'scenes':[{'nodes':[]}],'scene':0,
        'materials':[{'name':name,'extensions':{'KHR_materials_unlit':{}},'doubleSided':True,'pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':1,**({'baseColorTexture':{'index':0}} if not i else {})}} for i,name in enumerate(('campus fabric','functional colours'))],
        'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'textures':[{'sampler':0,'source':0}]}
    def addview(data,target=None):
        while len(binary)%4:binary.append(0)
        i=len(gm['bufferViews']);gm['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':len(data),**({'target':target} if target else {})});binary.extend(data)
        return i
    def attr(arr,t,vec,target=34962,mm=False,normalized=False):
        i=len(gm['accessors']);q={'bufferView':addview(arr.tobytes(),target),'componentType':t,'count':len(arr),'type':vec}
        if mm:q.update(min=arr.min(axis=0).tolist(),max=arr.max(axis=0).tolist())
        if normalized:q['normalized']=True
        gm['accessors'].append(q)
        return i
    gm['images']=[{'bufferView':addview((work/f'{k}.png').read_bytes()),'mimeType':'image/png'}]
    def add(m):
        if not m.pr:return
        data=np.array(m.pr,dtype='<f4');assert np.isfinite(data).all()
        info={'POSITION':attr(data,5126,'VEC3',mm=True)}
        if m.name=='terrain':info['TEXCOORD_0']=attr(np.array([(0,0),(1,0),(1,1),(0,1)],dtype='<f4'),5126,'VEC2')
        else:info['COLOR_0']=attr(np.array(m.cl,dtype='u1'),5121,'VEC4',normalized=True)
        prim={'attributes':info,'indices':attr(np.asarray(m.ix,dtype='<u4'),5125,'SCALAR',34963),'material':int(m.name!='terrain')}
        meshIndex=len(gm['meshes'])
        r=recs.get(m.name)
        name=m.name+' '+r['name'] if r else m.name
        gm['meshes'].append({'name':name,'primitives':[prim]})
        extra={'code':m.name}
        if r:extra.update({'zone':r['cls'],'function':r['use'],'modelFloors':r['stories'],'modelHeightM':r['high'],'basis':r['origin']})
        gm['nodes'].append({'name':name,'mesh':meshIndex,'extras':extra})
        gm['scenes'][0]['nodes'].append(meshIndex)
    for m in pads(k):add(m)
    add(common(k,b));add(vegetation(k))
    for i,g in b['buildings'].items():add(one(k,i,g))
    while len(binary)%4:binary.append(0)
    gm['buffers']=[{'byteLength':len(binary)}]
    j=json.dumps(gm,separators=(',',':'),ensure_ascii=False).encode()
    while len(j)%4:j+=b' '
    glb=struct.pack('<4sIIII',b'glTF',2,len(j)+len(binary)+28,len(j),0x4E4F534A)+j+struct.pack('<II',len(binary),0x004E4942)+binary
    (work/f'{k}.glb').write_bytes(glb)
    compressed=gzip.compress(glb,compresslevel=4,mtime=0)
    (work/f'{k}.gz').write_bytes(compressed)
    print(k,len(gm['nodes']),len(glb),len(compressed),flush=True)
if __name__=='__main__':
    for k in (sys.argv[1:] or list(views)):export(k,views[k])

