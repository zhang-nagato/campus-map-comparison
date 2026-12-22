import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const brow=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader'],executablePath:'/Users/zhangqiyue/Library/Caches/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-mac-arm64/chrome-headless-shell'}),p=await brow.newPage({viewport:{width:1520,height:980},deviceScaleFactor:1});
const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});p.on('console',m=>{if(m.type()==='error')console.log('browser',m.text().slice(0,170))});
p.setDefaultTimeout(9000)
try{
await p.goto('file:///Users/zhangqiyue/Desktop/room/output/校园三维对照_北区增补版/两校三维校园对照.html');
const drawDone=async()=>p.waitForFunction(()=>typeof loaded==='boolean'&&loaded&&!frame&&document.getElementById('wait').hidden);
await drawDone();
const click=async s=>p.locator(s).click();
const snap=async name=>{await drawDone();await p.mouse.move(120,17);await p.screenshot({path:'v2work/'+name+'.png',fullPage:true,timeout:15000});console.log(name,await p.evaluate(()=>[webgl,ppm,panes.map(p=>[p.w,p.h,p.labelsAt.length]),document.documentElement.scrollWidth]))}
await snap('all');
await click('[data-p=north]');await snap('north');
await click('#solo0');await snap('north-only');await click('#solo0');
await click('[data-p=village]');await snap('dorm');await click('[data-p=heritage]');await snap('arch');
await click('[data-p=sat]');await snap('remote');
console.log('errors',errors)
}finally{await brow.close()}
