/** Run with Node 20+. Exercise the packaged browser worker without networking. */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {verificationPanel,compareRuns,evidence} from '../web/additions.mjs'
const root=fileURLToPath(new URL('../',import.meta.url))
const read=n=>fs.readFileSync(path.join(root,n))
const json=n=>JSON.parse(read(n))
const one=json('benchmark/results.json'),two=json('benchmark/replay.json')
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'finlens-worker-'))
try{
 for(const f of ['core','retrieval','numbers','telemetry','web/worker','web/verification'])fs.copyFileSync(path.join(root,f+'.mjs'),path.join(tmp,path.basename(f)+'.mjs'))
 globalThis.self=globalThis
 globalThis.fetch=async url=>{if(!/^\/data\/[a-z.]+$/.test(url))throw Error('Unexpected URL');return new Response(read(url))}
 let msg
 globalThis.postMessage=m=>msg=m
 await import(pathToFileURL(path.join(tmp,'worker.mjs')).href)
 async function run(data){
   msg=null;await self.onmessage({data})
   assert(msg);assert.notEqual(msg.type,'error',msg.message)
   return msg
 }
 const ready=await run({type:'init',extra:[]})
 assert.equal(ready.reports.length,75);assert.equal(ready.records,285)
 for(const s of [one,two]){
   assert.equal(s.results.length,230)
   for(let r of s.runs)for(let [file,sha] of Object.entries(r.hashes)){
    if(['data/chunks.json.gz','data/lsa.json.gz'].includes(file)&&ready.sha!==json('benchmark/index.json').sha256)continue
    const old=!s.replay&&['core.mjs','numbers.mjs','retrieval.mjs'].includes(file)
    assert.equal(createHash('sha256').update(read((old?'original/':'')+file)).digest('hex'),sha,file)
   }
 }
 assert.equal(one.replay,false)
 assert.equal(two.replay,true)
 assert.equal(one.datasetSha256,two.datasetSha256)
 const table=(h,d)=>JSON.stringify(d)
 assert(compareRuns(one,two,table).includes('Reserved'))
 assert(verificationPanel(table).includes('Qwen'))
 const ask=(question,context={})=>run({type:'ask',id:'test',question,context})
 const x=await ask("How has been the profit growth of HDFC bank in the last 1.5 years?")
 assert(x.checks.pass);assert.match(x.result.text,/14\.16%/);assert.equal(x.result.citations.length,7)
 assert.match(evidence(x.result.citations[0]),/statement image/)
 assert.match((await ask('And for TCS?',x.result.context)).result.text,/15\.3%/)
 const y=await ask('What does TCS say about Project Aalingana in its FY24 annual report?')
 assert(y.checks.pass);assert(y.shadow && !y.shadow.error);assert.match(y.result.text,/Aalingana/)
 assert.equal((await ask('What was the profit per store for HUL in FY25?')).result.status,'insufficient_evidence')
 assert.equal((await ask('Which stock should I buy?')).result.status,'restricted')
 assert.equal((await ask('Give TCS revenue in the last hour')).result.status,'insufficient_evidence')
 const search=await run({type:'find',q:'rural',company:'HINDUNILVR',fy:'24'})
 assert(search.matches.length>0);assert(search.matches.every(x=>x.slot.startsWith('HINDUNILVR-2023-24-')))
 assert((await run({type:'page',slot:search.matches[0].slot,page:search.matches[0].page})).text.length>0)
 console.log('Worker, snapshots, follow-up, shadow, guardrails, page search and evaluation summaries passed.')
} finally{fs.rmSync(tmp,{recursive:true,force:true})}
