import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const brow=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader'],executablePath:'/Users/zhangqiyue/Library/Caches/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell'}),p=await brow.newPage({viewport:{width:1556,height:1280},deviceScaleFactor:2});
const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});p.on('console',m=>{if(m.type()==='error')console.log('browser',m.text().slice(0,170))});
p.setDefaultTimeout(22000)
try{
await p.goto('file:///Users/zhangqiyue/Desktop/room/output/校园三维对照_北区增补版/两校三维校园对照.html');
const drawDone=async()=>p.waitForFunction(()=>typeof loaded==='boolean'&&loaded&&!frame&&document.getElementById('wait').hidden);
await drawDone();
const click=async s=>p.locator(s).click();
const snap=async name=>{await drawDone();await p.mouse.move(120,17);await p.screenshot({path:'v2work/'+name+'.png',fullPage:true,timeout:15000});console.log(name,await p.evaluate(()=>[webgl,ppm,panes.map(p=>[p.w,p.h,p.labelsAt.length]),document.documentElement.scrollWidth]))}


const dir='/Users/zhangqiyue/Desktop/room/output/校园三维对照_北区增补版/',out={};
const finalize=async file=>{
 await p.mouse.move(0,0);await drawDone();
 await p.locator('main').screenshot({path:dir+file+'.png',timeout:30000});
 console.log(file,await p.evaluate(()=>[document.documentElement.scrollWidth,document.querySelector('main').getBoundingClientRect().height,ppm,panes.map(p=>[p.w,p.h,p.labelsAt.length])]));
}
await p.evaluate(()=>{document.querySelector('header').innerHTML='<input id="q" hidden><div id="results" hidden></div><div class="title"><h1 id="h00">两校校园鸟瞰对照</h1><span class="flag">宁大北区增补版</span></div><span class="kicker" id="kk">01　/　同尺度 · 正交鸟瞰</span>';
 document.querySelector('.status b').textContent='同一比例尺';$('caption0').textContent='风华路以北为北区教学、医学与学生居住组团';
 $('caption1').textContent='教学与科研楼群沿牛津路向南展开';
 document.querySelector('.attribution').innerHTML='<span>建筑按主要用途着色。楼层与高度含估算，灰色楼体用于交代周边环境。</span><span>© OpenStreetMap contributors · ODbL　　宁波大学校园图 · 曼大官方校园图　　2026.12.22</span>'
});
await p.addStyleTag({content:`
html,body{background:#fbfcfa;overflow:hidden}
main{padding:0 38px 20px;max-width:none} header{padding:25px 0 19px;border-bottom:1px solid #9ab7b8}
header h1{font-size:34px;font-weight:685;letter-spacing:.015em}
.flag{font-size:14px;padding:5px 10px}.kicker{font-size:15px;color:#21675e;font-weight:600;letter-spacing:.05em}
#nav,.presets,#controlbar,.more,#legend [data-c=""],.tip{display:none!important}
.legend{margin:0;gap:19px;padding:16px 0 16px}.legend .sw{width:14px;height:14px;border-radius:3px}
.status svg{display:none}.status,.legend button,.key{font-size:14px;padding:0;pointer-events:none}.status{letter-spacing:.015em}
#panels{gap:22px}.region{padding:13px 17px;min-height:60px}.place{font-size:14px}h2{font-size:22px}.en{font-size:14px}
.panel{border-radius:8px;border-color:#c2d1d4}
.viewport{height:752px}.foot{padding:11px 16px;font-size:14px}
.attribution{margin-top:17px;padding-top:12px;font-size:13px;color:#526f79}
`});
await p.evaluate(()=>{request()});await drawDone();assert(await p.evaluate(()=>webgl));await finalize('两校校园鸟瞰对照');
await p.evaluate(()=>{$('plan').click();$('h00').textContent='两校校园平面对照';$('kk').textContent='02　/　同尺度 · 正北朝上';document.querySelector('.attribution span').textContent='两块底图均为 2.16 公里见方。彩色轮廓为建筑屋顶与场地的俯视投影，按主要用途分区。';document.querySelectorAll('.viewport').forEach(a=>a.style.height='780px');request()});
await finalize('两校校园平面对照');
const shoot=async(key,v,width,height,w,h,x,z,a,y)=>{
 await p.evaluate(async({v,width,height,w,h,x,z,a,y})=>{
   await setPreset(v);
   single=0;layout(); const b=panes[0];
   b.wrap.style.width=width+'px';b.wrap.style.height=height+'px';b.x=x;b.z=z;
   variants[v].w=w;variants[v].h=h;alt=a;yaw=y;flat=false;zoom=1;
   request()
 },{v,width,height,w,h,x,z,a,y});
 await drawDone();await p.mouse.move(1,1);
 const report=await p.evaluate(()=>({dims:[panes[0].w,panes[0].h],ppm,count:panes[0].labelsAt.map(a=>a.r.id)}));
 console.log(key,report);if(key==='north')assert.equal(report.count.filter(t=>t>='N85').length,15);if(key==='dorm')assert.equal(report.count.filter(t=>t>='N85'&&t<='N95').length,11);
 out[key]='data:image/png;base64,'+(await p.locator('#map0').screenshot({timeout:30000})).toString('base64');
};
await shoot('north','north',702,924,660,927,-602,-784,89.999,0);
await shoot('dorm','village',750,431,412,234,-587,-1057,36,14);
await shoot('med','north',750,431,530,318,-630,-621,37,16);
await p.evaluate(async out=>{
  const b=document.createElement('article');b.id='poster';
  b.innerHTML='<section><h2><span>北校区总平面</span><em>正北朝上</em></h2><img src="'+out.north+'"></section><article><section><h2><span>学生二村与第五餐厅</span><em>毓秀路以北</em></h2><img src="'+out.dorm+'"></section><section><h2><span>教学、实验与医学楼群</span><em>毓秀路以南</em></h2><img src="'+out.med+'"></section></article>';
  document.querySelector('.attribution').before(b);
  $('panels').style.cssText='position:absolute;left:-4000px;top:0;width:1460px;visibility:hidden';$('h00').textContent='宁波大学北校区';$('kk').textContent='03　/　北区总平面与局部鸟瞰';
  document.querySelector('.status').innerHTML='<span id="angles" hidden></span><b>新增 15 项</b>　学生二村 1–10 号楼、第五餐厅、琴房、大门和两处球场';
  document.querySelector('.attribution').innerHTML='<span>依据所给两张校园图补绘，局部图各附比例尺。学生二村按地上 6 层、约 19.8 米估算，医学楼群以四座主楼和连廊表示。</span><span>© OpenStreetMap contributors · ODbL　　2026.12.22</span>';
  await Promise.all([...b.querySelectorAll('img')].map(e=>e.decode()))
},out);
await p.addStyleTag({content:`
#poster{display:grid;grid-template-columns:704px 752px;gap:24px}
#poster section{overflow:hidden;border:1px solid #bcced0;border-radius:8px;background:#fff}#poster img{display:block;width:100%;height:auto}
#poster h2{display:flex;justify-content:space-between;align-items:center;font-size:19px;padding:0 16px;height:46px;border-bottom:1px solid #d1dfde}
#poster h2 em{font-style:normal;font-weight:500;font-size:14px;color:#216d6d}#poster>article{display:grid;gap:14px}
`});
await finalize('宁大北校区详图');

assert.deepEqual(errors,[]);console.log('done, no JS errors');}finally{await brow.close()}

