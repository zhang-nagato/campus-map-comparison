from label import *
p=nativepdf('tmp/pdfs/map.pdf')
b=material()
for page,views in enumerate([[('N',153,210),('M',441,210)],[('S',110,148),('R',287,148),('A',464,148)]]):
 d=startpage(p)
 for k,x,y in views:
    w,h=[s/8 for s in locs[k][2:4]]
    p.saveState();p.translate(x,y)
    d.clip(-w/2,-h/2,w,h)
    base(d,k,b[k]);mapnotes(d,k,b[k],1)
    d.unclip();grid(d,k);p.restoreState()
 p.showPage()
p.save()
