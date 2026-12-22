import fs from "node:fs/promises";
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const rows=JSON.parse(await fs.readFile('data.json','utf8')),info=JSON.parse(await fs.readFile('meta.json','utf8'));
const outs="/Users/zhangqiyue/Desktop/room/outputs/01a29797-56b9-7711-aedb-661aed6d4f61";
const w=Workbook.create(),main=w.worksheets.add("功能对比"),d=w.worksheets.add("逐栋清单"),m=w.worksheets.add("面积口径");
const ink="#152F46", ocean="#145C75", teal="#08665E", plum="#593C77",muted="#40576B", pale="#F1F6F9", frost="#EAF5F3",lilac="#F3EFF8",rust="#91481D",cream="#FFF1DF",blue="#115D95",paper="#FFFFFF";
const ref=(s,a)=>s.getRange(a),fmt=(s,a)=>ref(s,a).format,v=(s,a,x)=>ref(s,a).values=[[x]],ff=(s,a,x)=>ref(s,a).formulas=[[x]],abc=i=>String.fromCharCode(65+i);
const font=(color=ink,bold=false,size=10,italic=false)=>({name:"Arial",size,bold,color,italic});
function base(s,cols,n,color){
    s.showGridLines=false;s.tabColor=color;
    let all=s.getRangeByIndexes(0,0,n,cols.length);all.format.font=font();all.format.verticalAlignment='center';all.format.rowHeight=29;
    cols.forEach((x,j)=>{s.getRangeByIndexes(0,j,1,1).format.columnWidthPx=x});
    fmt(s,'A1').rowHeight=8;
}
function title(s,a,b,t){let c=fmt(s,a);v(s,a,t);c.font=font(ink,true,16);c.rowHeight=29;fmt(s,b).borders={bottom:{style:'medium',color:ocean}}}
function bar(s,a,txt,color=ink){
   let b=ref(s,a);b.values=[txt];b.format.fill=color;b.format.font=font(paper,true);b.format.rowHeight=28;b.format.verticalAlignment='center';b.format.horizontalAlignment='center';b.format.wrapText=true;
   b.format.borders={insideVertical:{style:'thin',color:paper}};
}
function note(s,cell,txt,c=muted){v(s,cell,txt);fmt(s,cell).font=font(c,false,10,true);fmt(s,cell).rowHeight=22;}
function sourceLabel(uri){
 const u=new URL(uri),h=u.hostname;
 if(h==="www.openstreetmap.org")return u.pathname==='/copyright'?'OSM 许可':u.pathname.includes("relation")?"OSM 关系":u.pathname.includes("way")?"OSM 轮廓":"开放地图";
 if(uri.includes("buildings-geojson"))return "曼大边界数据";
 if(uri.includes('DocID=6507'))return uri.includes('page=2')?'曼大住宿图':'曼大总图';
 if(uri.includes('/interactive-map/'))return '曼大互动图';
 if(uri.includes('medicine.nbu.edu.cn/info/1345'))return '校方旧图';
 if(uri.includes('meishan.nbu.edu.cn/info/1121'))return '梅山地理图';
 if(h.includes("bilibili"))return '三区图转载';
 if(uri.includes('FULL_TEXT.PDF'))return '论文表 5.5';
 if(h.endsWith('nbu.edu.cn'))return h.startsWith('news')?'宁大新闻网':h.startsWith('jwc')?'宁大教务处':h.startsWith('www')?'宁大官网':'宁大院系';
 if(h.endsWith('manchester.ac.uk'))return h.includes('library')?'曼大图书馆':h.includes('museum')?'曼大博物馆':h.includes('staffnet')?'曼大通告':h.includes('sport.')?'曼大体育':h.includes('documents')?'曼大文件':'曼大官网';
 return h.includes('zjol')?'浙江在线':h.includes('cnnb')?'宁波报业':h.includes('nbyz')?'政府项目表':h.includes('aqa.org')?'AQA 官网':h.includes('prospects')?'机构登记地址':h.includes('students.com')?'宿舍运营方':'相关资料'
}
function link(s,addr,url,label){
 if(!url) return;
 if(url.length>252||!url.startsWith("https://"))throw Error(url);
 const l=label||sourceLabel(url);
 ff(s,addr,'=HYPERLINK("'+url.replaceAll('"','""')+'","'+l+'")');let st=fmt(s,addr);st.font=font(blue);st.horizontalAlignment='center';
}
const last=rows.length+4, nf='#,##0',est='"约 "#,##0';
base(d,[68,115,123,251,301,121,150,133,167,315,91,86,110,125,168,228,124,124,124,124,124,124,124],last,teal);
title(d,'A2','A2:W2','宁波大学与曼彻斯特大学主要建筑清单');
note(d,'A3','占地和参考面积均以平方米计。空白表示无可核值或不适用。最右侧附逐项来源与图形链接，筛选可按学校、片区、用途或面积口径进行。');
const header=['序号','学校','片区','建筑名称','具体用途','占地（㎡）','占地口径','参考面积（㎡）','参考面积口径','边界、别名与使用状态','功能','图号','对象范围','备查占地（㎡）','曼大图形 ID','OSM 对象、版本与编辑日','资料 1','资料 2','资料 3','资料 4','边界 1','边界 2','边界 3'];
const values=rows.map(r=>[r.id,r.school,r.zone,r.name,r.use,r.val,r.method,r.gfa,r.gfat,r.note,r.cat,r.number,r.kind,r.alt,r.official,r.shape,...Array(7).fill(null)]);
ref(d,'A4:W'+last).values=[header,...values];
const tab=d.tables.add('A4:W'+last,true,'CampusInventory');tab.style="TableStyleLight1";tab.showBandedRows=false;tab.showFilterButton=true;
bar(d,"A4:W4",header);fmt(d,"Q4:W4").fill=ocean;fmt(d,"F4:G4").fill=teal;fmt(d,"H4:I4").fill="#725338";fmt(d,'A4').rowHeight=31;
fmt(d,"A5:W"+last).wrapText=true;fmt(d,"A5:W"+last).rowHeight=42;
for(let c of ["A","B","C","G","K","L","M"])fmt(d,c+5+":"+c+last).horizontalAlignment="center";
for(let c of ["F","H","N"]){fmt(d,c+5+":"+c+last).horizontalAlignment="right"; ref(d,c+5+":"+c+last).setNumberFormat(c=="H"?nf:est)}
fmt(d,'D5:D'+last).font=font(ink,true);fmt(d,'F5:F'+last).font=font(teal,true,11);fmt(d,'I5:J'+last).font=font(muted);
rows.forEach((r,j)=>{
 const i=j+5,school=r.id.startsWith("N");
 if(j%2)fmt(d,'A'+i+':W'+i).fill=pale;
 fmt(d,'A'+i+':B'+i).fill=school?frost:lilac;fmt(d,'A'+i+':B'+i).font=font(school?teal:plum,true);
 if(r.method==='报道占地')ref(d,"F"+i).setNumberFormat(nf);
 if(!r.val||["施工期轮廓估算","局部估算","报道占地"].includes(r.method)){let a=fmt(d,'F'+i+':G'+i);a.fill=cream;a.font=font(rust,true)}
 if(r.gfa){fmt(d,'H'+i).font=font(rust,true);if(r.gfat.startsWith('约'))ref(d,'H'+i).setNumberFormat(est)}
 if(r.note.length>38 || r.name.length>44||r.id=="N36"||r.shape.length>35)fmt(d,"A"+i).rowHeight=58;
 if(j===84||j===44||j===52||j===62)fmt(d,"A"+i+":W"+i).borders={top:{style:"medium",color:school?teal:plum}};
 r.sources.forEach((url,k)=>link(d,abc(k+16)+i,url));r.edges.forEach((url,k)=>link(d,abc(k+20)+i,url))
});
d.freezePanes.freezeRows(4);d.freezePanes.freezeColumns(4);
base(main,[91,63,195,204,106,63,203,210,108],29,ocean);
title(main,"A2","A2:I2","宁波大学与曼彻斯特大学校园建筑对比");
note(main,'A3','2026 年 12 月 21 日　　同类功能举例。带“约”的数值为图形估算。医学楼按楼群计，体育场馆包含共享设施。');
bar(main,"A5:I5",['功能','序号','宁波大学','具体用途','占地（㎡）','序号','曼彻斯特大学','具体用途','占地（㎡）']);
fmt(main,'A4').rowHeight=7;fmt(main,'B5:E5').fill=teal;fmt(main,'F5:I5').fill=plum;
const lookup=(col,key)=>"=INDEX('逐栋清单'!$"+col+"$5:$"+col+"$"+last+",MATCH("+key+",'逐栋清单'!$A$5:$A$"+last+",0))";
info.pairs.forEach(([cat,nid,mid],j)=>{
 let i=6+j;
 v(main,'A'+i,cat);v(main,'B'+i,nid);v(main,'F'+i,mid);
 if(j%2)fmt(main,'A'+i+':I'+i).fill=pale;
 ['D','E','F'].forEach((c,l)=>{ff(main,abc(2+l)+i,lookup(c,'$B'+i));ff(main,abc(6+l)+i,lookup(c,'$F'+i))});
 fmt(main,'A'+i+':I'+i).wrapText=true;fmt(main,'A'+i).rowHeight=47;
 for(let c of ['A','B','F'])fmt(main,c+i).horizontalAlignment='center';
 for(let c of ['B','C','E','F','G','I'])fmt(main,c+i).font=font('BCE'.includes(c)?teal:plum,c!='B'&&c!='F',c=='E'||c=='I'?11:10);
 for(let c of ['E','I']){ref(main,c+i).setNumberFormat((nid==='N36'&&c==='E')?nf:est);fmt(main,c+i).horizontalAlignment='right';fmt(main,c+i).fill=c=='E'?frost:lilac}
 if(nid==='N36')fmt(main,'E'+i).font=font(rust,true,11);
});
fmt(main,"A20").rowHeight=8;
v(main,"A21","空间布局与功能分区");fmt(main,'A21').font=font(ink,true,13);fmt(main,'A21').rowHeight=24;
info.layout.forEach(([cat,nb,uk],j)=>{
 let i=j+22;v(main,'A'+i,cat);fmt(main,'A'+i).font=font(ink,true);fmt(main,'A'+i).horizontalAlignment='center';fmt(main,'A'+i).rowHeight=43;
 for(let [a,tx,col] of [['B'+i+':E'+i,nb,frost],['F'+i+':I'+i,uk,lilac]]){
    let c=ref(main,a);c.merge();c.values=[[tx]];c.format.wrapText=true;c.format.fill=col;c.format.horizontalAlignment="left"
 }
});
fmt(main,'A25').rowHeight=7;
note(main,'A26','“逐栋清单”列明 168 项的用途、面积、图号和证据。仅周亦卿综合体育馆采用落成报道所列占地。参考建筑面积与占地不可相加。');
note(main,'A27','宁大 2026 年通知的主校区附件需验证码，未能确认最新版图身。所用底图、更新依据和分翼方法详见“面积口径”。',rust);
main.freezePanes.freezeRows(5);
base(m,[186,133,139,149,150,116,116,116],48,plum);
title(m,'A2','A2:H2','面积口径与地图复核');
note(m,'A3','单击蓝色链接查看相关资料。逐栋清单中两种地图的估值分开保留。');
bar(m,'A4:H4',['主题','说明','','','','来源一','来源二','来源三']);
info.method.forEach(([cat,desc,refs],j)=>{
 let i=5+j;v(m,'A'+i,cat);fmt(m,'A'+i).font=font(ink,true);let cell=ref(m,'B'+i+':E'+i);cell.merge();cell.values=[[desc]];cell.format.wrapText=true;
 fmt(m,'A'+i).rowHeight=desc.length>76?55:43;
 if(j%2===0)fmt(m,'A'+i+':H'+i).fill=pale;
 refs.split(' ').filter(Boolean).forEach((k,l)=>link(m,abc(5+l)+i,info.urls[k]))
});
fmt(m,'A20').rowHeight=10;
v(m,'A21','宁大相连教学楼的面积拆分');fmt(m,'A21').font=font(teal,true,13);fmt(m,'A21').rowHeight=24;
bar(m,'A22:H22',['楼群','整体占地（㎡）','六翼合计（㎡）','共用及余量（㎡）','轮廓','方位','用途依据',''],teal);
info.groups.forEach(([g,a,b,c,url],j)=>{
 let i=23+j;ref(m,'A'+i+':C'+i).values=[[g,a,b]];ff(m,'D'+i,'=B'+i+'-C'+i);ref(m,'B'+i+':D'+i).setNumberFormat(est);
 fmt(m,'A'+i+':D'+i).font=font(teal,true);fmt(m,'A'+i+':H'+i).fill=j?pale:frost;
 link(m,'E'+i,url);link(m,'F'+i,info.urls.main);link(m,'G'+i,info.urls['n40.0']);
});
note(m,'A25','六翼面积先按未取整值合计，再取整至 10 ㎡。余量含连廊、门楼和未划入的边缘等。整体占地与分栋结果请勿重复加总。');
note(m,'A26','各窗口以米计，向东为正 X，向北为正 Y。与对应轮廓相交后扣除内环。1–6 号原点为东经 121.63308°、北纬 29.91125°。');
note(m,'A27','7–12 号原点为东经 121.63308°、北纬 29.90718°。切分框为按各翼转折和总图相对位置选取的近似范围，楼翼占地取整至 50 ㎡。');
bar(m,'A28:H28',['楼翼','序号','西界 X（m）','东界 X（m）','南界 Y（m）','北界 Y（m）','占地（㎡）','方向'],teal);
info.boxes.forEach((q,j)=>{
 let i=j+29;ref(m,'A'+i+':F'+i).values=[[(j<6?'包玉刚':'包玉书')+' '+(j+1)+' 号楼',rows[j].id,...q]];
 ff(m,'G'+i,lookup("F","B"+i));ref(m,'G'+i).setNumberFormat(est);v(m,'H'+i,rows[j].note.split('。')[0]);fmt(m,'A'+i).rowHeight=23;
 if(j%2==0)fmt(m,'A'+i+':H'+i).fill=pale;
});
v(m,"A42","空间分区依据");fmt(m,'A42').font=font(ink,true,13);
info.layout.forEach(([cat,nb,uk,na,ma],j)=>{
 let i=43+j;v(m,'A'+i,cat);fmt(m,'A'+i).font=font(ink,true);
 if(j%2==0)fmt(m,'A'+i+':H'+i).fill=pale;
 [...na.split(' '),...ma.split(' ')].forEach((k,l)=>link(m,abc(l+1)+i,info.urls[k]));
});
m.freezePanes.freezeRows(4);
w.recalculate();
const check=await w.inspect({kind:'table',range:'功能对比!A5:I8',include:'values,formulas',tableMaxRows:4,tableMaxCols:9,maxChars:950}); console.log(check.ndjson);
const errors=await w.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#N/A|#NAME\\?|#NUM!|#NULL!',options:{useRegex:true,maxResults:10},maxChars:450}); console.log(errors.ndjson);
const getRow=id=>rows.find(r=>r.id===id);
for(let [j,pp] of info.pairs.entries()){let a=ref(main,'A'+(6+j)+':I'+(6+j)).values[0]; for(let t=1;t<3;t++){let r=getRow(pp[t]);for(let [off,key] of ['name','use','val'].entries())if(a[t*4-2+off]!==r[key])throw Error(pp[t]+' '+key+' '+a)}}
for(let [s,range,out] of [[main,'A1:I27','compare'],[d,'A1:J10','detail'],[d,'D87:K93','uk'],[m,'A1:H24','guide'],[m,'A25:H45','guide2'],[d,'N87:W91','links']]){
 let b=await w.render({sheetName:s.name,range,scale:1,format:'png'});await fs.writeFile(out+'.png',new Uint8Array(await b.arrayBuffer()))
}
let book=await SpreadsheetFile.exportXlsx(w);await book.save(outs+'/两校主要建筑对比.xlsx');

