from north22 import *
from io import BytesIO
from PIL import Image
from zipfile import ZipFile,ZIP_DEFLATED
import gzip,struct,base64
html=(dest/'两校三维校园对照.html').read_text()
names={'N':'宁波大学主校区','M':'曼彻斯特大学主校区','S':'宁波大学梅山校区','R':'曼大约翰·赖兰兹图书馆','A':'曼大阿米蒂奇体育中心'}
globalIds=set()
def validate(k):
    raw=(work/f'{k}.glb').read_bytes()
    data=(work/f'{k}.gz').read_bytes()
    assert raw==gzip.decompress(data) and base64.b64encode(data).decode() in html
    magic,ver,total,jlen,tag=struct.unpack_from('<4sIIII',raw,0)
    assert (magic,ver,total,tag)==(b'glTF',2,len(raw),0x4e4f534a)
    j=json.loads(raw[20:20+jlen])
    blen,typ=struct.unpack_from('<II',raw,20+jlen);assert typ==0x004E4942 and blen==j['buffers'][0]['byteLength']
    blobs=memoryview(raw)[jlen+28:]
    assert len(blobs)==blen
    def view(i):
        vv=j['bufferViews'][i];start=vv['byteOffset'];end=start+vv['byteLength']
        assert end<=blen and start%4==0
        return blobs[start:end]
    im=Image.open(BytesIO(view(j['images'][0]['bufferView'])));im.verify()
    def fetch(i):
        c=j['accessors'][i]
        return np.frombuffer(view(c['bufferView']),dtype={5126:'<f4',5125:'<u4',5121:'u1'}[c['componentType']]).reshape((c['count'],dict(VEC2=2,VEC3=3,VEC4=4,SCALAR=1)[c['type']]))
    assigned=set()
    faces=0
    for n in j['nodes']:
        prim=j['meshes'][n['mesh']]['primitives'][0]
        attrs=prim['attributes'];v=fetch(attrs['POSITION'])
        ix=fetch(prim['indices']).ravel()
        assert len(ix)%3==0 and ix.max()<len(v) and np.isfinite(v).all()
        faces+=len(ix)//3
        assert all(len(fetch(a))==len(v) for a in attrs.values())
        id=n['extras']['code']
        if id=='terrain':
            assert 'TEXCOORD_0' in attrs
            assert np.all(np.ptp(v,axis=0)[[0,2]]==frames[k][2:])
            assert np.cross(v[ix[1]]-v[ix[0]],v[ix[2]]-v[ix[0]])[1]>0
        elif id in recs:
            assert id not in globalIds
            assert id in views[k]['buildings'] and recs[id]['name'] in n['name']
            assigned.add(id);globalIds.add(id)
            assert n['extras']['zone']==recs[id]['cls'] and n['extras']['modelFloors']==recs[id]['stories']
            assert abs(v[:,1].max()-recs[id]['high'])<4.5,(id,v[:,1].max(),recs[id]['high'])
        else: assert id in ('base','context','parks')
    assert assigned==set(views[k]['buildings'])
    print(k,len(assigned),faces,'triangles',im.size)
for k in names:validate(k)
assert len(globalIds)==181 and set(recs)-globalIds=={'N44','N62'}
assert set(recs)=={f'N{i:02}' for i in range(1,100)}|{f'M{i:02}' for i in range(1,85)}
data=[]
for k,t in names.items():
    data.append(dict(scene=t,code=k,originLonLat=locs[k][:2],boardCenterXZ=frames[k][:2],boardWidthDepthM=frames[k][2:]))
rows=[]
for i,r in sorted(recs.items(),key=lambda rr:(rr[0][0]!='N',rr[0])):
    rows.append(dict(id=i,school=r['school'],name=r['name'],area=r['zone'],type=r['kind'],uses=r['use'],category=r['cls'],subtype=r['cat'],added=r['new'],scene=r['site'] or None,modelStoreys=r['stories'] or None,modelHeightM=r['high'] if r['kind']!='场地' and r['high'] else None,heightBasis=r['origin'],refFootprintM2=r['val'],footprintBasis=r['method'],grossFloorAreaM2=r['gfa'],grossFloorAreaBasis=r['gfat'],notes=r['note'],sources=r['sources'],geometryReferences=r['edges']))
assert len(rows)==183
legend='　'.join(label+' '+color for color,label in cats.values())
doc=f"""宁波大学与曼彻斯特大学三维校园对照
宁大北区增补版　2026 年 12 月 22 日

使用方法
五个 GLB 均为独立的 glTF 2.0 米制场景，含地面贴图及顶点色。可在 Blender 等支持 GLB 的软件中分别导入。推荐使用材质预览查看分区颜色。各场景有独立原点，同时导入会重叠。若要在同一场景比较两所学校，可沿 X 轴将曼大主校区平移 2300 米，两边保留 1 倍缩放。两块主校区底板均为 2160 米见方。
正东为 +X，向上为 +Y，正北为 −Z。软件可能在导入时自动将 Y 轴向上转换为 Z 轴向上。地形按平面概括，地面为零高程，未将海拔和楼层高度混用。使用正交视角可避免透视缩短远处的楼体。
各楼名在场景节点中，分区、用途、模型层数、高度与取值依据在节点 extras 属性中。地面 terrain、底板 base、树木 parks 和周边及连接构件 context 为单独图层。屏幕上的可见中文标注和交互检索请使用同版《两校三维校园对照.html》。

北区增补
保留 N01 至 N84、M01 至 M84 编号。北侧根据所给 nbu.avif 和 IMG_0340.jpeg 及 18 处位置对应关系补绘。宁大主校区底板向北平移 180 米，沿用原米制坐标。N85 至 N94 为学生二村 1 至 10 号楼，N95 为第五餐厅，N96 为琴房，N97 为学生二村大门，N98、N99 为网球场和综合球场。
宿舍楼号参考两图并与开放地图楼号匹配。十栋宿舍暂按地上 6 层、约 19.8 米建模。第五餐厅按两层使用空间概括。对照所给新旧两图，保留医学楼群，按四座主楼与连廊表示。商业街及人才公寓作周边参照。球场按所给平面图露天表达，实际屋盖情况待核实。
183 条记录中 181 项在模型中可定位，含楼群、楼翼、门廊和室外运动场。N44 甬江研究生公寓 3 号楼及 N62 蒙民伟伉俪楼暂无可确认的独立边界，只保留资料。原清单的用途与面积口径见建筑索引文件。
地图按建筑主要用途着色，实际用途可能有交叉。未能获得实测数据的单体按公开轮廓、楼层标签、项目报道或同类建筑估算。模型高度为主体或塔楼近似高度，不计部分设备、女儿墙和装饰，立面与屋顶为概括表达。场地标线和植被位置为示意，不能作为测绘或工程资料。
{legend}

来源
本次提供的两份宁大校园总图、上版校园清单及本地包氏楼群与曼大老四方院模型的比例资料。宁大 2026 年主校区图附件需验证，未能核实最新图版。
宁波大学东区 https://medicine.nbu.edu.cn/info/1345/8387.htm
宁波大学梅山校区 https://meishan.nbu.edu.cn/info/1121/5922.htm
医学楼群 https://news.cnnb.com.cn/system/2024/03/22/030573457.shtml
医学楼群规划高度 https://news.cnnb.com.cn/system/2023/07/31/030510686.shtml
曼大校园图 https://www.manchester.ac.uk/about/maps/
曼大互动地图 https://www.manchester.ac.uk/about/maps/interactive-map/
地图数据 © OpenStreetMap contributors，ODbL https://www.openstreetmap.org/copyright
各条记录的来源链接与建模取值依据详见建筑索引.json。
"""
manifest={'version':'2026-12-22','units':'m','axes':{'X':'east','Y':'up','Z':'south'},'mapData':'© OpenStreetMap contributors · ODbL · https://www.openstreetmap.org/copyright','references':['nbu.avif','IMG_0340.jpeg'],'palette':cats,'scenes':data,'records':rows}
file=dest/'校园三维模型与建筑索引.zip'
with ZipFile(file,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
    z.writestr('模型说明.txt',doc.encode('utf-8-sig'))
    z.writestr('建筑索引.json',json.dumps(manifest,ensure_ascii=False,indent=2).encode())
    for k,t in names.items():z.write(work/f'{k}.glb',t+'.glb')
with ZipFile(file) as z:assert z.testzip()==None;print(z.namelist(),file.stat().st_size)

