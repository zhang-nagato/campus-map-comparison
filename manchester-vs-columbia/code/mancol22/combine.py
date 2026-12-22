import os,json
from pathlib import Path
d=Path('map.html').read_text()
for key,name in zip(['DATA','SVG','CATS','URLS'],['rows','svgs','cats','sources']):
    d=d.replace('__'+key+'__',json.dumps(json.load(open(name+'.json')),ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
(Path(os.environ['dest'])/'两校校园平面互动图.html').write_text(d)

