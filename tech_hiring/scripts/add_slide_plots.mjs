// Edit the existing deck: six timed slides plus two hidden diagnostic backups.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const BUILD=path.join(ROOT,'.slide-build');
const SKILL='/Users/jessica/.codex/plugins/cache/openai-primary-runtime/presentations/26.1026.10807/skills/presentations';
const PYTHON='/Users/jessica/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3';
process.env.RUNTIME_NODE_MODULES='/Users/jessica/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const require=createRequire(path.join(BUILD,'package.json'));
const {FileBlob,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const SOURCE=path.join(BUILD,'original-five-slide.pptx');
const deck=await PresentationFile.importPptx(await FileBlob.load(SOURCE));
const data=JSON.parse(await fs.readFile(path.join(BUILD,'plot_data.json'),'utf8'));
const summary=JSON.parse(await fs.readFile(path.join(ROOT,'results/summary.json'),'utf8'));
const C={navy:'#162A43',teal:'#176B87',orange:'#D46C36',muted:'#536579',line:'#D8E1E7',white:'#FFFFFF'};
const FONT='Helvetica Neue';
const round=(x,d=4)=>Number(Number(x).toFixed(d));
const chartSources='U.S. Census Bureau QWI, original source and filters in tech_hiring/data/raw/. Definitions: https://lehd.ces.census.gov/doc/QWI_101.pdf. Processed sample: tech_hiring/data/processed/states.csv. Numerical estimates: tech_hiring/results/summary.json. State regressions: tech_hiring/results/new_hires/. No new model fits or outcome selection occurred for this deck revision.';
function txt(sl,name,value,x,y,w,h,size=28,color=C.navy,bold=false,alignment='left'){
  const sh=sl.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  sh.text=value;sh.text.style={typeface:FONT,fontSize:size,color,bold,alignment,verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};return sh;
}
async function named(i,name){
  const result=await deck.inspect({select:`$.slides[${i}].elements[?(@.name == '${name}')]`,include:['id']});
  return result.records.map(r=>r.id);
}
function setup(sl,title){sl.background.fill=C.white;txt(sl,'heading',title,64,48,1152,78,44,C.navy,true);}
function scatter(sl,series,position,xAxis,yAxis){
  const ch=sl.charts.add('scatter',{position,series,scatterOptions:{style:'lineWithMarkers'},hasLegend:false,
    chartFill:C.white,plotAreaFill:C.white,
    xAxis:{visible:true,tickLabelPosition:'low',textStyle:{fontSize:21,fill:C.muted},line:{fill:C.line,width:1},majorGridlines:{fill:C.line,width:.5},...xAxis},
    yAxis:{visible:true,tickLabelPosition:'low',textStyle:{fontSize:21,fill:C.muted},line:{fill:C.line,width:1},majorGridlines:{fill:C.line,width:.5},...yAxis}});
  applyPresentationChartFont(ch,{fontFamily:FONT});return ch;
}
// Inspect and render source before changing content or order.
for(let i=0;i<deck.slides.items.length;i++){
  const image=await deck.export({slide:deck.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(BUILD,`before-more-plots-${i+1}.png`),new Uint8Array(await image.arrayBuffer()));
}
await fs.writeFile(path.join(BUILD,'source-layout.ndjson'),(await deck.inspect({kind:'slide,layout,textbox,chart',maxChars:18000})).ndjson??'');

// Replace only the dense final content slide, preserving the original design.
const last=deck.slides.items[4];
for(const n of ['prediction-title','performance','checks-title','checks','conclusion','limits']){
  const ids=await named(4,n);if(ids.length)deck.delete(ids);
}
for(const id of await named(4,'heading'))deck.resolve(id).text='State-level prediction remains weak';
txt(last,'rmse-caption','Five-fold prediction error (log points)',66,148,745,38,27,C.muted);
const rmse=last.charts.add('bar',{
  position:{left:54,top:205,width:760,height:300},categories:['Training mean','Size + earnings','+ prior hiring gap'],
  series:[{name:'Out-of-fold RMSE',values:data.metrics.map(r=>round(r.cv_rmse,2)),fill:C.teal,
    points:[{idx:0,fill:'#AABAC5'},{idx:1,fill:C.teal},{idx:2,fill:'#6DA5A1'}],valuesFormatCode:'0.00'}],
  barOptions:{direction:'bar',grouping:'clustered',gapWidth:55},hasLegend:false,
  xAxis:{visible:true,tickLabelPosition:'low',textStyle:{fontSize:23,fill:C.navy},line:{fill:'none',width:0},majorGridlines:null},
  yAxis:{visible:true,min:0,max:13,majorUnit:3,numberFormatCode:'0',textStyle:{fontSize:21,fill:C.muted},majorGridlines:{fill:C.line,width:.5}},
  dataLabels:{showValue:true,position:'outEnd',numberFormatCode:'0.00',textStyle:{fontSize:23,fill:C.navy,bold:true}},chartFill:C.white,plotAreaFill:C.white
});applyPresentationChartFont(rmse,{fontFamily:FONT});
txt(last,'r-squared','R² = 0.161',855,185,360,58,40,C.teal,true);
txt(last,'prediction-meaning','Baseline state characteristics\nexplain limited variation\nin the size of the gap.',855,268,360,135,27);
txt(last,'prediction-warning','Adding prior trends does\nnot improve held-out RMSE.',855,429,360,85,25,C.muted);
txt(last,'conclusion','Younger workers had a larger hiring decline\nin the included industries and states.',66,555,1148,90,32,C.navy,true);
txt(last,'limitations','This descriptive finding cannot identify an AI effect. Exclusions and shared shocks limit interpretation.',66,661,1055,43,19,C.muted);
last.speakerNotes.text='Target: 65 seconds.\n\nThe average age gap is consistent, but predicting which states have the largest gaps is harder. This chart compares out-of-fold RMSE, where lower is better. The full regression has RMSE 10.85 log points, compared with 10.82 for a training-mean baseline. It explains about 16 percent of observed variation in the training data. These state predictors add little predictive accuracy.\n\nThe negative mean gap also persists when recalls are included and when each state is left out. Those checks are available in backup slides. My conclusion is a larger decline in younger-worker hiring in these industries and included states. There is no direct AI-adoption measure or non-tech comparison, and shared economic shocks and changing age composition limit interpretation. Further analysis would be needed to explain why.\n\nSTOP HERE for the timed presentation. Two hidden backup slides follow for questions only.\n\n'+chartSources;

// New fifth main slide: every eligible state appears once.
deck.slides.insert({after:deck.slides.items[3]});
const states=deck.slides.items[4];
setup(states,'Younger growth was weaker in 34 of 35 states');
txt(states,'scatter-subtitle','Each dot represents one included state, 2022–2024',66,145,1130,38,26,C.muted);
scatter(states,[
  {name:'Equal growth',xValues:[-.6,-.1],values:[-.6,-.1],line:{fill:'#8C9BA6',width:1.5,style:'dash'},marker:{symbol:'none'}},
  {name:'Included states',xValues:data.states.map(r=>round(Number(r.older_growth_pct)/100)),values:data.states.map(r=>round(Number(r.young_growth_pct)/100)),
    line:{fill:'none',width:0},marker:{symbol:'circle',size:7,fill:C.teal}}
],{left:160,top:202,width:650,height:370},{min:-.65,max:-.05,majorUnit:.1,numberFormatCode:'0%'},{min:-.65,max:-.05,majorUnit:.1,numberFormatCode:'0%',title:{text:'Ages 22–24: new-hire growth (%)',textStyle:{fontSize:23,fill:C.muted}}});
txt(states,'x-axis-label','Ages 35–54: new-hire growth (%)',200,586,610,38,25,C.muted,false,'center');
txt(states,'scatter-key','Dashed line:\nequal growth',875,230,340,85,28,C.navy,true);
txt(states,'scatter-interpretation','Dots below the line\nindicate a larger decline\nfor younger workers.',875,354,340,135,28,C.teal,true);
txt(states,'scatter-caution','The states share economic shocks, so the dots are not fully independent.',66,644,1145,35,22,C.muted);
states.speakerNotes.text='Target: 45 seconds.\n\nThe aggregate difference is visible across individual states. The horizontal axis shows older-worker hiring growth and the vertical axis shows younger-worker hiring growth. The dashed diagonal represents equal growth. A point below that line means younger workers had a larger decline. Thirty-four of the 35 dots fall below it, so the pattern is not confined to one large state. Each dot receives equal weight in the main estimate. States share economic shocks, so this visual consistency should not be treated as 35 independent experiments or proof of an AI effect.\n\n'+chartSources;

// Backup 1: editable confidence-interval plot with the exact reported endpoints.
const sensitivity=deck.slides.add();setup(sensitivity,'Backup: the age gap persists across hiring measures');sensitivity.hidden=true;
txt(sensitivity,'ci-caption','Mean young-minus-older log-growth gap and approximate 95% HC3 interval',66,145,1140,42,26,C.muted);
const nh=summary.new_hires,ah=summary.all_hires;
const ciSeries=[
  {name:'New-hire interval',xValues:nh.approx_95_ci.map(v=>round(v)),values:[0,0],line:{fill:C.teal,width:3},marker:{symbol:'none'}},
  {name:'All-hire interval',xValues:ah.approx_95_ci.map(v=>round(v)),values:[1,1],line:{fill:C.teal,width:3},marker:{symbol:'none'}},
  {name:'Means',xValues:[round(nh.equal_state_mean_gap_logpoints),round(ah.equal_state_mean_gap_logpoints)],values:[0,1],line:{fill:'none',width:0},marker:{symbol:'circle',size:10,fill:C.teal}},
  {name:'Zero',xValues:[0,0],values:[-.5,1.5],line:{fill:'#8C9BA6',width:1,style:'dash'},marker:{symbol:'none'}}
];
scatter(sensitivity,ciSeries,{left:245,top:206,width:950,height:302},{min:-25,max:1,majorUnit:5,numberFormatCode:'0'},{visible:false,min:-.5,max:1.5,majorUnit:1,majorGridlines:null});
txt(sensitivity,'all-hire-label','All hires',66,270,180,42,27,C.navy,true);
txt(sensitivity,'new-hire-label','New hires',66,412,180,42,27,C.navy,true);
txt(sensitivity,'ci-axis','Young minus older hiring growth (log points)',277,522,880,39,25,C.muted,false,'center');
txt(sensitivity,'leave-out','Leaving out each state in turn keeps every interval below zero.',66,587,1145,45,28,C.navy,true);
txt(sensitivity,'ci-limit','These checks reuse the same data and state-independence approximation.',66,647,1130,35,22,C.muted);
sensitivity.speakerNotes.text='Optional backup only. Do not present within the five-minute talk unless asked.\n\nNew hires exclude recalls. All hires include recalls and use the exact same 35 states. The approximate HC3 intervals are negative for both definitions. The new-hire mean is -14.70 log points with interval [-18.44,-10.95]. The all-hire mean is -13.60 with interval [-17.09,-10.11]. Every leave-one-state-out upper confidence limit also remains negative. The intervals assume independence across states. This is a sensitivity check with shared data and assumptions, not an independent replication.\n\n'+chartSources;

// Backup 2: prediction calibration and residual spread as native scatter charts.
const diagnostic=deck.slides.add();setup(diagnostic,'Backup: prediction and residual diagnostics');diagnostic.hidden=true;
txt(diagnostic,'calibration-label','Held-out predictions',66,147,550,40,28,C.teal,true);
txt(diagnostic,'residual-label','Residuals versus fitted values',690,147,530,40,28,C.teal,true);
const pred=data.predictions;
scatter(diagnostic,[
  {name:'Perfect prediction',xValues:[-50,30],values:[-50,30],line:{fill:'#8C9BA6',width:1.5,style:'dash'},marker:{symbol:'none'}},
  {name:'States',xValues:pred.map(r=>round(r.actual,2)),values:pred.map(r=>round(r.oof_prediction,2)),line:{fill:'none',width:0},marker:{symbol:'circle',size:6,fill:C.teal}}
],{left:70,top:214,width:532,height:333},{min:-50,max:30,majorUnit:20,numberFormatCode:'0',textStyle:{fontSize:19,fill:C.muted}},{min:-50,max:30,majorUnit:20,numberFormatCode:'0',textStyle:{fontSize:19,fill:C.muted}});
scatter(diagnostic,[
  {name:'Zero residual',xValues:[-30,0],values:[0,0],line:{fill:'#8C9BA6',width:1.5,style:'dash'},marker:{symbol:'none'}},
  {name:'States',xValues:pred.map(r=>round(r.fitted,2)),values:pred.map(r=>round(r.residual,2)),line:{fill:'none',width:0},marker:{symbol:'circle',size:6,fill:C.teal}}
],{left:696,top:214,width:520,height:333},{min:-30,max:0,majorUnit:10,numberFormatCode:'0',textStyle:{fontSize:19,fill:C.muted}},{min:-40,max:40,majorUnit:20,numberFormatCode:'0',textStyle:{fontSize:19,fill:C.muted}});
txt(diagnostic,'calibration-x','Actual gap (log points)',152,554,430,35,24,C.muted,false,'center');
txt(diagnostic,'residual-x','Fitted gap (log points)',765,554,430,35,24,C.muted,false,'center');
txt(diagnostic,'calibration-y','Vertical axis: out-of-fold prediction',80,601,545,35,22,C.muted);
txt(diagnostic,'residual-y','Vertical axis: residual',700,601,510,35,22,C.muted);
txt(diagnostic,'diagnostic-takeaway','The regression struggles to predict differences between states.',66,650,1130,36,26,C.navy,true);
diagnostic.speakerNotes.text='Optional backup only. Left: each predicted value comes from a model fitted without that state’s fold. The dashed line indicates perfect prediction. Predictions have much less variation than actual gaps and fail to capture some extremes. Right: full-sample residuals against fitted values help identify outliers and unequal spread. These are diagnostics for the multiple-regression model, not proof of model assumptions. Leverage/Cook’s distances and numerical details remain in the analysis files.\n\n'+chartSources;

// Retiming and clear stopping point for a 4:40 main presentation.
for(const [i,oldTime,newTime] of [[0,25,20],[1,45,35],[2,65,50],[3,75,65]]){
  deck.slides.items[i].speakerNotes.text=deck.slides.items[i].speakerNotes.text.replace(`Target: ${oldTime} seconds.`,`Target: ${newTime} seconds.`);
}
for(let i=1;i<deck.slides.items.length;i++){
  const label=i<6?`${i+1} / 6`:`Backup ${i-5} / 2`;
  const ids=await named(i,'page-number');
  if(ids.length)for(const id of ids){const sh=deck.resolve(id);sh.text=label;sh.position={left:1085,top:674,width:130,height:24};}
  else txt(deck.slides.items[i],'page-number',label,1085,674,130,24,18,C.muted,false,'right');
}
for(let i=0;i<deck.slides.items.length;i++){
  const png=await deck.export({slide:deck.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(BUILD,`more-plots-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));
}
const candidate=path.join(BUILD,'more-plots-candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidate);
execFileSync(PYTHON,[path.join(ROOT,'scripts/preserve_chart_workbook.py'),SOURCE,candidate],{stdio:'inherit'});
await fs.mkdir(path.join(BUILD,'finalized'),{recursive:true});
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,finalPath:path.join(BUILD,'finalized/more-plots-final-v1.pptx'),
  pythonExecutable:PYTHON,integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],explicitTotalSlideCount:8,
  requiredNativeChartOwnerSlides:[4,5,6,7,8],requiredNativeTableOwnerSlides:[],materializeLiteralChartWorkbooks:true,
  fontPolicy:{basis:'reference',families:[FONT],referencePath:SOURCE,referenceSha256:createHash('sha256').update(await fs.readFile(SOURCE)).digest('hex')},
  verifyArtifactToolImport:true,receiptPath:path.join(BUILD,'more-plots-validation.json')});
console.log(JSON.stringify({finalPath:result.finalPath,slides:8,mainSlides:6,hiddenBackups:2,chartCheck:result.nativeChartValidation},null,2));
