import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const brow=await chromium.launch({headless:true,executablePath:'/Users/zhangqiyue/Library/Caches/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell'}),p=await brow.newPage({viewport:{width:1480,height:995}});
const errors=[];p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(3000);
try {
await p.goto('file:///Users/zhangqiyue/Desktop/room/output/pdf/两校校园平面图.html');
const get=sel=>p.locator(sel),click=async sel=>get(sel).click();
async function testScales(){
const result=await p.evaluate(()=>[...document.querySelectorAll('.map svg')].filter(el=>el.clientWidth>0).map(el=>[el.clientWidth/(el.viewBox.baseVal.width*8),el.clientHeight/(el.viewBox.baseVal.height*8)]));
console.log('Scale px per metre',result);const q=result.flat();assert.ok(Math.max(...q)/Math.min(...q)<1.014)
}
console.log('outlines & names',await get('.building').count(),await get('.mapname').count());
assert.equal(await get('.building').count(),166);
await testScales();await p.screenshot({path:'live.png',fullPage:true});
await click('#plus');await click('#plus');await testScales();
await click('[data-cat="教学"]');console.log('teaching',await get('.building:not(.dim)').count());
assert.equal(await get('.building:not(.dim)').count(),48);
await click('#show');await click('#reset');
await get('#q').fill('N13');await p.keyboard.press('Enter');assert.ok((await get('#info').innerText()).includes('真诚图书馆'));
await testScales();
await p.screenshot({path:'livefocus.png'});
await click('#exit');await click('#reset');
let anchor=await p.evaluate(()=>{const s=document.querySelector('#viewM svg'), b=s.getBoundingClientRect(),pt=byid.M36.anchor;return [b.x+b.width*(.5+pt[0]/270),b.y+b.height*(.5+pt[1]/270)]});
await p.mouse.click(anchor[0],anchor[1]);console.log('click M36',await get('#readout').isVisible(),(await get('#info').innerText()).slice(0,60));assert.ok((await get('#info').innerText()).includes('Main Library'));
await click('#exit');await click('#auxTab');await testScales();await p.screenshot({path:'liveextra.png'});
await get('#q').fill('蒙民伟');await p.keyboard.press('Enter');assert.ok((await get('#info').innerText()).includes('未定位'));
await get('#q').fill('M83');await p.keyboard.press('Enter');assert.ok((await get('#info').innerText()).includes('John Rylands'));await testScales();
await p.setViewportSize({width:390,height:840});await click('#reset');await testScales();await p.screenshot({path:'livemobileextra.png',fullPage:true});
await click('#mainTab');await testScales();await p.screenshot({path:'livemobile.png',fullPage:true});
assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
await get('#q').fill('M31');await p.keyboard.press('Enter');await p.screenshot({path:'livemobilefocus.png'});
await p.setViewportSize({width:1360,height:970});
await click('#exit');await click('#reset');await click('#plus');await click('#plus');
await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
const defects=await p.evaluate(()=>[...document.querySelectorAll(".auto")].filter(n=>{let a=n.getBoundingClientRect(),b=n.closest('svg').getBoundingClientRect();return a.left<b.left||a.right>b.right||a.top<b.top||a.bottom>b.bottom}).length);console.log('Labels outside map',defects);assert.equal(defects,0)
const init=await get('#viewN svg').getAttribute("viewBox"), br=await get('#viewN').boundingBox();await p.mouse.move(br.x+40,br.y+145);await p.mouse.down();await p.mouse.move(br.x+130,br.y+240,{steps:4});await p.mouse.up();assert.notEqual(init,await get('#viewN svg').getAttribute('viewBox'));await testScales();
for (let cat of ["行政","文博","科研","体育","生活","医疗"]) { await click('[data-cat="'+cat+'"]'); assert.ok(await get('.building:not(.dim)').count()>0); }
console.log('errors',errors)
assert.equal(errors.length,0)
}finally{await brow.close()}
