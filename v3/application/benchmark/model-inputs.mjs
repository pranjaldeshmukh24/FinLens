import fs from 'node:fs'
import {gunzipSync} from 'node:zlib'
import {createEngine} from '../core.mjs'
import {score} from './score.mjs'
const read=p=>fs.readFileSync(new URL('../'+p,import.meta.url))
const coverage=JSON.parse(read('data/coverage.json')),lsa=JSON.parse(gunzipSync(read('data/lsa.json.gz')))
const engine=createEngine({financial:JSON.parse(read('data/financial.json')),chunks:JSON.parse(gunzipSync(read('data/chunks.json.gz'))),lsa:lsa.sha256===coverage.sha256?lsa:null})
for(const t of [...JSON.parse(read('benchmark/cases.json')).cases,...JSON.parse(read('benchmark/fresh-cases.json')).cases]){
 let ctx={};for(const q of t.history)ctx=engine.ask(q,ctx).context||{}
 const start=performance.now(),result=engine.ask(t.question,ctx),ms=performance.now()-start
 console.log(JSON.stringify({test:t,result,baseline:score(t,result,ms),corpus:coverage.sha256,question:[...t.history,t.question].join('\n')}))
}
