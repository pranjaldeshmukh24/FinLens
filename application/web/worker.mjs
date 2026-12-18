import audit from './verification.mjs'
import {createEngine,version} from './core.mjs'
import {examine} from './telemetry.mjs'
const get=async url=>{const r=await fetch(url);if(!r.ok)throw Error('Could not open '+url);return r}
const compressed=async url=>{
 const data=await (await get(url)).arrayBuffer()
 if(new Uint8Array(data)[0]!==31)return new TextDecoder().decode(data)
 return new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).text()
}
const digest=async data=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',data))].map(x=>x.toString(16).padStart(2,'0')).join('')
let benchmark,engine,financial,base,chunks,chunkSet,lsa,coverage,catalog,active
function build(extra){
 const records=extra.filter(x=>catalog.some(c=>c.slot===x.slot&&c.sha256===x.sha)&&coverage.reports.find(v=>v.slot===x.slot)?.mode!=='complete')
 chunks=base.concat(records.flatMap(x=>x.chunks))
 chunkSet=new Set(chunks.map(x=>x.slot+'|'+x.page+'|'+x.text))
 engine=createEngine({financial,chunks,lsa});benchmark=null
 active=coverage.reports.map(r=>{
  const found=records.find(x=>x.slot===r.slot)
  return found?{...r,mode:'device',indexed:found.count,chunkCount:found.chunks.length}:r
 })
 postMessage({type:'ready',reports:active,passages:chunks.length,records:financial.length,semantic:!!lsa,sha:coverage.sha256})
}
async function init(extra){
 const [raw,model,f,c,cat]=await Promise.all([compressed('/data/chunks.json.gz'),compressed('/data/lsa.json.gz').catch(()=>null),get('/data/financial.json'),get('/data/coverage.json'),get('/data/catalog.json')])
 financial=await f.json();catalog=await cat.json();coverage=await c.json()
 if(coverage.sha256!==await digest(new TextEncoder().encode(raw)))throw Error('Report digest mismatch. Refresh to load the latest index.')
 base=JSON.parse(raw);lsa=model?JSON.parse(model):null
 if(lsa?.sha256!==coverage.sha256)lsa=null
 build(extra)
}
self.onmessage=async({data:d})=>{
 try{
  if(d.type==='init')return await init(d.extra)
  if(d.type==='extra')return build(d.extra)
  let result
  const start=performance.now()
  if(d.type==='find'){
   const q=d.q.toLowerCase().replace(/\s+/g,' ').trim()
   const scope=chunks.filter(x=>(d.company==='all'||x.slot.startsWith(d.company+'-'))&&(d.fy==='all'||x.slot.split('-')[2]===d.fy))
   const exact=scope.filter(x=>x.text.toLowerCase().replace(/\s+/g,' ').includes(q)).map(x=>({...x,quote:x.text}))
   const ranked=engine.search(q,{tickers:d.company==='all'?[...new Set(catalog.map(c=>c.slot.split('-')[0]))]:[d.company]},40).hits
   const allowed=new Set(scope.map(c=>c.slot)),used=new Set()
   const matches=[]
   for(const x of [...exact,...ranked.sort((a,b)=>b.score-a.score)]){
     const k=x.slot+'#'+x.page
     if(allowed.has(x.slot)&&!used.has(k)){
       matches.push({slot:x.slot,page:x.page,quote:x.quote})
       used.add(k)
     }
     if(matches.length>=18)break
   }
   return postMessage({type:'found',matches})
  }
  if(d.type==='page'){
   const matches=chunks.filter(c=>c.slot===d.slot&&c.page===d.page)
   return postMessage({type:'page',id:d.id,text:matches.map(c=>c.text).join('\n\n')})
  }
  result=engine.ask(d.question,d.context)
  const latencyMs=+(performance.now()-start).toFixed(2),checks=examine(result,financial,chunkSet)
  if(result.citations?.some(c=>['manualCheck','imageRead','secondOCR'].includes(audit.states[c.id])))checks.flags.push('Verify statement image')
  let shadow=null
  if(result.route==='retrieval'){
    try{
      const begin=performance.now()
      benchmark??=createEngine({financial,chunks,lsa:null},{mode:'keyword'})
      const other=benchmark.ask(d.question,d.context),elapsedMs=performance.now()-begin
      const refs=r=>(r.citations||[]).map(c=>c.slot+' p.'+c.page)
      const here=refs(result),there=refs(other)
      shadow={model:'BM25 without vectors',status:other.status,locators:there,elapsedMs,
       statusMatch:other.status===result.status,firstMatch:here.length&&there.length?here[0]===there[0]:null}
    }catch{shadow={error:true}}
  }
  postMessage({type:'answer',id:d.id,result,checks,latencyMs,version,shadow})
 }catch(e){postMessage({type:'error',id:d.id,message:e.message})}
}
