import {createEngine,version} from '../application/core.mjs'
import {examine} from '../application/telemetry.mjs'
import audit from '../application/web/verification.mjs'
const load=async file=>{
 const r=await fetch('../application/data/'+file+'.json')
 if(!r.ok)throw Error('Unable to load financial data. Refresh to retry.')
 return r.json()
}
let financial,engine,catalog
self.onmessage=async({data:d})=>{
 try{
  if(d.type==='init'){
   const [facts,coverage,sources]=await Promise.all(['financial','coverage-frozen-v3.1','catalog'].map(load))
   financial=facts;catalog=sources
   if(coverage.reports.length!==75||!coverage.reports.every(r=>catalog.some(s=>s.slot===r.slot)))throw Error('Source catalog mismatch')
   engine=createEngine({financial,chunks:[],lsa:null})
   return postMessage({type:'ready',reports:coverage.reports,records:facts.length,sha:'financial-register',semantic:false,passages:0})
  }
  if(d.type==='find'){
   const words=d.q.toLowerCase().match(/[a-z0-9]+/g)||[]
   const matches=[]
   for(const f of financial){
    if(d.company!=='all'&&d.company!==f.ticker||d.fy!=='all'&&f.slot.split('-')[2]!==d.fy)continue
    const company=catalog.find(x=>x.slot===f.slot)?.company
    const quote=company+' · '+f.period+' · '+f.metric.replaceAll('_',' ')+' · '+f.value.toLocaleString('en-IN')+' '+f.unit
    if(words.every(w=>(quote+' '+f.ticker+' '+f.slot).toLowerCase().includes(w)))matches.push({slot:f.slot,page:f.page,quote})
   }
   return postMessage({type:'found',matches})
  }
  const start=performance.now()
  const result=engine.ask(d.question,d.context)
  if(result.route==='retrieval'&&result.status==='insufficient_evidence'){
   result.text='This question needs the report text. The public chat searches consolidated financial figures. Check the issuer filings below for the disclosure.'
   const {tickers=[],periods=[]}=result.context||{}
   result.sources=catalog.filter(c=>tickers.includes(c.slot.split('-')[0])&&c.slot.endsWith('-FY-AR')&&(!periods.length||periods.some(p=>p.startsWith('FY'+c.slot.split('-')[2])))).slice(0,6)
   if(!result.sources.length)result.text='This question needs report text. Open Reports to check the issuer filings for this disclosure.'
  }
  const checks=examine(result,financial,new Set())
  if(result.citations?.some(c=>['manualCheck','imageRead','secondOCR'].includes(audit.states[c.id])))checks.flags.push('Verify statement image')
  postMessage({type:'answer',id:d.id,result,checks,latencyMs:+(performance.now()-start).toFixed(2),version})
 }catch(e){postMessage({type:'error',id:d.id,message:e.message})}
}
