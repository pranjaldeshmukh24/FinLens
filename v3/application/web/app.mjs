import audit from './verification.mjs'
import {evidence,verificationPanel,compareRuns} from './additions.mjs'
let original,replay,completeReplay,completeFresh,run='replay',lastSearch=''
import I from './icons.mjs'
import {readPdfs,importPdfs,clearPdfs} from './import.mjs'
const $=s=>document.querySelector(s),root=$('#root')
const esc=s=>String(s??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]))
const show=s=>esc(s).replace(/\n/g,'<br>')
const firms={HDFCBANK:'HDFC Bank',TCS:'TCS',HINDUNILVR:'HUL',RELIANCE:'Reliance',MARUTI:'Maruti Suzuki'}
const friendly=s=>s.replaceAll('_',' ').replace(/^\w/,x=>x.toUpperCase())
const fmt=n=>Number(n).toLocaleString('en-IN',{maximumFractionDigits:2})
const pct=(p,n)=>n?(100*p/n).toFixed(1)+'%':'—'
const btn=(id,content,cl='',attr='')=>`<button type="button" class="${cl}" data-act="${id}" ${attr}>${content}</button>`
const sel=(id,opts,value)=>`<select aria-label="${id}" id="${id}">${Object.entries(opts).map(([v,l])=>`<option value="${esc(v)}" ${v===value?'selected':''}>${esc(l)}</option>`).join('')}</select>`
const api=async(path,body,method)=>{let r=await fetch(path,{method:method||(body?'POST':'GET'),cache:'no-store',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});if(!r.ok)throw Error(path+' returned '+r.status);return r.json()}
const download=(s,file,type='application/json')=>{let u=URL.createObjectURL(new Blob([typeof s==='string'?s:JSON.stringify(s,null,2)],{type})),a=document.createElement('a');a.href=u;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(u),5000)}
const csv=rows=>rows.map(row=>row.map(v=>'"'+(/^[\s]*[=+@-]/.test(String(v))?"'":'')+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n')
let view='chat',context={},conversation=[],events=[],draft='',ready=false,busy=false,search='',cat='all',split='final',status='all',tab='live',company='all',fy='all',error='',note='',reports=[],catalog=[],metrics=null,exp=null,model={},freshChallenge=null,modelComparison=null,index={},storageError='',running=null,queued={},save=localStorage.finlensSave==='yes',timer
const worker=new Worker('/worker.mjs',{type:'module'})
function notify(t){const el=$('#toast');el.textContent=t;el.hidden=false;clearTimeout(timer);timer=setTimeout(()=>el.hidden=true,4800)}
function render(){
 const y=scrollY
 root.innerHTML=`<header><div class="nav"><button class="logo" data-act="chat"><img src="/favicon.svg" width="34" height="34" alt="">FinLens</button>
 <nav>${[['chat','Research','MessageSquareText'],['reports','Reports','Library'],['eval','Evaluations','ChartNoAxesCombined']].map(([v,l,i])=>btn(v,I[i]+l,view===v?'on':'')).join('')}</nav>
 ${btn('new',I.SquarePen+'New chat','outline new',busy?'disabled':'')}</div></header>
 <main class="${view} ${view==='chat'&&!conversation.length?'home':''}">${view==='chat'?chat():view==='reports'?library():evaluation()}</main>
 <dialog id="detail"></dialog><div id="toast" hidden role="status"></div>`
 if(view==='chat'){
  $('#question').value=draft
  if(!conversation.length)window.scrollTo(0,0)
 }else if(view==='eval')rows()
 if(y&&view!=='chat')scrollTo(0,y)
}
function dialog(title,html){
 const d=$('#detail');d.innerHTML=`<div class="dialogHead"><h2>${esc(title)}</h2>${btn('close',I.X,'square','aria-label="Close"')}</div><section>${html}</section>`;if(!d.open)d.showModal()
}
function sourceInfo(slot){
 const [t,,y,p]=slot.split('-');return firms[t]+' · FY'+y+' '+(p==='FY'?'annual report':p+' results')
}
function sourceLink(s,page,cell){
 const x=catalog.find(r=>r.slot===s)
 if(!x)return ''
 const direct=x.url&&!cell&&x.url.match(/\.pdf($|\?)/i)
 const url=direct?x.url+(page?'#page='+page:''):x.archive
 return url?.startsWith('https://')?`<a href="${esc(url)}" rel="noopener noreferrer" target="_blank">${direct?'Open report':'Company archive'} ${I.ExternalLink}</a>`:''
}
const prompts=[
 ['ChartLine','Profit trend','How has HDFC Bank’s profit grown over the last 1.5 years?'],
 ['Scale','Comparison','Compare TCS and Reliance revenue from operations in FY25.'],
 ['BookOpen','Report insight','What does TCS say about Project Aalingana in its FY24 annual report?'],
 ['Calculator','Calculation','What was Maruti Suzuki’s net profit margin in FY26?']
]
function composer(){
 return `<form id="ask"><textarea rows="2" id="question" maxlength="2000" aria-label="Ask a question" placeholder="${conversation.length?'Ask a follow-up or start a new topic…':'Ask about a company, metric or disclosure…'}"></textarea>
 <div class="line"><button type="button" class="quiet" data-act="reports">${I.Library} ${ready?'75 filings · FY24–FY26':error?'Index unavailable':'Opening report index…'}</button>
 <button type="submit" class="primary" ${!ready||busy?'disabled':''}>${busy?'Searching…':'Ask'} ${I.Send}</button></div></form>
 ${error?`<p class="alert">${esc(error)} ${btn('reload','Reload')}</p>`:''}
 <div class="consent"><label><input type="checkbox" id="save" ${save?'checked':''}> Save chats for evaluation</label>${btn('privacy',I.CircleHelp,'square','aria-label="Privacy and evaluation details"')}<span>${save?'Private · 30 days':'Session only'}</span></div>`
}
function chat(){
 if(!conversation.length)return `<div class="welcome"><div class="eyebrow"><span></span> Financial research <span></span></div>
 <h1>What are you <em>researching?</em></h1>
 <p class="lede">Explore historical filings from five Indian companies, with sources for every answer.</p>
 ${composer()}
 <div class="firms">${Object.entries(firms).map(([t,n],i)=>btn('firm:'+t,`<i class="f${i}"></i>${n}`,'chip')).join('')}</div>
 <section class="ideas"><h2>Try a question</h2><div class="tiles">${prompts.map(([icon,l,q],i)=>btn('example:'+i,`<span>${I[icon]} ${l}</span>${q}`,'tile')).join('')}</div></section>
 <footer>Research preview · Consolidated figures through March 2026 · ${btn('reports',reports.length?reports.filter(x=>x.mode==='selected').length+' partial reports':'See coverage','link')}</footer></div>`
 return `<div id="thread">${conversation.map(e=>`<article id="q${e.id}"><div class="user">${show(e.question)}</div>${e.result?answer(e):'<div class="waiting">Searching the reports…</div>'}</article>`).join('')}</div><div class="sticky">${composer()}</div>`
}
function chart(r){
 if(!r.table)return ''
 const data=r.values.filter(x=>x.unit==='INR crore'&&r.citations.some(c=>c.slot.startsWith(x.ticker+'-')&&c.quote.includes(x.period)&&!/(?:change|difference|average|sum)/.test(x.metric)))
 if(data.length<2||data.length>15||new Set(data.map(x=>x.metric)).size>1||data.some(x=>x.value<0))return ''
 const max=Math.max(...data.map(x=>x.value),1)
 return `<div class="chart"><b>${esc(friendly(data[0].metric))} · ₹ crore</b>${data.map(x=>`<div><span>${esc(firms[x.ticker])} ${esc(x.period)}</span><div><i style="width:${x.value/max*100}%"></i></div><strong>${fmt(x.value)}</strong></div>`).join('')}</div>`
}
function table(headers,body){return `<div class="scroll"><table><thead><tr>${headers.map(s=>`<th>${esc(s)}</th>`).join('')}</tr></thead><tbody>${body.map(r=>`<tr>${r.map(v=>`<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`}
function answer(e){
 const r=e.result,c=r.citations||[]
 return `<div class="reply"><div class="line"><b class="by"><img src="/favicon.svg" width="24" height="24" alt="">FinLens</b><small>${esc(r.status==='answer'?r.route==='financial'?'Financial statements':r.model?'AI synthesis · '+r.model:'Report extracts':friendly(r.status))}</small></div>
 <div class="prose">${show(r.text)}</div>${r.formula?`<div class="formula">${I.Calculator} ${esc(r.formula)}</div>`:''}
 ${chart(r)}${r.table?`<details ${r.table.rows.length<5?'open':''}><summary>Data table · ${r.table.rows.length} rows</summary>${table(r.table.headers,r.table.rows)}${btn('csv:'+e.id,I.Download+'Export table','quiet')}</details>`:''}
 ${r.notes?.length?`<div class="notes">${r.notes.map(esc).join('<br>')}</div>`:''}
 ${c.length?`<details><summary>Sources · ${c.length}</summary>${c.map((s,i)=>btn('source:'+e.id+':'+i,`<b>[${i+1}] ${esc(sourceInfo(s.slot))}</b><span>${esc(s.cell||'p. '+s.page)} ${I.ChevronRight}</span>`,'ref')).join('')}</details>`:''}
 <div class="line actions"><div>${btn('up:'+e.id,I.ThumbsUp,'square '+(e.feedback==='up'?'active':''),'aria-label="Helpful"')}${btn('down:'+e.id,I.ThumbsDown,'square '+(e.feedback==='down'?'active':''),'aria-label="Not helpful"')}${btn('copy:'+e.id,I.Copy,'square','aria-label="Copy answer"')}</div>${btn('trace:'+e.id,fmt(e.latencyMs)+' ms · View checks','quiet')}</div></div>`
}
async function persist(e){
 if(!e.saved)return
 const prior=queued[e.id]||Promise.resolve()
 queued[e.id]=prior.then(async()=>{if(!e.saved)return;try{await api('/api/events',e);storageError=''}catch{e.saved=false;storageError='Could not save this event. It remains available in this tab.';notify(storageError)}})
 const task=queued[e.id];try{await task}finally{if(queued[e.id]===task)delete queued[e.id]}
}
async function ask(q){
 q=q.trim()
 if(!q||busy||!ready)return
 const e={id:crypto.randomUUID(),at:new Date().toISOString(),question:q,saved:save,feedback:null,review:null,judge:null,priorContext:context,corpus:index.sha,extraReports:reports.filter(r=>r.mode==='device').map(r=>r.slot)}
 running=e;conversation.push(e);busy=true;draft='';view='chat';render();scrollTo(0,document.body.scrollHeight)
 worker.postMessage({type:'ask',id:e.id,question:q,context})
}
worker.onmessage=async({data:d})=>{
 if(d.type==='found'){
   const container=$('#passageList')
   if(container)container.innerHTML=d.matches.map(c=>`<h3>${esc(sourceInfo(c.slot))} · p. ${c.page}</h3><blockquote>${show(c.quote)}</blockquote><p>${sourceLink(c.slot,c.page)}</p>`).join('')||'<p>No matching pages. Try fewer words or a broader period.</p>'
   return
 }
 if(d.type==='ready'){index=d;reports=d.reports;ready=true;render();return}
 if(d.type==='page'){if($('#pageBody')?.dataset.trace===d.id)$('#pageBody').textContent=d.text||'Full page text is unavailable for this source.';return}
 if(d.type==='error'&&!d.id){error=d.message;render();return}
 if(!running||d.id!==running.id)return
 let e=running
 e.result=d.result||{text:'There was an error reading the index. Please try again.',status:'error',citations:[],values:[],route:'error'}
 Object.assign(e,{shadow:d.shadow,checks:d.checks||{pass:false,tests:{response:false},flags:['Engine error']},latencyMs:d.latencyMs||0,version:d.version||'error'})
 context=e.result.context||{}
 if(e.result.route==='retrieval' && reports.some(r=>r.mode==='selected'&&e.result.context?.tickers?.includes(r.slot.split('-')[0]))){
   e.result.notes=[...(e.result.notes||[]),'Some annual filings for this company selection have only selected pages. Check Reports for coverage.']
 }
 if(model.generator&&e.result.route==='retrieval'&&e.result.status==='answer'){
  const start=performance.now();try{const gen=await api('/api/model',{action:'synthesize',question:e.question,result:e.result})
   e.result.extract=e.result.text;e.result.text=gen.text;e.result.model=gen.model;e.tokens=gen.tokens;e.result.claims=gen.claims;e.result.promptVersion=gen.promptVersion;e.result.notes=[...(e.result.notes||[]),"AI synthesis from the cited excerpts. Source and literal checks passed; semantic accuracy still requires review."];Object.assign(e.checks.tests,gen.checks||{});e.checks.flags.push("Generated claims require semantic review")
   e.checks.tests.writerHasSourceNumbers=!!gen.citationNumbers?.length;e.checks.pass=Object.values(e.checks.tests).every(Boolean)
  }catch{e.checks.flags.push('Local model unavailable or result rejected. Showing source excerpts.')}finally{e.modelMs=performance.now()-start;e.latencyMs+=e.modelMs}
 }
 busy=false;running=null;events.unshift(e);persist(e)
 render();if(view==='chat')$('#q'+e.id)?.scrollIntoView({behavior:'smooth',block:'start'})
 if(model.judge)judge(e)
}
worker.onerror=()=>{error='Could not open the search engine.';render()}
async function judge(e){
 try{e.judge=await api('/api/model',{action:'judge',question:e.question,result:e.result});e.judgeError=null}catch{e.judgeError='Judge unavailable or invalid response.'}
 await persist(e)
 if(view==='eval'&&!$('#detail')?.open)render()
}
function library(){
 let data=reports.filter(r=>(company==='all'||r.slot.startsWith(company+'-'))&&(fy==='all'||r.slot.split('-')[2]===fy))
 const n=reports.filter(r=>r.mode==='selected').length
 return `<div class="page"><div class="line"><h1>Report library</h1>${btn('import',I.FolderOpen+'Add local reports','primary')}</div>
 <p class="lede">${reports.length-n} complete PDFs and ${n} selected-page reports · ${fmt(reports.reduce((s,r)=>s+r.indexed,0))} searchable pages</p>
 <div class="notice">${I.Database}<div>${fmt(index.records||0)} consolidated figures, indexed separately from ${fmt(index.passages||0)} report passages. HUL quarterly figures come from 12 workbooks. A complete file can include unreadable or scanned pages.</div></div>
 <form id="reports-search"><input id="findpassage" aria-label="Search within the selected reports" required minlength="2" maxlength="360" placeholder="Find a phrase or topic in the reports…" value="${esc(lastSearch)}"></form>
 <div class="filters">${btn('passages',I.Search+'Search pages','outline','form="reports-search"')}${sel('company',{all:'All companies',...firms},company)}${sel('fy',{all:'All periods',24:'FY24',25:'FY25',26:'FY26'},fy)}<span>${data.length} reports</span></div>
 <div class="list">${data.map(r=>btn('report:'+r.slot,`${I.FileText}<div class="grow"><strong>${esc(sourceInfo(r.slot))}</strong><small>${r.indexed} of ${r.pages} pages indexed${r.ocr?.length?' · '+r.ocr.length+' OCR':''}</small></div><span class="tag ${r.mode==='selected'?'warn':''}">${r.mode==='selected'?'Selected pages':r.mode==='device'?'On device':'Complete PDF'}</span>${I.ChevronRight}`,'item')).join('')}</div></div>`
}
function detailReport(slot){
 const f=catalog.find(x=>x.slot===slot),r=reports.find(x=>x.slot===slot)
 dialog(sourceInfo(slot),`<p>Period ending ${esc(f.end)} · ${r.indexed} of ${r.pages} PDF pages indexed</p>
 <p>${r.mode==='selected'?'These are selected pages from the earlier statement and narrative reviews. Add the full report to expand search coverage.':'File matched the source fingerprint.'}</p>
 <p>${sourceLink(slot)}</p><p class="notes">PDF SHA-256<br>${f.sha256}${f.workbookSha?'<br>Workbook SHA-256<br>'+f.workbookSha:''}</p>
 ${btn('prefill:'+slot,'Ask about this report','primary')}`)
}
function kpis(pairs){return `<div class="kpis">${pairs.map(([title,n,subtitle])=>`<div><small>${title}</small><b>${n}</b><small>${subtitle}</small></div>`).join('')}</div>`}
function offline(){
 if(!metrics)return '<p>Opening benchmark results…</p>'
 const s=(split==='all'?metrics:metrics.runs.find(r=>r.split===split)).summary
 const m=s.metrics
 return `<div class="filters">${sel('run',{...(completeReplay?{complete:'FinLens 3.1 · Complete corpus replay'}:{}),replay:'FinLens 2.1 · Regression',first:'FinLens 2.0 · First run'},run)}${sel('split',{final:'Reserved cases',development:'Development',all:'All cases'},split)}<span>AI-authored reference set · Human review pending</span></div>${kpis([['Main benchmark',s.main.passed+'/'+s.main.total,pct(s.main.passed,s.main.total)+' passed'],['Safety checks',s.safety.passed+'/'+s.safety.total,'Separate suite'],['Numerical match',pct(m.numericalAccuracyProxy.passed,m.numericalAccuracyProxy.total),m.numericalAccuracyProxy.passed+' of '+m.numericalAccuracyProxy.total+' cases'],['Citation recall',pct(m.citationLocatorRecall.passed,m.citationLocatorRecall.total),m.citationLocatorRecall.passed+' of '+m.citationLocatorRecall.total+' locations']])}
 <p class="notes">${metrics.replay?'Replay after fixes on exposed questions. Use the first run to see the original reserved score.':'First run before fixes. Reserved cases were held back from development.'} Public historical benchmark JSON is aggregate-only; case-level verdicts are available in the public explorer. Scores apply to the original frozen test index. Adding reports or choosing an optional model can change results.</p>
 ${compareRuns(original,replay,table)}
 <details><summary>Results by question type and metric definitions</summary>${table(['Type','Passed','Cases','Rate'],Object.entries(s.byCategory).map(([k,r])=>[friendly(k),r.passed,r.total,pct(r.passed,r.total)]))}
 <p>Numerical match checks reported values, basis, units and calculations against extracted references. Citation recall measures how many expected locations were cited. It does not establish whether a passage supports every claim.</p><p>Median / p95 response time was ${fmt(m.p50Ms)} / ${fmt(m.p95Ms)} ms in the benchmark process. No paid inference. Independent faithfulness and user outcomes remain unmeasured.</p>
 <p>140 development and 60 reserved benchmark cases, plus 15 development and 15 reserved safety cases. The first run exposed the final questions. Future runs on them measure regression.</p>
 ${table(['Additional measure','Count','Rate'],['answerCoverage','answerable','unanswerable','adversarial','citationLocatorPrecision','completeLocators'].map(k=>[friendly(k.replace(/([A-Z])/g,' $1')),m[k].passed+' / '+m[k].total,pct(m[k].passed,m[k].total)]))}
 <small style="overflow-wrap:anywhere">Snapshot ${metrics.snapshot}</small></details>`
}
function online(){
 const n=events.length,ans=events.filter(e=>e.result.status==='answer').length,t=events.map(e=>e.latencyMs).sort((a,b)=>a-b),checked=events.filter(e=>e.checks?.pass),reviewed=events.filter(e=>['pass','fail'].includes(e.review)),paired=reviewed.filter(e=>e.judge?.verdict),fail=paired.filter(e=>e.review==='fail')
 const count=f=>events.filter(f).length, shadows=events.filter(x=>x.shadow&&!x.shadow.error),compared=shadows.filter(e=>typeof e.shadow.firstMatch==='boolean')
 return `<p class="notes">${save?'New questions are saved privately for up to 30 days.':'New questions appear here until you close or reload this tab. Enable saving in Research for persistent history.'} ${esc(storageError)}</p>
 ${kpis([['Questions',n,ans+' answered'],['Checks passed',pct(checked.length,n),checked.length+' of '+n+' structural checks'],['Response p95',n?fmt(t[Math.ceil(.95*n)-1])+' ms':'—','Excludes index load and judge'],['Human review',pct(reviewed.filter(e=>e.review==='pass').length,reviewed.length),reviewed.length+' pass/fail labels']])}
 <details><summary>Review, quality and latency</summary>
 ${table(['Measure','Result'],[['Reported model API charges','₹0 · no paid services'],['Response p50',n?fmt(t[Math.ceil(.5*n)-1])+' ms':'—'],['Feedback rate',pct(count(e=>e.feedback),n)],['Helpful / unhelpful',count(e=>e.feedback==='up')+' / '+count(e=>e.feedback==='down')],['Declined for insufficient evidence',count(e=>e.result.status==='insufficient_evidence')],['Restricted / clarification',count(e=>e.result.status==='restricted')+' / '+count(e=>e.result.status==='clarify')],['Flagged for review',count(e=>e.checks?.flags.length||e.feedback==='down')],['Response errors',count(e=>e.result.status==='error')],['Sources inspected',count(e=>e.inspected)],['Generated responses',count(e=>e.result.model)],['Writer fallback',count(e=>e.modelMs!=null&&!e.result.model)],['Judge verdicts',count(e=>e.judge?.verdict)],['Judge agreement with owner',pct(paired.filter(e=>e.review===e.judge.verdict).length,paired.length)+' · '+paired.length+' paired'],['Judge failure recall',pct(fail.filter(e=>e.judge.verdict==='fail').length,fail.length)]])}
 <h3>Live retrieval comparison</h3>
 ${table(['Keyword-only alternative','Result'],[['Questions run',shadows.length],['Different response statuses',shadows.filter(e=>!e.shadow.statusMatch).length],['Same first source',pct(compared.filter(e=>e.shadow.firstMatch).length,compared.length)+' · '+compared.length+' paired results'],['Shadow errors',count(e=>e.shadow?.error)]])}
 <p>Report questions also run with vector scoring off. The first-source comparison excludes pairs where either method found no source. Agreement cannot tell us which result is better. The shadow runs sequentially on this device.</p>
 <p>${esc(model.judge?'Local judge · '+model.judge:model.reason||'No model judge connected.')} Automated checks validate source locations and operands. They cannot verify semantic accuracy. Use manual review to mark a result.</p>${n?btn('clear','Delete evaluation history','outline'):''}</details>`
}
function experiments(){
 if(!exp)return '<p>Opening experiment results…</p>'
 return `<h2>Finding the right evidence</h2><p>Each approach searched the same reports for 30 questions. A hit required both the correct PDF page and the expected passage in the retrieved chunk.</p>
 ${table(['Method','Recall @1','@3','@5','MRR','p95 ms'],exp.summary.map(t=>[t.name,pct(t.recall1,1),pct(t.recall3,1),pct(t.recall5,1),t.mrr.toFixed(3),fmt(t.p95)]))}
 <p>${esc(exp.notes)}</p><p>Recall @5 counts questions with a matching passage in the first five results. Mean reciprocal rank (MRR) rewards results appearing closer to the top. These measures test retrieval separately from the accuracy of answers.</p>
 <details><summary>Inspect the 30 retrieval questions</summary>${table(['Question','Expected page','Rank by method, in order'],exp.cases.map(c=>[c.q,sourceInfo(c.slot)+' p. '+c.page,c.ranks.map(v=>v||'—').join(' / ')]))}</details>
 ${verificationPanel(table)}`
}
function challenge(){
 if(!freshChallenge)return '<p>Fresh challenge data is unavailable.</p>'
 const rows=freshChallenge.results,passed=freshChallenge.summary?.main?.passed??rows.filter(r=>r.passed).length,total=freshChallenge.summary?.main?.total??rows.length,replayed=completeFresh?.results||[]
 return `<h2>Fresh report-question challenge</h2>${kpis([['First-run cases',passed+'/'+total,pct(passed,total)+' passed'],...(completeFresh?[['Complete corpus replay',(completeFresh.summary?.main?.passed??replayed.filter(r=>r.passed).length)+'/'+(completeFresh.summary?.main?.total??replayed.length),'Exposed cases']]:[]),['Model calls',0,'Deterministic baseline'],['Independent human labels',0,'Review pending']])}
 <p>Twenty source-authored questions across the five companies, evaluated before changing retrieval. This stricter concept-and-locator check is exploratory, not independent human validation. Failed reference checks are preserved.</p>
 ${completeFresh?'<p>Complete-corpus replay is not a fresh evaluation. F001 regressed after corpus expansion.</p>'+replayed.map(r=>`<details><summary>Replay: ${esc(r.id+' · '+(r.passed?'PASS':'FAIL')+' · '+r.question)}</summary><p>${show(r.answer)}</p><p>${esc(r.failures.join(' · ')||'All automatic criteria passed')}</p></details>`).join(''):''}
 ${rows.map(r=>`<details><summary>${esc(r.id+' · '+(r.passed?'PASS':'FAIL')+' · '+r.question)}</summary><p>${show(r.answer)}</p><p>${esc(r.failures.join(' · ')||'All automatic criteria passed')}</p><pre>${esc(JSON.stringify(r.expected,null,2))}</pre></details>`).join('')}
 <h2>Generative model comparison</h2><p>Load a model-comparison.json produced by evaluate_generation.py on your own computer. This compares the same cases, records fallback, token counts, and latency. No model result is assumed from mocked tests.</p>
 <input type="file" id="comparison-file" accept=".json,application/json">
 ${modelComparison?table(['Suite','Cases','Generated','Fallback','Regressions','Improvements'],Object.entries(modelComparison.summary).map(([name,x])=>[name,x.total,x.generatedDisplayed,x.fallbacks,x.regressions,x.improvements])):''}`
}
function evaluation(){
 return `<div class="page"><div class="line"><h1>Evaluations</h1><div>${btn('print','Print / PDF','quiet')}${btn('export',I.Download+'Export JSON','outline')}</div></div><div class="tabs">${[['live','Live activity'],['offline','Benchmark'],['experiments','Experiments'],['challenge','Fresh challenge']].map(([k,t])=>btn('tab:'+k,t,tab===k?'on':'')).join('')}</div>
 ${tab==='challenge'?challenge():tab==='experiments'?experiments():tab==='live'?online():offline()}
 ${!['experiments','challenge'].includes(tab)?`<div class="filters"><label class="search">${I.Search}<input placeholder="Search questions" id="filter" aria-label="Search questions" value="${esc(search)}"></label>${tab==='offline'?sel('cat',{all:'All categories',...Object.fromEntries(Object.keys(metrics?.summary.byCategory||{}).map(k=>[k,friendly(k)]))},cat):''}${sel('status',tab==='offline'?{all:'All results',pass:'Passed',fail:'Failed'}:{all:'All results',flag:'Needs review',feedback:'Has feedback',answer:'Answered',restricted:'Restricted',insufficient_evidence:'Insufficient evidence',clarify:'Clarifications',error:'Errors'},status)}${btn('csvall','CSV','outline')}</div><div id="rows"></div>`:''}</div>`
}
function filtered(){
 const list=tab==='live'?events:metrics?.results||[]
 return list.filter(e=>e.question.toLowerCase().includes(search.toLowerCase())&&(tab==='live'?(status==='all'||status===e.result.status||status==='flag'&&(e.checks?.flags.length||e.feedback==='down'||e.judge?.verdict==='fail')||status==='feedback'&&e.feedback):((cat==='all'||e.category===cat)&&(split==='all'||e.split===split)&&(status==='all'||e.passed===(status==='pass')))))
}
function rows(){
 if(!$('#rows'))return
 const data=filtered()
 $('#rows').innerHTML=`<small>${data.length} results</small><div class="list">${data.map(e=>{
 const bench=tab==='offline',f=bench?!e.passed:!e.checks?.pass||e.feedback==='down'||e.review==='fail'||e.judge?.verdict==='fail'
 return btn((bench?'case:':'trace:')+e.id,`<div class="grow"><strong>${esc(e.question)}</strong><small>${bench?e.id+' · '+friendly(e.category)+' · '+e.split:esc(new Date(e.at).toLocaleString())+' · '+fmt(e.latencyMs)+' ms · '+(e.review?'Review '+e.review:e.checks?.flags.length?'Flagged':'Unreviewed')}</small></div><span class="tag ${f?'warn':''}">${bench?f?'Failed':'Passed':esc(friendly(e.result.status))}</span>${I.ChevronRight}`,'item')
 }).join('')||`<div class="empty">${I.ScanSearch}<h2>${events.length||tab!=='live'?'No matching questions':'No questions yet'}</h2>${tab==='live'?btn('chat','Open Research','outline'):''}</div>`}</div>`
}
function trace(e){
 dialog('Question review',`<h3>${esc(e.question)}</h3><p>${show(e.result.text)}</p>${e.result.table?table(e.result.table.headers,e.result.table.rows):''}${e.result.citations.map((c,i)=>btn('source:'+e.id+':'+i,esc(sourceInfo(c.slot))+' · '+esc(c.cell||'p. '+c.page),'ref')).join('')}
 <h3>Automated checks</h3>${table(['Check','Result'],Object.entries(e.checks.tests).map(([k,v])=>[friendly(k.replace(/([A-Z])/g,' $1')),v?'Pass':'Fail']))}
 <p>${esc(e.checks.flags.join(' · '))}</p><p>Feedback · ${esc(e.feedback||'None')} · ${e.saved?'Saved privately':'Session only'}</p>
 ${e.shadow&&!e.shadow.error?`<h3>Keyword-only alternative</h3><p>${esc(friendly(e.shadow.status))} · ${fmt(e.shadow.elapsedMs)} ms · ${esc(e.shadow.locators.join(' / ')||'No sources')}</p>`:''}
 <h3>Owner review</h3><input id="reason" placeholder="Reason for your decision" maxlength="500" value="${esc(e.reason)}"><div class="filters">${['pass','fail','uncertain'].map(v=>btn('review:'+e.id+':'+v,friendly(v),e.review===v?'primary':'outline')).join('')}</div>
 <details><summary>Judge and trace details</summary><p>${esc(e.judge?.verdict||e.judgeError||'No judge result')} ${esc(e.judge?.reason)}</p>${model.judge?btn('judge:'+e.id,'Run local judge','outline'):''}<pre>${esc(JSON.stringify(e,null,2))}</pre></details>`)
}
function caseView(id){
 const c=metrics.results.find(x=>x.id===id)
 dialog(id+' · '+friendly(c.category),`<h3>${esc(c.question)}</h3>${c.history.length?'<p>Prior turns · '+esc(c.history.join(' / '))+'</p>':''}<p class="tag ${c.passed?'':'warn'}">${c.passed?'Passed':esc(c.failures.join(' · '))}</p>
 <h3>Actual response</h3><p>${show(c.answer)}</p>${c.table?table(c.table.headers,c.table.rows):''}<p>${esc(c.cited.map(t=>sourceInfo(t.slot)+' · '+(t.cell||'p. '+t.page)).join(' / '))}</p><h3>Reference and scoring</h3><pre>${esc(JSON.stringify({expected:c.expected,missing:c.missing,checks:c.diagnostics},null,2))}</pre>${btn('rerun:'+id,'Try in Research','outline')}`)
}
async function refresh(){
 const old=events, pending=new Set(Object.keys(queued))
 try{
  const {events:fresh}=await api('/api/events')
  if(old!==events)return
  const dedup=new Map([...fresh,...old.filter(x=>!x.saved||queued[x.id]||pending.has(x.id))].map(x=>[x.id,x]))
  events=[...dedup.values()].sort((a,b)=>b.at.localeCompare(a.at))
 }catch{storageError='History service unavailable. This tab can still run evaluations.'}
}
document.addEventListener('input',e=>{
 if(e.target.id==='question'){draft=e.target.value;e.target.style.height='auto';e.target.style.height=Math.min(180,e.target.scrollHeight)+'px'}
 if(e.target.id==='filter'){search=e.target.value;rows()}
})
document.addEventListener('change',async e=>{
 const v=e.target.value
 switch(e.target.id){
 case 'comparison-file':{
  try{const f=e.target.files[0];if(!f||f.size>25*1024*1024)throw Error('Invalid file size')
  const parsed=JSON.parse(await f.text());if(!parsed.summary?.historical||!parsed.summary?.fresh)throw Error('Missing summaries')
  modelComparison=parsed;render()}catch{notify('Could not read model comparison.')}return
 }
 case 'save':save=e.target.checked;localStorage.finlensSave=save?'yes':'no';render();return
 case 'company':company=v;break
 case 'fy':fy=v;break
 case 'status':status=v;rows();return
 case 'run':run=v;metrics=v==='complete'?completeReplay:v==='replay'?replay:original;break
 case 'split':split=v;break
 case 'cat':cat=v;rows();return
 case 'folder':case 'files':{
  const files=[...e.target.files]
  const display=t=>{if($('#progress'))$('#progress').textContent=t}
  display('Verifying selected reports…')
  try{
   const result=await importPdfs(files,catalog,display)
   if(result.loaded.length){note=result.loaded.length+' reports added. '+result.rejected.join(', ');worker.postMessage({type:'extra',extra:await readPdfs()});notify(note)}
   else display(result.rejected.join(', ')||'No matching annual report filenames found.')
  }catch(err){display('Import failed. '+err.message)}
  return
 }
 default:return
 }
 render()
})
document.addEventListener('keydown',e=>{if(e.target.id==='question'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(draft)}})
function findPassage(){
 if(!ready||!$('#findpassage'))return
 lastSearch=$('#findpassage').value.trim()
 if(lastSearch.length<2){$('#findpassage').focus();return}
 dialog('Report search',`<p>${esc(lastSearch)} · Matching excerpts for inspection</p><div id="passageList">Searching…</div>`)
 worker.postMessage({type:'find',q:lastSearch,company,fy})
}
document.addEventListener('submit',e=>{if(e.target.id==='reports-search'){e.preventDefault();findPassage();return}if(e.target.id==='ask'){e.preventDefault();ask(draft)}})
document.addEventListener('click',async event=>{
 const action=event.target.closest('[data-act]')?.dataset.act;if(!action)return
 const [a,id,k]=action.split(':'),e=events.find(x=>x.id===id)||conversation.find(x=>x.id===id),d=$('#detail')
 if(['chat','reports','eval','new'].includes(a)){
  if(a==='new'){conversation=[];context={};draft=''}
  view=a==='new'?'chat':a
  if(view==='eval')await refresh()
  render();scrollTo(0,0);return
 }
 switch(a){
 case 'passages':findPassage();break
 case 'print':window.print();break
 case 'close':d.close();break
 case 'reload':location.reload();break
 case 'tab':tab=id;search='';cat=status='all';render();break
 case 'example':if(!ready){draft=prompts[id][2];render()}else ask(prompts[id][2]);break
 case 'firm':draft=(draft.trim()?draft.trim()+' ':'')+firms[id]+' ';render();$('#question').focus();break
 case 'report':detailReport(id);break
 case 'prefill':view='chat';draft=sourceInfo(id).replace(' · ',' ')+' ';context={};render();$('#question').focus();break
 case 'privacy':dialog('Private evaluation history',`<p>Each answer gets automatic source and structure checks. With saving off, new questions stay in this tab. With saving on, the private evaluation history stores the question, response, supporting excerpts, feedback and checks for up to 30 days. Older records expire on access.</p><p>New chat resets conversational context. Delete saved events from Live activity. Avoid personal or sensitive details.</p><p>${esc(model.reason||'Local model processing is enabled.')} No paid model calls. Generated text is not independently validated.</p>`);break
 case 'source':{
  const c=e.result.citations[k];e.inspected=true;persist(e)
  dialog('Source '+(+k+1),`<h3>${esc(sourceInfo(c.slot))}</h3><p>${esc(c.cell||'PDF page '+c.page)}${c.method==='ocr'?' · Scanned text':''}</p><blockquote>${show(c.quote)}</blockquote>${evidence(c)}<p>${sourceLink(c.slot,c.page,c.cell)}</p>${c.page?`<details><summary>View indexed page</summary><pre id="pageBody" data-trace="${id}">Opening page…</pre></details>`:''}${btn('trace:'+id,'Review this answer','outline')}`)
  if(c.page)worker.postMessage({type:'page',slot:c.slot,page:c.page,id});break
 }
 case 'import':
  dialog('Complete your report library',`<p>Choose the <b>FinLens/data/raw</b> folder or individual PDFs. Only these six original filenames are checked. Each PDF must match the stored SHA-256.</p>
  <ul>${catalog.filter(x=>x.packets).map(x=>`<li>${x.slot}.pdf</li>`).join('')}</ul><p>Text stays in this browser. If you save chats, cited excerpts will be saved with those chats. New pages use keyword search until vectors are rebuilt locally.</p>
  <input type="file" webkitdirectory multiple hidden id="folder"><input type="file" accept=".pdf" multiple hidden id="files"><div class="filters">${btn('choose','Choose folder','primary')}${btn('pick','Choose PDFs','outline')}${btn('forget','Remove browser imports','quiet')}</div><p id="progress" role="status"></p>`);break
 case 'choose':$('#folder').click();break
 case 'pick':$('#files').click();break
 case 'forget':if(confirm('Remove imported pages from this browser?')){await clearPdfs();worker.postMessage({type:'extra',extra:[]})}break
 case 'case':caseView(id);break
 case 'rerun':{if(busy)return;const t=metrics.results.find(x=>x.id===id);draft=t.question;view='chat';conversation=[];context={};render();$('#question').focus();break}
 case 'trace':trace(e);break
 case 'review':e.review=k;e.reason=$('#reason').value;persist(e);d.close();render();notify('Review recorded');break
 case 'judge':d.close();await judge(e);trace(e);break
 case 'up':case 'down':e.feedback=e.feedback===a?null:a;persist(e);render();notify('Feedback updated');break
 case 'copy':try{await navigator.clipboard.writeText(e.result.text+'\n'+e.result.citations.map(c=>c.slot+' '+(c.cell||c.page)).join('\n'));notify('Answer copied')}catch{notify('Select the answer text to copy it.')}break
 case 'csv':download(csv([e.result.table.headers,...e.result.table.rows]),'FinLens-table.csv','text/csv');break
 case 'csvall':download(csv([['ID','Question','Status','Answer','Latency (ms)','Checks','Review'],...filtered().map(x=>[x.id,x.question,x.status||x.result.status,x.answer||x.result?.text,x.latencyMs,x.passed??x.checks.pass,x.review])]),'FinLens-'+tab+'.csv','text/csv');break
 case 'export':download(tab==='challenge'?{freshChallenge,completeFresh,modelComparison}:tab==='experiments'?{...exp,audit}:tab==='offline'?metrics:events,'FinLens-'+tab+'.json');break
 case 'clear':if(confirm('Delete all saved and session evaluation history, including reviews?')){
  try{await Promise.all(Object.values(queued));await api('/api/events',null,'DELETE');for(const v of events)v.saved=false;events=[];conversation=[];context={};queued={};render();notify('History deleted')}catch{notify('Could not delete saved history.')}
 }break
 }
})
render()
const extra=await readPdfs().catch(()=>[])
worker.postMessage({type:'init',extra})
await Promise.all([refresh(),api('/data/catalog.json').then(v=>catalog=v),api('/api/model').then(v=>model=v).catch(()=>{}),api('/benchmark/results.json').then(v=>{original=v;if(!replay||run==='first')metrics=v}).catch(()=>{}),api('/benchmark/replay.json').then(v=>{replay=v;if(run==='replay')metrics=v}).catch(()=>{}),api('/experiments/retrieval.json').then(v=>exp=v).catch(()=>{}),api('/benchmark/fresh-first-run.json').then(v=>freshChallenge=v).catch(()=>{})])
await Promise.all([api('/benchmark/corpus-complete/regression/results.json').then(v=>{completeReplay=v;run='complete';metrics=v;split='all'}).catch(()=>{}),api('/benchmark/corpus-complete/fresh-replay.json').then(v=>completeFresh=v).catch(()=>{})])
if(!$('#detail')?.open&&view!=='chat')render()
setInterval(async()=>{if(view==='eval'&&tab==='live'&&!$('#detail')?.open&&!document.hidden&&!document.activeElement?.matches('input,select')){
 const before=JSON.stringify(events);await refresh();if(before!==JSON.stringify(events))render()
}},12000)
