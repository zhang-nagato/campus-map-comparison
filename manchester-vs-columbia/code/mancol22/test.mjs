import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const brow=await chromium.launch({headless:true,executablePath:'/Users/zhangqiyue/Library/Caches/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell'}),p=await brow.newPage({viewport:{width:1480,height:995}});
const errors=[];p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(3000);
try {

await p.goto('file:///Users/zhangqiyue/Desktop/room/output/曼彻斯特大学与哥伦比亚大学/两校校园平面互动图.html');let seek=s=>p.locator(s),click=async s=>seek(s).first().click(),count=async s=>seek(s).count();
async function scale(){
let a=await p.evaluate(()=>[...document.querySelectorAll('.map svg')].map(el=>[el.clientWidth/(el.viewBox.baseVal.width*8),el.clientHeight/(el.viewBox.baseVal.height*8)]));console.log('px/m',a[0][0],a[1][0]);let q=a.flat();assert.ok(Math.max(...q)/Math.min(...q)<1.008)
}
if(errors.length)throw Error(errors.join());
assert.equal(await count('[data-row]'),185);
await scale();await p.screenshot({path:'web.png'});
let ids=new Set();
for(let n of [0,1,2,3]){
 await click('[data-mode="'+n+'"]');await scale();if(n==1)await p.screenshot({path:'core.png'});if(n==0)assert.equal(await count('.mapname:not(.cropped)'),58);
 for(let id of await p.locator('[data-id]').evaluateAll(nodes=>nodes.map(n=>n.dataset.id)))ids.add(id);
 if(n===2)await p.screenshot({path:'aux.png'});
}
assert.equal(ids.size,185);await click('#reset');
await click('.mapname[data-ref="C01"]');assert.match(await seek('#info1').innerText(),/3,000/);
await click('.mapname[data-ref="M08"]');assert.match(await seek('#info0').innerText(),/8,370/);
await click('[data-cat="体育"]');assert.equal(await count('[data-row]'),9);
await click('#in');await scale();
assert.equal(await count('.sel.building'),0);await click('#names');assert.equal(await seek('#map0 .labelLayer').isVisible(),false);
await click('#clear');await seek('#find').fill('Dodge Physical');assert.equal(await count('[data-row]'),1);
await click('[data-go="C21"]');assert.match(await seek('#info1').innerText(),/19,182/);await scale();assert.equal(await count('.pin'),2);await p.screenshot({path:'locate.png'});
await click('#clear');await seek('#find').fill('C99');
await click('[data-go="C99"]');assert.equal(await seek('#site1').inputValue(),'B');
assert.match(await seek('#info1').innerText(),/5,040/);await scale();
await click('#reset');await p.setViewportSize({width:393,height:808});await scale();
await p.screenshot({path:'phone.png'});assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1));
console.log('Tested maps, search, filters, area and links.',errors);
assert.equal(errors.length,0)
}finally{await brow.close()}

