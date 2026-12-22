import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const brow=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader'],executablePath:'/Users/zhangqiyue/Library/Caches/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell'}),p=await brow.newPage({viewport:{width:1280,height:730},deviceScaleFactor:1});
const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});p.on('console',m=>{if(m.type()==='error')console.log('browser',m.text().slice(0,170))});
p.setDefaultTimeout(22000)
try{
await p.goto('file:///Users/zhangqiyue/Desktop/room/output/校园三维对照_北区增补版/两校三维校园对照.html');
const drawDone=async()=>p.waitForFunction(()=>typeof loaded==='boolean'&&loaded&&!frame&&document.getElementById('wait').hidden);
await drawDone();
const click=async s=>p.locator(s).click();
const snap=async name=>{await drawDone();await p.mouse.move(120,17);await p.screenshot({path:'v2work/'+name+'.png',fullPage:true,timeout:15000});console.log(name,await p.evaluate(()=>[webgl,ppm,panes.map(p=>[p.w,p.h,p.labelsAt.length]),document.documentElement.scrollWidth]))}


const status=async()=>{await drawDone();let a=await p.evaluate(()=>({webgl,yaw,alt,flat,current,zoom,ppm,chosen,single,filter,show,l:panes.map(p=>p.labelsAt.map(t=>t.r.id)),r:panes.map(p=>p.w/(p.cam.right-p.cam.left)),ctr:panes.map(p=>[p.x,p.z]),sizes:panes.map(p=>[p.w,p.h])}));
 if(a.single===-1)assert(Math.abs(a.r[0]-a.r[1])<1e-6);return a};
const goto=async s=>{await p.fill('#q',s);await p.press('#q','Enter');await drawDone();assert.equal((await status()).chosen,s);console.log(await p.innerText('#tiny'))};
assert((await status()).webgl);
await click('#openlist');assert.equal(await p.innerText('#howmany'),'15 项');await snap('list22');
for(const [what,num] of [['north',24],['all',183],['M',84],['N',99],['new',15]]){await p.selectOption('#scope',what);assert.equal(await p.innerText('#howmany'),num+' 项')}
await p.fill('#filterlist','第五餐厅');assert.equal(await p.innerText('#howmany'),'1 项');await click('[data-row=N95] button');await drawDone();assert.equal((await status()).chosen,'N95');await click('#dismiss');
await click('[data-p=north]');await snap('laptop');console.log(await status());
const locate=async(id,e='label')=>p.evaluate(([id,e])=>{const pn=panes[0],b=pn.wrap.getBoundingClientRect(),t=pn.labelsAt.find(t=>t.r.id===id);return e==='label'?[b.x+t.u,b.y+t.v]:[b.x+t.pt[0],b.y+t.pt[1]]},[id,e]);
await p.mouse.click(...await locate('N95'));assert.equal((await status()).chosen,'N95');console.log('label',await p.innerText('#contents'));
await click('#fly');assert((await status()).zoom>1);await click('#dismiss');await click('#reset');
await click('[data-p=village]');await drawDone();
await p.mouse.click(...await locate('N94','mesh'));console.log('mesh',await p.innerText('#tiny'));assert.equal((await status()).chosen,'N94');
await click('#dismiss');let st=await status();
await p.mouse.move(335,394);await p.mouse.down();await p.mouse.move(425,456,{steps:4});await p.mouse.up();
let st2=await status();console.log('angles',st.yaw,st.alt,st2.yaw,st2.alt);assert(st.yaw!==st2.yaw&&st.alt!==st2.alt);
await p.mouse.wheel(0,-120);await p.waitForFunction(()=>zoom>1);assert((await status()).zoom>1);
let v=await status();await p.mouse.down({button:'right'});await p.mouse.move(400,350,{steps:2});await p.mouse.up({button:'right'});let u=await status();assert.deepEqual(v.ctr[1],u.ctr[1]);assert.notDeepEqual(v.ctr[0],u.ctr[0]);
await click('#plan');assert((await status()).flat);await click('#plan');
await click('#text');assert.equal((await status()).l[0].length,0);await click('#text');
await click('#solo0');assert.equal((await status()).single,0);await click('#solo0');
await click('#reset');await click('[data-c="生活"]');assert.equal((await status()).filter,'生活');await click('[data-c=""]');
await goto('N94');await goto('M31');await goto('N44');console.log('no footprint',await p.innerText('#contents'));await click('#dismiss');await goto('N61');await click('#dismiss');
await click('[data-p=sat]');await drawDone();await p.selectOption('#remote','A');await drawDone();assert.equal(await p.innerText('#place1'),'法洛菲尔德');
await goto('M83');await goto('N95');await click('#dismiss');await click('#readme');
const down=p.waitForEvent('download');await click('#downloads button:first-child');const dl=await down;console.log('download',dl.suggestedFilename());assert.equal(await dl.failure(),null);await click('#done');
await p.setViewportSize({width:390,height:840});await click('[data-p=north]');await p.evaluate(()=>window.scrollTo(0,0));await snap('mobile');console.log('mobile',await status());assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
await click('[data-p=village]');await snap('mobile2');await click('#openlist');assert.equal(await p.innerText('#howmany'),'24 项');await snap('listmobile');assert(await p.evaluate(()=>$('tablewrap').scrollWidth<=$('tablewrap').clientWidth+1));await click('#closelist');await goto('N86');await snap('mobilecard');
await click('#dismiss');await click('[data-p=north]');await drawDone();
let hits=await p.evaluate(()=>{const p=panes[0];return p.labelsAt.filter(t=>t.r.new&&t.r.id<='N95').map(t=>[t.r.id,pick(p,t.u,t.v)?.id])});assert.equal(hits.length,11);for(const [id,actual] of hits)assert.equal(id,actual);
console.log('dorm and fifth labels aligned',hits.length);

assert.deepEqual(errors,[]);console.log('done, no JS errors');}finally{await brow.close()}

