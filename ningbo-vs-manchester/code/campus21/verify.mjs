import {chromium} from 'playwright';
const brow=await chromium.launch({headless:true,executablePath:'/Users/zhangqiyue/Library/Caches/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell'}),p=await brow.newPage({viewport:{width:1300,height:875}});
const errors=[];p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(3000);
try {
await p.goto('file:///Users/zhangqiyue/Desktop/room/outputs/01a29797-56b9-7711-aedb-661aed6d4f61/两校建筑检索与对照.html');
const count=async x=>await p.locator(x).count();
console.log(await count('#directory tr'),await count('#pairs tr'),errors);
await p.screenshot({path:'web.png'});
await p.locator('button.action').first().click();
await p.screenshot({path:'pair.png'});
console.log(await p.locator('.measure').allTextContents());
await p.locator('#ns').selectOption('N36');
if(await count('.draw svg')!==1)throw Error('No outline fallback');
await p.locator('#ns').selectOption('N01');
if(await count('.draw svg')!==2)throw Error('No wing outline');
await p.locator('nav button').nth(0).click();
await p.locator('#pairs .ln').first().click();
console.log(await p.locator('#directory').innerText());
await p.locator('#reset').click();await p.locator('#order').selectOption('missing');if(await count('#directory tr')!==2)throw Error('missing');
await p.locator('#reset').click();await p.locator('#school').selectOption('曼彻斯特大学');if(await count('#directory tr')!==84)throw Error('school');
await p.locator('#reset').click();await p.locator('#cat').selectOption('图书');await p.locator('#order').selectOption('down');await p.screenshot({path:'list.png'});
await p.locator('nav button').nth(3).click();
console.log(await count('#notes tr'),await count('#groups tr'));
console.log(await p.evaluate(()=>[...document.querySelectorAll('a')].filter(a=>!a.href.startsWith('https://')).length));
await p.setViewportSize({width:390,height:820});
for(let i=0;i<4;i++){await p.locator('nav button').nth(i).click();console.log('mobile viewport',i,await p.evaluate(()=>document.body.scrollWidth));}
console.log(errors)
}finally{await brow.close()}
