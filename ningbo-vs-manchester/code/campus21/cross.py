import json,openpyxl,collections,sys,os,re,zipfile
from pathlib import Path
p=Path('/Users/zhangqiyue/Desktop/room/outputs/01a29797-56b9-7711-aedb-661aed6d4f61')
src=json.load(open('data.json'))
x=next(p.glob('*.xlsx'))
assert zipfile.ZipFile(x).testzip() is None
h=next(p.glob("*.html")).read_text()
rows=json.JSONDecoder().raw_decode(h.split("const data=",1)[1])[0]
meta=json.JSONDecoder().raw_decode(h.split(",meta=",1)[1])[0]
assert meta==json.load(open('meta.json'))
w=openpyxl.load_workbook(x)
wc=openpyxl.load_workbook(x,data_only=True)
ws=w["逐栋清单"]
print('Freeze panes',[(a.title,a.freeze_panes) for a in w])
assert len(src)==len(rows)==ws.max_row-4==len(set(t['id'] for t in rows))==168
assert sum(1 for t in rows if t["path"])==165
assert not [(a.title,b.coordinate) for a in wc for c in a for b in c if b.data_type=='e']
norm=lambda s: '' if s==None else str(s)
lookup={s['id']:s for s in src}
linkCount=0
for j,(s,t) in enumerate(zip(src,rows),5):
    assert all(s[k]==t[k] for k in s), s['id']
    assert s['sources'] and s['use']
    if '估算' in s['method']:assert s['val']>0 and s['edges'] and "约" in ws[f'F{j}'].number_format
    for i,k in enumerate('id school zone name use val method gfa gfat note cat number kind alt official shape'.split(),1):
        a,b=ws.cell(j,i).value,s[k]
        assert norm(a)==norm(b),[j,k,a,b]
    for at,key in [(17,'sources'),(21,'edges')]:
        for z,u in enumerate(s[key]):
            assert u in ws.cell(j,at+z).value and u.startswith('https://')
            linkCount+=1
for j,(title,n,m) in enumerate(meta['pairs'],6):
    a=wc["功能对比"]
    expect=[title]+[lookup[i][k] for i in (n,m) for k in ('id','name','use','val')]
    got=[v.value for v in a[j]][:9]
    assert got==expect,[j,got,expect]
print('Passed',len(rows),linkCount, 'links',len(meta['pairs']),'pairs',collections.Counter(r['method'] for r in rows))
for s in src:
    if s['id'] in 'N13 M36 N17 M31 N36 M06 N19 M48 N61 M59 N71 M05 N15 M29 N54 M18 N62 N44'.split():
        print(s['id'],s['name'],s['use'],s['val'],s['note'],s['sources'][0],s['edges'][:1])
print('Files', [i.name for i in p.iterdir()])
