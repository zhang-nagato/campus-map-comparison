import fs from "node:fs/promises";
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const pick=async key=>JSON.parse(await fs.readFile(key+".json","utf8"));
const rows=await pick('rows'),cats=await pick('cats'),urls=await pick('sources');
const outs="/Users/zhangqiyue/Desktop/room/outputs/manchester-columbia-20261222";await fs.mkdir(outs,{recursive:true});
const w=Workbook.create(),m=w.worksheets.add("功能对照"),d=w.worksheets.add("建筑清单"),g=w.worksheets.add("口径与来源");
const ink="#152F46", ocean="#145C75", teal="#08665E", plum="#593C77",muted="#40576B", pale="#F1F6F9", frost="#EAF5F3",lilac="#F3EFF8",rust="#91481D",cream="#FFF1DF",blue="#115D95",paper="#FFFFFF";
const ref=(s,a)=>s.getRange(a),fmt=(s,a)=>ref(s,a).format,v=(s,a,x)=>ref(s,a).values=[[x]],ff=(s,a,x)=>ref(s,a).formulas=[[x]],abc=i=>String.fromCharCode(65+i);
const font=(color=ink,bold=false,size=10,italic=false)=>({name:"Helvetica Neue",size,bold,color,italic});
function base(s,cols,n,color){
    s.showGridLines=false;s.tabColor=color;
    let all=s.getRangeByIndexes(0,0,n,cols.length);all.format.font=font();all.format.verticalAlignment='center';all.format.rowHeight=29;
    cols.forEach((x,j)=>{s.getRangeByIndexes(0,j,1,1).format.columnWidthPx=x});
    fmt(s,'A1').rowHeight=8;
}
function title(s,a,b,t){let c=fmt(s,a);v(s,a,t);c.font=font(ink,true,15);c.rowHeight=29;fmt(s,b).borders={bottom:{style:'thin',color:ocean}}}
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
 if(h==='data.cityofnewyork.us')return '纽约市轮廓';
 if(uri===urls.C)return "晨边高地校图";
 if(uri===urls.V)return "曼哈顿维尔";
 if(uri===urls.H)return "医学中心地图";
 if(h.includes('gocolumbialions'))return "哥大体育";
 if(h.includes('operations.cufo'))return "哥大设施目录";
 if(h.includes('columbia.edu'))return h.includes('housing')||h.includes('residential')?'哥大住宿':h.includes('cuimc')?'哥大医学中心':h.includes('business')?'哥大商学院':'哥大官网';
 if(h.endsWith('manchester.ac.uk'))return h.includes('library')?'曼大图书馆':h.includes('museum')?'曼大博物馆':h.includes('staffnet')?'曼大通告':h.includes('sport.')?'曼大体育':h.includes('documents')?'曼大文件':'曼大官网';
 return h.includes('zjol')?'浙江在线':h.includes('cnnb')?'宁波报业':h.includes('nbyz')?'政府项目表':h.includes('aqa.org')?'AQA 官网':h.includes('prospects')?'机构登记地址':h.includes('students.com')?'宿舍运营方':'相关资料'
}
function link(s,addr,url,label){
 if(!url) return;
 if(url.length>252||!url.startsWith("https://"))throw Error(url);
 const l=label||sourceLabel(url);
 ff(s,addr,'=HYPERLINK("'+url.replaceAll('"','""')+'","'+l+'")');let st=fmt(s,addr);st.font=font(blue);st.horizontalAlignment='center';
}

const end=rows.length+5, nf='#,##0',est='"约 "#,##0';
base(d,[16,74,122,146,246,294,118,135,95,126,132,148,125,105,110,306,212,76,130,128,128,128,128,128],end,teal);
title(d,'B2','B2:X2','曼彻斯特大学与哥伦比亚大学  /  主要建筑清单');
note(d,'B3','按校名、功能或校区筛选。绿色列为估算占地，留空的五项仅提供建筑面积。横向滚动可查看原始资料。');
note(d,'B4','面积单位为平方米。参考建筑面积可能涵盖多个楼层或多栋楼。相连分区、合并轮廓和历史设施请结合范围说明阅读。');
let headers=['索引','学校','校区或片区','建筑名称','具体用途','估算占地 (㎡)','占地依据','主功能','对象范围','参考建面 (㎡)','建面口径','原值 (ft²)','曼大图号','图格或分图','范围、别名与使用状态','轮廓标识','来源号','资料 1','资料 2','资料 3','资料 4','轮廓 1','轮廓 2'];
ref(d,'B5:X'+end).values=[headers,...rows.map(r=>[r.id,r.school,r.zone,r.name,r.use,r.val,r.method,r.cls,r.kind,r.gfa,r.gfat||null,r.sf,r.number||null,r.cell,r.note||null,r.shape,r.id,...Array(6).fill(null)])];
const tab=d.tables.add('B5:X'+end,true,'CampusInventory');tab.style="TableStyleLight1";tab.showBandedRows=false;tab.showFilterButton=true;
bar(d,'B5:X5',headers);fmt(d,'R5:X5').fill=ocean;
fmt(d,"G5:H5").fill=teal;fmt(d,"K5:M5").fill="#795733";fmt(d,'B5').rowHeight=32;
fmt(d,"B6:X"+end).wrapText=true;fmt(d,"B6:X"+end).rowHeight=42;
for(let c of ["B","C","D","H","I","J","N","O","R"])fmt(d,c+6+":"+c+end).horizontalAlignment="center";
for(let c of ["G","K","M"]){fmt(d,c+6+":"+c+end).horizontalAlignment="right";ref(d,c+6+":"+c+end).setNumberFormat(c=="G"?est:nf)}
fmt(d,'E6:E'+end).font=font(ink,true);fmt(d,'G6:G'+end).font=font(teal,true,11);fmt(d,'P6:Q'+end).font=font(muted);fmt(d,'K6:K'+end).font=font(rust,true);
rows.forEach((r,j)=>{
 const i=j+6,ma=r.id.startsWith("M");
 if(j%2)fmt(d,'B'+i+':X'+i).fill=pale;
 for(const str of ['B'+i+':C'+i,'R'+i]){fmt(d,str).fill=ma?frost:lilac;fmt(d,str).font=font(ma?teal:plum,true)}
 fmt(d,'I'+i).fill=cats[r.cls][0];fmt(d,'I'+i).font=font(['生活','体育'].includes(r.cls)?'#0C2935':paper,true);
 if(!r.val){let a=fmt(d,'G'+i+':H'+i);a.fill=cream;a.font=font(rust,true)}
 if(r.sf) ff(d,'K'+i,"=ROUND(M"+i+"*'口径与来源'!$C$5,0)");
 if((r.gfat||'').startsWith("约"))ref(d,'K'+i).setNumberFormat(est);
 if((r.note||'').length>33 || r.name.length>39 || r.shape.length>32)fmt(d,"B"+i).rowHeight=57;
 for(let [k,t] of r.sources.entries())link(d,abc(18+k)+i,t);
 for(let [k,t] of r.edges.entries())link(d,abc(22+k)+i,t);
});
d.freezePanes.freezeRows(5);d.freezePanes.freezeColumns(3);
base(g,[16,178,653,160,160,160],24,ocean);
title(g,'B2','B2:F2','测算方法与原始资料');
note(g,'B3','各项来源见建筑清单右侧。点击蓝字打开校图、楼宇网页或原始轮廓。整理于 2026 年 12 月 22 日。');
bar(g,'B4:F4',['字段','取值与适用范围','资料一','资料二','资料三']);
v(g,'B5','每平方英尺折合 ㎡');v(g,'C5',0.09290304);ref(g,'C5').setNumberFormat("0.00000000");fmt(g,"C5").horizontalAlignment='left';fmt(g,'C5').font=font(teal,true,11);
const doc=[
 ['曼彻斯特大学','牛津路、萨克维尔街为主，另列丁斯盖特的特藏图书馆和法洛菲尔德体育中心。M80、M81 是原北校区旧址。',['M','G']],
 ['哥伦比亚大学','主图并列晨边高地与曼哈顿维尔。另绘欧文医学中心、贝克体育区。晨边高地旧版平面图与设施目录互相核对。',['C','V','U']],
 ['医学与体育设施','医学中心分图含合作医院和研究机构。贝克体育区只测建筑轮廓，室外球场和码头不计入单体。',['H','B']],
 ['估算占地','采用校方图形、纽约市建筑轮廓及 OpenStreetMap。将经纬度转换为局部米制坐标，计算建筑地面投影的多边形面积，减去已标出的内院及重叠部分，取整到 10 ㎡。',['G','N','O']],
 ['误差来源','建筑连通处、平台、雨棚和各数据源更新日期均会影响面积。取整位数不代表测绘精度。本表不用于确权、估价或工程测量。',[]],
 ['参考建面','哥大以公开的总建筑面积为主，按 C5 换算并取整。曼大部分资料为 GIA，即各层内部总面积。占地与建面分别列出，空白表示无可核数据或不适用。',['U']],
 ['仅列建面','C20、C21、C23、C29、C35 为地下或相连设施，缺乏可独立测量的地面边界。图上以空心圈定位，占地栏留空，不按零处理。',[]],
 ['合并与拆分','相连分区按校图分栋并参照公开轮廓拆分。两翼合计、合并轮廓只记一项，局部轮廓只代表所标楼体。C53 与 C54 的 492,000 ft² 仅在 C53 记一次。',[]],
 ['功能和身份','主功能与图上着色一致。文博涵盖图书、博物馆及文化空间，生活涵盖住宿、餐饮和活动。历史建筑及合作或邻近设施均可用对象范围列单独筛选。',[]],
 ['定位与图号','图格参照主图列 A 至 F、行 1 至 6，每格 360 米。分图直接列片区。M 和 C 为本项目编号，另保留曼大校图的原编号。',[]],
 ['轮廓标识','W 和 R 是开放地图的路段或关系要素，标识附版本或日期时可从历史记录查验。BIN 和 DoITT 为纽约市建筑或轮廓标识。校图要素为曼大官方地图对象号。',['O','N','G']],
 ['底图署名','© OpenStreetMap contributors，按 ODbL 许可使用。纽约市轮廓来自 NYC Open Data 的 Building Footprints。校图用于辨识建筑与功能。',['O','N']],
 ['统计范围','设施项目包括楼群、相连单元与合作设施。功能对照中的项数为选取样本，不能据此推算学校的全部楼宇数、校园土地面积或容积率。',[]]
];
doc.forEach(([t,desc,src],j)=>{let i=j+6;v(g,"B"+i,t);v(g,"C"+i,desc);fmt(g,"C"+i).wrapText=true;fmt(g,"B"+i).font=font(ink,true);fmt(g,"B"+i).rowHeight=desc.length>=82?55:43;if(j%2===0)fmt(g,'B'+i+':F'+i).fill=pale;src.forEach((k,t)=>link(g,abc(3+t)+i,urls[k],({M:'曼大校园图',G:'曼大建筑轮廓',C:'晨边高地平面图',V:'曼哈顿维尔图',H:'医学中心地图',B:'贝克体育区',U:'哥大设施目录',N:'纽约市建筑轮廓',O:'OpenStreetMap'})[k]))});
g.freezePanes.freezeRows(4);

base(m,[16,103,72,202,226,113,72,205,226,113],29,ocean);
title(m,'B2','B2:J2','曼彻斯特大学与哥伦比亚大学  /  功能与空间对照');
note(m,'B3','每类各取一例。占地为地面轮廓估算，单位为平方米。建筑清单包含用途、片区、轮廓与出处，清单中的编号可在配套地图中查找。');
bar(m,'B5:J5',['主功能','索引','曼彻斯特大学','具体用途','估算占地','索引','哥伦比亚大学','具体用途','估算占地']);
fmt(m,'B4').rowHeight=6;fmt(m,'C5:F5').fill=teal;fmt(m,'G5:J5').fill=plum;
const lookup=(col,key)=>"=INDEX('建筑清单'!$"+col+"$6:$"+col+"$"+end+",MATCH("+key+",'建筑清单'!$B$6:$B$"+end+",0))";
const pair=[['M08','C28'],['M69','C26'],['M29','C01'],['M48','C03'],['M84','C98'],['M36','C02'],['M59','C79']];
pair.forEach(([a,b],j)=>{
 let i=6+j,cat=Object.keys(cats)[j];
 v(m,'B'+i,cat);v(m,'C'+i,a);v(m,'G'+i,b);
 if(j%2)fmt(m,'B'+i+':J'+i).fill=pale;
 ['E','F','G'].forEach((c,l)=>{ff(m,abc(3+l)+i,lookup(c,'$C'+i));ff(m,abc(7+l)+i,lookup(c,'$G'+i))});
 fmt(m,'B'+i+':J'+i).wrapText=true;fmt(m,'B'+i).rowHeight=53;
 for(let c of ['B','C','G'])fmt(m,c+i).horizontalAlignment='center';
 for(let c of ['C','D','F','G','H','J'])fmt(m,c+i).font=font('CDF'.includes(c)?teal:plum,c!='C'&&c!='G',c=='F'||c=='J'?11:10);
 for(let c of ['F','J']){ref(m,c+i).setNumberFormat(est);fmt(m,c+i).horizontalAlignment='right';fmt(m,c+i).fill=c=='F'?frost:lilac}
 fmt(m,'B'+i).fill=cats[cat][0];fmt(m,'B'+i).font=font(['生活','体育'].includes(cat)?'#0C2935':paper,true)
});
fmt(m,"B13").rowHeight=8;
v(m,'B14','清单收录情况');fmt(m,'B14').font=font(ink,true,13);fmt(m,'B14').rowHeight=24;
bar(m,'B15:J15',['主功能','曼大','收录项目数','有估算占地','仅列建面','哥大','收录项目数','有估算占地','仅列建面']);
fmt(m,'C15:F15').fill=teal;fmt(m,'G15:J15').fill=plum;
const dataset=col=>"'建筑清单'!$"+col+"$6:$"+col+"$"+end;
Object.keys(cats).forEach((k,j)=>{
 let i=16+j;
 ff(m,'B'+i,'=B'+(j+6));
 fmt(m,'B'+i+':J'+i).horizontalAlignment='center';fmt(m,'B'+i).rowHeight=21;
 if(j%2)fmt(m,'B'+i+':J'+i).fill=pale;
 for(let [a,b,c,z] of [['D','E','F','$D$5'],['H','I','J','$H$5']]){
 const start="=COUNTIFS("+dataset("C")+","+z+","+dataset("I")+",$B"+i;
 ff(m,a+i,start+")");ff(m,b+i,start+","+dataset("G")+',">0")');ff(m,c+i,"="+a+i+"-"+b+i)
 }
});
v(m,'B23','合计');for(const k of "DEFHIJ")ff(m,k+23,"=SUM("+k+"16:"+k+"22)");
fmt(m,"B23:J23").borders={top:{style:'thin',color:ocean}};fmt(m,"B23:J23").font=font(ink,true,11);fmt(m,'B23:J23').horizontalAlignment='center';
note(m,'B24','统计对象含楼群、连体楼分区、合作设施和原北校区旧址。两校样本覆盖不同，不能由各类数量直接推断总体功能占比。');
fmt(m,'B25').rowHeight=7;
v(m,'B26','空间布局');fmt(m,'B26').font=font(ink,true,13);fmt(m,'B26').rowHeight=24;
note(m,'B27','曼大沿牛津路展开。工程教学与科研相邻，图书馆、博物馆和学生服务沿街分布，医学楼接近医院，主要校队场地另设于法洛菲尔德。',teal);
note(m,'B28','哥大晨边高地以广场和草坪为中心，宿舍沿周边街道分布。曼哈顿维尔汇集商学、脑科学和艺术设施，医学与校队训练各有独立片区。',plum);
m.freezePanes.freezeRows(5);
w.recalculate();
console.log((await w.inspect({kind:'table',range:'功能对照!B19:J23',include:'values,formulas',tableMaxRows:5,tableMaxCols:9,maxChars:950})).ndjson);
console.log((await w.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#N/A|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10},maxChars:450})).ndjson);
console.log('counts',ref(m,'D23:J23').values);
let values=ref(d,'B6:X190').values;
for(const [i,k] of rows.entries())if(values[i][9]!==k.gfa && (k.gfa||values[i][9]))throw Error(k.id+' conversion '+values[i][9]);
for(let [j,pp] of pair.entries()){let a=ref(m,'B'+(6+j)+':J'+(6+j)).values[0];for(let t=0;t<2;t++){let r=rows.find(k=>k.id===pp[t]);for(let [off,key] of ['name','use','val'].entries())if(a[t*4+2+off]!==r[key])throw Error(pp[t]+' '+key+' '+a)}}
for(let [s,range,out] of [[m,'A1:J28','overview'],[d,'A1:K10','records'],[d,'F108:O114','gfa'],[g,'A1:F18','info'],[d,'Q108:X114','links']]){
 let b=await w.render({sheetName:s.name,range,scale:1,format:'png'});await fs.writeFile(out+'.png',new Uint8Array(await b.arrayBuffer()))
}
await (await SpreadsheetFile.exportXlsx(w)).save(outs+'/曼大与哥大主要建筑对照.xlsx');
