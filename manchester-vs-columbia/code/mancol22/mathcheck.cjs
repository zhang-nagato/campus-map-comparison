const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const raw=fs.readFileSync('js-test.js','utf8');
const subset=raw.slice(0,raw.indexOf("$('pair').innerHTML"))+raw.slice(raw.indexOf("const box=i"),raw.indexOf("function describe"))+raw.slice(raw.indexOf('function ring'),raw.indexOf('function mark'))+raw.slice(raw.indexOf('function refresh'),raw.indexOf('function preset'));
let pane=[{},{}];let ext={};
const dc={getElementById:id=>id==='ext'?ext:pane[+id.slice(-1)],createElementNS:()=>({setAttribute(k,v){this[k]=v}})};
const ctx={document:dc};vm.createContext(ctx);
vm.runInContext(subset+';this.test=(a,b,t,p,q,r)=>{wide=t;sites=[a,b];center=[p,q];sel=r;refresh()}',ctx);
const svgs=JSON.parse(fs.readFileSync('svgs.json')),rows=JSON.parse(fs.readFileSync('rows.json'));
function make(k){
 let el={labels:[],pins:[],querySelectorAll(sel){return sel=='.pin'?this.pins:this.labels},appendChild(n){this.pins.push(n);n.remove=()=>{el.pins=el.pins.filter(v=>v!==n)}},setAttribute(k,v){this[k]=v}};
 for(const r of svgs[k].matchAll(/class="mapname" data-ref="([^"]+)"[^>]*><g transform="translate\(([-.0-9]+) ([-.0-9]+)\)[^>]+><rect x="([-.0-9]+)" y="([-.0-9]+)" width="([-.0-9]+)" height="([-.0-9]+)"/g)){
 let [,id,tx,ty,x,y,w,h]=r;let mark={dataset:{ref:id},bb:[+tx+ +x,+ty+ +y,+w,+h],stem:{classList:{toggle(){}}}};mark.classList={toggle(a,b){mark.hide=b}};el.labels.push(mark)
 }
 return {el,clientWidth:680,querySelector:n=>n==='svg'?el:{style:{}}}
}
for(const [a,b] of [['M','C'],['R','H'],['A','B']]){
 pane=[make(a),make(b)];let t=a==='M'?2160:1000;
 ctx.test(a,b,t,[0,0],[0,0],[null,null]);
 for(const p of pane){assert(p.el.labels.every(l=>!l.hide));console.log(p.el.labels.length,'labels',p.el.viewBox)}
 for(const r of rows.filter(r=>r.site===a||r.site===b)){
  let i=Number(r.site===b),s=[null,null],p=[[0,0],[0,0]];p[i]=r.pt;s[i]=r.id;
  for(const w of [720,400,140]){
   ctx.test(a,b,w,...p,s);let el=pane[i].el, [x,y,width,height]=el.viewBox.split(' ').map(Number);
   assert.equal(width*8,w);assert.equal(pane[0].el.viewBox.split(' ')[2],pane[1].el.viewBox.split(' ')[2]);
   assert.equal(el.pins.length,2);let pin=el.pins[0];assert(pin.cx>=x&&pin.cx<x+width&&pin.cy>=y&&pin.cy<y+height)
  }
 }
}
console.log('All 185 focus points in view at three tested scales, label and pin checks passed.');
