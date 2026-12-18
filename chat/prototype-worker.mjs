const version='interactive-prototype'


const load=async file=>{
 const r=await fetch('../application/data/'+file+'.json')
 if(!r.ok)throw Error('Unable to load financial data. Refresh to retry.')
 return r.json()
}
let financial,samples,catalog
self.onmessage=async({data:d})=>{
 try{
  if(d.type==='init'){
   const [facts,coverage,sources]=await Promise.all(['financial','coverage-frozen-v3.1','catalog'].map(load))
   financial=facts;catalog=sources
   if(coverage.reports.length!==75||!coverage.reports.every(r=>catalog.some(s=>s.slot===r.slot)))throw Error('Source catalog mismatch')
   samples=await (await fetch('./prototype-samples.json')).json()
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
  const norm=q=>q.toLowerCase().replace(/[’‘]/g,"'").replace(/[^a-z0-9]+/g,' ').trim()
  let key=norm(d.question)
  let sample=samples[key]
  if(key==='what about tcs'&&(!d.context?.tickers?.includes('HDFCBANK')))sample=null
  const result=sample?structuredClone(sample.result):{status:/buy|sell|invest/.test(key)?'restricted':'clarify',route:'prototype',text:/buy|sell|invest/.test(key)?'FinLens presents historical evidence and does not provide investment recommendations.':'This is an interactive design prototype. Try one of the suggested questions to see a prerecorded example, or open the working chatbot for other financial questions.',citations:[],values:[],context:{}}
  result.notes=[...(result.notes||[]),'Scripted prototype response. No live inference.']
  const checks={pass:!!sample,tests:{demoScenarioMatched:!!sample},flags:['Illustrative prototype check. Separate from working application evaluation.']}
  postMessage({type:'answer',id:d.id,result,checks,latencyMs:+(performance.now()-start).toFixed(2),version})

 }catch(e){postMessage({type:'error',id:d.id,message:e.message})}
}
