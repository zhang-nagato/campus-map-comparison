import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
const path='/private/tmp/uni-area-20261222';
const dest='/Users/zhangqiyue/Desktop/room/outputs/01a29ba5-f330-7a41-950a-d5a4c7e31b69';
const x=JSON.parse(await fs.readFile(path+'/gfa.json','utf8'));
const {rows,pieces,projects}=x;
const workbook=Workbook.create();
const [sum,dt,pr,st]=['两校对比','楼栋明细','项目校准','分层与用地'].map(n=>workbook.worksheets.add(n));
const ink='#152E46', dk='#153A52', teal='#006D6B', dim='#486174', line='#A0BEC4', blue='#1A5EAC', lt='#E1F2EF', pale='#F1F6FA', white='#FFFFFF', faded='#EDFAF6', periwinkle='#EAF2FC';
const get=(ws,addr)=>ws.getRange(addr), cell=(ws,a,v)=>{get(ws,a).values=[[v]]}, fm=(ws,a,v)=>{get(ws,a).formulas=[['='+v]]}, font=(size,color,bold=false)=>({name:'Arial',size,color,bold}), format=(ws,a)=>get(ws,a).format;
const cols='ABCDEFGHIJKLMNOPQRSTUVWXYZ';
function title(ws,widths,until,label,lead,col){
  ws.showGridLines=false; ws.tabColor=col;
  const end=cols[widths.length-1];
  let z=format(ws,'A1:'+end+until);z.font=font(10,ink);z.verticalAlignment='center';z.rowHeightPx=28;
  widths.forEach((v,j)=>{format(ws,cols[j]+'1:'+cols[j]+until).columnWidthPx=v});
  format(ws,'A1').rowHeightPx=10;
  cell(ws,'B2',label); cell(ws,'B3',lead);
  const a=format(ws,'B2:'+end+'2');a.font=font(16,dk,true);a.rowHeightPx=38;a.borders={bottom:{style:'thin',color:line}};
  const b=format(ws,'B3:'+end+'3');b.rowHeightPx=32;b.font=font(10,dim);
  format(ws,'A4').rowHeightPx=7;
}
function head(ws,n,labels,color=dk){
  const s=get(ws,'B'+n+':'+cols[labels.length]+n);s.values=[labels];
  const f=s.format;f.fill=color;f.font=font(10,white,true);f.rowHeightPx=36;f.horizontalAlignment='center';f.wrapText=true;
}
const num=(ws,a,pattern='#,##0;[Red](#,##0);"-"')=>{get(ws,a).setNumberFormat(pattern);format(ws,a).horizontalAlignment='right'};
const inpt=(ws,a)=>{format(ws,a).font=font(10,blue);format(ws,a).fill=periwinkle};
const sub=(ws,r,end,txt)=>{cell(ws,'B'+r,txt);const f=format(ws,'B'+r+':'+end+r);f.rowHeightPx=34;f.font=font(12,teal,true);f.borders={bottom:{style:'thin',color:line}}};
const note=(ws,r,end,txt)=>{cell(ws,'B'+r,txt);const f=format(ws,'B'+r+':'+end+r);f.font=font(10,dim);f.rowHeightPx=27};
const wrap=(ws,addr)=>{format(ws,addr).wrapText=true};
const paleRows=(ws,start,end,last)=>{for(let r=start;r<=end;r+=2)format(ws,'B'+r+':'+last+r).fill=pale};
const check=(a,b,hint)=>{if(typeof a!=='number'||Math.abs(a-b)>.02)throw new Error(hint+' '+a+' <> '+b)};
const ranges=(a,tag)=>a.map((z,j)=>tag(z)?j+6:null).filter(Boolean);
const bounded=(name,col,rr)=>"'"+name+"'!"+col+rr[0]+':'+col+rr.at(-1);
const agg=(name,col,rr)=>{if(rr.length===1)return "'"+name+"'!"+col+rr[0];if(rr.at(-1)-rr[0]+1===rr.length)return 'SUM('+bounded(name,col,rr)+')';return 'SUM('+rr.map(t=>"'"+name+"'!"+col+t).join(',')+')'};
const dr=rows.length+5, pp=projects.length+5, ps=pieces.length+5;
title(st,[18,142,213,145,129,141,440,18,396],36,'分层体量与校园用地','基底有重叠时只计一次。楼群按各部分的投影面积和层数分别计量，施工外框内的露天空地按零层处理。','#547B8C');
head(st,5,['原编号','三维模型分区','分区占地（㎡）','楼层数','楼面合计（㎡）','模型依据']);
const basis={M59:'Stopford 楼局部有第 5 层，原索引统一写 4 层。',N36:'主馆和附属段以 5,100 ㎡为基准按图上占比分配。',N52:'按多边形划分南北体块，北部在本图中为单一体块。',N61:'按四个主体、二层架空连廊和未建区域拆分。'};
get(st,'B6:E'+ps).values=pieces.map(p=>[p.uid,p.name,p.area,p.stories]);
get(st,'F6:F'+ps).formulas=pieces.map((p,j)=>['=D'+(j+6)+'*E'+(j+6)]);
get(st,'G6:G'+ps).values=pieces.map(p=>[basis[p.uid]]);
paleRows(st,6,ps,'G');num(st,'D6:F'+ps);num(st,'E6:E'+ps,'0');inpt(st,'D6:E'+ps);
sub(st,19,'G','校园用地换算');
head(st,20,['学校','输入及计算','数值','单位','性质','取值说明']);
const land=[
 ['曼彻斯特大学','扣减前市区校园用地',x.areas[0],'㎡','上轮计算','主图用地、法洛菲尔德、四处宿舍及分散楼宇，已合并去重。'],
 ['曼彻斯特大学','原北校区转用地块',x.areas[1],'㎡','边界假设','假设 Sister 创新区的 8 公顷全部落在原校园图内。'],
 ['曼彻斯特大学','采用市区用地',null,'㎡','计算','结果随扣减地块变化，建筑清单维持本次所选范围。'],
 ['宁波大学','两校区总用地',x.areas[2],'亩','校方统计','主校区与梅山校区合计，另列的慈溪校区不计入。'],
 ['宁波大学','其中梅山校区',x.areas[3],'亩','校方统计','校区概况取约 528 亩，用于反算主校区面积。'],
 ['宁波大学','采用两校区总用地',null,'㎡','计算','按 1 公顷等于 15 亩换算。'],
 ['宁波大学','其中主校区',null,'㎡','计算','主校区面积由两校区合计扣除梅山。'],
 ['宁波大学','其中梅山校区',null,'㎡','计算','用于片区容积率估算。']];
get(st,'B21:G28').values=land;num(st,'D21:D28');inpt(st,'D21:D22');inpt(st,'D24:D25');
for(const [r,expr] of [[23,'D21-D22'],[26,'D24*10000/15'],[27,'D26-D28'],[28,'D25*10000/15']]){fm(st,'D'+r,expr);format(st,'B'+r+':G'+r).fill=r===23||r===26?lt:pale;}
format(st,'B21:G28').rowHeightPx=40;wrap(st,'G21:G28');
cell(st,'I20','统计口径及底图来源');format(st,'I20').font=font(10,teal,true);
get(st,'I21:I25').values=[['output/两校占地面积估算.md'],['https://oxfordroadcorridor.com/id-manchester/'],['https://www.scieng.manchester.ac.uk/innovation-academy/welcome/sister'],['https://www.nbu.edu.cn/xxgk/ndjj.htm'],['https://meishan.nbu.edu.cn/xqgk.htm']];
format(st,'I21:I25').font=font(9,dim);wrap(st,'I21:I25');
sub(st,30,'G','资料与处理方式');
note(st,31,'G','原始清单来自 output/校园三维对照_北区增补版/校园三维模型与建筑索引.zip 内的建筑索引.json 及配套三维模型。');
note(st,32,'G','索引主楼保留曼大 76 项、宁大 94 项。宁大另增补 N44。编号带加号的行为补入轮廓，名称带“合并”的行按同类同层汇总。');
note(st,33,'G','无楼层标签的配套，按模型高度除以约 3.3 米向下取整，最低取一层。维多利亚公园没有模型的宿舍参照相邻建筑取三层。');
note(st,34,'G','沿用上次范围，计入科创中心的项目规模。蒙民伟伉俪楼缺少可确认的独立轮廓，未另行加总。露天场地和孤立门廊不计建筑面积。');
note(st,35,'G','轮廓与部分楼层来自 © OpenStreetMap contributors，按 ODbL 提供。原始项目的高度假设与本次校准值均可在前两张明细表核对。');
cell(st,'I35','https://www.openstreetmap.org/copyright');
st.freezePanes.freezeRows(5);
title(pr,[18,90,266,121,120,128,123,418,18,360,360],pp+5,'项目面积校准','参考面积替换对应模型值。工程校园、宁大西区公寓及梅山全区在楼栋表中按模型面积比例分摊，每个项目只算一次。',teal);
head(pr,5,['组号','项目或单体','项目总量（㎡）','地下扣除（㎡）','模型小计（㎡）','调整额（㎡）','采用依据']);
get(pr,'B6:E'+pp).values=projects.map(p=>[p.key,p.name,p.total,p.under]);
get(pr,'H6:H'+pp).values=projects.map(p=>[p.why]);
get(pr,'J5:K5').values=[['面积来源','补充资料或地下口径']];
get(pr,'J6:K'+pp).values=projects.map(p=>[p.url,p.url2||null]);
paleRows(pr,6,pp,'H');num(pr,'D6:G'+pp);inpt(pr,'D6:E'+pp);
format(pr,'J5:K5').font=font(10,teal,true);format(pr,'J6:K'+pp).font=font(9,dim);
wrap(pr,'J6:K'+pp);wrap(pr,'C6:C'+pp);wrap(pr,'H6:H'+pp);format(pr,'B6:K'+pp).rowHeightPx=75;
note(pr,pp+2,'H','地下扣除栏留空表示没有可靠的分项数。此时暂用该项目总量近似地上面积，楼内存在未知地下空间时，估算容积率可能偏高。');
note(pr,pp+3,'H','英国部分资料为内部总面积（GIA）。各项目外墙、机房、架空层和地下空间的统计规则可能不同，仅用于修正模型体量。');
pr.freezePanes.freezeRows(5);
title(dt,[16,82,123,310,104,86,117,119,86,119,112,118,119,180,430,14,395],dr+1,'楼栋与附楼明细','面积均以平方米计。蓝底为输入，分层体量另见末页。各项目按模型楼面占比分摊，单栋分摊额不代表实测值。','#446795');
head(dt,5,['编号','片区','建筑或合并范围','基底面积','索引或\n估计层数','基底 × 层数','分层后面积','校准组','估算总面积','地下扣除','近似计容','未校准面积','层数来源','说明']);
get(dt,'B6:F'+dr).values=rows.map(r=>[r.uid,r.zone,r.name,r.foot,r.stories]);
get(dt,'I6:I'+dr).values=rows.map(r=>[r.group||null]);
get(dt,'N6:O'+dr).values=rows.map(r=>[r.basis,r.note]);
cell(dt,'Q5','轮廓或补充资料');format(dt,'Q5').font=font(10,teal,true);
get(dt,'Q6:Q'+dr).values=rows.map(r=>[r.source||null]);
paleRows(dt,6,dr,'O');num(dt,'E6:H'+dr);num(dt,'F6:F'+dr,'0');inpt(dt,'E6:F'+dr);num(dt,'J6:M'+dr);
format(dt,'Q6:Q'+dr).font=font(9,dim);
format(dt,'I6:I'+dr).horizontalAlignment='center';
format(dt,'I6:I'+dr).font=font(10,teal,true);
format(dt,'N6:N'+dr).horizontalAlignment='center';
format(st,'E21:F28').horizontalAlignment='center';
format(st,'G6:G'+ps).horizontalAlignment='center';
for(const c of ['D','N','O','Q'])wrap(dt,c+'6:'+c+dr);
format(dt,'B6:Q'+dr).rowHeightPx=45;
format(dt,'J6:J'+dr).fill=faded;format(dt,'L6:L'+dr).fill=lt;
const wide=s=>Array.from(s).reduce((t,q)=>t+(q.charCodeAt(0)>127?1:.56),0);
rows.forEach((r,j)=>{
  const n=j+6, height=Math.max(45,Math.ceil(wide(r.note)/28)*19+7,Math.ceil(wide(r.name)/20)*19+7,Math.ceil(wide(r.source)/28)*18+7);
  if(height>45)format(dt,'D'+n).rowHeightPx=height;
  if(j===0||rows[j-1].k!==r.k){format(dt,'B'+n+':O'+n).borders={top:{style:'medium',color:teal}}}
  if(pieces.some(p=>p.uid===r.uid)){format(dt,'F'+n).fill='#FCEBD1';format(dt,'F'+n).font=font(10,'#7E4B0E',true)}
});
get(dt,'G6:H'+dr).formulas=rows.map((r,j)=>{
 const n=j+6, rr=ranges(pieces,a=>a.uid===r.uid);
 return ['=E'+n+'*F'+n,rr.length?'='+agg(st.name,'F',rr):'=G'+n];
});
get(pr,'F6:G'+pp).formulas=projects.map((p,j)=>['='+agg(dt.name,'H',ranges(rows,r=>r.group===p.key)),'=D'+(j+6)+'-F'+(j+6)]);
const grpRef=(j,col)=>"'项目校准'!"+col+'$'+j;
get(dt,'J6:J'+dr).formulas=rows.map((r,j)=>{
 if(!r.group)return ['=H'+(j+6)];
 const n=projects.findIndex(p=>p.key===r.group)+6;
 return ['='+grpRef(n,'D')+(ranges(rows,v=>v.group===r.group).length===1?'':'*H'+(j+6)+'/'+grpRef(n,'F'))];
});
for(const [j,r] of rows.entries()){
 if(!r.group)continue;
 const n=projects.findIndex(p=>p.key===r.group)+6;
 const cellE=grpRef(n,'E');
 fm(dt,'K'+(j+6),'IF(ISNUMBER('+cellE+'),'+cellE+'*H'+(j+6)+'/'+grpRef(n,'F')+',"")');
}
get(dt,'L6:M'+dr).formulas=rows.map((r,j)=>['=J'+(j+6)+'-SUM(K'+(j+6)+')','=IF(I'+(j+6)+'="",H'+(j+6)+',0)']);
dt.freezePanes.freezeRows(5);dt.freezePanes.freezeColumns(2);
title(sum,[18,165,127,128,142,140,117,128,130],37,'两校总建筑面积与容积率估算','2026 年 12 月 22 日    /    曼彻斯特大学市区主要片区与宁波大学主校区、梅山校区    /    建筑边界沿用北区增补版',dk);
head(sum,5,['学校','校园用地\n万㎡','建筑占地\n万㎡','总建筑面积\n万㎡','近似计容面积\n万㎡','估算容积率','等效地上层数','建筑覆盖率']);
const labels=['曼彻斯特大学','宁波大学'];
for(const [i,t] of labels.entries()){
 const n=i+6;cell(sum,'B'+n,t);
 const [a,b]=i?[16,17]:[12,15];
 const cv=['分层与用地!D'+(i?26:23)+'/10000',...['C','F','H'].map(c=>'SUM('+c+a+':'+c+b+')/10000'),'F'+n+'/C'+n,'F'+n+'/D'+n,'D'+n+'/C'+n];
 get(sum,'C'+n+':I'+n).formulas=[cv.map(f=>'='+f)];
}
format(sum,'B6:I7').rowHeightPx=44;format(sum,'B6:I7').fill=pale;format(sum,'B6:I7').font=font(12,ink,true);
for(const c of ['E','G']){format(sum,c+'6:'+c+'7').fill=lt;format(sum,c+'6:'+c+'7').font=font(14,teal,true)}
num(sum,'C6:F7','0.00');num(sum,'G6:H7','0.00');num(sum,'I6:I7','0.0%');
note(sum,8,'I','近似计容面积取估算总建筑面积扣除可识别地下部分。容积率按近似计容面积除以校园用地计算，等效地上层数则除以建筑占地。');
format(sum,'A9').rowHeightPx=8;
sub(sum,10,'I','从模型到项目校准   /   分区面积，单位为㎡');
head(sum,11,['片区','建筑占地','基底 × 层数','分层后面积','校准后总面积','地下扣除','近似计容面积','未校准部分']);
const regions=Object.keys(x.zones);
for(const [j,k] of regions.entries()){
  const n=12+j;cell(sum,'B'+n,x.zones[k]);
  const rr=ranges(rows,r=>r.k===k);
  if(rr.at(-1)-rr[0]+1!==rr.length)throw Error(k);
  get(sum,'C'+n+':I'+n).formulas=[['E','G','H','J','K','L','M'].map(c=>c==='K'&&!rr.some(a=>projects.find(p=>p.key===rows[a-6].group)?.under)?'=IF(COUNT('+bounded(dt.name,c,rr)+')=0,"",SUM('+bounded(dt.name,c,rr)+'))':'=SUM('+bounded(dt.name,c,rr)+')')];
}
num(sum,'C12:I17');paleRows(sum,12,17,'I');format(sum,'B12:I17').rowHeightPx=29;
format(sum,'F12:F17').font=font(10,teal,true);format(sum,'B16:I16').borders={top:{style:'thin',color:line}};
note(sum,18,'I','地下栏空白表示缺少可靠分项。地下未单列的项目暂用总量估算地上面积。零星地下室可能漏算，地上停车楼和连廊按模型计入。');
format(sum,'A19').rowHeightPx=7;
sub(sum,20,'I','敏感性分析   /   仅调整缺少项目面积校准的部分');
cell(sum,'B21','假设浮动幅度');cell(sum,'C21',.10);num(sum,'C21','0%');inpt(sum,'C21');cell(sum,'D21','  保持用地、已校准的项目与地下扣除量不变。下表为假设情景，不能当作测量误差区间。');format(sum,'D21').font=font(10,dim);
head(sum,22,['学校','未校准部分\n万㎡','较低总面积\n万㎡','基准总面积\n万㎡','较高总面积\n万㎡','较低容积率','基准容积率','较高容积率'],teal);
for(const [i,t] of labels.entries()){
 const n=i+23,q=i+6;
 const vals=[i?'SUM(I16:I17)/10000':'SUM(I12:I15)/10000','E'+q+'-C'+n+'*$C$21','E'+q,'E'+q+'+C'+n+'*$C$21','(F'+q+'-C'+n+'*$C$21)/C'+q,'G'+q,'(F'+q+'+C'+n+'*$C$21)/C'+q];
 get(sum,'B'+n+':I'+n).formulas=[['B'+q,...vals].map(d=>'='+d)];
}
num(sum,'C23:I24','0.00');paleRows(sum,23,24,'I');format(sum,'B23:I24').rowHeightPx=30;
format(sum,'A25').rowHeightPx=7;sub(sum,26,'I','如何理解估算值');
const notes=[
 ['范围','曼大包括牛津路等主图楼宇、法洛菲尔德、维多利亚公园四处宿舍及丁斯盖特图书馆，部分宿舍由第三方运营。'],
 ['','宁大包括东、西、北区、学生二村和梅山，未计科技学院慈溪校区。科创中心依据项目规模计算，施工进度未逐楼确认。'],
 ['校准','有分层模型的楼宇按各段基底乘层数相加。存在可靠项目总量时，以项目总量替代同组模型面积，避免重复。'],
 ['局限','地区间建筑面积规则有差异，未知的地下层、挑空和退台会影响结果。此处容积率供校园整体比较，不能代替规划审批指标。'],
 ['复算','调整蓝色输入可复算。楼栋表橙色层数仅作原始对照，此类建筑的分段面积和楼层应在“分层与用地”表中修改。']];
notes.forEach(([label,s],j)=>{let n=j+27;if(label)cell(sum,'B'+n,label);cell(sum,'C'+n,s);format(sum,'B'+n).font=font(10,teal,true);format(sum,'C'+n+':I'+n).font=font(10,dim);format(sum,'B'+n).rowHeightPx=30});

format(pr,'G6:G'+pp).fill='#F5F6F9';
const rec=()=>workbook.recalculate();
const val=(ws,a)=>get(ws,a).values[0][0];
rec();
for(const [j,v] of ['MAVR','NS'].entries()){let n=6+j;console.log(v,JSON.stringify(get(sum,'B'+n+':I'+n).values));check(val(sum,'E'+n)*1e4,x.stats[v].gfa,v+' gfa');check(val(sum,'F'+n)*1e4,x.stats[v].above,v+' above');check(val(sum,'C'+(23+j))*1e4,x.stats[v].uncal,v+' test');}
cell(sum,'C21',.15); rec();check(val(sum,'D23')*10000,x.stats.MAVR.gfa-.15*x.stats.MAVR.uncal,'test edit');
cell(sum,'C21',.10);rec();
for(const [i,r] of rows.entries()){check(val(dt,'L'+(i+6)),r.above,'row '+r.uid)}
console.log((await workbook.inspect({kind:'table',range:"两校对比!B5:I7",include:'values,formulas',tableMaxRows:3,tableMaxCols:8,maxChars:650})).ndjson);
console.log((await workbook.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:6},maxChars:350})).ndjson);
for(const [sheet,rg,fn,scale] of [[sum,'A1:I31','sum',1],[dt,'A1:O14','det',.76],[pr,'A1:H13','proj',.9],[st,'A1:G28','parts',.84]]){
 const png=await workbook.render({sheetName:sheet.name,range:rg,scale,format:'png'});
 await fs.writeFile(path+'/'+fn+'.png',new Uint8Array(await png.arrayBuffer()));
}
await fs.mkdir(dest,{recursive:true});
await (await SpreadsheetFile.exportXlsx(workbook)).save(dest+'/两校总建筑面积与容积率估算.xlsx');
console.log('saved');
