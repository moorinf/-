/** Import the supplied school layout. Replace domain content, preserving the native
 * title, page number, logo and footer placeholders. Run from a clean build folder. */
import fs from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {execFileSync} from 'node:child_process';
import {createHash} from "node:crypto";
import {FileBlob,PresentationFile} from "@oai/artifact-tool";
const {SKILL_DIR,RUNTIME_PYTHON,PROJECT:repo,REPORT_NAME,REPORT_TUTOR}=process.env;
const workspaceDir=process.cwd(), DOC=path.join(repo,"文稿");
const stage=path.join(workspaceDir,"staging");
const id=process.argv[2];
if(!id || !/^[a-zA-Z0-9_-]+$/.test(id))throw Error("Supply a version id");
const finalPath=path.join(workspaceDir,"validated",id+".pptx");
const lib=filename=>import(pathToFileURL(path.join(SKILL_DIR,"container_tools",filename)).href);
const {finalizePresentation,makeSpeakerNotesParagraphs,applyPresentationChartFont}=await lib("artifact_tool_utils.mjs");
const templatePath=path.join(DOC,"汇报版式.pptx");
const family="Microsoft YaHei",fontPolicy={basis:"reference",families:[family],referencePath:templatePath,
 referenceSha256:createHash("sha256").update(await fs.readFile(templatePath)).digest("hex")};
const navy="#0D2C4E",blue="#075CA2",teal="#006D66",orange="#AF461B",gray="#475F74",ink="#1A344B";
const deck=await PresentationFile.importPptx(await FileBlob.load(templatePath));
const pages=deck.slides.items;
const before=await deck.inspect({select:"$.slides[*]",include:["id","index","layout","elements.id","elements.name","elements.isPlaceholder"]});
if(pages.length!==10||before.records.length!==10||deck.masters.items.length!==1)throw Error('School template mismatch');
const read=async f=>JSON.parse(await fs.readFile(path.join(repo,f),'utf8'));
const script=await read('文稿/讲稿.json'), trace=await read('evidence/mysql-trace.json'), trial=await read('evidence/model-trial.json');
const names=trial.facts.cases.map(d=>d.leadDays+' 天');
const unique=[...new Map(trace.steps.filter(s=>s.http===200).map(s=>[s.response.id,s.response])).values()];
const actual=unique.filter(f=>f.type==='OUT').reduce((a,b)=>a+b.quantity,0);
const diff=unique.find(f=>f.type==='COUNT').delta;
if(actual!==8||diff!==-1||trace.steps.length!==7||trial.answer.length!==170||trace.steps.at(-1).balance!==17)throw Error('Recheck figures');
const keys=['01-overview','05-compare','03-limit','04-warning','07-count','10-ledger'];
const blobs=Object.fromEntries(await Promise.all(keys.map(async k=>[k,await fs.readFile(path.join(repo,'evidence/screens',k+'.png'))])));
const box=(left,top,width,height)=>({left,top,width,height});
const style=(pt,color=ink,bold=false,alignment="left",etc={})=>({typeface:family,fontSize:pt+"pt",color,bold,alignment,verticalAlignment:"middle",autoFit:"none",wrap:"none",insets:{top:0,bottom:0,left:0,right:0},...etc});
function tx(s,name,v,x,y,w,h,pt=18,c=ink,b=false,al="left",extra={}){
 const t=s.shapes.add({name,geometry:"textbox",position:box(x,y,w,h),fill:"none",line:{style:'solid',fill:"none",width:0}});
 t.text=v;t.text.style=style(pt,c,b,al,extra);return t;
}
function slot(p,name,value,format){
 const t=p.shapes.items.find(q=>q.name===name);
 if(!t||!value||(['Title','Subtitle','Panel heading'].includes(name)&&/[。.]$/.test(value)))throw Error(name+' '+value);
 t.text=value;t.text.style=format;
 return t;
}
function page(n,foot){
 const p=pages[n-1],s=script[n-1];
 if(n>1){
  slot(p,'Title',s.title,style(34,'#182E66',true));
  slot(p,'Subtitle',s.subtitle,style(20.5,navy,true));
  slot(p,'Footnote',foot,style(11,gray,false,'left',{italic:true}));
 }
 p.speakerNotes.text=makeSpeakerNotesParagraphs({cues:s.cues,sources:s.sources});
 return p;
}
function picture(p,key,x,y,w,h,alt){
 const f=blobs[key],ratio=f.readUInt32BE(16)/f.readUInt32BE(20);
 const fw=Math.min(w,h*ratio),fh=fw/ratio;
 return p.images.add({name:alt,blob:f.buffer.slice(f.byteOffset,f.byteOffset+f.byteLength),contentType:'image/png',alt,
 fit:'contain',position:box(x+(w-fw)/2,y+(h-fh)/2,fw,fh)});
}
function point(p,x,y,w,title,detail,color=blue,pt=17.5){
 tx(p,'Panel heading',title,x,y,w,45,20,color,true);
 tx(p,title+'正文',detail,x,y+53,w,114,pt,ink,false,'left',{verticalAlignment:'top'});
}

const tableOwners=[], chartOwners=[],chartSources={};
function table(p,number,rows,colwidths,x,y,h,{sz=16.5,hi=-1,align="LRRR",special=[]}={}){
 tableOwners.push(number);
 const t=p.tables.add({rows:rows.length,columns:colwidths.length,left:x,top:y,width:colwidths.reduce((a,b)=>a+b,0),height:h,columnWidths:colwidths,values:rows});
 t.borders.assign({style:"solid",fill:"#FFFFFF",width:2});
 for(let i=0;i<rows.length;i++) for(let j=0;j<colwidths.length;j++){
   const cell=t.getCell(i,j);
   const emphasis=special.some(([rr,cc])=>i===rr&&j===cc);
   cell.fill=i===0?navy:i===hi?"#DCF3F0":i%2?"#ECF3FA":"#F6F9FC";
   // WPS reads the text body's insets while Impress uses the native cell margins.
   const padding={left:15,right:15,top:8,bottom:8};
   cell.text.style=style(i===0?sz-.5:sz,i===0?"#FFFFFF":emphasis?orange:i===hi?teal:ink,i===0||i===hi||emphasis,({L:"left",R:"right",C:"center"})[align[j]],{insets:padding});
   cell.anchor="center"; cell.margins=padding;
 }
 return t;
}
function bars(p,number,series,x,y,w,h,ymax,step,sourceNote,categories){
 chartOwners.push(number);chartSources["ppt/slides/charts/chart"+chartOwners.length+".xml"]=sourceNote;
 const chart=p.charts.add("bar",{position:box(x,y,w,h),categories,series,
   hasLegend:series.length>1,legend:{position:"bottom",textStyle:{fontSize:"14pt",color:gray}},
   barOptions:{direction:"column",grouping:"clustered",varyColors:false,gapWidth:68,overlap:-8},
   chartFill:"#FFFFFF",chartLine:{width:0,fill:"none"},plotAreaFill:"#FFFFFF",
   xAxis:{textStyle:{fontSize:"13pt",color:ink,bold:true},majorTickMark:"none",minorTickMark:"none",line:{fill:"#B7C8D8",width:1}},
   yAxis:{min:0,max:ymax,majorUnit:step,numberFormatCode:"#,##0",textStyle:{fontSize:"12pt",color:gray},majorGridlines:{fill:"#D7E2ED",width:1},line:{fill:"none",width:0}},
   dataLabels:{numberFormatCode:"#,##0",numberFormatSourceLinked:false,showValue:true,showSeriesName:false,showCategoryName:false,showLegendKey:false,showPercent:false,showBubbleSize:false,position:"outEnd",textStyle:{fontSize:series.length>1?"13pt":"16pt",bold:true,color:navy}}});
 for(let j=0;j<series.length;j++){
   const item=chart.series.getItemAt(j);
   item.dataLabels={showValue:true,numberFormatCode:"#,##0",numberFormatSourceLinked:false,position:"outEnd",showSeriesName:false,showCategoryName:false,showLegendKey:false,textStyle:{fontSize:"13pt",typeface:family,bold:true,color:navy}};
   item.dataLabels.textStyle.typeface=family;
 }
 applyPresentationChartFont(chart,{fontFamily:family});return chart;
}

{
 const p=page(1);
 const coverTitle='企业备件库存管理系统\n的设计与实现';
 slot(p,'Title',coverTitle,style(40,'#ffffff',true,'center'));
 slot(p,'汇报人与指导教师',REPORT_NAME&&REPORT_TUTOR?'汇报人　'+REPORT_NAME+'　　　　指导教师　'+REPORT_TUTOR:'软件工程（“互联网＋”培养实验班）',style(21,navy,true,'center'));
}
{
 const p=page(2,'数据来源　2026 年 12 月 14 日至 27 日的模拟库存数据。左图为领用演示开始前的库存总览');
 picture(p,'01-overview',63,193,663,433,'知仓原型的库存总览，含 24 条库存和 4 条低库存预警');
 point(p,761,198,460,'先查发料仓库','一号仓有 18 只，二号仓有 7 只。\n若班组来一号仓领料，就只能\n先从这 18 只里发。');
 point(p,761,410,459,'按仓库建账','两仓共用 12 种备件编码。\n系统为每个仓库分别记录数量，\n共维护 24 条库存。',teal);
}
{
 const p=page(3,'调研依据　ERPNext 的库存业务与盘点文档、Odoo 18 的补货规则。对比基于公开文档，未开展企业现场调研');
 table(p,3,[['参考做法','能回答的问题','本课题的设计选择'],
  ['人工台账','仓库里还剩多少？','保留期初数，逐笔核对每次增减'],
  ['ERPNext 盘点','实盘和账面差在哪里？','盘盈、盘亏单独记账，保留调整前数量'],
  ['Odoo 补货规则','什么时候应当补货？','先按仓库预警，再试算交期内的用量']
 ],[244,351,548],68,206,274,{sz:17,align:'LLL'});
 tx(p,'Panel heading','本阶段的取舍',70,514,239,53,20,teal,true);
 tx(p,'说明','基础资料、采购入库、领用出库、查询盘点和统计报表共用一套数据。\\n补货建议由人复核，暂不自动下单。'.replace('\\n','\n'),316,502,891,103,17.5,ink);
}
{
 const p=page(4,'数据来源　按型号筛选的模拟库存台账，截图取自第二次领用之后。每个仓库分别设置安全库存');
 picture(p,'05-compare',67,191,1148,257,'6204 轴承在两个仓库的库存和各自的预警状态');
 point(p,70,464,350,'Vue 3 页面','一号仓剩 10 只，低于 12 只。\n二号仓剩 7 只，高于 6 只。');
 point(p,455,464,350,'Spring Boot 服务','先核对单号与库存，再计算\n本次业务造成的数量变化。');
 point(p,842,464,382,'MySQL 数据库','用仓库和备件定位库存行，\n在同一事务内更新余额和流水。',teal);
}
{
 const p=page(5,'数据来源　同一备件的两次领用预览。预警条件为现存数量严格小于安全库存，领用上限为可发数量');
 picture(p,'03-limit',60,188,376,431,'首次领用 6 只，剩余 12 只，系统不预警');
 picture(p,'04-warning',450,188,376,431,'再领用 2 只，剩余 10 只，缺口为 2 只');
 point(p,861,199,350,'允许领用','剩 10 只时，仍可按实际\n需要领用。预警提醒仓管员\n及时检查是否需要补货。',teal,17);
 point(p,861,408,350,'超额领用','若班组再申请 11 只，\n系统拒绝出库，余额保持\n10 只，流水不增加。',orange,17);
}
{
 const p=page(6,'数据来源　两张领用单和一张盘点单。高估比例按多计的 1 只除以实际领用的 8 只计算');
 picture(p,'07-count',72,189,387,438,'实盘 9 只，盘点差异为负 1，差异参考金额 24.50 元');
 tx(p,'Panel heading','一号仓 6204 轴承的数量变化（只）',504,185,700,42,17.5,navy,true);
 bars(p,6,[{name:'库存余额（只）',values:[trace.initial.qty,...unique.slice(0,3).map(v=>v.afterQty)],fill:blue}],493,239,707,253,20,5,
  'evidence/mysql-trace.json，initial.qty 和前 3 笔不同成功单据的 afterQty，单位为只。',['期初','领用 6 只','再领 2 只','复点后']);
 tx(p,'核算','两次实际领用共 8 只。盘亏 1 只，原因待查。',505,504,703,49,18,teal,true);
 tx(p,'反例','若把盘亏算进消耗，报表就会把 8 只写成 9 只。',505,557,703,54,17.5,ink);
}
{
 const p=page(7,'数据来源　七次本机接口请求与 MySQL 查询结果。下图为相同样例在浏览器中的四笔业务，按时间倒序排列');
 picture(p,'10-ledger',65,199,1149,354,'一号仓领用、盘点、入库的四条流水');
 tx(p,'等式','期末库存为 18 − 6 − 2 − 1 + 8 = 17 只',68,562,585,65,20,navy,true);
 tx(p,'无新增','重复单返回原记录。超额领用和过期盘点均未记账。',657,565,563,61,15.5,teal,true);
}
{
 const p=page(8,'试算条件　实存 9 只，安全库存 12 只，14 天领用 8 只。假设没有在途与预留，等待期用量向上取整');
 tx(p,'Panel heading','不同到货时间下的建议补货量（只）',70,188,720,45,17.5,navy,true);
 bars(p,8,[{name:'当前缺口（只）',values:names.map(()=>trial.facts.gap),fill:blue},{name:'建议补货量（只）',values:trial.facts.cases.map(c=>c.suggested),fill:teal}],
      57,238,717,343,12,3,'evidence/model-trial.json，facts.gap 和 facts.cases[].suggested。输入来自盘点后的快照，单位为只。',names);
 point(p,808,203,404,'预计等待 7 天','过去 14 天领用了 8 只。\n按这段时间的日均用量估算，\n等待 7 天还会领走 4 只。');
 const misclassified=trial.facts.gap+Math.ceil((actual-diff)*7/14);
 if(misclassified!==8)throw Error('Counterfactual check');
 tx(p,'误计盘亏的影响','若把盘亏算成领用，等待期用量从 4.5 只向上取整为 5 只，建议量就会从 7 只增至 8 只。',69,593,1148,53,16.5,navy,true);
 point(p,808,398,404,'补到 12 只','到货前预计还剩 5 只，\n补 7 只可恢复到安全库存。\n若已有在途订单，需重新核算。',teal);
}
{
 const p=page(9,'资料来源　本地模型的一次模拟数据试验。输入已含计算结果，未发送个人资料和实际企业数据');
 tx(p,'Panel heading','模型答复节选',70,194,280,46,20,teal,true);
 tx(p,'原答逐字摘录','“'+trial.answer.split('。')[0]+'。”',70,248,1145,55,20,navy,true);
 table(p,9,[['核对项','这次回复的表现','人工复核意见'],
 ['补货数量','解释了缺口 3 只和等待期用量 4 只','与手算一致，建议补 7 只'],
 ['盘点与采购','区分盘亏和领用，提醒核实在途订单','查明差异原因，再核实交期'],
 ['字数限制','要求 120 字以内，实际返回 170 个字符','保留原文，审核后再采用']
 ],[202,536,406],67,319,251,{sz:16.5,align:'LLL',special:[[3,1]]});
 tx(p,'结论','单次试验说明接口能用，建议的稳定性还需要更多样本检验。',70,582,1145,51,17.5,navy,true);
}
{
 const p=page(10,'计划依据　本科毕业设计任务书和二十周工作安排。当前结果仅适用于固定的两仓模拟样例');
 table(p,10,[['工作周','接续工作','验收方法'],
  ['第 9 至 12 周','主数据维护、权限与收发单据','多人同时领用最后一只，检查是否重复发放'],
  ['第 13 至 16 周','盘点复核、报表和模型评测','对比人工核算，核查跨期与在途订单'],
  ['第 17 至 20 周','测试、论文与答辩','在 Linux 上复验 Docker 部署和数据恢复']
 ],[205,384,555],68,208,262,{sz:16.5,align:'LLL'});
 tx(p,'Panel heading','后续评价',69,503,236,49,20,teal,true);
 tx(p,'评价方法','结合企业领用记录，对照缺件次数与平均库存金额。\\n只有同时看这两项，才能判断减少积压是否影响维修。'.replace('\\n','\n'),312,489,894,111,18,ink);
}

// Finalization, validation receipt, native charts with source-bearing workbooks.
await fs.mkdir(stage,{recursive:true});await fs.mkdir(path.dirname(finalPath),{recursive:true});
const candidatePath=path.join(stage,id+".pptx");
await(await PresentationFile.exportPptx(deck)).save(candidatePath);
const sourcesPath=path.join(stage,id+'.sources.json');
await fs.writeFile(sourcesPath,JSON.stringify(chartSources));
const embedded=Number(execFileSync(RUNTIME_PYTHON,[path.join(DOC,'workbooks.py'),candidatePath,sourcesPath,templatePath],{encoding:'utf8'}).trim());
console.log("STAGED" ,candidatePath,tableOwners,chartOwners);
const requirements={
 approvedFixedTemplateSlideCount:10,sourceTemplatePath:templatePath,
 // CJK titles require the explicit run check in workbooks.py and visual review.
 requiredNativeTableOwnerSlides:tableOwners,
 requiredNativeChartOwnerSlides:chartOwners,
 ...(embedded===0 ? {materializeLiteralChartWorkbooks:true,chartSources} : {requiredEmbeddedWorkbookChartOwnerSlides:chartOwners})
};
const result=await finalizePresentation({...requirements,workspaceDir,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
 integrityValidatorPath:path.join(SKILL_DIR,"container_tools/inspect_presentation_package_integrity.py"),
 layoutValidatorPath:path.join(SKILL_DIR,"container_tools/inspect_presentation_layout_geometry.py"),
 layoutArgs:["--expected-slide-size-emu","12192000,6858000","--validate-bullet-geometry",...tableOwners.flatMap(n=>["--require-native-table-slide",String(n)])],
 requiredNativeTableOwnerSlides:tableOwners,fontPolicy,verifyArtifactToolImport:true,
 receiptPath:path.join(stage,id+".pptx.validation.json")
});
console.log("VALIDATED",finalPath);
