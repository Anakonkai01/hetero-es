// Slide bảo vệ HeteroES. Chạy: NODE_PATH=<nơi có pptxgenjs> node src/deck.js (từ thư mục slide-2026-12-15)
const P=require('pptxgenjs'),fs=require('fs'),path=require('path');
const {applyTheme}=require(process.env.SKILL+'/scripts/apply_theme.js');
const NOTES=require('./notes.js');
const THEME={name:'HeteroES',headFontFace:'Arial',bodyFontFace:'Arial',colors:{dk1:'12263F',lt1:'FFFFFF',dk2:'4A5B70',lt2:'EEF4F6',accent1:'0B8A7D',accent2:'6B7A8D',accent3:'D9552B',accent4:'BFE3DD',accent5:'CDD5DE',accent6:'41618F',hlink:'0B8A7D',folHlink:'41618F'}};
const pres=new P(); pres.layout='LAYOUT_WIDE'; pres.theme={headFontFace:'Arial',bodyFontFace:'Arial'};
pres.title='HeteroES: Distributed Evolution Strategies for Language Model Post-Training on Heterogeneous GPU Infrastructure'; pres.author='Nguyễn Trần Hoàng Nhân; Nguyễn Nhựt Khang'; pres.subject='Final project defense';
const C=pres.SchemeColor,INK=C.text1,MUT=C.text2,WH=C.background1,PALE=C.background2,TEAL=C.accent1,SLATE=C.accent2,CORAL=C.accent3,MINT=C.accent4,FOG=C.accent5,BLUE=C.accent6;
const GRID={color:'DDE4EA',size:.75};
const tl=f=>{const b=fs.readFileSync(f);return b.readUInt32BE(20)/b.readUInt32BE(16)}, HC=tl('img/hill-cover.png'), HP=tl('img/hill-path.png');
// ---- bố cục
const ph=(name,type,o,text='')=>({placeholder:{options:{name,type,margin:0,...o},text}});
const num=c=>({x:12.13,y:6.98,w:.6,h:.3,valign:'middle',fontSize:12,color:c,align:'right',margin:0});
const title=c=>ph('title','title',{x:.6,y:.42,w:12.13,h:.82,fontSize:32,bold:true,color:c,align:'left',valign:'middle'});
const src=c=>ph('source','body',{x:.6,y:6.98,w:10.5,h:.3,fontSize:11,color:c,align:'left',valign:'middle',bullet:false});
pres.defineSlideMaster({title:'COVER',background:{color:THEME.colors.dk1},objects:[
 ph('title','title',{x:.75,y:1.75,w:6.2,h:1.1,fontSize:66,bold:true,color:WH,align:'left',valign:'middle'}),
 ph('subtitle','body',{x:.75,y:2.95,w:5.9,h:1.35,fontSize:22,color:MINT,align:'left',valign:'top',bullet:false})]});
pres.defineSlideMaster({title:'CONTENT',background:{color:THEME.colors.lt1},objects:[title(INK),src(MUT)],slideNumber:num(MUT)});
pres.defineSlideMaster({title:'BACKUP',background:{color:THEME.colors.lt1},objects:[title(INK),src(MUT),{text:{text:'Backup',options:{x:10.9,y:6.98,w:1.1,h:.3,fontSize:12,bold:true,color:TEAL,align:'right',margin:0}}}],slideNumber:num(MUT)});
pres.defineSlideMaster({title:'CLOSING',background:{color:THEME.colors.dk1},objects:[title(WH)],slideNumber:num(MINT)});
// ---- công cụ vẽ
let uid=0; const nm=o=>o.objectName||('item '+(++uid));
const box=(s,x,y,w,h,f,o={})=>s.addShape(o.round===0?'rect':'roundRect',{x,y,w,h,...(o.round===0?{}:{rectRadius:o.round||.08}),fill:f?{color:f,...(o.tr?{transparency:o.tr}:{})}:{type:'none'},line:o.line?{color:o.line,width:o.lw||1.25,dashType:o.dash||'solid'}:{type:'none'},objectName:nm(o)});
const oval=(s,x,y,d,f,o={})=>s.addShape('ellipse',{x,y,w:d,h:d,fill:{color:f},line:o.line?{color:o.line,width:o.lw||1}:{type:'none'},objectName:nm(o)});
const T=(s,t,x,y,w,h,o={})=>s.addText(t,{x,y,w,h,isTextBox:true,margin:0,fontSize:16,color:INK,valign:'middle',align:'left',...o,objectName:nm(o)});
const card=(s,t,x,y,w,h,f,o={})=>s.addText(t,{shape:o.round===0?'rect':'roundRect',rectRadius:.08,x,y,w,h,fill:{color:f},line:o.line?{color:o.line,width:o.lw||1.25,dashType:o.dash||'solid'}:{type:'none'},margin:o.margin??6,fontSize:16,color:INK,align:'center',valign:'middle',...(({line,lw,dash,round,margin,...r})=>r)(o),objectName:nm(o)});
const L=(s,x1,y1,x2,y2,c=INK,o={})=>s.addShape('line',{x:Math.min(x1,x2),y:Math.min(y1,y2),w:Math.abs(x2-x1),h:Math.abs(y2-y1),flipH:x2<x1,flipV:y2<y1,line:{color:c,width:o.w||2,dashType:o.dash||'solid',endArrowType:o.head===false?'none':'triangle',...(o.both?{beginArrowType:'triangle'}:{})},objectName:'arrow '+(++uid)});
const b=(t,o={})=>({text:t,options:{bold:true,...o}}), r=(t,o={})=>({text:t,options:o}), br=(t,o={})=>({text:t,options:{breakLine:true,...o}});
const ax=(o={})=>({catAxisLabelColor:INK,valAxisLabelColor:MUT,catAxisLabelFontSize:14,valAxisLabelFontSize:12,catAxisLabelFontFace:'+mn-lt',valAxisLabelFontFace:'+mn-lt',dataLabelFontFace:'+mn-lt',dataLabelFontSize:14,legendFontFace:'+mn-lt',legendFontSize:14,legendColor:INK,valGridLine:{...GRID},catGridLine:{style:'none'},showValue:true,showTitle:false,valAxisTitleFontFace:'+mn-lt',catAxisTitleFontFace:'+mn-lt',valAxisTitleFontSize:13,catAxisTitleFontSize:13,valAxisTitleColor:MUT,catAxisTitleColor:MUT,...o});
const cell=(t,o={})=>({text:t,options:{fontSize:15,color:INK,valign:'middle',align:'left',fill:{color:WH},...o}});
function table(s,rows,x,y,colW,rowH,o={}){ const hl=o.hl??-1;
 s.addTable(rows.map((q,i)=>q.map((t,j)=>cell(t,{bold:i===0||j===0||i===hl,color:i===0?WH:INK,fill:{color:i===0?INK:i===hl?MINT:i%2?WH:PALE},fontSize:o.fs||15,...(o.center&&j>0?{align:'center'}:{})}))),{x,y,w:colW.reduce((a,c)=>a+c),colW,rowH,border:{type:'solid',pt:.75,color:'CDD5DE'},margin:[.05,.12,.05,.12],objectName:'table'}); }
const IDS=[]; let sec='';
const section=t=>{sec=t;pres.addSection({title:t})};
const slide=(id,ti,source,m='CONTENT')=>{const s=pres.addSlide({masterName:m,sectionTitle:sec}); if(ti)s.addText(ti,{placeholder:'title'}); if(source)s.addText(source,{placeholder:'source'}); IDS.push([id,s,m]); return s;};
const pc=(s,x,y,w,name,os,gb,f)=>{ box(s,x,y,w,1.5,f); T(s,[br(name,{bold:true,fontSize:20}),r(os,{fontSize:14})],x+.25,y+.14,w-.5,.72,{color:WH}); box(s,x+.25,y+1.0,(w-.5)*gb/16,.28,WH,{round:.04}); T(s,gb+' GB',x+.33,y+1.0,1.2,.28,{fontSize:13,bold:true,color:INK}); };

// ================= 1. mở đầu
section('Problem and idea');
{ const s=slide('cover',null,null,'COVER'); s.addText('HeteroES',{placeholder:'title'}); s.addText('Distributed Evolution Strategies for Language Model Post-Training on Heterogeneous GPU Infrastructure',{placeholder:'subtitle'});
 s.addImage({path:'img/hill-cover.png',x:6.75,y:1.35,w:6.3,h:6.3*HC,altText:'A path climbing a hill: each turn is one generation of Evolution Strategies'});
 T(s,'Ton Duc Thang University  |  Faculty of Information Technology',.75,.6,8,.35,{fontSize:14,color:WH});
 T(s,[br('Nguyễn Trần Hoàng Nhân  –  523H0164',{bold:true}),r('Nguyễn Nhựt Khang  –  523H0145',{bold:true})],.75,4.75,6,.75,{fontSize:17,color:WH});
 T(s,'Supervisor: Assoc. Prof. Lê Anh Cường, PhD',.75,5.65,6,.35,{fontSize:15,color:WH});
 T(s,'Ho Chi Minh City, December 2026',.75,6.55,6,.35,{fontSize:13,color:MINT}); }

{ const s=slide('problem','Small teams own several GPUs, but no GPU server','Report 1.1');
 box(s,.6,1.55,5.75,3.75,PALE); T(s,'Post-training: improve a model on one task',.9,1.75,5.2,.4,{fontSize:17,bold:true});
 ['2','3','4'].forEach((t,k)=>card(s,t,.9+k*.85,2.4,.7,.7,WH,{fontSize:26,bold:true,line:FOG})); L(s,3.5,2.75,4.15,2.75); card(s,'14',4.3,2.4,.95,.7,INK,{fontSize:26,bold:true,color:WH});
 T(s,'Use each number once to reach the target',.9,3.2,5.2,.35,{fontSize:14,color:MUT});
 T(s,'Base model',.9,3.8,1.6,.5,{fontSize:15}); card(s,'14',2.55,3.8,2.0,.5,WH,{fontSize:18,bold:true,color:CORAL,line:CORAL}); T(s,'wrong',4.7,3.8,1.4,.5,{fontSize:15,color:CORAL});
 T(s,'What we want',.9,4.5,1.6,.5,{fontSize:15}); card(s,'2 + 3 × 4',2.55,4.5,2.0,.5,WH,{fontSize:18,bold:true,color:TEAL,line:TEAL}); T(s,'correct',4.7,4.5,1.4,.5,{fontSize:15,color:TEAL});
 pc(s,6.95,1.55,5.78,'RTX 5070 Ti','Linux PC',16,INK); pc(s,6.95,3.8,5.78,'RTX 3060','Windows PC',12,BLUE);
 L(s,9.84,3.1,9.84,3.75,MUT,{both:true,dash:'dash'}); T(s,'Wi-Fi or Internet',10.05,3.2,2.6,.4,{fontSize:15,color:MUT});
 T(s,[b('Gradient training did not fit. ',{color:CORAL}),r('GRPO on all weights of a 1.5-billion-parameter model ran out of memory on the 16 GB card, in both setups we tried.')],.6,5.65,12.13,.85,{fontSize:18}); }

{ const s=slide('es','Evolution Strategies (ES): test small steps, then climb','Illustration with two weights. Method: Salimans et al. (2017); for language models: Qiu et al. (2025). Report 2.1');
 const w=3.35,y=2.1; s.addImage({path:'img/hill-try.png',x:.6,y,w,h:w,altText:'Eight random trial points around the current model'}); s.addImage({path:'img/hill-step.png',x:4.35,y,w,h:w,altText:'One step towards the higher points'});
 const hw=4.75; s.addImage({path:'img/hill-path.png',x:8.0,y:2.0,w:hw,h:hw*HP,altText:'Seven steps climbing to the top'});
 ['1. Test points around you','2. Step to the high side','3. Repeat'].forEach((t,k)=>T(s,t,[.6,4.35,8.1][k],1.5,4.4,.45,{fontSize:18,bold:true}));
 const g=[['ellipse',INK,'current model'],['triangle',CORAL,'high score'],['flowChartMerge',BLUE,'low score']];
 g.forEach(([sh,c,t],k)=>{const x=.6+k*2.15; s.addShape(sh,{x,y:5.75,w:.22,h:.22,fill:{color:c},line:{type:'none'},objectName:'legend '+t}); T(s,t,x+.32,5.68,1.75,.36,{fontSize:14});});
 T(s,[r('Position = model weights.  Height = score.  '),b('Each test only runs the model, so no gradients are stored.',{color:TEAL})],.6,6.2,12.13,.5,{fontSize:18}); }

{ const s=slide('example','The model moves towards the better candidate','Worked example with one weight, noise size 0.1, learning rate 0.02. Report 2.1.2');
 const X=v=>6.665+(v-1)*42, y=4.75; L(s,1.1,y,12.23,y,SLATE,{head:false,w:2.5});
 [[.9,'0.9'],[1,'1.0'],[1.1,'1.1']].forEach(([v,t])=>{L(s,X(v),y-.12,X(v),y+.12,SLATE,{head:false}); T(s,t,X(v)-.5,y+.2,1,.35,{align:'center',fontSize:16,color:MUT});});
 [[.9,'Candidate 2','noise −1',1,'−1',BLUE],[1.1,'Candidate 1','noise +1',3,'+1',TEAL]].forEach(([v,n,e,k,z,c])=>{const x=X(v)-1.75; box(s,x,1.6,3.5,2.35,PALE); T(s,[b(n,{fontSize:19}),r('   '+e,{fontSize:15,color:MUT})],x+.25,1.7,3.1,.5); for(let i=0;i<4;i++)oval(s,x+.25+i*.48,2.4,.36,i<k?c:WH,{line:c,lw:1.5}); T(s,k+' of 4 correct',x+.25,2.85,3,.4,{fontSize:15}); T(s,[r('coefficient '),b(z,{color:c,fontSize:20})],x+.25,3.3,3,.45,{fontSize:15}); L(s,X(v),3.98,X(v),y-.2,c); oval(s,X(v)-.11,y-.11,.22,c);});
 oval(s,X(1)-.13,y-.13,.26,INK); L(s,X(1)+.1,y-.45,X(1.02)+.12,y-.45,CORAL,{w:4}); T(s,'new weight 1.02',X(1)-1.2,y-1.02,2.9,.4,{fontSize:18,bold:true,color:CORAL,align:'center'});
 [['One seed','a whole number that recreates the noise'],['One score','the only thing the update needs back'],['No order','candidates do not depend on each other']].forEach(([a,c],k)=>{const x=.6+k*4.1; T(s,[br(a,{bold:true,fontSize:20,color:TEAL}),r(c,{fontSize:15})],x,5.75,3.9,.85);}); }

{ const s=slide('gap','The existing program expects one server, not mixed PCs','Baseline: ES at Scale, public code by Qiu et al. (2025). Report 1.2, 5.2.2, 5.4.2');
 T(s,'Built for: one Linux server',.6,1.5,5,.4,{fontSize:17,bold:true}); box(s,.6,2.0,4.9,1.5,PALE); for(let k=0;k<4;k++)card(s,'GPU',.85+k*1.14,2.2,1.0,.62,SLATE,{fontSize:14,bold:true,color:WH}); box(s,.85,3.02,4.42,.16,SLATE,{round:.03}); T(s,'fast link inside the server',.85,3.18,4.42,.3,{fontSize:13,color:MUT,align:'center'});
 T(s,'Our case: different PCs',.6,3.95,5,.4,{fontSize:17,bold:true}); card(s,[br('RTX 5070 Ti',{bold:true}),r('Linux',{fontSize:13})],.6,4.5,1.85,1.35,INK,{fontSize:15,color:WH}); card(s,[br('RTX 3060',{bold:true}),r('Windows',{fontSize:13})],3.75,4.8,1.75,1.05,BLUE,{fontSize:15,color:WH}); L(s,2.5,5.32,3.7,5.32,MUT,{both:true,dash:'dash'}); T(s,'Wi-Fi',2.5,4.88,1.2,.35,{fontSize:14,color:MUT,align:'center'});
 const Q=[['Slow link','988 MB of weights sent after every generation: over 6 minutes on Wi-Fi'],['Uneven speed','3–4 s against 9–12 s per candidate, so the fast GPU waits'],['Different arithmetic','Same seed, different random numbers on the two GPUs'],['Machines leave','A personal PC can switch off while holding a task']];
 Q.forEach(([a,c],k)=>{const y=1.5+k*1.24; oval(s,6.25,y+.1,.62,TEAL); T(s,String(k+1),6.25,y+.1,.62,.62,{align:'center',bold:true,fontSize:20,color:WH}); T(s,[br(a,{bold:true,fontSize:20}),r(c,{fontSize:16,color:MUT})],7.15,y,5.58,1.0);}); }

{ const s=slide('hero','Faster training, tiny updates, more puzzles solved','Three separate measurements. Report 5.2, 5.3, 5.8');
 const W=3.75,G=.44,X=k=>.6+k*(W+G);
 ['Time per generation','Data to synchronize','Countdown test puzzles solved'].forEach((t,k)=>T(s,t,X(k),1.5,W,.4,{fontSize:17,color:MUT}));
 [['7×','faster'],['1.9 KB','per update'],['4 → 31','of 250']].forEach(([a,c],k)=>T(s,[b(a,{fontSize:k?50:60,color:TEAL}),r('  '+c,{fontSize:18})],X(k),1.95,W,1.05));
 const base=5.75,bar=(x,w,h,c,t,l,tc)=>{box(s,x,base-h,w,h,c,{round:.03}); T(s,t,x-.45,base-h-.42,w+.9,.38,{align:'center',bold:true,fontSize:17,color:tc||INK}); T(s,l,x-.5,base+.1,w+1,.35,{align:'center',fontSize:14});};
 bar(X(0)+.45,1.05,2.1,SLATE,'494 s','ES at Scale'); bar(X(0)+2.25,1.05,2.1*66.9/494,TEAL,'67 s','HeteroES');
 bar(X(1)+.45,1.05,2.1,SLATE,'988 MB','ES at Scale'); bar(X(1)+2.25,1.05,.03,TEAL,'1.9 KB','HeteroES');
 bar(X(2)+.45,1.05,2.1*4/31,SLATE,'4','before'); bar(X(2)+2.25,1.05,2.1,TEAL,'31','after');
 ['RTX 5070 Ti + RTX 3060 over Wi-Fi','Qwen2.5-0.5B, each machine','Qwen2.5-1.5B, puzzles not used in training'].forEach((t,k)=>T(s,t,X(k),6.3,W+.3,.4,{fontSize:13,color:MUT})); }

// ================= 2. thiết kế
section('Design');
{ const s=slide('arch','The lab manages, the coordinator trains','Report 3.2, 4.2');
 box(s,.6,1.5,12.13,1.95,PALE); box(s,.6,4.05,12.13,2.6,PALE);
 T(s,'Management',.8,1.58,2,.35,{fontSize:14,bold:true,color:MUT}); T(s,'Training',.8,4.13,2,.35,{fontSize:14,bold:true,color:MUT});
 card(s,[br('Notebook',{bold:true,fontSize:18}),r('submits the experiment',{fontSize:14})],.95,2.05,2.9,1.1,WH,{line:FOG});
 card(s,[br('Lab Server',{bold:true,fontSize:20}),r('accounts, machines, queue, saved models. CPU only',{fontSize:14})],5.0,1.85,3.4,1.4,INK,{color:WH});
 card(s,[br('Web page',{bold:true,fontSize:18}),r('watch, pause, cancel',{fontSize:14})],9.5,2.05,2.9,1.1,WH,{line:FOG});
 L(s,3.9,2.6,4.95,2.6); L(s,9.45,2.6,8.45,2.6);
 card(s,[br('Coordinator',{bold:true,fontSize:20}),br('gives out tasks, scores answers,',{fontSize:14}),r('keeps the ledger, decides the update',{fontSize:14})],.95,4.6,4.0,1.75,TEAL,{color:WH});
 [['Worker','RTX 5070 Ti, Linux'],['Worker','RTX 3060, WSL2'],['Worker','RTX 3060, Windows']].forEach(([a,c],k)=>{const y=4.22+k*.8; card(s,[b(a,{fontSize:16}),r('   '+c,{fontSize:14})],8.35,y,4.05,.66,WH,{line:TEAL}); L(s,8.3,y+.33,5.02,5.0+k*.48,TEAL);});
 T(s,'ask for a task, return answers',5.15,4.15,3.0,.45,{fontSize:14,color:TEAL,bold:true,align:'center'});
 L(s,2.95,4.56,5.2,3.3,MUT,{dash:'dash'}); L(s,10.4,4.18,8.2,3.3,MUT,{dash:'dash'}); T(s,'agents on GPU machines ask for commands',4.75,3.5,3.95,.5,{fontSize:14,color:MUT,align:'center'}); }

{ const s=slide('six','Only seeds, answers and one small record travel','N = 30 candidates in the speed test, 32 in the learning runs. Report 3.2.3');
 box(s,.6,1.5,12.13,2.25,PALE); box(s,.6,4.15,12.13,2.25,PALE); T(s,'Coordinator',.8,1.58,3,.35,{fontSize:15,bold:true,color:TEAL}); T(s,'Workers',.8,4.23,1.2,.35,{fontSize:15,bold:true,color:BLUE});
 const st=(n,a,c,x,y,f,w=2.6)=>{card(s,[br(n+'. '+a,{bold:true,fontSize:17}),r(c,{fontSize:14})],x,y,w,1.25,WH,{line:f,lw:1.75});};
 st(1,'List seeds','one per candidate',.95,2.1,TEAL,2.35);
 st(2,'Ask for a task','when idle, get one seed',.95,4.8,BLUE,2.35); st(3,'Add noise','rebuilt from the seed',3.75,4.8,BLUE,2.35); st(4,'Answer','all prompts in the batch',6.55,4.8,BLUE,2.35);
 st(5,'Score','one coefficient per seed',6.55,2.1,TEAL,2.35); st(6,'Update and check','same formula, same hash',9.85,3.28,CORAL,2.6);
 L(s,2.5,3.38,2.5,4.77); T(s,'seed',2.65,3.78,1.2,.34,{fontSize:15,bold:true}); L(s,3.33,5.42,3.72,5.42); L(s,6.13,5.42,6.52,5.42); L(s,7.72,4.77,7.72,3.38); T(s,'answers',7.85,3.78,1.2,.34,{fontSize:15,bold:true});
 L(s,8.93,2.72,9.82,3.5,CORAL); T(s,'record, 1.9 KB',9.75,2.65,2.7,.36,{fontSize:15,bold:true,color:CORAL});
 T(s,'done by the coordinator and all workers',9.65,4.62,3.0,.6,{fontSize:13,color:MUT,align:'center'}); }

{ const s=slide('record','Send the recipe for the change, not the changed model','Example with 4 seeds. Model size for Qwen2.5-0.5B. Report 3.3');
 T(s,'ES at Scale',.6,1.55,3,.4,{fontSize:18,bold:true,color:MUT}); card(s,[br('New model',{bold:true}),r('on one GPU',{fontSize:14})],.6,2.05,2.3,1.1,SLATE,{color:WH}); box(s,3.55,2.22,5.9,.76,SLATE,{round:.05}); T(s,'988 MB of weights, every generation, to each machine',3.65,2.22,5.7,.76,{align:'center',fontSize:16,bold:true,color:WH}); L(s,2.95,2.6,3.5,2.6,SLATE); L(s,9.5,2.6,10.1,2.6,SLATE); card(s,[br('Copy',{bold:true}),r('on the other GPU',{fontSize:14})],10.15,2.05,2.58,1.1,SLATE,{color:WH});
 T(s,'HeteroES',.6,3.6,3,.4,{fontSize:18,bold:true,color:TEAL});
 box(s,.6,4.1,3.1,2.5,WH,{line:TEAL,lw:2}); T(s,'Update record, 1.9 KB',.8,4.2,2.8,.35,{bold:true,fontSize:15,color:TEAL});
 [['seed 11','+1.4'],['seed 27','−1.4'],['seed 58','0.0'],['seed 93','0.0']].forEach(([a,c],k)=>{T(s,a,.85,4.6+k*.32,1.2,.3,{fontSize:14}); T(s,c,2.2,4.6+k*.32,1.2,.3,{fontSize:14,bold:true,align:'right'});}); T(s,'learning rate, model hash',.85,6.0,2.7,.4,{fontSize:14,color:MUT});
 ['RTX 5070 Ti','RTX 3060'].forEach((g,k)=>{const y=4.1+k*1.35; L(s,3.75,5.35,4.35,y+.57,TEAL); card(s,[br(g,{bold:true}),r('current model + record',{fontSize:14})],4.4,y,2.75,1.15,TEAL,{color:WH}); L(s,7.2,y+.57,7.7,y+.57,TEAL); card(s,[br('New model',{bold:true}),r('computed locally',{fontSize:14})],7.75,y,2.1,1.15,MINT); L(s,9.9,y+.57,10.5,k?5.6:5.1,TEAL);});
 card(s,[br('Same SHA-256',{bold:true,fontSize:17}),r('every bit matches',{fontSize:14})],10.55,4.75,2.18,1.2,INK,{color:WH}); }

{ const s=slide('noise','The same seed must give the same noise on every GPU','Real values from HeteroES for seed 11. Generator: PCG64 (O’Neill, 2014). Report 3.3.2');
 const st=[['Seed + position','seed 11, block 3','input'],['Hash','starts the generator','SHA-256'],['Whole numbers','259 326 834','PCG64'],['Lookup table','fixed, same file everywhere','bell shape'],['Noise','0.152','result']];
 st.forEach(([a,c],k)=>{const x=.6+k*2.5; card(s,[br(a,{bold:true,fontSize:17}),r(c,{fontSize:14})],x,1.6,2.13,1.3,k===4?TEAL:PALE,{color:k===4?WH:INK}); if(k<4)L(s,x+2.16,2.25,x+2.47,2.25);});
 L(s,3.1,3.15,10.23,3.15,TEAL,{head:false,w:1.5}); T(s,'whole numbers and table reads only, so nothing is rounded',3.1,3.22,7.13,.4,{align:'center',fontSize:16,bold:true,color:TEAL});
 T(s,'Three more rules keep the update identical',.6,4.1,7,.4,{fontSize:18,bold:true});
 [['Fixed order','Add candidates 1, 2, … N, not in order of arrival'],['Restore from a copy','Subtracting noise leaves rounding errors'],['Coefficients once','Computed by the coordinator only']].forEach(([a,c],k)=>T(s,[b(a+'.  ',{color:TEAL}),r(c)],.6,4.6+k*.6,7.3,.5,{fontSize:16}));
 box(s,8.45,4.1,4.28,2.35,PALE); T(s,[b('6 models',{fontSize:30,color:TEAL}),r('')],8.7,4.2,3.85,.6); T(s,[b('3 GPU types',{fontSize:30,color:TEAL})],8.7,4.8,3.85,.6); T(s,'0.36–4.2 billion weights. Hashes matched after adding noise, restoring and updating',8.7,5.42,3.85,.9,{fontSize:15}); }

{ const s=slide('sched','Idle GPUs ask for work instead of taking turns','Illustration: 8 equal tasks, the slow GPU needs 3 times longer. Report 3.4');
 const x0=2.35,u=.7,R=(y,n,c)=>T(s,n,.6,y,1.6,.62,{fontSize:15}); const bar=(x,w,y,f,o={})=>box(s,x0+x*u,y,w*u-.05,.62,f,{round:.04,...o});
 T(s,'Take turns: everyone waits for the slowest',.6,1.5,9,.4,{fontSize:18,bold:true,color:MUT}); R(2.0,'Fast GPU'); R(2.75,'Slow GPU');
 for(let k=0;k<4;k++){bar(3*k,1,2.0,SLATE);bar(3*k+1,2,2.0,null,{line:SLATE,dash:'dash',lw:1});T(s,'wait',x0+(3*k+1)*u,2.0,2*u-.05,.62,{align:'center',fontSize:13,color:MUT});bar(3*k,3,2.75,SLATE);}
 T(s,[b('12',{fontSize:40,color:MUT}),r('  time units',{fontSize:15,color:MUT})],10.95,2.2,2,.9);
 T(s,'HeteroES: the idle GPU takes the next task',.6,4.0,9,.4,{fontSize:18,bold:true,color:TEAL}); R(4.5,'Fast GPU'); R(5.25,'Slow GPU');
 for(let k=0;k<6;k++)bar(k,1,4.5,TEAL); for(let k=0;k<2;k++)bar(3*k,3,5.25,BLUE);
 T(s,[b('6',{fontSize:40,color:TEAL}),r('  time units',{fontSize:15})],x0+6*u+.25,4.75,2.4,.9);
 T(s,[b('Last-task rule.  '),r('A slow GPU gets no more work if the others would finish the rest sooner.')],9.05,4.4,3.68,1.5,{fontSize:16,valign:'middle'});
 T(s,'Speeds are measured while running. Nobody has to declare them.',.6,6.25,12.13,.4,{fontSize:16,color:MUT}); }

{ const s=slide('once','A lost task is given out again, but counted only once','Lease: Gray and Cheriton (1989). Report 3.5, 3.6');
 const y=2.35; [['Waiting','seed fixed in advance',.6,PALE,INK],['Leased','one machine, secret key',5.165,BLUE,WH],['Result saved','one row per candidate',9.73,TEAL,WH]].forEach(([a,c,x,f,q])=>card(s,[br(a,{bold:true,fontSize:22}),r(c,{fontSize:15})],x,y,3.0,1.35,f,{color:q}));
 L(s,3.65,y+.68,5.11,y+.68,INK,{w:2.5}); L(s,8.22,y+.68,9.67,y+.68,INK,{w:2.5}); T(s,'worker asks',3.62,y+.2,1.52,.4,{fontSize:14,align:'center',color:MUT}); T(s,'answers arrive',8.19,y+.2,1.52,.4,{fontSize:14,align:'center',color:MUT});
 L(s,6.67,y+1.38,6.67,y+1.95,CORAL,{head:false,w:2.5}); L(s,6.67,y+1.95,2.25,y+1.95,CORAL,{head:false,w:2.5}); L(s,2.25,y+1.95,2.25,y+1.4,CORAL,{w:2.5}); T(s,'machine lost or error: no score is recorded',2.5,y+2.0,4.4,.4,{fontSize:15,bold:true,color:CORAL});
 [['60 s','a lease lasts unless renewed'],['20 s','between “still working” signals'],['3','attempts at most, then the run stops']].forEach(([a,c],k)=>{const x=.6+k*4.2; T(s,a,x,5.35,1.35,.8,{fontSize:36,bold:true,color:TEAL}); T(s,c,x+1.4,5.35,2.35,.8,{fontSize:15});});
 T(s,'Writing the record before changing the model lets a crashed coordinator resume.',.6,6.35,12.13,.4,{fontSize:15,color:MUT}); T(s,'Life of one candidate',.6,1.5,6,.4,{fontSize:18,bold:true}); }

{ const s=slide('vllm','HeteroES edits the weights inside vLLM','vLLM: Kwon et al. (2023). Report 3.7, 4.5');
 T(s,'GPU memory',.6,1.5,4,.4,{fontSize:18,bold:true});
 T(s,'Simple way: two copies',.6,2.0,5,.35,{fontSize:15,color:MUT}); box(s,.6,2.4,5.6,1.15,null,{line:SLATE}); card(s,'our model',.72,2.52,1.75,.91,SLATE,{color:WH,fontSize:15,bold:true}); card(s,'vLLM model',2.55,2.52,1.75,.91,SLATE,{color:WH,fontSize:15,bold:true}); T(s,'work space',4.4,2.52,1.7,.91,{align:'center',fontSize:14,color:MUT});
 T(s,'HeteroES: one shared copy',.6,4.0,5,.35,{fontSize:15,color:TEAL,bold:true}); box(s,.6,4.4,5.6,1.15,null,{line:TEAL,lw:2}); card(s,'one model',.72,4.52,1.75,.91,TEAL,{color:WH,fontSize:15,bold:true}); T(s,'more room to answer prompts',2.6,4.52,3.5,.91,{align:'center',fontSize:14});
 T(s,'Add noise, restore, update and hash all work directly on the memory that vLLM reads.',.6,5.8,5.6,.75,{fontSize:15});
 T(s,'What matches across machines?',6.95,1.5,5.7,.4,{fontSize:18,bold:true});
 s.addTable([['','vLLM (default)','Strict'],['Model weights','same bits','same bits'],['Answers on different GPU types','may differ','same'],['Speed','fastest','slower'],['Best for','everyday training','exact re-runs']].map((q,i)=>q.map((t,j)=>cell(t,{bold:i===0||j===0,fontSize:15,color:i===0?WH:(i===1&&j)?TEAL:INK,fill:{color:i===0?INK:i%2?PALE:WH}}))),{x:6.95,y:2.05,w:5.78,colW:[2.2,1.85,1.73],rowH:[.5,.62,.8,.62,.62],border:{type:'solid',pt:.75,color:'CDD5DE'},margin:[.05,.12,.05,.12],objectName:'decoder table'});
 T(s,'All machines apply the same recorded coefficients, so their weights match even if answers differ.',6.95,5.8,5.78,.75,{fontSize:15}); }

// ================= 3. demo
section('Demo');
{ const s=slide('demo','Demo: from a notebook to a trained model','Recorded clip, 2 min 35 s, no sound. If it does not play: open HeteroES-Demo.mp4 or use the backup slide “Demo in pictures”');
 s.addMedia({type:'video',path:'files/HeteroES-Demo.mp4',x:.6,y:1.5,w:8.85,h:4.98,cover:'image/png;base64,'+fs.readFileSync('img/demo-cover.png').toString('base64'),objectName:'demo video'});
 [['0:00','Define the task and the scorer'],['0:33','Choose settings and machines, then submit'],['1:10','Follow a run on the web page (test data)'],['1:36','Read a real finished run'],['2:16','Reuse a saved model']].forEach(([a,c],k)=>{const y=1.5+k*1.02; T(s,a,9.85,y,.85,.8,{bold:true,fontSize:18,color:TEAL,valign:'top'}); T(s,c,10.7,y+.02,2.03,.9,{fontSize:15,valign:'top'});}); }

// ================= 4. kết quả
section('Results');
{ const s=slide('wifi','HeteroES is about seven times faster over Wi-Fi','RTX 5070 Ti + RTX 3060, Qwen2.5-0.5B, 30 candidates × 200 prompts. vLLM 0.11 (ES at Scale) and 0.32 (HeteroES). Report 5.2');
 const lab=['ES at Scale, gen. 1','ES at Scale, gen. 2','HeteroES, gen. 2','HeteroES, gen. 3'];
 s.addChart(pres.charts.BAR,[{name:'Scoring and other work',labels:lab,values:[57,54,0,0]},{name:'Fast GPU waiting for slow GPU',labels:lab,values:[98,99,0,0]},{name:'Sending weights',labels:lab,values:[364,389,0,0]},{name:'HeteroES, whole generation',labels:lab,values:[0,0,67,65]}],{x:.45,y:1.85,w:8.6,h:4.9,barDir:'bar',barGrouping:'stacked',barGapWidthPct:45,chartColors:[BLUE,CORAL,SLATE,TEAL],...ax({catAxisOrientation:'maxMin',valAxisLabelFontSize:12,showLegend:true,legendPos:'b',dataLabelPosition:'ctr',dataLabelColor:WH,dataLabelFormatCode:'0;;;',dataLabelFontBold:true,valAxisMaxVal:560,valAxisHidden:true,valGridLine:{style:'none'}}),altText:'Stacked bars of seconds per generation',objectName:'chart wifi'});
 T(s,'Seconds per generation',.6,1.45,6,.4,{fontSize:17,bold:true}); T(s,[b('71%',{fontSize:44,color:SLATE}),r('  sending weights',{fontSize:16})],9.35,1.6,3.4,.85); T(s,[b('19%',{fontSize:44,color:CORAL}),r('  waiting',{fontSize:16})],9.35,2.5,3.4,.85); T(s,'HeteroES removes both',9.35,3.4,3.4,.4,{fontSize:17,bold:true,color:TEAL});
 T(s,[br('All measured generations',{bold:true}),br('ES at Scale: 438–567 s'),r('HeteroES: 65–68 s')],9.35,4.2,3.4,1.0,{fontSize:15}); T(s,'Library versions differ, but sending weights alone took over 5 times a full HeteroES generation.',9.35,5.35,3.38,1.15,{fontSize:14,color:MUT}); }

{ const s=slide('add','A weaker GPU can slow you down or speed you up','RTX 3060 added to RTX 5070 Ti. Means after warm-up. Report 5.4');
 T(s,'Seconds per generation',.6,1.45,6,.4,{fontSize:17,bold:true});
 const l=['ES at Scale','HeteroES']; s.addChart(pres.charts.BAR,[{name:'RTX 5070 Ti alone',labels:l,values:[104,83.5]},{name:'RTX 5070 Ti + RTX 3060',labels:l,values:[494,66.1]}],{x:.45,y:1.85,w:6.3,h:4.0,barDir:'col',barGapWidthPct:55,chartColors:[FOG,TEAL],...ax({showLegend:true,legendPos:'b',dataLabelPosition:'outEnd',dataLabelColor:INK,dataLabelFontBold:true,dataLabelFormatCode:'0.#',valAxisMaxVal:600,valAxisMajorUnit:200}),altText:'Seconds before and after adding the RTX 3060',objectName:'chart add'});
 T(s,[b('4.7× slower',{color:CORAL,fontSize:24})],1.2,5.95,2.6,.55,{align:'center'}); T(s,[b('1.26× faster',{color:TEAL,fontSize:24})],4.0,5.95,2.7,.55,{align:'center'});
 T(s,'How HeteroES shared 30 candidates',7.2,1.45,5.5,.4,{fontSize:17,bold:true});
 const g=['Generation 1','Generation 2','Generation 3']; s.addChart(pres.charts.BAR,[{name:'RTX 5070 Ti',labels:g,values:[26,22,23]},{name:'RTX 3060',labels:g,values:[4,8,7]}],{x:7.05,y:1.85,w:5.75,h:2.75,barDir:'bar',barGrouping:'stacked',barGapWidthPct:45,chartColors:[TEAL,BLUE],...ax({catAxisOrientation:'maxMin',valAxisHidden:true,valGridLine:{style:'none'},showLegend:true,legendPos:'b',dataLabelPosition:'ctr',dataLabelColor:WH,dataLabelFontBold:true}),altText:'Candidates per GPU in three generations',objectName:'chart share'});
 box(s,7.2,4.85,5.53,1.65,PALE); T(s,[b('21%',{fontSize:30,color:TEAL}),br('  of the work went to the RTX 3060',{fontSize:15}),b('20.8%',{fontSize:30,color:TEAL}),r('  less time per generation',{fontSize:15})],7.45,4.95,5.1,1.45); }

{ const s=slide('cluster','Four GPUs, three environments, one identical model','Strict decoder, because Windows cannot run vLLM and hashes were compared with the one-GPU run. Report 5.5');
 const l=['1 GPU','2 GPUs','3 GPUs','4 GPUs']; T(s,'Seconds per generation',.6,1.45,6,.4,{fontSize:17,bold:true});
 s.addChart(pres.charts.BAR,[{name:'Generation 1',labels:l,values:[386,323,248,213]},{name:'Generation 2',labels:l,values:[null,298,236,190]}],{x:.45,y:1.85,w:7.2,h:4.75,barDir:'col',barGapWidthPct:60,chartColors:[TEAL,MINT],...ax({showLegend:true,legendPos:'b',dataLabelPosition:'outEnd',dataLabelColor:INK,dataLabelFontBold:true,valAxisMaxVal:450,valAxisMajorUnit:150}),altText:'Seconds per generation with one to four GPUs',objectName:'chart cluster'});
 [['1','RTX 5070 Ti','Linux, local'],['+1','RTX 3060','Windows, Cloudflare Tunnel'],['+1','RTX 3060','WSL2, Tailscale'],['+1','RTX 4070 Ti Super','Linux, rented, Cloudflare Tunnel']].forEach(([n,a,c],k)=>{const y=1.5+k*.86; card(s,n,8.05,y+.06,.62,.62,k?MINT:TEAL,{fontSize:17,bold:true,color:k?INK:WH,margin:0}); T(s,[br(a,{bold:true,fontSize:17}),r(c,{fontSize:14,color:MUT})],8.9,y,3.83,.74);});
 card(s,[br('Same model hash in every setup',{bold:true,fontSize:17}),r('1.8 to 2.0 times faster with four GPUs',{fontSize:15})],8.05,5.2,4.68,1.2,INK,{color:WH}); }

{ const s=slide('repro','Strict decoding: more GPUs, still the same model','Four RTX 5070 Ti in one rented server, 3 generations, compared with the one-GPU run. Report 5.6');
 const grid=(x,y,n)=>{for(let i=0;i<30;i++)oval(s,x+(i%10)*.17,y+Math.floor(i/10)*.17,.13,i<n?CORAL:FOG);};
 T(s,'ES at Scale: scores that changed',.6,1.5,6.5,.4,{fontSize:18,bold:true}); ['Generation 1','Generation 2','Generation 3'].forEach((t,k)=>T(s,t,2.2+k*2.05,2.0,1.8,.35,{fontSize:14,color:MUT}));
 [['1 GPU again',[0,0,0]],['2 GPUs',[29,30,28]],['4 GPUs',[29,30,30]]].forEach(([n,v],i)=>{const y=2.5+i*1.12; T(s,n,.6,y,1.5,.48,{fontSize:15,bold:true}); v.forEach((q,k)=>{grid(2.2+k*2.05,y,q); T(s,q+' of 30',2.2+k*2.05,y+.53,1.7,.3,{fontSize:13,color:q?CORAL:MUT,bold:!!q});});});
 T(s,'HeteroES (strict): model hash',8.6,1.5,4.2,.4,{fontSize:18,bold:true}); for(let i=0;i<3;i++)card(s,'identical',8.6,2.5+i*1.12,4.13,.68,TEAL,{color:WH,bold:true,fontSize:17});
 T(s,[b('With vLLM: ',{color:TEAL}),r('all machines still share one model, but a re-run can differ. Moving 4 candidates to another GPU type changed 278 of 800 answers; the 26 that stayed changed 0 of 5,200.')],.6,5.85,12.13,.85,{fontSize:16}); }

{ const s=slide('fault','A machine dropped out, yet no result was lost','Measured run: 3 generations of 20 candidates, RTX 3060 disconnected on purpose. Report 5.7');
 const d=JSON.parse(fs.readFileSync('../bao-cao-tdtu-2026-12-15/data/fault-small.json')),x0=2.2,u=10.4/112,X=t=>x0+t*u,yA=2.3,yB=3.6;
 T(s,[b('RTX 5070 Ti')],.6,yA,1.5,.6,{fontSize:15}); T(s,[b('RTX 3060')],.6,yB,1.5,.6,{fontSize:15});
 box(s,X(0),yB,60.1*u,.6,null,{round:0,line:CORAL,dash:'dash',lw:1.75}); T(s,'holds 1 task, no signal for 60 s',X(0),yB,60.1*u,.6,{align:'center',fontSize:15,color:CORAL,bold:true});
 d.attempts.filter(a=>a.accepted).forEach(a=>box(s,X(a.start),a.worker==='w5070'?yA:yB,Math.max((a.end-a.start)*u-.018,.05),.6,a.attempt===2?CORAL:a.worker==='w5070'?TEAL:BLUE,{round:0}));
 L(s,X(0),4.65,X(111),4.65,SLATE,{head:false,w:1.5}); [0,20,40,60,80,100].forEach(t=>{L(s,X(t),4.65,X(t),4.75,SLATE,{head:false,w:1.5});T(s,t+' s',X(t)-.4,4.8,.8,.3,{align:'center',fontSize:13,color:MUT});});
 T(s,'lease expires, task redone in 1.1 s',X(60.6)-4.35,1.5,4.2,.4,{fontSize:15,bold:true,color:CORAL,align:'right'}); L(s,X(60.6)-.1,1.72,X(60.7),yA-.05,CORAL); T(s,'back again: 6 more tasks',X(81),yB+.63,3.2,.35,{fontSize:15,bold:true,color:BLUE});
 [['60','candidates'],['61','attempts'],['60','results counted']].forEach(([a,c],k)=>T(s,[b(a,{fontSize:40,color:k===1?CORAL:TEAL}),r('  '+c,{fontSize:18})],.6+k*4.2,5.55,4.1,.9)); }

{ const s=slide('learn','Trained models solve more unseen questions','Strict decoder, 32 candidates × 32 prompts, one seed set per run, McNemar p < 0.0001. * See note on answer length. Report 5.8');
 const l=['Countdown\n1.5B','Countdown\n0.5B','Multiplication\n0.5B','GSM8K*\n0.5B','GSM8K*\n1.5B'],pc1=(a,b)=>+(100*a/b).toFixed(1);
 T(s,'Correct answers on held-out test questions (%)',.6,1.45,8,.4,{fontSize:17,bold:true});
 s.addChart(pres.charts.BAR,[{name:'Base model',labels:l,values:[pc1(4,250),0,pc1(95,300),pc1(462,1319),pc1(703,1319)]},{name:'After HeteroES training',labels:l,values:[pc1(31,250),pc1(32,249),pc1(186,300),pc1(528,1319),pc1(871,1319)]}],{x:.45,y:1.85,w:8.6,h:4.85,barDir:'col',barGapWidthPct:50,chartColors:[SLATE,TEAL],...ax({catAxisLabelFontSize:13,showLegend:true,legendPos:'b',dataLabelPosition:'outEnd',dataLabelColor:INK,dataLabelFormatCode:'0.0',valAxisMaxVal:80,valAxisMajorUnit:20}),altText:'Accuracy before and after training',objectName:'chart learn'});
 [['Countdown','4 → 31 of 250, using two GPU types. Still a hard task for small models.'],['Multiplication','95 → 186 of 300 in 15 minutes on one GPU. Part of it is learning the format.'],['GSM8K*','Mostly shorter answers that fit the limit, not better reasoning.']].forEach(([a,c],k)=>T(s,[br(a,{bold:true,fontSize:18,color:TEAL}),r(c,{fontSize:15})],9.35,1.55+k*1.65,3.38,1.5,{valign:'top'})); }

section('Conclusion');
{ const s=slide('limits','HeteroES fits mixed PCs; some questions are still open','Report 5.9, 6.2, 6.3');
 box(s,.6,1.5,7.2,5.1,PALE); T(s,'Which setup to choose',.9,1.65,6,.45,{fontSize:20,bold:true,color:TEAL});
 [['Mixed PCs on Wi-Fi','HeteroES with vLLM'],['Same model needed again','Strict decoder, slower'],['Windows without WSL2','Strict or Hugging Face'],['One server, same GPUs','Test both systems first']].forEach(([a,c],k)=>{const y=2.35+k*1.02; card(s,a,.9,y,3.0,.8,WH,{line:FOG,fontSize:16,bold:true}); L(s,3.97,y+.4,4.5,y+.4,TEAL); T(s,c,4.65,y,3.0,.8,{fontSize:16});});
 T(s,'Not measured yet',8.3,1.65,4.4,.45,{fontSize:20,bold:true,color:CORAL});
 [['HeteroES with vLLM on four identical GPUs','so we claim no winner there'],['Different seeds','each learning run was done once'],['Larger models and harder tasks','one small GPU must hold the model'],['Energy use','time saved is not power saved']].forEach(([a,c],k)=>{const y=2.3+k*1.07; oval(s,8.3,y+.13,.2,CORAL); T(s,[br(a,{bold:true,fontSize:16}),r(c,{fontSize:15,color:MUT})],8.7,y,4.03,.95,{valign:'top'});}); }

{ const s=slide('close','A weaker GPU helps once weights stay off the network',null,'CLOSING');
 [['Faster?','65–68 s','against 438–567 s per generation over Wi-Fi. Adding an RTX 3060 saves 20.8%.'],['Still correct?','60 of 60','results counted once after a machine was lost. All machines hold the same bits.'],['Does it learn?','4 → 31','of 250 unseen Countdown puzzles; multiplication 95 → 186 of 300.']].forEach(([q,a,c],k)=>{const x=.6+k*4.18; T(s,q,x,1.75,3.75,.45,{fontSize:19,color:MINT}); T(s,a,x,2.25,3.75,1.0,{fontSize:44,bold:true,color:WH}); T(s,c,x,3.35,3.75,1.3,{fontSize:17,color:WH,valign:'top'});});
 T(s,'Delivered: lab server, web page, Linux and Windows workers, Python library, tutorial notebooks.',.6,5.0,12.1,.45,{fontSize:17,color:MINT});
 T(s,'Thank you. We welcome your questions.',.6,5.85,12.1,.6,{fontSize:26,bold:true,color:WH}); }

// ================= 5. dự phòng
section('Backup');
const B=(id,t,q)=>slide(id,t,q,'BACKUP');
{ const s=B('b-submit','Four checks happen before any GPU starts working','Report 4.1.3, 4.2.2, 4.2.4');
 [['Files arrive','complete, right format, within the size limit'],['Settings arrive','valid values, approved machines, model already tested on them'],['Enter the queue','owner may use these machines; settings and hash are locked'],['Just before start','rights and machines checked again']].forEach(([a,c],k)=>{const x=.6+k*3.1; card(s,[br((k+1)+'. '+a,{bold:true,fontSize:17}),r(c,{fontSize:14})],x,1.6,2.83,1.6,PALE); if(k<3)L(s,x+2.86,2.4,x+3.07,2.4);});
 T(s,'Then, in one database transaction',.6,3.55,8,.4,{fontSize:18,bold:true,color:TEAL});
 ['Create the assignment','Reserve all GPUs, or none','Queue the coordinator command'].forEach((t,k)=>card(s,t,.6+k*4.13,4.05,3.87,.7,TEAL,{color:WH,bold:true}));
 T(s,'The agents do the rest',.6,5.1,8,.4,{fontSize:18,bold:true,color:BLUE});
 ['Coordinator machine downloads, checks hashes, starts','It asks the lab to start the workers','Each worker compares its settings hash with the coordinator'].forEach((t,k)=>{card(s,t,.6+k*4.13,5.6,3.87,.95,WH,{line:BLUE,fontSize:15}); if(k<2)L(s,.6+k*4.13+3.9,6.07,.6+(k+1)*4.13-.03,6.07,BLUE);}); }
{ const s=B('b-crash','After a crash, the ledger says where to resume','Write-ahead logging: Kleppmann (2017). Report 3.6.4');
 ['All results in','Write the record to the ledger','Update the model','Write the new model hash','Save the new model'].forEach((t,k)=>{const x=.6+k*2.5; card(s,t,x,1.65,2.13,1.0,k===2?TEAL:PALE,{bold:true,fontSize:15,color:k===2?WH:INK}); if(k<4)L(s,x+2.16,2.15,x+2.47,2.15);});
 const S4=[['Before the record','Keep saved results, run only the missing candidates',1.66],['After the record','Load the old model, apply the saved record again',5.4],['Before the model is saved','Apply the record to the old model, compare with the saved hash',9.1],['After the model is saved','Load the new model, open the next generation',12.2]];
 T(s,'If it stops here …',.6,3.3,4,.35,{fontSize:15,bold:true,color:CORAL}); S4.forEach(([a,c],k)=>{const x=.6+k*3.1; card(s,a,x,3.8,2.83,.75,WH,{line:CORAL,fontSize:15,bold:true}); L(s,x+1.41,4.58,x+1.41,5.0,INK); card(s,c,x,5.05,2.83,1.35,PALE,{fontSize:15});}); }
{ const s=B('b-cases','Every unusual case has one defined outcome','Report 3.6, 5.7.2');
 table(s,[['Situation','What HeteroES does'],['Worker off or offline','Lease expires, the candidate goes to another machine'],['Duplicate, or late after reassignment','Confirm the old one, or refuse; never a second row'],['Late, but not reassigned yet','Accept it: same seed and model, so it is still correct'],['Worker restored the wrong bits','Isolate it until a person checks'],['Coordinator crash','Restart once from the ledger; a second crash ends the run'],['No progress for 5 minutes','Stop and report, do not wait forever']],.6,1.5,[4.6,7.53],.5,{fs:15});
 T(s,[b('Stability tests.  ',{color:TEAL}),r('80 generations with injected faults: all completed, 99 of 99 re-checks matched. 600 generations, 14,400 candidates, 4 hours: replay matched 600 of 600 on two machines.')],.6,5.65,12.13,.9,{fontSize:16}); }
{ const s=B('b-baseline','How we ran ES at Scale on two machines','Public code, version 574a9d13. Ray: Moritz et al. (2018). Report 5.1.3');
 [['Join','Both PCs form one Ray cluster over Tailscale. The RTX 3060 runs Linux in WSL2.'],['Change','Two lines: the cluster address and the address that receives weights.'],['Keep','Noise, turn-based sharing, update and weight sending stay as published.'],['Check','15 of 15 scores from the RTX 5070 Ti match the run on a server. The 15 from the RTX 3060 differ, because the same seed gives other noise there.']].forEach(([a,c],k)=>{const y=1.55+k*1.05; card(s,a,.6,y,1.7,.8,k===3?TEAL:INK,{color:WH,bold:true,fontSize:17}); T(s,c,2.6,y,10.1,.8,{fontSize:17});});
 T(s,'This shows what happens outside the setting it was built for. On the rented server with identical GPUs, ES at Scale ran 1.8 times faster with two GPUs than with one.',.6,5.85,12.13,.8,{fontSize:16,color:MUT}); }
{ const s=B('b-setup','Setup of the speed measurements','Report 5.1.2');
 table(s,[['Setting','Value'],['Model','Qwen2.5-0.5B-Instruct, 494 million weights'],['Task and load','Countdown; 30 candidates, 200 prompts each'],['Longest answer','512 tokens'],['Noise size σ, learning rate α','0.001, 0.0005'],['Software','ES at Scale: vLLM 0.11, BF16. HeteroES: vLLM 0.32, FP16']],.6,1.5,[3.7,8.43],.5);
 table(s,[['GPU','Memory','System','Role'],['RTX 5070 Ti','16 GB','Linux','Main machine'],['RTX 3060 (two)','12 GB','Windows; WSL2 on Windows','Weaker GPUs'],['RTX 4070 Ti Super','16 GB','Linux','Rented, over the Internet']],.6,4.75,[3.2,1.8,3.9,3.23],.45); }
{ const s=B('b-curve','Countdown: validation score rose from 0.097 to 0.201','Qwen2.5-1.5B, 250 validation puzzles. Correct expression 1 point, right format only 0.1. Report 5.8.2');
 const v=[[0,.0968],[25,.1036],[50,.1496],[75,.1604],[100,.1712],[111,.1712],[136,.1756],[161,.1828],[186,.1864],[211,.2008]];
 s.addChart(pres.charts.SCATTER,[{name:'Updates',values:v.map(q=>q[0])},{name:'Validation score',values:v.map(q=>q[1])}],{x:.45,y:1.5,w:8.5,h:5.2,lineSize:2.5,lineDataSymbolSize:9,lineDataSymbol:'circle',chartColors:[TEAL],...ax({showValue:false,valAxisLabelFormatCode:'General',valAxisMinVal:.05,valAxisMaxVal:.25,valAxisMajorUnit:.05,catAxisMinVal:0,catAxisMaxVal:225,catAxisMajorUnit:25,catAxisLabelFontSize:13,catAxisLabelFormatCode:'0',showCatAxisTitle:true,catAxisTitle:'Generations completed',showValAxisTitle:true,valAxisTitle:'Mean validation score'}),altText:'Validation score over generations',objectName:'chart curve'});
 [['First 110','two RTX 5070 Ti: 4 → 31 correct on the test set'],['Last 100','two RTX 3060 joined and scored about 17% of candidates; still 31 correct'],['341','re-scored tasks, all matched']].forEach(([a,c],k)=>T(s,[br(a,{bold:true,fontSize:22,color:TEAL}),r(c,{fontSize:15})],9.35,1.6+k*1.65,3.38,1.45,{valign:'top'})); }
{ const s=B('b-learn','Gains and losses on the same test questions','McNemar exact test, largest p = 0.00007. Report 5.8');
 table(s,[['Task','Model','Before','After','Wrong → right','Right → wrong'],['Countdown','Qwen2.5-1.5B','4 / 250','31 / 250','29','2'],['Countdown','Qwen2.5-0.5B','0 / 249','32 / 249','32','0'],['Multiplication','Qwen2.5-0.5B','95 / 300','186 / 300','96','5'],['GSM8K','Qwen2.5-0.5B','462 / 1,319','528 / 1,319','168','102'],['GSM8K','Qwen2.5-1.5B','703 / 1,319','871 / 1,319','251','83']],.6,1.5,[2.4,2.4,1.85,1.85,1.8,1.83],.5,{center:true});
 [['GSM8K','Among finished answers, 1.5B was right 77.5% before and 76.8% after. Answers had a 320-token limit.'],['Multiplication','Ignoring the format, the last number was right 47% before and 62% after.'],['A failed run','SmolLM2-360M stayed at 0 of 300. If every candidate fails, scores give no direction.']].forEach(([a,c],k)=>T(s,[br(a,{bold:true,fontSize:17,color:TEAL}),r(c,{fontSize:15})],.6+k*4.18,4.9,3.75,1.7,{valign:'top'})); }
{ const s=B('b-decoder','Three decoders, chosen for speed or for exact re-runs','Report 3.7.2, 5.6.2');
 table(s,[['Decoder','Use it when','Limits'],['vLLM (default)','Almost always','Needs Linux or WSL2; answers may differ between GPU types'],['Hugging Face','vLLM does not support the model, or Windows','Many times slower than vLLM'],['Strict','Answers must match on every GPU','Slower; Qwen2, Llama and Mistral families only']],.6,1.5,[2.6,4.4,5.13],.65,{hl:1});
 T(s,'Why can two GPUs answer differently?',.6,4.45,7,.4,{fontSize:18,bold:true}); T(s,'Example: a machine that keeps two digits',.6,4.9,6,.35,{fontSize:14,color:MUT});
 card(s,[br('(100 − 100) + 0.4',{fontSize:18}),r('= 0.4',{bold:true,fontSize:24,color:TEAL})],.6,5.35,2.9,1.2,PALE); card(s,[br('100 + (−100 + 0.4)',{fontSize:18}),r('= 0',{bold:true,fontSize:24,color:CORAL})],3.75,5.35,2.9,1.2,PALE);
 T(s,'GPUs add long lists in different orders. A tiny difference can pick another word. The strict decoder fixes the order: 6,000 of 6,000 answers matched between RTX 3060 and RTX 5070 Ti.',7.1,5.1,5.63,1.5,{fontSize:16}); }
{ const s=B('b-drift','Subtracting noise does not restore the model in BF16','Measured on Qwen2.5-0.5B. This does not show that ES at Scale learns worse. Report 2.2.2');
 T(s,'Weights that differ from the original (%)',.6,1.5,7,.4,{fontSize:17,bold:true}); s.addChart(pres.charts.BAR,[{name:'Weights changed',labels:['after 1 candidate','after 30 candidates'],values:[8.44,50.57]}],{x:.45,y:1.95,w:6.6,h:4.7,barDir:'col',barGapWidthPct:80,chartColors:[THEME.colors.accent3],...ax({showLegend:false,dataLabelPosition:'outEnd',dataLabelColor:INK,dataLabelFontBold:true,dataLabelFormatCode:'0.00',valAxisMaxVal:60,valAxisMajorUnit:20}),altText:'Share of weights changed after adding and subtracting noise',objectName:'chart drift'});
 T(s,[br('ES at Scale',{bold:true,fontSize:20,color:CORAL}),r('Adds noise, then subtracts it. Each step rounds, so two machines that score different numbers of candidates drift apart unless weights are sent again.',{fontSize:17})],7.6,1.95,5.13,2.1,{valign:'top'}); T(s,[br('HeteroES',{bold:true,fontSize:20,color:TEAL}),r('Copies the original back from an exact copy after every candidate and checks every bit. The update is added in FP32 and rounded once.',{fontSize:17})],7.6,4.3,5.13,2.0,{valign:'top'}); }
{ const s=B('b-related','Related work moves weights, or does not train with ES','Among the work we surveyed. Report 2.4');
 table(s,[['Work','Goal','Data exchanged','Setting'],['ES at Scale (Qiu et al., 2025)','Train with ES','All weights, every generation','One Linux server'],['DiLoCo (Douillard et al., 2023)','Train with gradients','Weight changes, after many steps','Several clusters'],['Petals (Borzunov et al., 2023)','Run and fine-tune','Values between layers','Many PCs, Internet'],['Verde (Arun et al., 2025)','Verify computation','Hashes','Machines without trust'],['HeteroES','Train with ES','1.9 KB record','Mixed personal PCs']],.6,1.5,[3.9,2.5,3.35,2.38],.62,{hl:5});
 T(s,'We inherit the ES algorithm, vLLM, leases and write-ahead logging. Our part is synchronizing without sending weights, sharing work among uneven GPUs, changing weights inside vLLM, and a complete system.',.6,5.65,12.13,.95,{fontSize:17}); }
{ const s=B('b-demo','Demo in pictures, if the clip does not play','Frames from HeteroES-Demo.mp4. Web page with test data; results from a real finished run. Report 4.7');
 [['Test the scorer in the notebook','img/demo-1.png'],['Choose settings','img/demo-2.png'],['Follow a run on the web page','img/demo-3.png'],['Read the test result','img/demo-4.png']].forEach(([t,p],k)=>{const x=.6+(k%2)*6.2,y=1.4+Math.floor(k/2)*2.8; s.addImage({path:p,x:x+1.0,y:y+.36,w:4.1,h:2.31,altText:t}); T(s,(k+1)+'. '+t,x+1.0,y,4.5,.32,{fontSize:14,bold:true});}); }
{ const s=B('b-refs','Main sources','Full list in the report');
 const R=['Douillard et al. (2023). DiLoCo. arXiv:2311.08105','Gray & Cheriton (1989). Leases. ACM SOSP','Kleppmann (2017). Designing Data-Intensive Applications','Kwon et al. (2023). vLLM / PagedAttention. arXiv:2309.06180','Moritz et al. (2018). Ray. arXiv:1712.05889','O’Neill (2014). PCG random number generators','Qiu et al. (2025). Evolution Strategies at Scale. arXiv:2509.24372','Qwen Team (2024). Qwen2.5 technical report. arXiv:2412.15115','Salimans et al. (2017). ES as an alternative to RL. arXiv:1703.03864','Shao et al. (2024). DeepSeekMath (GRPO). arXiv:2402.03300'];
 R.forEach((t,k)=>{const x=.6+(k%2)*6.2,y=1.55+Math.floor(k/2)*1.0; card(s,t,x,y,5.93,.8,PALE,{align:'left',fontSize:15,margin:10});}); }

// ================= ghi chú
let t=0,n=0; const mm=q=>Math.floor(q/60)+':'+String(q%60).padStart(2,'0'); const rep=[];
for(const [id,s,m] of IDS){ n++; const o=NOTES[id]; if(!o)throw Error('thiếu ghi chú '+id);
 if(m==='BACKUP'){s.addNotes('DỰ PHÒNG. Chỉ mở khi được hỏi.\n\n'+o.n.trim()); continue;}
 const w=o.n.trim().split(/\s+/).length; rep.push([n,id,o.t,w,Math.round(w/o.t*60),o.skip?'bỏ được':'']);
 s.addNotes(`[${mm(t)} – ${mm(t+o.t)}, ${o.t} giây]${o.skip?' CÓ THỂ BỎ KHI CHỈ CÓ 20 PHÚT.':''}\n\n${o.n.trim()}`); t+=o.t; }
console.table(rep); console.log('tổng',mm(t),'| bản 20 phút',mm(t-Object.values(NOTES).filter(o=>o.skip).reduce((a,o)=>a+o.t,0)));
(async()=>{const f='files/HeteroES-Slides.pptx'; await pres.writeFile({fileName:f}); await applyTheme(f,THEME); console.log('xong',f,n,'slide');})();
