'use strict';
const $=id=>document.getElementById(id), qs=s=>Array.from(document.querySelectorAll(s)),T=THREE,clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),rad=Math.PI/180,html=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const byid=Object.fromEntries(collection.map(r=>[r.id,r])),sounds={N:'宁波大学主校区',M:'曼彻斯特大学主校区',S:'宁波大学梅山校区',R:'约翰·赖兰兹图书馆',A:'阿米蒂奇体育中心'};
const cache={},packed={},names='NMSRA',variants={
 all:{y:12,a:48,w:2120,h:1630,k:'NM',c:[[0,-182],[-79,0]],n:['主校区','牛津路及萨克维尔街'],d:['风华路以北是北区教学、医学与住宿组团','教学与科研设施沿牛津路向南延伸']},
 north:{y:16,a:46,w:868,h:705,k:'NM',c:[[-585,-777],[-185,-598]],n:['北区 · 毓秀路两侧','原北校区及工程教学区'],d:['从学生二村向南，经毓秀路到公共教学区和医学楼群','从萨克维尔街向南，经曼昆尼路到工程教学区']},
 village:{y:11,a:44,w:430,h:311,k:'NM',c:[[-586,-1052],[12,716]],n:['学生二村与第五餐厅','Whitworth Park 宿舍'],d:['西侧 1–6 号楼，东侧 7–10 号楼，入口面向毓秀路','宿舍楼围合公共空间，东侧与牛津路相接']},
 heritage:{y:21,a:39,w:294,h:206,k:'NM',c:[[9,-39],[-178,257]],n:['包玉刚教学楼群','老四方院'],d:['南北门楼与步桥连接六栋教学楼','四方院东侧为惠特沃思大楼和礼堂']},
 sat:{y:13,a:53,w:1080,h:857,k:'SR',c:[[0,0],[0,0]],n:['梅山校区','丁斯盖特'],d:['共享教学、图书馆与海洋学科实验区','约翰·赖兰兹图书馆位于曼大主馆西北约 2 公里']}
};
let yaw=12,alt=48,zoom=1,base=1,ppm=1,current='all',filter='',show=true,single=-1,chosen='',flat=false,token=0,frame=0,loaded=false,webgl=true;
if(innerWidth<630)$('q').placeholder='找楼名、用途或编号';
const V3=T.Vector3,vec=new V3(),faces='"Avenir Next","PingFang SC","Microsoft YaHei",Arial,sans-serif';
function dom(i,t){return $(t+i)}
function panel(i){
 const el=dom(i,'canvas'),labels=dom(i,'labels'),wrap=dom(i,'map');
 let renderer=null;
 try{renderer=new T.WebGLRenderer({canvas:el,antialias:true,alpha:true,powerPreference:'high-performance',preserveDrawingBuffer:true});renderer.outputColorSpace=T.SRGBColorSpace;renderer.setClearColor(0x000000,0)}
 catch(e){webgl=false;console.warn('Using low-detail geometry mode');}
 return {i,el,labels,wrap,ctx:labels.getContext('2d'),renderer,cam:new T.OrthographicCamera(-1,1,1,-1,1,13000),x:0,z:0,k:'',labelsAt:[],pointers:new Map(),pick:new T.Raycaster(),h:1,w:1};
}
const panes=[panel(0),panel(1)];
if(!webgl){document.querySelector('.help').textContent='设备未启用 WebGL，当前显示简化模型，仍可旋转和缩放。';for(let p of panes){p.el.hidden=true;const c=document.createElement('canvas');p.wrap.prepend(c);p.fallback=c.getContext('2d')} }
async function unpack(k){
 if(packed[k])return packed[k];
 packed[k]=(async()=>{
   const b=atob(modelData[k]),arr=new Uint8Array(b.length);
   for(let i=0;i<b.length;i++)arr[i]=b.charCodeAt(i);
   return new Response(new Blob([arr]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 })();
 return packed[k]
}
async function model(k){
 if(cache[k])return cache[k];
 cache[k]=(async()=>{
  const bin=await unpack(k),dv=new DataView(bin);
  const size=dv.getUint32(12,true),file=JSON.parse(new TextDecoder().decode(new Uint8Array(bin,20,size))),offset=size+28;
  const read=i=>{const a=file.accessors[i],v=file.bufferViews[a.bufferView],n=({VEC2:2,VEC3:3,VEC4:4,SCALAR:1})[a.type],type=({5126:Float32Array,5125:Uint32Array,5121:Uint8Array})[a.componentType];return new T.BufferAttribute(new type(bin,offset+v.byteOffset,a.count*n),n,!!a.normalized)};
  const source=file.bufferViews[file.images[0].bufferView],url=URL.createObjectURL(new Blob([new Uint8Array(bin,offset+source.byteOffset,source.byteLength)],{type:'image/png'})),im=new Image(); im.src=url;await im.decode();URL.revokeObjectURL(url);
  const tex=new T.Texture(im);tex.flipY=false;tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;tex.needsUpdate=true;
  const scene=new T.Scene(),targets=[],meshes={},items=[];
  for(const n of file.nodes){
   const raw=file.meshes[n.mesh].primitives[0],geometry=new T.BufferGeometry();
   geometry.setAttribute('position',read(raw.attributes.POSITION));geometry.setIndex(read(raw.indices));
   if(raw.material===0)geometry.setAttribute('uv',read(raw.attributes.TEXCOORD_0));else geometry.setAttribute('color',read(raw.attributes.COLOR_0));
   const mat=new T.MeshBasicMaterial(raw.material===0?{map:tex,side:T.DoubleSide}:{vertexColors:true,side:T.DoubleSide});
   const mesh=new T.Mesh(geometry,mat);mesh.name=n.extras.code;mesh.userData.mat=mat;mesh.frustumCulled=true;scene.add(mesh);meshes[mesh.name]=mesh;
   if(byid[mesh.name]){targets.push(mesh);items.push(byid[mesh.name])}
  }
  scene.updateMatrixWorld(true);return {scene,im,targets,meshes,items,k}
 })();return cache[k]
}
function request(){if(!frame)frame=requestAnimationFrame(draw)}
const faded=new T.MeshBasicMaterial({color:'#d6dcde',side:T.DoubleSide});
function draw(){
 frame=0;if(!loaded)return;
 const visible=panes.filter(p=>!dom(p.i,'panel').hidden);
 const v=variants[current];const dpr=Math.min(2.25,window.devicePixelRatio||1);
 for(const p of visible){
  const w=p.wrap.clientWidth,h=p.wrap.clientHeight;
  if(p.w!==w||p.h!==h||p.dpr!==dpr){
   p.w=w;p.h=h;p.dpr=dpr;
   if(webgl){p.renderer.setPixelRatio(dpr);p.renderer.setSize(w,h,false)}
   else{p.fallback.canvas.width=w*dpr;p.fallback.canvas.height=h*dpr}
   p.labels.width=Math.round(w*dpr);p.labels.height=Math.round(h*dpr);p.ctx.setTransform(dpr,0,0,dpr,0,0)
  }
 }
 const viewHeight=flat?({all:2178,north:953,village:346,heritage:282,sat:965}[current]):v.h;const viewWidth=flat&&current==='all'?2178:v.w;base=Math.min(...visible.map(p=>Math.min(p.w/viewWidth,p.h/viewHeight)));ppm=zoom*base;
 for(const p of visible)render(p);
 $('angles').textContent=(flat?'垂直俯视':'俯角 '+Math.round(alt)+'°')+'　方位 '+((Math.round(yaw)%360+360)%360)+'°';
 $('zd').textContent=Math.round(zoom*100)+'%';$('plus').disabled=zoom>=12;$('minus').disabled=zoom<=.6;
 $('plan').textContent=flat?'返回鸟瞰':'垂直俯视';
}
const C=(a)=>Math.cos(a*rad),S=a=>Math.sin(a*rad);
function point(p,x,z,y=0){
 const a=x-p.x,b=z-p.z;
 return [p.w/2+(a*C(yaw)-b*S(yaw))*ppm,p.h/2+((a*S(yaw)+b*C(yaw))*S(alt)-y*C(alt))*ppm]
}
function anchor(p,r){
 const [x,z]=r.id==='N61'?[-550,-491]:r.id==='M80'?[-211.3,-916.8]:r.anchor;
 return point(p,x,z,r.high)
}
function render(p){
 const h=p.h/ppm,w=p.w/ppm,cam=p.cam;
 cam.left=-w/2;cam.right=w/2;cam.top=h/2;cam.bottom=-h/2;
 cam.position.set(p.x+5500*S(yaw)*C(alt),5500*S(alt),p.z+5500*C(yaw)*C(alt));cam.up.set(0,1,0);
 cam.lookAt(p.x,0,p.z);cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
 for(const o of p.data.targets){
   const r=byid[o.name];o.material=filter&&r.cls!==filter&&r.id!==chosen?faded:o.userData.mat;
   o.userData.mat.color.setScalar(r.id===chosen?1.35:1)
 }
 if(webgl)p.renderer.render(p.data.scene,cam);else software(p);
 const n=[1000,500,250,200,100,50,25,20,10,5,2,1].find(t=>t*ppm<Math.min(109,p.w*.25))||1;
 dom(p.i,'length').textContent=n+' m';dom(p.i,'rule').style.width=ppm*n+'px';
 dom(p.i,'compass').style.transform='rotate('+(Math.atan2(S(yaw),C(yaw)*S(alt))/rad)+'deg)';
 dom(p.i,'range').textContent='横向 '+Math.round(w).toLocaleString()+' 米';
 marks(p)
}
function software(p){
 const c=p.fallback,d=p.dpr;c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,p.w,p.h);
 const [ox,oz,w,h]=regions[p.k],s=point(p,ox-w/2,oz-h/2);
 c.save();c.transform(C(yaw)*ppm,S(yaw)*S(alt)*ppm,-S(yaw)*ppm,C(yaw)*S(alt)*ppm,...s);c.drawImage(p.data.im,0,0,w,h);c.restore();
 const records=p.data.items.slice().sort((a,b)=>point(p,...a.anchor)[1]-point(p,...b.anchor)[1]);
 for(const r of records){
   const fg=filter&&r.cls!==filter?'#D6DCDF':palette[r.cls][0];
   for(const group of r.simple){
     const co=group.map(l=>l.map(v=>point(p,...v,flat?0:r.high)));
     let rise=flat?0:r.high*C(alt)*ppm;
     c.fillStyle=fg;
     for(const q of co){
       c.beginPath();for(let i=0;i<q.length;i++){let a=q[i],b=q[(i+1)%q.length];c.moveTo(...a);c.lineTo(...b);c.lineTo(b[0],b[1]+rise);c.lineTo(a[0],a[1]+rise);c.closePath()}c.fill();c.fillStyle='#152F4048';c.fill('evenodd');c.fillStyle=fg
     }
     c.beginPath();for(const q of co){c.moveTo(...q[0]);q.slice(1).forEach(t=>c.lineTo(...t));c.closePath()}c.fill('evenodd');c.lineWidth=.65;c.strokeStyle='white';c.stroke()
   }
 }
}
function overlaps(r,q){return !(r[2]<q[0]||r[0]>q[2]||r[3]<q[1]||r[1]>q[3])}
function crosses(a,b){const side=(x,z,u,v,a,b)=>(v-z)*(a-x)-(u-x)*(b-z);return side(...a,b[0],b[1])*side(...a,b[2],b[3])<0&&side(...b,a[0],a[1])*side(...b,a[2],a[3])<0}
function through(l,r){const [a,b,c,d]=r;return crosses(l,[a,b,c,b])||crosses(l,[a,d,c,d])||crosses(l,[a,b,a,d])||crosses(l,[c,b,c,d])}
const primary={
 N:'N95 N01 N61 N13 N07 N36 N54 N52 N15 N48 N19 N35 N17 N45 N40 N22 N30 N54 N43 N14 N53 N59 N60 N25 N38 N37 N26 N56 N57 N20 N96 N49 N94 N42',
 M:'M80 M08 M36 M59 M25 M12 M69 M05 M31 M64 M18 M48 M06 M27 M62 M74 M29 M82 M35 M43 M78 M81 M47 M01 M03 M39 M41 M72 M76 M57 M54 M23 M09',
 S:'N64 N71 N63 N70 N76 N77 N82 N69 N78 N74 N68 N66 N79 N75 N80 N83',R:'M83',A:'M84'};
const revN='N95 N61 N53 N54 N55 N56 N57 N58 N59 N60 N96 N98 N99 N97 N86 N90 N92 N94 N88 N91 N93 N89 N87 N85';
const alias={N01:'包玉刚教学楼群',N07:'包玉书科学楼群',N61:'雅戈尔医学楼群',N60:'忻元甫楼',N53:'怀真楼',N54:'静虚楼',N55:'涵美楼',N56:'慎思楼',N57:'笃行楼',N58:'邵逸夫楼',N59:'杨咏曼楼',N48:'潘天寿艺术楼',N52:'科技创新中心',N95:'第五餐厅',M12:'Alliance Business School',M69:'National Graphene Institute',M25:'Manchester Museum',M83:'John Rylands Library',M77:'AMBS Executive Centre',M75:'Clinical Research Facility',M02:'Manchester Conference Centre',M23:'Martin Harris Centre',N64:'刘浩清孔爱菊图书馆'};
function marks(p){
 const ctx=p.ctx,w=p.w,h=p.h;ctx.clearRect(0,0,w,h);p.labelsAt=[];
 const pri=(p.k==='N'&&['north','village'].includes(current)?revN:primary[p.k]).split(' ');
 const candidates=p.data.items.map(r=>{
    const [x,y]=anchor(p,r),pos=pri.indexOf(r.id);
    return {r,x,y,pos,rank:r.id===chosen?2000:pos>=0?900-pos:r.new?400:Math.min(300,(r.val||0)/30)}
 }).filter(a=>a.x>4&&a.y>4&&a.x<w-4&&a.y<h-4&&(!filter||filter===a.r.cls||chosen===a.r.id)).sort((a,b)=>b.rank-a.rank);
 const fixed=[[w-63,0,w,64],[0,h-47,177,h]],dots=candidates.map(a=>[a.x-3,a.y-3,a.x+3,a.y+3]);
 const gaps=[],runs=[],texts=[];let max=clamp(Math.round(w*h/(p.k==='M'?23200:18800)),9,29);
 if(current==='north'&&p.k==='N')max=29;
 if(ppm>1)max=36;
 if(current==='village')max=19;
 for(const a of candidates){
   const r=a.r,id=r.id,x=a.x,y=a.y,hit=chosen===id;
   if(!hit&&(!show||texts.length>=max))continue;
   const dorm=id>='N85'&&id<='N94',village=p.k==='N'&&['north','village'].includes(current);
   if(!hit&&dorm&&village&&current==='north'&&ppm<.62){const name=String(Number(id.slice(1))-84);const box=[x-6,y-6,x+6,y+6];if(!fixed.some(o=>overlaps(o,box))) {fixed.push(box);const tag={r,box,name,pt:[x,y,x,y],u:x,v:y,bw:name.length>1?15:12,bh:12,hit:false,bold:680,sz:9.8};texts.push(tag);p.labelsAt.push(tag)}continue}
   if(!hit&&!filter&&a.pos<0&&ppm<.63)continue;
   if(!hit&&dorm&&ppm<.63&&!filter&&!village)continue;
   if(!hit&&id[0]==='N'&&parseInt(id.slice(1))<=12&&ppm<1.16&&!['N01','N07'].includes(id))continue;
   let name=(alias[id]||placeLabels[id]||r.name.split('（')[0]).replaceAll('（项目）','');
   if(dorm)name=(village&&current==='north'?'':(ppm<.62?'学生二村 ':''))+parseInt(id.slice(1)-84)+' 号楼';
   if(r.kind==='楼翼'&&(ppm>=1.16||hit))name=r.number+' 号楼';
   if(id==='N95'&&ppm<.59&&current==='all')name='学生二村 · 第五餐厅';
   if(current==='village'&&dorm)name=(w<480?'':'学生二村 ')+(Number(id.slice(1))-84)+' 号楼';if(current==='north'&&dorm&&w<500)name=String(Number(id.slice(1))-84);
   if(id==='N61'&&ppm>.76)name='雅戈尔医学楼群';if(w<485&&id==='N95'&&current==='north')name='第五餐厅';
   if(hit)name=r.name.split('（')[0];
   const sz=(w<460?10.6:w<640?11.5:12.4)+(hit?1:a.pos>=0&&a.pos<7?.65:0),bold=hit||a.pos>=0&&a.pos<10?660:550;
   ctx.font=bold+' '+sz+'px '+faces;
   const tw=Math.min(ctx.measureText(name).width,w*.55),bw=tw+14,bh=sz+9;
   let best=1e5,choice;
   const s=x<w/2?-1:1;
   for(const g of [10,21,37,53,76,106]){
    const gap=g*(w<450?.78:1);
    for(const [dx,dy] of [[s,0],[0,-1],[-s,0],[s,-1],[-s,-1],[0,1],[s,1],[-s,1]]){
      const u=clamp(x+dx*(bw/2+gap),bw/2+5,w-bw/2-5),v=clamp(y+dy*(bh/2+gap),bh/2+5,h-bh/2-5),l=u-bw/2,t=v-bh/2;
      const box=[l-2,t-2,l+bw+2,t+bh+2],pt=[x,y,clamp(x,l,l+bw),clamp(y,t,t+bh)];
      const d=Math.hypot(x-pt[2],y-pt[3]);
      if(d<6||fixed.some(o=>overlaps(o,box)||through(pt,o))||runs.some(o=>crosses(o,pt)||through(o,box)))continue;
      if(!hit&&dots.some(o=>overlaps(o,box)))continue;
      let cost=d+6*(dx!==s)+3*(dy===1)+1.6*(dy===-1);
      if(!hit)for(const b of candidates){
       const di=Math.hypot(Math.max(0,Math.abs(b.x-u)-bw/2),Math.max(0,Math.abs(b.y-v)-bh/2));
       const radius=clamp(Math.sqrt(b.r.val||250)*ppm*.4,5,26);
       cost+=Math.max(0,radius-di)*1.7;
      }
      if(cost<best){choice={r,box,u,v,bw,bh,pt,hit,name,bold,sz};best=cost}
    }
    if(best<gap+9)break;
   }
   if(!choice)continue;
   runs.push(choice.pt);fixed.push(choice.box);texts.push(choice);p.labelsAt.push(choice)
 }
 ctx.lineCap='round';
 for(const t of texts){
    const [x,y,a,b]=t.pt;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(a,b);ctx.strokeStyle='#ffffffe6';ctx.lineWidth=2.65;ctx.stroke();ctx.strokeStyle='#385064df';ctx.lineWidth=1;ctx.stroke();
    ctx.beginPath();ctx.arc(x,y,t.hit?4:2.65,0,Math.PI*2);ctx.fillStyle=t.hit?'#102b3b':palette[t.r.cls][0];ctx.fill();ctx.strokeStyle='#fff';ctx.lineWidth=1.2;ctx.stroke()
 }
 for(const t of texts){
    const {u,v,bw,bh,hit}=t;ctx.fillStyle=hit?'#133C49':'#fffffff2';ctx.beginPath();ctx.roundRect(u-bw/2,v-bh/2,bw,bh,4);ctx.shadowColor='#05364820';ctx.shadowBlur=4;ctx.shadowOffsetY=1;ctx.fill();ctx.shadowBlur=0;ctx.shadowOffsetY=0;
    ctx.strokeStyle=hit?'#ffffff':'#b6c8cebb';ctx.lineWidth=.65;ctx.stroke();
    ctx.fillStyle=hit?'#ffffff':'#193649';ctx.font=t.bold+' '+t.sz+'px '+faces;ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(t.name,u,v+.7,bh<15?bw-1:bw-11)
 }
 if(show&&!filter&&ppm>.26)roads(p,fixed,runs);
 if(chosen&&byid[chosen]?.site===p.k){
   const [x,y]=anchor(p,byid[chosen]);ctx.lineWidth=2;ctx.strokeStyle='#16343f';ctx.beginPath();ctx.arc(x,y,7.4,0,2*Math.PI);ctx.stroke();ctx.strokeStyle='white';ctx.lineWidth=1;ctx.beginPath();ctx.arc(x,y,5.6,0,2*Math.PI);ctx.stroke()
 }
}
function roads(p,occupied,runs){
 const c=p.ctx;const data=p.k==='N'?[
  ['毓 秀 路',-740,-881,100,-7],['思 源 路',-829,-941,0,100],['思 源 路',-827,-648,0,100],['中 官 西 路',-678,-1130,100,-65],['风 华 路',-520,-346,100,2.4],
  ['甬　江',-610,383,100,45],['宁大商业街',-421,-994,0,100],['宁大商业街',-423,-1110,0,100],['人才公寓',-382,-684,0,0],['毓 秀 路',-559,-893,100,1],['风 华 路',-142,-339,100,2],
  ['北校区北门',-670,-856,0,0],['北校区南门',-690,-412,0,0]
 ]:p.k==='M'?[
  ['Oxford Road',-319,-141,52,100],['Sackville Street',-260,-840,38,100],['Mancunian Way',-377,-410,100,-28],['Oxford Road',-135,217,51,100],['Oxford Road',162,701,48,100],
 ]:[];
 const seen=new Set;
 for(const [name,x,z,u,v] of data){
   if(seen.has(name)||((name.includes('公寓')||name.includes('门')||name.includes('商业'))&&ppm<.7))continue;
   const [a,b]=point(p,x,z),[d,e]=point(p,x+u,z+v);
   let rot=Math.atan2(e-b,d-a);
   if(rot>Math.PI/2)rot-=Math.PI;if(rot< -Math.PI/2)rot+=Math.PI;
   if(rot< -1.5)rot+=Math.PI;
   const size=clamp(10.4+ppm*1.55,10.6,14);c.font='560 '+size+'px '+faces;
   const l=c.measureText(name).width*.5+4,lx=Math.abs(l*Math.cos(rot))+6,ly=Math.abs(l*Math.sin(rot))+6,rect=[a-lx,b-ly,a+lx,b+ly];
   if(a<lx+6||a>p.w-lx-6||b<ly+6||b>p.h-ly-6||occupied.some(o=>overlaps(o,rect))||runs.some(o=>through(o,rect)))continue;
   c.save();c.translate(a,b);c.rotate(rot);c.textAlign='center';c.textBaseline='middle';c.lineWidth=3.6;c.strokeStyle='#ffffffed';c.strokeText(name,0,0);c.fillStyle=name.includes('江')?'#417f95':'#536c77';c.fillText(name,0,0);c.restore();seen.add(name);occupied.push(rect)
 }
}
function limit(p){
 const [u,v,w,h]=regions[p.k];p.x=clamp(p.x,u-w*.51,u+w*.51);p.z=clamp(p.z,v-h*.51,v+h*.51)
}
function pan(p,dx,dy){
 const da=dx/ppm,db=dy/(ppm*Math.max(.3,S(alt)));p.x-=da*C(yaw)+db*S(yaw);p.z-=db*C(yaw)-da*S(yaw);limit(p)
}
function magnify(z,p=null,x=0,y=0){
 const old=zoom;zoom=clamp(z,.6,12);
 if(p){const k=1-old/zoom;pan(p,-(x-p.w/2)*k,-(y-p.h/2)*k)}
 request()
}
function turn(dh,dv){
 yaw=(yaw+dh+360)%360;alt=clamp(alt+dv,15,89.95);flat=false;request()
}
function clearInfo(){chosen='';$('info').hidden=true;$('tip').hidden=true;request()}
function chooseFilter(c){
 filter=c;qs('#legend button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.c===filter)));request()
}
function layout(){
 $('panels').classList.toggle('single',single!==-1);
 for(const p of panes){
  dom(p.i,'panel').hidden=single!==-1&&single!==p.i;
  dom(p.i,'solo').textContent=single===p.i?'恢复双图':'单独查看'
 }
 request()
}
async function setPreset(v,keepPanel=false){
 const i=++token;current=v;
 const def=variants[v],sat=v==='sat';def.k=sat?'S'+$('remote').value:def.k;
 if(sat){def.n[1]=$('remote').value==='A'?'法洛菲尔德':'丁斯盖特';def.d[1]=$('remote').value==='A'?'阿米蒂奇体育中心及周围公寓和运动场':'约翰·赖兰兹图书馆位于曼大主馆西北约 2 公里'}
 if(!keepPanel)single=-1;
 layout();$('remote').hidden=!sat;qs('[data-p]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.p===v));clearInfo();chooseFilter('');$('q').value='';$('results').hidden=true;
 loaded=false;$('wait').hidden=false;
 const data=await Promise.all(def.k.split('').map(model));if(i!==token)return;
 flat=false;zoom=1;yaw=def.y;alt=def.a;show=true;$('text').setAttribute('aria-pressed',true);
 for(const p of panes){
   p.k=def.k[p.i];p.data=data[p.i];[p.x,p.z]=def.c[p.i];dom(p.i,'place').textContent=def.n[p.i];dom(p.i,'caption').textContent=def.d[p.i];
 }
 loaded=true;$('wait').hidden=true;request()
}
function reset(){if(!loaded)return;setPreset(current,true)}
function err(e){console.error(e);$('wait').hidden=false;$('wait').textContent='模型未能加载，请用新版 Safari、Chrome 或 Edge 打开。'}
function pick(p,x,y){
 const label=p.labelsAt.find(a=>a.box[0]<=x&&a.box[2]>=x&&a.box[1]<=y&&a.box[3]>=y);
 if(label)return label.r;
 if(!webgl){
   let d=Infinity,who;
   for(const r of p.data.items){const a=anchor(p,r),u=Math.hypot(a[0]-x,a[1]-y);if(u<d&&u<Math.min(70,Math.sqrt(r.val||500)*ppm*.66+4)){d=u;who=r}}
   return who;
 }
 p.pick.setFromCamera({x:x/p.w*2-1,y:1-y/p.h*2},p.cam);
 const hits=p.pick.intersectObjects(p.data.targets,false);
 return hits.length?byid[hits[0].object.name]:null
}
function detail(r,go=false){
 if(!r)return clearInfo();chosen=r.id;
 const p=panes.find(p=>p.k===r.site);
 if(filter&&r.cls!==filter)chooseFilter('');
 if(go&&p){
    if(single!==-1&&single!==p.i){single=p.i;layout()}
    const a=r.id==='N61'?[-550,-491]:r.id==='M80'?[-211.3,-916.8]:r.anchor;
    p.x=a[0];p.z=a[1]-.46*r.high/Math.tan(rad*alt);
    const sz=Math.max(235,(r.box[2]-r.box[0])*2.15,(r.box[3]-r.box[1])*2.3);
    zoom=clamp(Math.min(variants[current].w/Math.max(sz,275),variants[current].h/(sz*.72)),1.05,10);
    if(innerWidth<746)dom(p.i,'map').scrollIntoView({block:'center'})
 }
 const isField=r.kind==='场地',size=r.val?(r.method==='报道占地'?'':'约 ')+r.val.toLocaleString()+' ㎡':'未列';
 const stories=isField?'室外场地':r.kind==='门廊'?'门廊':r.stories?(r.id==='N61'?'最高 ':r.verified?'':'估 ')+r.stories+' 层':'待核';
 const high=isField?'—':r.high?(r.id==='N61'||r.id==='M78'?'规划 ':'约 ')+r.high+' m':'待核';
 $('info').style.setProperty('--c',palette[r.cls][0]);$('tiny').textContent=[r.id,r.school,r.zone,r.cat].join(' · ');
 const links=r.sources.map((u,j)=>'<a href="'+html(u)+'" target="_blank" rel="noreferrer">资料 '+(j+1)+'</a>').concat(r.edges.map((u,j)=>'<a href="'+html(u)+'" target="_blank" rel="noreferrer">轮廓 '+(j+1)+'</a>')).join('');
 $('contents').innerHTML='<h3>'+html(r.name)+'</h3><p>'+html(r.use)+'</p><div class="mdata"><div>地上层数<b>'+stories+'</b></div><div>模型高度<b>'+high+'</b></div><div>参考占地<b>'+size+'</b></div></div><p class="notice">'+html(r.origin)+'</p>'+(r.note?'<p class="meta">'+html(r.note)+'</p>':'')+(r.gfa?'<p class="meta">'+r.gfat+' '+r.gfa.toLocaleString()+' ㎡</p>':'')+(r.new?'<p class="meta">北区增补 · 对照 nbu.avif 与 IMG_0340.jpeg</p>':'')+'<div class="links">'+links+'</div>'+(r.site&&!go?'<p><button class="goto" id="fly">居中近看</button></p>':'');
 $('info').hidden=false;$('info').scrollTop=0;$('info').style.left='';$('info').style.right='';
 if(p&&p.i===1&&innerWidth>850){$('info').style.left='3vw';$('info').style.right='auto'}
 if($('fly'))$('fly').onclick=()=>detail(r,true);$('tip').hidden=true;request()
}
async function find(r){
 if(r.site&&!panes.some(p=>p.k===r.site)){
   if(r.site==='A'||r.site==='R')$('remote').value=r.site;
   await setPreset('SRA'.includes(r.site)?'sat':'all')
 }
 $('q').value=r.name;$('results').hidden=true;$('q').blur();detail(r,true)
}
function bind(p){
 const el=p.wrap;
 let last=null,delta=0,drag=false,pinch=0,panOnly=false;
 function loc(e){const b=el.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top]}
 function distance(){const [a,b]=Array.from(p.pointers.values());return Math.hypot(a[0]-b[0],a[1]-b[1])}
 el.addEventListener('wheel',e=>{
    if(!loaded)return;e.preventDefault();magnify(zoom*Math.exp(-clamp(e.deltaY,-130,130)*.0028),p,...loc(e));$('tip').hidden=true
 },{passive:false});
 el.addEventListener('contextmenu',e=>e.preventDefault());
 el.addEventListener('pointerdown',e=>{
   if(!loaded||e.target.closest('button'))return;
   el.setPointerCapture(e.pointerId);last=loc(e);p.pointers.set(e.pointerId,last);el.classList.add('drag');panOnly=e.button===2||e.shiftKey||e.button===1;delta=0;drag=false;$('tip').hidden=true;
   if(p.pointers.size===2){drag=true;pinch=distance()}
 });
 el.addEventListener('pointermove',e=>{
   if(!loaded)return;
   const pt=loc(e);
   if(!p.pointers.has(e.pointerId)){
     if(e.pointerType!=='mouse')return;
     const r=pick(p,...pt);$('tip').hidden=!r;
     if(r){$('tip').textContent=r.id+' · '+r.name;$('tip').style.left=Math.max(6,Math.min(e.clientX+16,innerWidth-$('tip').offsetWidth-12))+'px';$('tip').style.top=Math.min(e.clientY+16,innerHeight-$('tip').offsetHeight-12)+'px'}
     el.style.cursor=r?'pointer':'grab';return
   }
   const prev=p.pointers.get(e.pointerId);p.pointers.set(e.pointerId,pt);const dx=pt[0]-prev[0],dy=pt[1]-prev[1];delta+=Math.hypot(dx,dy);
   if(p.pointers.size>1){const next=distance();if(pinch>1)magnify(zoom*next/pinch);pinch=next;drag=true;pan(p,dx*.5,dy*.5);request();return}
   if(delta<3&&!drag)return;
   drag=true;el.style.cursor='grabbing';
   if(panOnly||flat){pan(p,dx,dy);request()}else turn(-dx*.32,dy*.23);
 });
 function stop(e){if(!p.pointers.has(e.pointerId))return;p.pointers.delete(e.pointerId);if(e.type==='pointerup'&&!drag&&!panOnly)detail(pick(p,...loc(e)));if(!p.pointers.size){el.classList.remove('drag');el.style.cursor='grab';pinch=0}}
 el.addEventListener('pointerup',stop);el.addEventListener('pointercancel',stop);el.addEventListener('pointerleave',()=>$('tip').hidden=true);
 dom(p.i,'solo').onclick=()=>{single=single===p.i?-1:p.i;layout()};
 dom(p.i,'north').onclick=()=>{yaw=0;request()};
}
panes.forEach(bind);
qs('[data-p]').forEach(b=>b.onclick=()=>setPreset(b.dataset.p).catch(err));
qs('#legend button').forEach(b=>b.onclick=()=>{clearInfo();chooseFilter(filter===b.dataset.c?'':b.dataset.c)});
$('remote').onchange=()=>setPreset('sat',true).catch(err);
$('dismiss').onclick=clearInfo;$('plan').onclick=()=>{if(!flat){yaw=0;alt=89.999;flat=true;if(current==='all'&&zoom===1&&panes[1].x===-79)panes[1].x=0}else{yaw=variants[current].y;alt=variants[current].a;flat=false;if(current==='all'&&zoom===1&&panes[1].x===0)panes[1].x=-79}request()};
$('text').onclick=()=>{show=!show;$('text').setAttribute('aria-pressed',show);request()};
$('minus').onclick=()=>magnify(zoom/1.27);$('plus').onclick=()=>magnify(zoom*1.27);$('left').onclick=()=>turn(-15,0);$('right').onclick=()=>turn(15,0);
$('lower').onclick=()=>turn(0,-9);$('higher').onclick=()=>turn(0,9);$('reset').onclick=reset;
function fillTable(){
 const k=$('scope').value,s=$('filterlist').value.trim().toLowerCase().replaceAll(' ','');
 const items=collection.filter(r=>(k==='north'?r.zone==='主校区北区':k==='new'?r.new:k==='all'||r.id[0]===k)&&[r.id,r.school,r.zone,r.name,r.cls,r.cat,r.use,alias[r.id],placeLabels[r.id]].join('|').toLowerCase().replaceAll(' ','').includes(s));
 $('howmany').textContent=items.length+' 项';
 $('rows').innerHTML=items.map(r=>{
   const v=r.val?(r.method==='报道占地'?'':'约 ')+r.val.toLocaleString():'—';
   const floors=r.kind==='门廊'||!r.stories?'—':(r.id==='N61'?'最高 ':r.verified?'':'估 ')+r.stories;
   const h=r.kind==='场地'||!r.high?'—':(r.id==='N61'||r.id==='M78'?'规划 ':'约 ')+r.high;
   return '<tr data-row="'+r.id+'"><td>'+r.id+'<small>'+(r.new?'新增':!r.site?'待定位':'')+'</small></td><td><button><i class="sw" style="--c:'+palette[r.cls][0]+'"></i>'+html(r.name)+'</button><small>'+html(r.school+' · '+r.zone)+'</small></td><td>'+html(r.use)+'</td><td>'+v+'<small>'+html(r.method)+'</small></td><td>'+floors+'</td><td>'+h+'</td></tr>'
 }).join('')||'<tr><td colspan="6">未找到匹配项目</td></tr>';
 $('tablewrap').scrollTop=0
}
$('openlist').onclick=()=>{
 $('scope').value=['north','village'].includes(current)?'north':current==='all'?'new':'all';$('filterlist').value='';fillTable();$('directory').showModal();
};
$('closelist').onclick=()=>$('directory').close();
$('filterlist').oninput=fillTable;$('scope').onchange=fillTable;
$('rows').onclick=async e=>{const b=e.target.closest('tr[data-row]');if(!b)return;const r=byid[b.dataset.row];$('directory').close();try{if(r.zone==='主校区北区'&&!['north','village'].includes(current))await setPreset('north');await find(r)}catch(e){err(e)}};
$('readme').onclick=()=>$('about').showModal();$('done').onclick=()=>$('about').close();
for(const k of names){
 const btn=document.createElement('button');btn.textContent=sounds[k];btn.onclick=async()=>{
   const a=document.createElement('a'),blob=await unpack(k);a.href=URL.createObjectURL(new Blob([blob],{type:'model/gltf-binary'}));a.download=sounds[k]+'.glb';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 };$('downloads').appendChild(btn)
}
function query(){
 const s=$('q').value.trim().toLowerCase().replaceAll(' ','');
 const rs=collection.filter(r=>[r.name,r.school,r.id,r.cls,r.zone,r.cat,r.use,alias[r.id],placeLabels[r.id],r.new?'北区增补':'',r.id==='M31'?'惠特沃思礼堂':'',r.id==='M36'?'主图书馆':'',r.id==='M25'?'曼彻斯特博物馆':'',r.id==='M80'?'萨克维尔街大楼':''].join('|').toLowerCase().replaceAll(' ','').includes(s)).sort((a,b)=>Number(b.new)-Number(a.new));
 $('results').innerHTML=rs.map(r=>'<button data-result="'+r.id+'"><i class="sw" style="--c:'+palette[r.cls][0]+'"></i><strong>'+r.id+'</strong><span>'+html(r.name)+'<small>'+[r.school,r.zone,r.site?r.cat:'未定位'].join(' · ')+'</small></span></button>').join('')||'<p>未找到匹配的建筑</p>';
 $('results').hidden=false;$('results').scrollTop=0
}
$('q').onfocus=query;$('q').oninput=query;$('q').onkeydown=e=>{if(e.key==='Enter')$('results').querySelector('button')?.click();if(e.key==='ArrowDown'){e.preventDefault();$('results').querySelector('button')?.focus()}};
$('results').onclick=e=>{const b=e.target.closest('button');if(b)find(byid[b.dataset.result]).catch(err)};
$('results').onkeydown=e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();(e.key==='ArrowDown'?e.target.nextElementSibling:e.target.previousElementSibling||$('q'))?.focus()}};
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.search'))$('results').hidden=true});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){$('results').hidden=true;clearInfo();document.activeElement.blur()}if(e.target.closest('input,button,select,dialog'))return;
 if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();turn(e.key==='ArrowLeft'?-9:e.key==='ArrowRight'?9:0,e.key==='ArrowUp'?5:e.key==='ArrowDown'?-5:0)}
 if(e.key==='+'||e.key==='=')magnify(zoom*1.18);if(e.key==='-')magnify(zoom/1.18)
});
window.addEventListener('resize',request);new ResizeObserver(request).observe($('panels'));
setPreset(Object.hasOwn(variants,location.hash.slice(1))?location.hash.slice(1):'all').catch(err);

