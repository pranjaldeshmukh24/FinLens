const version='interactive-prototype'


const load=async file=>{
 const r=await fetch('../application/data/'+file+'.json')
 if(!r.ok)throw Error('Unable to load financial data. Refresh to retry.')
 return r.json()
}
let financial,catalog
self.onmessage=async({data:d})=>{
 try{
  if(d.type==='init'){
   const [facts,coverage,sources]=await Promise.all(['financial','coverage-frozen-v3.1','catalog'].map(load))
   financial=facts;catalog=sources
   if(coverage.reports.length!==75||!coverage.reports.every(r=>catalog.some(s=>s.slot===r.slot)))throw Error('Source catalog mismatch')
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
  // Chat questions are intentionally not executed in the design prototype.

 }catch(e){postMessage({type:'error',id:d.id,message:e.message})}
}
