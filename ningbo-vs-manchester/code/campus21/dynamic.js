const measureCanvas=document.createElement('canvas').getContext('2d');
const callouts=new Set(['M80','M05','M08','M69','M12','M25','M18','M36','M31','M59','M64','N01','N07','N13','N61','N52','N36','N48','N19','N15','N54','N35','N64','N71','M83','M84']);
const ns='http://www.w3.org/2000/svg',faces='"Avenir Next", "PingFang SC", "Microsoft YaHei", Arial, sans-serif';
function overlap(a,b){return Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]))}
function intersects(u,v){
 const is=(a,b,c,d,e,f)=>(d-b)*(e-a)-(c-a)*(f-b);
 return is(...u,v[0],v[1])*is(...u,v[2],v[3])<0&&is(...v,u[0],u[1])*is(...v,u[2],u[3])<0;
}
function goesThrough(l,r){
 const [x0,y0,x1,y1]=r;
 return (l[0]>x0&&l[0]<x1&&l[1]>y0&&l[1]<y1)||intersects(l,[x0,y0,x1,y0])||intersects(l,[x1,y0,x1,y1])||intersects(l,[x1,y1,x0,y1])||intersects(l,[x0,y1,x0,y0])
}
function reflow(p){
 const svg=p.svg,rect=svg.getBoundingClientRect(),w=rect.width,h=rect.height;
 const use=zoom>1.015||w<(p.aux?320:548)||!!focusCat;
 svg.classList.toggle('adaptive',use);
 let layer=svg.querySelector('.liveNames');
 if(!use||!show){layer?.remove();return}
 if(!layer){layer=document.createElementNS(ns,'g');layer.setAttribute('class','liveNames');svg.appendChild(layer)}
 const vb=svg.viewBox.baseVal,ratio=w/vb.width;
 layer.setAttribute('transform','translate('+vb.x+' '+vb.y+') scale('+1/ratio+')');
 const px=x=>(x-vb.x)*ratio,py=y=>(y-vb.y)*ratio;
 const near=list.filter(r=>r.site===p.k&&(!focusCat||r.cls===focusCat)).map(r=>{
   const x=px(r.anchor[0]),y=py(r.anchor[1]),id=r.id;
   const box=[px(r.bounds[0]),py(r.bounds[1]),px(r.bounds[2]),py(r.bounds[3])];
   const value=id===selected?8:callouts.has(id)?4:r.short?2:1;
   return {r,id,x,y,box,value}
 }).filter(a=>a.x>3&&a.x<w-3&&a.y>3&&a.y<h-3).sort((a,b)=>b.value-a.value||(b.r.val||0)-(a.r.val||0));
 const fixed=[],lines=[],pins=[],captions=[];
 const core=near.map(a=>[a.x-4,a.y-4,a.x+4,a.y+4]);
 for(const f of near){
   if(!focusCat&&zoom<1.8&&!f.r.short&&f.id!==selected)continue;
   if(!focusCat&&zoom<2.5&&f.r.kind==='楼翼'&&f.id!==selected&&!f.r.short)continue;
   let txt=f.r.short||f.r.name.split('（')[0];
   if(f.r.kind==='楼翼'&&(zoom>=2.5||f.id===selected))txt=f.r.number+' 号楼';
   if(txt.length>34)txt=txt.replace('Alliance Manchester Business School','AMBS').replace('NIHR / Wellcome Trust ','').replace('Manchester Conference Centre and Pendulum Hotel','Manchester Conference Centre');
   const {x,y}=f;
   const size=(w<415?10.6:w<550?11.8:12.6)+(f.value>=4?1.15:0),heavy=f.value>=4?700:550;
   measureCanvas.font=heavy+' '+size+'px '+faces;
   const tw=Math.min(measureCanvas.measureText(txt).width,w*.78),bw=tw+10,bh=size+7;
   const side=x<w*.5?-1:1;
   let best=Infinity,choice;
   for(const gap of [10,21,36,54,78]){
     for(const [dx,dy] of [[side,0],[-side,0],[0,-1],[0,1],[side,-1],[side,1],[-side,-1],[-side,1]]){
        let cx=x+dx*(gap+bw/2),cy=y+dy*(gap+bh/2);
        cx=bound(cx,6+bw/2,w-bw/2-6);cy=bound(cy,6+bh/2,h-bh/2-6);
        const bx=cx-bw/2,by=cy-bh/2,right=cx+bw/2,bottom=cy+bh/2;
        const r=[bx-2,by-2,right+2,bottom+2];
        if(fixed.some(a=>overlap(a,r))||lines.some(l=>goesThrough(l,r)))continue;
        if(core.some(a=>overlap(a,r)))continue;
        const line=[x,y,bound(x,bx,right),bound(y,by,bottom)];
        if(fixed.some(a=>goesThrough(line,a))||lines.some(l=>intersects(l,line)))continue;
        const dist=Math.hypot(x-line[2],y-line[3]);
        let cost=dist+4*(dx!==side)+3*Math.abs(dy);
        if(cost>=best)continue;
        for(const a of near){cost+=overlap(r,a.box)/(bw*bh)*(a.id===f.id?27:58);if(cost>=best)break}
        if(cost<best){best=cost;choice={cx,cy,bx,by,r,line}}
     }
     if(best<gap+8)break;
   }
   if(!choice)continue;
   const {cx,cy,bx,by,r,line}=choice;fixed.push(r);lines.push(line);
   const stroke='M'+x+' '+y+'L'+line[2]+' '+line[3];
   const ink=f.id===selected?'#006e63':'#18384b';
   pins.push('<path d="'+stroke+'" stroke="white" stroke-width="2.3"/><path d="'+stroke+'" stroke="#36525e" stroke-width=".95"/><circle cx="'+x+'" cy="'+y+'" r="2.15" fill="#173748" stroke="white" stroke-width=".9"/>');
   captions.push('<g class="mapname auto" data-ref="'+f.id+'"><rect x="'+bx+'" y="'+by+'" width="'+bw+'" height="'+bh+'" rx="3" fill="white" opacity=".95" '+(f.id===selected?'stroke="#007e73"':'')+'/><text x="'+cx+'" y="'+(cy+size*.34)+'" text-anchor="middle" font-size="'+size+'" fill="'+ink+'" font-weight="'+heavy+'" textLength="'+tw+'" lengthAdjust="spacingAndGlyphs">'+esc(txt)+'</text></g>');
 }
 layer.innerHTML=pins.join('')+captions.join('')
}
let timer=0;
function requestRefresh(){if(timer)return;timer=requestAnimationFrame(()=>{timer=0;live().forEach(reflow)})}
