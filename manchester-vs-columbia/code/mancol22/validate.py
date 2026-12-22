from pathlib import Path
import os,json,re
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as et
from pypdf import PdfReader
from PIL import Image
from notes import *
filepaths=[Path("/Users/zhangqiyue/Desktop/room/output/pdf/曼大与哥大校园平面及建筑对照.pdf"),Path("/Users/zhangqiyue/Desktop/room/outputs/manchester-columbia-20261222/曼大与哥大主要建筑对照.xlsx"),dest/'两校校园平面对照.png',dest/'两校校园平面互动图.html']
f=PdfReader(filepaths[0])
assert len(f.pages)==6
pdfbody=' '.join([p.extract_text() for p in f.pages[2:]])
assert set(re.findall(r'\b[CM][0-9]{2,3}\b',pdfbody))==set(DATA)
assert all(abs(float(p.mediabox.width)-594*mm)<.01 and abs(float(p.mediabox.height)-420*mm)<.01 for p in f.pages)
print(len(f.pages),'pages',len(DATA),'ids',sum(len(p['/Annots']) for p in f.pages),'links')
h=filepaths[3].read_text()
s=json.load(open('svgs.json'))
assert len(s)==6
arrays=h.split("const DB=")[1].split(",S=")[0]
assert json.loads(arrays)==list(DATA.values())
X=ZipFile(filepaths[1])
for x in X.namelist():
 if x.endswith('.xml'):et.fromstring(X.read(x))
rt=et.fromstring(X.read('xl/worksheets/sheet2.xml'));cells={j.get('r'):j.findtext('{*}v') for j in rt.iter() if j.tag.endswith('}c')}
for n,(id,r) in enumerate(DATA.items(),6):
 for col,key in [('B','id'),('C','school'),('E','name'),('F','use'),('I','cls'),('J','kind'),('O','cell'),('G','val'),('K','gfa')]:
    a=cells.get(col+str(n));actual=r[key]
    if actual!=None:assert str(actual)==a,(id,col,actual,a)
    else:assert not a
 g=r['site'];u=next(j for j in et.fromstring(s[g]).iter() if j.get('data-id')==id)
 assert u.get("data-zone")==r['cls']
 if r['val']:assert r['val']==rounded(GS[g][id])
 assert format(r['val'] or r['gfa'],',') in pdfbody
print("185 rows checked against workbook, PDF, interactive maps and original outlines")
with Image.open(filepaths[2]) as im:
 print('Poster',im.size);im.verify()
out=Path("/Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学/曼大与哥大校园对照_完整资料.zip")
with ZipFile(out,'w',compression=ZIP_DEFLATED) as z:
 for p in filepaths:z.write(p,p.name)
with ZipFile(out) as z:
 assert not z.testzip();print(out.name,out.stat().st_size,z.namelist())

