import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
const path='/private/tmp/campus-recalc-final-2212';
const dest='/Users/zhangqiyue/Desktop/room/outputs/01a29ba5-f330-7a41-950a-d5a4c7e31b69';
const x=JSON.parse(await fs.readFile(path+'/revised.json','utf8'));
const {main,other,areas,regions}=x;
const workbook=Workbook.create();
const [sum,dt,pr,st]=['重算结果','建筑索引','补绘轮廓','用地与参数'].map(n=>workbook.worksheets.add(n));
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

const mr=main.length+5, nr=other.length+5;
const f1=n=>main.findIndex(r=>r.uid===n)+6;
const width=s=>Array.from(s||'').reduce((t,q)=>t+(q.charCodeAt(0)>127?1:.56),0);
const center=(ws,o)=>format(ws,o).horizontalAlignment='center';
const outNum=(ws,addr)=>{format(ws,addr).font=font(10,teal,true);format(ws,addr).fill=lt;num(ws,addr);};
const series=(ws,c,rs,fn)=>{get(ws,c+'6:'+c+(5+rs.length)).formulas=rs.map((v,i)=>['='+fn(v,i+6)]);};
const loc=(i,c)=>"'用地与参数'!$"+c+'$'+i;
const rawsrc='两校校园平面地图对比_终版.html';
title(st,[18,153,134,128,129,134,150,145,415],37,'校园用地与估算参数','同图内按米制边界求并集。不同图幅各自计算，再按学校相加。展示框、阴影、水印与功能底色均不作地块边界。',teal);
head(st,5,['图幅','外环面积合计\n㎡','地块间重叠\n㎡','完整内孔\n㎡','图内净用地\n㎡','界外建筑补入\n㎡','计入用地\n㎡','边界说明']);
const landNotes={
 N:'四块底色相交处只算一次。第五餐厅及部分生活配套越界，仅补超出的投影。',
 S:'梅山单独计量，以图内独立校界为准。',
 M:'北片同时有索引内楼宇和历史楼宇，图中缺少更新区独立界线，保留整块。补入界外楼宇基底。',
 A:'按法洛菲尔德校界，含图中住宿区与运动场地。',
 R:'图中未给独立用地边界，只按约翰·赖兰兹图书馆建筑基底计入。'
};
get(st,'B6:E10').values=areas.map(v=>[v.name,v.outer,Math.max(0,v.dup),v.holes]);
get(st,'G6:G10').values=areas.map(v=>[v.outside]);
get(st,'I6:I10').values=areas.map(v=>[landNotes[v.region]]);
series(st,'F',areas,(v,n)=>'C'+n+'-D'+n+'-E'+n);
series(st,'H',areas,(v,n)=>'F'+n+'+G'+n);
paleRows(st,6,10,'I');num(st,'C6:H10','#,##0.0;[Red](#,##0.0);"-"');outNum(st,'H6:H10');wrap(st,'I6:I10');format(st,'B6:I10').rowHeightPx=55;
sub(st,12,'H','楼层估计与单项资料');
head(st,13,['参数','取值','单位','依据或用法']);
const params=[
 ['生活类层高',x.hper,'米 / 层','取文件中有楼层和高度的住宿类建筑之比的中位数。修改此值可以试算不同层高。'],
 ['高度取整间隔',.5,'米','先将图示高度归至最近的半米，减小矢量坐标取整引起的楼层跳变。'],
 ['连廊折算层数',3,'层','教学楼及学生二村连廊按三层有效楼面估，未把架空层视作整层。'],
 ['公共平台折算层数',2,'层','包玉刚楼公用部分按两层估，覆盖门厅、连廊和平台。'],
 ['疑似餐厅层数',3,'层','主校区西侧最大生活类轮廓暂按餐厅估计，参照 N38、N39、N40 和 N95。'],
 ['N75 与 N76',x.pair,'㎡','N75 备注有两栋楼的合计面积，按模型楼面占比分配。'],
 ['阴影 1 位移系数',x.scale[0],'米 / 米','索引楼高与同形阴影的质心位移之比取倒数，按样本中位数计。'],
 ['阴影 2 位移系数',x.scale[1],'米 / 米','第一至第三层阴影只辅助补绘生活类楼高估计，不作面积输入。'],
 ['阴影 3 位移系数',x.scale[2],'米 / 米','图高为三个位移对对应系数的最小二乘拟合结果。'],
 ['位移系数平方和',null,'无量纲','用于计算图高。阴影长度与建筑实测高度无直接对应关系。']
];
get(st,'B14:E23').values=params;fm(st,'C23','SUMSQ(C20:C22)');inpt(st,'C14:C18');num(st,'C14:C15','0.0');num(st,'C16:C19');num(st,'C20:C23','0.000000');
format(st,'B14:D23').rowHeightPx=29;format(st,'E14:I23').font=font(10,dim);
sub(st,25,'H','数据范围和复核方法');
const trace=[
 '唯一数据源为 '+rawsrc+' 中的 ITEMS 原始记录、对照说明及五幅 SVG。未读取顶部五项估算作为输入。',
 '页面说明中的记录总数未同步更新。实际索引有 184 项，其中 182 项能定位。N44 与 N62 仅在索引出现。',
 '用地来自米制校园底色。未细分的北部更新地块仍在曼大校界内。界外建筑仅计基底，附属空地可能低估。',
 '建筑取 b-shape 与 supp-areas。扣除内院与交叠，忽略重复斜纹、阴影、灰色背景建筑及医学楼群矩形底衬。',
 'N36 按矢量图记录基底。N48 北翼已落图。N61 项目总量已含连接部分。M76 按制图说明与 N100 同列附属酒店。',
 '住宿类层高用 high ÷ floors 的中位数。三组阴影按形状和位置配对，按编号排序后，奇数序位 78 项估计位移系数，偶数序位 77 项复核。',
 '155 个同形匹配样本中，154 个的反推高度与索引高度相差不足 0.2 米。N100 为例外。此检验仅验证图示关系，无法确认实际楼层。',
 '蓝底单元格可复算。没有可靠分项数据的地下空间、建筑挑空、设备夹层和架空连接都会影响面积，结果适合比较图内建筑规模。',
 '原始轮廓参考 © OpenStreetMap 贡献者及文件所附校方地图。原件 SHA-256 指纹如下。',
 x.digest
];
trace.forEach((s,i)=>note(st,26+i,'I',s));
title(dt,[16,78,116,313,100,102,105,65,110,113,112,145,438,92,95,17,367,118,116],mr+2,'建筑索引   /   184 项','基底取自终版轮廓。原占地只供核对，单项面积仅用于范围匹配的楼宇。蓝底层数可以修改，校准项目仍采用文件给出的面积。','#385A88');
head(dt,5,['编号','图幅','楼宇或项目名称','原占地\n㎡','图形面积\n㎡','净计入占地\n㎡','楼层','单项资料\n㎡','基底 × 层数\n㎡','计入楼面\n㎡','采用方式','本次处理或索引备注','索引楼高\n米','阴影反推\n米']);
get(dt,'B6:I'+mr).values=main.map(v=>[v.uid,regions[v.region],v.name,v.ref,v.gross,v.foot,v.floors,v.reported]);
get(dt,'L6:O'+mr).values=main.map(v=>[v.source,v.comment,v.height,v.shadow]);
get(dt,'Q5:S5').values=[['原始层数依据','原索引用途','原占地 × 层数']];format(dt,'Q5:S5').font=font(10,teal,true);
get(dt,'Q6:R'+mr).values=main.map(v=>[v.hb,v.usage]);
const sFirst=f1('N75'), sLast=f1('N76');
series(dt,'J',main,(v,n)=>v.inc?'G'+n+'*H'+n:'""');
series(dt,'K',main,(v,n)=>{
 if(!v.inc)return '""';
 if(v.source==='合并面积')return loc(19,'C')+'*J'+n+'/SUM(J$'+sFirst+':J$'+sLast+')';
 if(v.source==='单体或项目')return 'I'+n;
 return 'J'+n;
});
series(dt,'S',main,(v,n)=>v.ref?'E'+n+'*H'+n:'""');
paleRows(dt,6,mr,'O');num(dt,'E6:K'+mr);num(dt,'N6:O'+mr,'0.0');num(dt,'S6:S'+mr);center(dt,'L6:L'+mr);center(dt,'R6:R'+mr);
inpt(dt,'H6:H'+mr);outNum(dt,'K6:K'+mr);
format(dt,'Q6:Q'+mr).font=font(9,dim);
for(const a of ['D','M','Q'])wrap(dt,a+'6:'+a+mr);
main.forEach((v,j)=>{
 const t=j+6;const h=Math.max(43,Math.ceil(width(v.name)/20)*18+8,Math.ceil(width(v.comment)/28)*18+8,Math.ceil(width(v.hb)/26)*18+8);
 format(dt,'D'+t).rowHeightPx=h;
 if(!v.inc){const e=format(dt,'B'+t+':O'+t);e.fill='#F4F1E9';e.font=font(10,'#735F45')}
 if(j===0||main[j-1].region!==v.region)format(dt,'B'+t+':O'+t).borders={top:{style:'medium',color:teal}};
});
dt.freezePanes.freezeRows(5);dt.freezePanes.freezeColumns(2);

title(pr,[16,88,117,178,99,103,108,96,83,112,106,397,104,104,106,105,105],nr+2,'补绘轮廓   /   125 项','浅色补绘建筑独立列示。图示高度仅供折层参考，医学楼连廊已在项目内计量。右侧保留三层阴影位移及轮廓位置。','#367475');
head(pr,5,['图内编号','图幅','类别','图形面积\n㎡','已重叠\n㎡','净计入占地\n㎡','反推图高\n米','估算层数','新增楼面\n㎡','折算方式','依据与假设','位移 1\n米','位移 2\n米','位移 3\n米','中心 X\n米','中心 Y\n米']);
get(pr,'B6:F'+nr).values=other.map(v=>[v.uid,regions[v.region],v.name,v.gross,Math.max(0,v.gross-v.foot)]);
get(pr,'K6:Q'+nr).values=other.map(v=>[v.method,v.note,...(v.ds||[null,null,null]),v.x,v.y]);
series(pr,'G',other,(v,t)=>'E'+t+'-F'+t);
series(pr,'H',other,(v,n)=>v.ds?'(M'+n+'*'+loc(20,'C')+'+N'+n+'*'+loc(21,'C')+'+O'+n+'*'+loc(22,'C')+')/'+loc(23,'C'):'""');
series(pr,'I',other,(v,n)=>{
 if(v.method==='已含')return '""';
 if(v.method==='图高折算')return 'MAX(1,ROUND(ROUND(H'+n+'/'+loc(15,'C')+',0)*'+loc(15,'C')+'/'+loc(14,'C')+',0))';
 return loc(({连廊:16,平台:17,餐厅:18})[v.method],'C');
});
series(pr,'J',other,(v,n)=>v.fl?'G'+n+'*I'+n:'""');
paleRows(pr,6,nr,'Q');num(pr,'E6:G'+nr);num(pr,'H6:H'+nr,'0.0');num(pr,'I6:J'+nr);num(pr,'M6:O'+nr,'0.00');num(pr,'P6:Q'+nr,'0.0');
outNum(pr,'J6:J'+nr);center(pr,'K6:K'+nr);wrap(pr,'L6:L'+nr);format(pr,'B6:Q'+nr).rowHeightPx=46;
other.forEach((v,j)=>{const t=j+6;if(!j||v.region!==other[j-1].region||v.name!==other[j-1].name)format(pr,'B'+t+':Q'+t).borders={top:{style:'thin',color:line}}});
pr.freezePanes.freezeRows(5);pr.freezePanes.freezeColumns(2);
title(sum,[18,158,135,134,144,127,126,128,126],39,'两校校园面积与开发强度','终版地图复算    /    2026 年 12 月 22 日    /    按图内校界、建筑轮廓和单项资料独立汇总，未采用页面的五项旧估值。',dk);
head(sum,5,['学校','校园用地\n万㎡','建筑占地\n万㎡','总建筑面积\n万㎡','建筑覆盖率','估算容积率','已计索引项','补绘轮廓数']);
const school=['宁波大学','曼彻斯特大学'];
const slices=[[12,13],[14,16]];
const indexSlices=[[6,105],[106,189]];
const span=(c,i,ls=slices)=>'SUM('+c+ls[i][0]+':'+c+ls[i][1]+')';
const cuts=(c,i)=>"SUM('建筑索引'!"+c+indexSlices[i][0]+':'+c+indexSlices[i][1]+')';
const rMain=(col,k)=>agg(dt.name,col,ranges(main,v=>v.region===k));
const rOther=(col,k)=>agg(pr.name,col,ranges(other,v=>v.region===k));
const asFormulas=(a)=>a.map(x=>'='+x);
sub(sum,10,'I','分图核算   /   面积单位为平方米');
head(sum,11,['图幅','计入用地','索引净占地','补绘净占地','索引楼面','补绘楼面','总建筑面积','容积率']);
areas.forEach((v,i)=>{
 const n=i+12,k=v.region;cell(sum,'B'+n,regions[k]);
 get(sum,'C'+n+':I'+n).formulas=[asFormulas([loc(i+6,'H'),rMain('G',k),v.shapes?rOther('G',k):'""',rMain('K',k),v.shapes?rOther('J',k):'""','SUM(F'+n+':G'+n+')','H'+n+'/C'+n])];
});
num(sum,'C12:H16');num(sum,'I12:I16','0.00');paleRows(sum,12,16,'I');format(sum,'B12:I16').rowHeightPx=28;
format(sum,'H12:H16').font=font(10,teal,true);format(sum,'B14:I14').borders={top:{style:'thin',color:teal}};
school.forEach((label,i)=>{
 const n=i+6;cell(sum,'B'+n,label);
 get(sum,'C'+n+':I'+n).formulas=[asFormulas([span('C',i)+'/10000','('+span('D',i)+'+'+span('E',i)+')/10000',span('H',i)+'/10000','D'+n+'/C'+n,'E'+n+'/C'+n,"COUNT('建筑索引'!G"+indexSlices[i][0]+':G'+indexSlices[i][1]+')',i?"COUNTA('补绘轮廓'!B105:B130)":"COUNTA('补绘轮廓'!B6:B104)"])];
});
format(sum,'B6:I7').rowHeightPx=44;format(sum,'B6:I7').fill=pale;format(sum,'B6:I7').font=font(12,ink,true);
for(const c of ['E','G']){format(sum,c+'6:'+c+'7').fill=lt;format(sum,c+'6:'+c+'7').font=font(14,teal,true)}
num(sum,'C6:E7','0.00');num(sum,'F6:F7','0.0%');num(sum,'G6:G7','0.00');num(sum,'H6:I7','0');
note(sum,8,'I','覆盖率为建筑占地除以校园用地。文件未系统区分地下或免计容楼面，容积率以总建筑面积除以用地近似。分校结果用面积合计值相除。');
note(sum,17,'I','曼大主图含牛津路、萨克维尔街及图上标出的分散建筑。丁斯盖特仅有图书馆轮廓，其用地按基底暂计，单点比值不代表周边街区。');
sub(sum,19,'I','校验   /   原始清单与终版图形采用不同范围，面积单位为万㎡');
head(sum,20,['学校','原索引占地和','原占地 × 层数','计入索引占地','补绘占地','计入索引楼面','补绘楼面','合计楼面'],teal);
school.forEach((label,i)=>{
 const n=21+i;cell(sum,'B'+n,label);get(sum,'C'+n+':I'+n).formulas=[asFormulas([cuts('E',i),cuts('S',i),span('D',i),span('E',i),span('F',i),span('G',i),span('H',i)].map(s=>s+'/10000'))];
});num(sum,'C21:I22','0.00');paleRows(sum,21,22,'I');
note(sum,23,'I','左侧两列只复核有原占地值的索引，包含历史及合作项，未加入补绘。主结果采用去重的底图净面积及可匹配的项目资料。');
sub(sum,25,'I','单项假设变化   /   每行只改变一项，其余条件保持基准');
head(sum,26,['学校','变动项目','占地变化\n㎡','楼面变化\n㎡','新占地\n万㎡','新总面积\n万㎡','新覆盖率','新容积率'],teal);
const indexCell=(id,c)=>"'建筑索引'!"+c+f1(id);
const sens=[
 [0,'N44 独立补入','0',indexCell('N44','I')],
 [0,'N36 用报道占地',indexCell('N36','E')+'-'+indexCell('N36','G'),'0'],
 [1,'M76 不计酒店','-'+indexCell('M76','G'),'-'+indexCell('M76','K')],
 [0,'补绘少一层','0',"-SUMIFS('补绘轮廓'!G6:G104,'补绘轮廓'!I6:I104,\">1\")"],
 [0,'补绘多一层','0',"SUMIFS('补绘轮廓'!G6:G104,'补绘轮廓'!I6:I104,\">0\")"],
 [1,'补绘少一层','0',"-SUMIFS('补绘轮廓'!G105:G130,'补绘轮廓'!I105:I130,\">1\")"],
 [1,'补绘多一层','0',"SUMIFS('补绘轮廓'!G105:G130,'补绘轮廓'!I105:I130,\">0\")"]];
sens.forEach(([i,label,d,e],j)=>{
 const n=j+27,r=i+6;
 get(sum,'B'+n+':C'+n).values=[[school[i],label]];
 get(sum,'D'+n+':I'+n).formulas=[asFormulas([d,e,'D'+r+'+D'+n+'/10000','E'+r+'+E'+n+'/10000','F'+n+'/C'+r,'G'+n+'/C'+r])];
});
num(sum,'D27:E33');num(sum,'F27:G33','0.00');num(sum,'H27:H33','0.0%');num(sum,'I27:I33','0.00');paleRows(sum,27,33,'I');
note(sum,34,'I','N44 只提供项目面积，假设其在图外独立存在时只补楼面。补绘增减一层仅检验层数敏感度，医学楼连廊已在项目内计量，保持不变。');
note(sum,35,'I','不计灰色背景建筑、历史建筑、校外合作设施、露天场地和独立门廊。两所附属酒店按终版制图说明纳入。主校区科技创新中心按项目规模计。');
note(sum,36,'I','核算依据为 '+rawsrc+'。建筑索引页保留原资料和纳入理由，补绘轮廓页及用地与参数页列出图形测算过程。');

const val=(ws,a)=>get(ws,a).values[0][0];
workbook.recalculate();
for(const [i,tag] of ['NS','MAR'].entries()){
 const row=i+6,v=x.summary[tag];
 console.log(tag,get(sum,'B'+row+':I'+row).values);
 check(val(sum,'C'+row)*10000,v.land,'land');check(val(sum,'D'+row)*10000,v.foot,'base');
 check(val(sum,'E'+row)*10000,v.total,'floor');check(val(sum,'H'+row),v.included,'ids');check(val(sum,'I'+row),v.shapes,'shapes');
 check(val(sum,'E'+(30+i*2)),-v.impact,'test low');check(val(sum,'E'+(31+i*2)),v.impact,'test high');
}
main.forEach((v,j)=>{if(v.inc)check(val(dt,'K'+(j+6)),v.total,v.uid)});
other.forEach((v,j)=>{if(v.fl)check(val(pr,'J'+(j+6)),v.total,v.uid)});
cell(st,'C16',2);workbook.recalculate();check(val(sum,'E6')*10000,x.summary.NS.total-other.filter(z=>z.method==='连廊').reduce((t,v)=>t+v.foot,0),'test bridge change');
cell(st,'C16',3);workbook.recalculate();check(val(sum,'E6')*10000,x.summary.NS.total,'restore');
console.log((await workbook.inspect({kind:'table',range:"重算结果!B5:I7",include:'values,formulas',tableMaxRows:3,tableMaxCols:8,maxChars:700})).ndjson);
console.log((await workbook.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10},maxChars:530})).ndjson);
for(const [sheet,rg,fn,scale] of [[sum,'A1:I36','sum',.95],[dt,'A1:O12','idx',.75],[pr,'A1:L11','sup',.85],[st,'A1:I35','land',.82]]){
 const png=await workbook.render({sheetName:sheet.name,range:rg,scale,format:'png'});
 await fs.writeFile(path+'/'+fn+'.png',new Uint8Array(await png.arrayBuffer()));
}
await fs.mkdir(dest,{recursive:true});
const name='终版地图重算_两校校园面积与容积率.xlsx';
await (await SpreadsheetFile.exportXlsx(workbook)).save(path+'/'+name);
await fs.copyFile(path+'/'+name,dest+'/'+name);
console.log('saved');
