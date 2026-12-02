// Editable five-slide presentation from the saved analysis. No model refitting.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const BUILD=path.join(ROOT,'.slide-build');
const OUT=path.join(ROOT,'presentation');
const SKILL='/Users/jessica/.codex/plugins/cache/openai-primary-runtime/presentations/26.1026.10807/skills/presentations';
const PYTHON='/Users/jessica/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3';
process.env.RUNTIME_NODE_MODULES='/Users/jessica/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
await fs.mkdir(BUILD,{recursive:true});
await fs.mkdir(OUT,{recursive:true});
const require=createRequire(path.join(BUILD,'package.json'));
const {Presentation,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation,resolvePresentationFont,applyPresentationChartFont}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const font=resolvePresentationFont();
console.log('Presentation font:',font);
const summary=JSON.parse(await fs.readFile(path.join(ROOT,'results/summary.json'),'utf8'));
const s=summary.new_hires;
const colors={navy:'#162A43',teal:'#176B87',orange:'#D46C36',muted:'#536579',white:'#FFFFFF',light:'#F4F7F9',line:'#D8E1E7'};
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const f1=n=>Number(n).toFixed(1);
const f2=n=>Number(n).toFixed(2);
function text(slide,name,value,x,y,w,h,size=28,color=colors.navy,bold=false,align='left'){
  const sh=slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  sh.text=value;
  sh.text.style={fontSize:size,typeface:font,color,bold,alignment:align,verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};
  return sh;
}
function slide(title,index){
  const sl=deck.slides.add();sl.background.fill=colors.white;
  text(sl,'heading',title,64,48,1152,78,44,colors.navy,true);
  text(sl,'page-number',`${index} / 5`,1135,674,80,24,18,colors.muted,false,'right');
  return sl;
}
function notes(sl,script,source){
  sl.speakerNotes.text=script+'\n\nSources and interpretation notes:\n'+source;
}
const qwiSource='U.S. Census Bureau, Quarterly Workforce Indicators (QWI), LED Extraction Tool. https://ledextract.ces.census.gov/qwi/all\nDefinitions: https://lehd.ces.census.gov/doc/QWI_101.pdf\nSchema and status flags: https://lehd.ces.census.gov/data/schema/latest/lehd_public_use_schema.html\nOriginal extract and hash: tech_hiring/data/raw/source.json. Exact filters: tech_hiring/data/raw/extract_request.json.';

// 1. Minimal title slide.
{
  const sl=deck.slides.add();sl.background.fill=colors.navy;
  text(sl,'course','STATS 202A FINAL PROJECT',64,58,1000,32,22,'#A9C6D8',true);
  text(sl,'title','Is the tech hiring\nslowdown hitting\nyounger workers harder?',64,150,1150,278,64,colors.white,true);
  text(sl,'subtitle','New hiring across 35 U.S. states, 2022–2024',68,468,1110,50,31,'#D8E5EE');
  text(sl,'presenter','Jessica Hung',68,595,1000,40,29,colors.white);
  notes(sl,'Target: 25 seconds.\n\nAs a computer science student, I wanted to understand whether the slowdown in tech hiring affected younger workers more. I compare changes in new hiring for ages 22–24 and ages 35–54 across states. This study describes hiring patterns. It does not identify the effect of AI.',qwiSource);
}
// 2. Flat, readable dataset description.
{
  const sl=slide('Census hiring data across 35 states',2);
  const rows=[
    ['Source','U.S. Census Quarterly Workforce Indicators'],
    ['Industries','Software publishing, hosting/data processing,\nand computer systems design / IT services'],
    ['Age groups','22–24 versus 35–54'],
    ['Period','Full calendar years 2022 and 2024'],
    ['Measure','New hires excluding recalls'],
    ['Sample','35 states with complete, usable records']
  ];
  let y=158;
  for(const [label,value] of rows){
    const h=label==='Industries'?80:54;
    text(sl,'label-'+label,label,66,y,190,h,24,colors.teal,true);
    text(sl,'value-'+label,value,270,y,935,h,28);
    y+=h+12;
  }
  text(sl,'sample-caveat','One observation per state. Coverage or suppression excludes 15 states.',66,613,1140,42,23,colors.muted);
  text(sl,'source','Source: U.S. Census Bureau, QWI, LED Extraction Tool',66,675,1000,24,18,colors.muted);
  notes(sl,'Target: 45 seconds.\n\nThese administrative data measure hiring flows. I sum all four quarters within each year and combine three nonoverlapping tech industries. The older group pools ages 35–44 and 45–54. I retain 35 states with complete records for both the hiring comparison and the regression variables. Fifteen states fail coverage or disclosure checks. I exclude suppressed cells rather than treating them as zero. Age is a proxy for career stage, rather than a direct measure of experience. These counts measure hiring accessions, not unique people or layoffs.\n\nTechnical detail if asked: NAICS 5132, 5182, and 5415, private ownership A05, all sexes. The exact design was recorded before inspecting these hiring outcomes. The earlier broad AI-exposure study asked a different question.',qwiSource+'\nSelection audit: tech_hiring/data/processed/state_audit.csv. Sample: tech_hiring/data/processed/states.csv.');
}
// 3. Explain the response and the actual three-predictor model.
{
  const sl=slide('Modeling the hiring growth gap',3);
  text(sl,'response-label','Response for each state',66,155,1100,37,25,colors.teal,true);
  text(sl,'response','Growth gap = young log growth − older log growth',66,206,1150,56,34,colors.navy,true);
  text(sl,'log-definition','Log growth = 100 × ln(2024 new hires / 2022 new hires)',66,271,1150,45,28);
  text(sl,'response-direction','A negative gap means weaker hiring growth for younger workers.',66,328,1150,42,25,colors.muted);
  text(sl,'model-label','Multiple linear regression: three baseline predictors',66,412,1150,40,27,colors.teal,true);
  text(sl,'predictors','Log tech employment (2022)\nLog younger-worker monthly earnings (2022)\nPrior age-group hiring growth gap (2019–2022)',66,464,1150,142,29);
  text(sl,'method-footer','C implementation, HC3 robust standard errors, five-fold state-level validation',66,638,1120,34,22,colors.muted);
  notes(sl,'Target: 65 seconds.\n\nFor each state, I calculate the difference in log hiring growth between the age groups. A negative value means younger workers had weaker growth. I use log growth because it compares relative changes, and its units are log points. I first estimate the mean gap with an intercept-only regression. I then fit a multiple linear regression with three predictors: baseline tech employment, younger-worker earnings, and the prior age-gap hiring growth from 2019 to 2022. The state-level response is the same in both analyses.\n\nThe C program uses reorthogonalized QR for ordinary least squares. It centers the predictors using training-only means, calculates HC3 robust standard errors, and predicts held-out states in five-fold cross-validation.\n\nDetails if asked: Gap_s = alpha + beta1*ln(2022 employment_s) + beta2*ln(2022 young earnings_s) + beta3*prior gap_s + error_s. Full-sample centering makes the intercept equal the sample mean by OLS construction. Its equality across models is not independent evidence of robustness to controls. The prior gap shares the 2022 endpoint with the response and can reflect regression to the mean.',qwiSource+'\nMethod: tech_hiring/docs/findings.md and tech_hiring/src/regression.c.');
}
// 4. Editable evidence chart, preserving signed values and percentage units.
{
  const sl=slide('New hiring declined more for younger workers',4);
  text(sl,'chart-subtitle','Average new-hire growth, 2022–2024',66,146,720,38,26,colors.muted);
  const chart=sl.charts.add('bar',{
    name:'Age-group hiring growth',position:{left:54,top:204,width:742,height:319},
    categories:['Ages 22–24','Ages 35–54'],
    series:[{name:'New-hire growth',values:[Number((s.mean_young_growth_pct/100).toFixed(3)),Number((s.mean_older_growth_pct/100).toFixed(3))],
      fill:colors.teal,points:[{idx:0,fill:colors.orange},{idx:1,fill:colors.teal}],valuesFormatCode:'0.0%'}],
    barOptions:{direction:'bar',grouping:'clustered',gapWidth:85},hasLegend:false,
    chartFill:colors.white,plotAreaFill:colors.white,
    xAxis:{visible:true,tickLabelPosition:'low',textStyle:{fontSize:24,fill:colors.navy},line:{fill:'none',width:0},majorGridlines:null},
    yAxis:{visible:true,numberFormatCode:'0%',min:-.5,max:0,majorUnit:.1,
      textStyle:{fontSize:22,fill:colors.muted},line:{fill:colors.line,width:1},majorGridlines:{fill:colors.line,width:.5}},
    dataLabels:{showValue:true,position:'inEnd',numberFormatCode:'0.0%',textStyle:{fontSize:28,bold:true,fill:colors.white}}
  });
  applyPresentationChartFont(chart,{fontFamily:font});
  text(sl,'count','34 of 35 states',840,172,376,62,43,colors.teal,true);
  text(sl,'count-description','had weaker younger-worker\nhiring growth',840,244,376,85,27);
  text(sl,'estimate','−14.70 log points',840,364,376,48,31,colors.navy,true);
  text(sl,'interval','95% HC3 interval\n[−18.44, −10.95]\np < .001',840,426,376,125,25,colors.muted);
  text(sl,'ordinary-gap','9.6 percentage points weaker average ordinary growth for ages 22–24',66,582,1150,45,29,colors.navy,true);
  text(sl,'inference-note','Equal weight per state. Approximate inference assumes independent states.',66,640,1150,31,21,colors.muted);
  notes(sl,'Target: 75 seconds.\n\nAcross the 35 included states, new hiring fell by an average of 38.5 percent among younger workers and 28.9 percent among older workers. That is approximately 9.6 percentage points weaker ordinary growth for younger workers. The pattern appears in 34 of 35 states.\n\nThe primary inferential response is the difference in log growth. Its equal-state mean is minus 14.70 log points, with an approximate 95 percent HC3 interval from minus 18.44 to minus 10.95. The interval excludes zero under the state-independence approximation. This is a descriptive age-group difference.\n\nDo not confuse the two scales: the ordinary growth difference is minus 9.62 percentage points, while the log-growth difference is minus 14.70 log points. The inferential values shown are from the intercept-only regression, not an age coefficient in the three-predictor model. P-value is approximately 2.71e-9, displayed conservatively as p < .001. Model-based uncertainty does not account for all common national/regional shocks or disclosure protection.',qwiSource+'\nNumbers: tech_hiring/results/summary.json (new_hires) and tech_hiring/results/new_hires/coefficient_intervals.csv. The chart and embedded workbook store the displayed values rounded to one decimal percentage point; statistical calculations retain full precision.');
}
// 5. Retain the prediction limitation as well as the substantive finding.
{
  const sl=slide('A consistent hiring gap with limited prediction',5);
  text(sl,'prediction-title','Regression performance',66,154,670,42,29,colors.teal,true);
  text(sl,'performance','Full-model training R²: 0.161\nFive-fold RMSE: 10.85 log points\nTraining-mean baseline RMSE: 10.82 log points',66,214,1120,143,29);
  text(sl,'checks-title','Sensitivity checks',66,385,1120,42,29,colors.teal,true);
  text(sl,'checks','The negative gap persists when recalls are included.\nEvery leave-one-state-out interval remains below zero.',66,443,1145,90,28);
  text(sl,'conclusion','Younger workers had a larger decline in new hiring\nin these tech industries and included states.',66,554,1148,89,32,colors.navy,true);
  text(sl,'limits','AI causation is unresolved. Age composition, exclusions, baseline year, and shared shocks limit interpretation.',66,663,1055,43,18,colors.muted);
  notes(sl,'Target: 70 seconds.\n\nThe multiple regression explains about 16 percent of the observed variation, but its held-out prediction error is similar to the simple training-mean baseline. The full model has RMSE 10.85 log points, compared with 10.82 for that baseline. So the average gap is clear, while these predictors do little to identify which states have the largest gaps.\n\nThe negative mean gap persists when I include recall hires and when I leave each state out in turn. However, these checks share the same data and assumptions. There is no direct AI-adoption measure or non-tech comparison, and states share economic shocks. The 2022 hiring boom and changing age composition can also matter. The finding applies to these industries and 35 states.\n\nMy conclusion is a larger decline in younger-worker hiring in this sample. Further analysis would be needed to explain why.\n\nIf asked whether AI caused it: No. There is no AI treatment or credible causal comparison.\nIf asked why significant mean but weak prediction: A consistently negative average can coexist with limited ability to explain state-to-state variation.\nIf asked about the earlier project: The broad industry study asked a different question. This new design fixed ages, years, industries, and eligibility before inspecting these hiring outcomes.\n\nTotal target speaking time: 4 minutes 40 seconds.',qwiSource+'\nMetrics: tech_hiring/results/new_hires/metrics.csv. Sensitivities: tech_hiring/results/summary.json and tech_hiring/results/leave_one_state_out.csv.');
}

for(let i=0;i<deck.slides.items.length;i++){
  const sl=deck.slides.items[i];
  const png=await deck.export({slide:sl,format:'png',scale:1});
  await fs.writeFile(path.join(BUILD,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));
  const layout=await sl.export({format:'layout'});
  await fs.writeFile(path.join(BUILD,`slide-${i+1}.layout.json`),await layout.text());
}
const candidate=path.join(BUILD,'candidate.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidate);
const result=await finalizePresentation({
  workspaceDir:ROOT,candidatePath:candidate,finalPath:path.join(OUT,'tech_hiring_presentation.pptx'),
  pythonExecutable:PYTHON,
  integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit'],
  explicitTotalSlideCount:5,requiredNativeChartOwnerSlides:[4],requiredNativeTableOwnerSlides:[],
  materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:[font]},
  verifyArtifactToolImport:true,receiptPath:path.join(BUILD,'validation.json')
});
console.log(JSON.stringify(result,null,2));
