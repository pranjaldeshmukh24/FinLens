/** First-run exploratory challenge: exact concepts and locator, no model calls. */
import fs from 'node:fs'
import {gunzipSync} from 'node:zlib'
import {createHash} from 'node:crypto'
import {createEngine} from '../core.mjs'
import {score,summarizeResults} from './score.mjs'
const get=p=>fs.readFileSync(new URL('../'+p,import.meta.url))
const sha=b=>createHash('sha256').update(b).digest('hex')
const bytes=get('benchmark/fresh-cases.json'), hash=sha(bytes)
if(hash!==get('benchmark/fresh-cases.sha256').toString().trim())throw Error('Changed references')
const data=JSON.parse(bytes),coverage=JSON.parse(get('data/coverage.json')),lsa=JSON.parse(gunzipSync(get('data/lsa.json.gz')))
const engine=createEngine({financial:JSON.parse(get('data/financial.json')),chunks:JSON.parse(gunzipSync(get('data/chunks.json.gz'))),lsa:lsa.sha256===coverage.sha256?lsa:null})
const results=data.cases.map(t=>{const start=performance.now(),answer=engine.ask(t.question,{});return score(t,answer,performance.now()-start)})
const files=['core.mjs','numbers.mjs','retrieval.mjs','benchmark/score.mjs','data/chunks.json.gz','data/financial.json','data/lsa.json.gz']
const report={version:data.version,referenceSha256:hash,hashes:Object.fromEntries(files.map(p=>[p,sha(get(p))])),independentHumanLabels:false,modelCalls:0,results,summary:summarizeResults(results)}
const path=process.argv[2];if(!path)throw Error('Supply an output path. Existing files are preserved.')
fs.writeFileSync(path,JSON.stringify(report,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify({passed:results.filter(x=>x.passed).length,total:results.length,failures:results.filter(x=>!x.passed).map(x=>({id:x.id,failures:x.failures}))},null,2))
