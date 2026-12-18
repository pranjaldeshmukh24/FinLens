/** Run one frozen partition. Node 20+. No cloud services or model downloads. */
import fs from 'node:fs'
import path from 'node:path'
import {gunzipSync} from 'node:zlib'
import {fileURLToPath} from 'node:url'
import {createHash} from 'node:crypto'
import {score,summarizeResults} from './score.mjs'
const root=fileURLToPath(new URL('../',import.meta.url)), bench=path.join(root,'benchmark')
const [split,outName,mode]=process.argv.slice(2)
if(!['development','final'].includes(split)||mode&&!['--replay'].includes(mode))throw Error('Usage: node benchmark/run.mjs development|final [output-directory] [--replay]')
const out=outName?path.resolve(outName):bench
fs.mkdirSync(out,{recursive:true})
const target=which=>path.join(out,'run-'+which+'.json')
const read=name=>fs.readFileSync(path.join(root,name))
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const bytes=read('benchmark/cases.json'),digest=hash(bytes)
if(read('benchmark/cases.sha256').toString().split(/\s/)[0]!==digest)throw Error('Frozen labels have changed.')
const data=JSON.parse(bytes),tests=data.cases.filter(c=>c.split===split)
if(data.cases.length!==230||tests.length!==(split==='development'?155:75))throw Error('Bad partition size')
if(fs.existsSync(target(split)))throw Error('Partition already run. Use a fresh output directory for a replay.')
const measured=['benchmark/score.mjs','benchmark/run.mjs','data/financial.json','data/chunks.json.gz','data/lsa.json.gz',
 'core.mjs','numbers.mjs','retrieval.mjs']
const hashes=Object.fromEntries(measured.map(f=>[f,hash(read(f))]))
const snapshot=hash(JSON.stringify(hashes))
const prior=split==='final'?JSON.parse(fs.readFileSync(target('development'))):null
if(prior&&(prior.snapshot!==snapshot||prior.datasetSha256!==digest||prior.split!=='development'))throw Error('Development snapshot has changed. Re-run both splits as a labeled replay in a fresh directory.')
const replay=mode==='--replay'||(out!==path.resolve(bench)&&fs.existsSync(path.join(bench,'run-final.json')))
if(prior&&prior.replay!==replay)throw Error('Use the same replay mode as development')
const {createEngine}=await import('../core.mjs')
const financial=JSON.parse(read('data/financial.json')),chunks=JSON.parse(gunzipSync(read('data/chunks.json.gz'))),lsa=JSON.parse(gunzipSync(read('data/lsa.json.gz')))
const begin=performance.now()
const engine=createEngine({financial,chunks,lsa})
const initMs=performance.now()-begin, results=[]
for(const test of tests){
 let response,start=performance.now()
 try{
    let context={}
    for(const q of test.history) context=(await engine.ask(q,context)).context||{}
    start=performance.now()
    response=await engine.ask(test.question,context)
 }catch(err){response={status:'error',text:'Engine exception: '+err.name}}
 const elapsed=performance.now()-start
 results.push(score(test,response,elapsed))
}
const run={version:data.version,datasetSha256:digest,snapshot,hashes,split,replay,completedAt:new Date().toISOString(),node:process.version,initMs,summary:summarizeResults(results),results}
const runs=prior?[prior,run]:[run]
const combined=runs.flatMap(x=>x.results)
const report={version:data.version,datasetSha256:digest,snapshot,replay,status:data.status,
 caveat:'Automatic reference and locator checks only. No independent human verification or semantic judge validation. Final prompts are exposed after this run. Repeated evaluations are regression tests.',
 productionValidated:false,releaseAuthorized:false,runs:runs.map(({results,...r})=>r),summary:summarizeResults(combined),results:combined}
fs.writeFileSync(target(split),JSON.stringify(run)+'\n',{flag:'wx'})
fs.writeFileSync(path.join(out,'results.tmp'),JSON.stringify(report)+'\n')
fs.renameSync(path.join(out,'results.tmp'),path.join(out,'results.json'))
console.log(JSON.stringify({split,snapshot,datasetSha256:digest,replay,...run.summary},null,2))
