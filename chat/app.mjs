import {createEngine} from '../application/core.mjs'
import {examine} from '../application/telemetry.mjs'
const $=s=>document.querySelector(s), node=(p,t,v='',cls='')=>{let el=document.createElement(t);el.textContent=v;el.className=cls;p.append(el);return el}
const form=$('form'), field=$('form input'), box=$('#conversation'), key='finlens.live.counts',remember=$('#remember')
let financial,catalog,engine,ctx={},events=[],chunks=new Set()
function stats(){
 const n=events.length,pass=events.filter(e=>e.pass).length,answers=events.filter(e=>e.status==='answer').length,positive=events.filter(e=>e.feedback==='Helpful').length,reviewed=events.filter(e=>e.feedback).length
 $('#stats').textContent=n?pass+'/'+n+' checks passed · '+answers+' answered · '+positive+'/'+reviewed+' helpful':'No turns yet'
 const log=$('#log');log.replaceChildren()
 for(const e of events.slice().reverse()){
  let row=node(log,'details');node(row,'summary','#'+e.turn+' · '+e.status+' · '+(e.pass?'Passed':'Review')+' · '+e.ms+' ms · '+(e.feedback||'Unrated'))
  node(row,'p',Object.entries(e.tests).map(([k,v])=>k+' '+(v?'✓':'✗')).join(' · '));node(row,'small',e.flags.join(' · '))
 }
 try{if(remember.checked)localStorage.setItem(key,JSON.stringify({n,pass,answers,reviewed,positive,time:Date.now()}))}catch{remember.checked=false;$('#notice').textContent='Browser storage unavailable.'}
}
function reset(){ctx={};box.replaceChildren();field.value='';field.focus()}
$('#reset').onclick=reset
function forget(){try{localStorage.removeItem(key)}catch{}}
remember.onchange=()=>remember.checked?stats():forget()
$('#clear').onclick=()=>{remember.checked=false;forget();events=[];reset();stats()}
$('#export').onclick=()=>{const a=document.createElement('a');a.download='FinLens-checks.json';a.href=URL.createObjectURL(new Blob([JSON.stringify(events,null,2)],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
function activity(){if(location.hash==='#activity'){$('#activity').open=true;$('#activity').scrollIntoView()}}
window.addEventListener('hashchange',activity);stats();activity()
function ask(q){
 if(!q||!engine)return
 const start=performance.now()
 let r
 try{r=engine.ask(q,ctx)}catch{r={status:'error',text:'Unable to process this question. Try one metric and period.',route:'error'}}
 ctx=r.context||{}; if(chunks.size&&r.route==='retrieval')r.text=r.text.replace(' Some annual reports have only selected pages.','')
 if(r.route==='retrieval'&&!chunks.size&&r.status==='insufficient_evidence')r.text='This tab has consolidated financial figures only. Load the report indexes below to search narrative disclosures.'
 const check=examine(r,financial,chunks)
 const e={turn:events.length+1,status:r.status,route:r.route,ms:+(performance.now()-start).toFixed(2),...check,feedback:null}
 events.push(e);stats();field.value=''
 const a=node(box,'article');node(a,'p',q);node(a,'small','FinLens · '+r.status.replaceAll('_',' ')+' · '+e.ms+' ms');node(a,'p',r.text,'answer')
 if(r.table){
 const {headers,rows}=r.table
 const series=(r.values||[]).filter(v=>!/_change$|_growth$|_qoq$/.test(v.metric))
 if(series?.length>1&&new Set(series.map(v=>v.unit)).size===1&&new Set(series.map(v=>v.metric)).size===1&&series.every(v=>v.value>=0)){
 const chart=node(a,'div','','bars'),max=Math.max(...series.map(v=>v.value),1)
 for(const v of series){node(chart,'span',v.ticker+' · '+v.period+'   '+v.value.toLocaleString('en-IN')+' '+v.unit);node(chart,'div').style.width=(v.value/max*100)+'%'}
 }
 let table=node(node(a,'div','','scroll'),'table')
 for(const [i,row] of [headers,...rows].entries()){let tr=node(table,'tr');for(const val of row)node(tr,i?'td':'th',val)}
 }
 if(r.formula)node(a,'p',r.formula)
 for(const note of r.notes||[])node(node(a,'p'),'small',note)
 if(r.citations?.length){
 let d=node(a,'details');node(d,'summary','Sources ('+r.citations.length+')')
 for(const [i,c] of r.citations.entries()){
 const entry=catalog.find(f=>f.slot===c.slot),url=entry?.url||entry?.archive,p=node(d,'p'),label='['+(i+1)+'] '+c.slot+' · PDF p. '+c.page
 if(/^https?:\/\//.test(url)){let link=node(p,'a',label);link.href=url.split('#')[0]+'#page='+Number(c.page);link.target='_blank';link.rel='noopener noreferrer'}else node(p,'b',label)
 node(node(d,'p'),'small',c.quote)
 }}
 let controls=node(a,'section');for(const v of ['Helpful','Needs review']){const b=node(controls,'button',v);b.onclick=()=>{e.feedback=e.feedback===v?null:v;for(const el of controls.querySelectorAll('button'))el.setAttribute('aria-pressed',String(el.textContent===e.feedback));stats()}}
 node(controls,'small',check.pass?'Automatic checks passed':'Check failed')
 a.scrollIntoView({block:'start'})
}
form.onsubmit=ev=>{ev.preventDefault();ask(field.value.trim())}
const read=async file=>{let r=await fetch('../application/data/'+file+'.json');if(!r.ok)throw Error();return r.json()}
try{
 ;[financial,catalog]=await Promise.all(['financial','catalog'].map(read))
 engine=createEngine({financial,chunks:[],lsa:null})
 $('#mode').textContent=financial.length+' figures · '+catalog.length+' filings · Data through 31 March 2026'
 for(const q of ['How has HDFC Bank’s profit grown in the last 1.5 years?','Compare TCS and Reliance revenue in FY25','Maruti Suzuki profit in FY26'])node($('#examples'),'button',q).onclick=()=>ask(q)
 $('form button').disabled=false
}catch{$('#mode').textContent='Could not load the financial register. Please refresh.'}
$('#files').onchange=async ev=>{
 const files=[...ev.target.files],notice=$('#notice')
 notice.textContent='Checking both indexes…'
 try{
 const [base,lsa]=await Promise.all(['chunks','lsa'].map(async name=>{
 let file=files.find(f=>f.name===name+'.json.gz')
 if(!file||file.size>12000000)throw Error()
 let bytes=await file.arrayBuffer(),hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('')
 if(hash!==({chunks:'0950267f7bf322bf9d52995d5e806ec639922d6a632ea516d7f642a6274e40ad',lsa:'bbb83dfa6edd2192a66d5cc030cd8034c37b3f5cb8c2e784ca90cf2b95bc6efc'})[name])throw Error()
 return new Response(file.stream().pipeThrough(new DecompressionStream('gzip'))).json()
 }))
 engine=createEngine({financial,chunks:base,lsa});chunks=new Set(base.map(x=>x.slot+'|'+x.page+'|'+x.text));ctx={}
 notice.textContent='Ready for report questions.';$('#mode').textContent='All 75 reports · '+base.length.toLocaleString()+' passages · 285 figures'
 }catch{notice.textContent='Select both original compressed indexes from the complete build. File integrity or decompression check failed.'}
}
