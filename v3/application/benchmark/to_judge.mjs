// Regenerate full response objects from the current index without sending labels to the judge.
import {readFileSync} from 'node:fs'
import {gunzipSync} from 'node:zlib'
import {createEngine} from '../core.mjs'
import {score} from './score.mjs'
const read=file=>readFileSync(new URL('../'+file,import.meta.url))
const engine=createEngine({financial:JSON.parse(read('data/financial.json')),chunks:JSON.parse(gunzipSync(read('data/chunks.json.gz'))),lsa:null})
const docs=JSON.parse(read('data/coverage.json')),lsa=JSON.parse(gunzipSync(read('data/lsa.json.gz')))
const live=lsa.sha256===docs.sha256?createEngine({financial:JSON.parse(read('data/financial.json')),chunks:JSON.parse(gunzipSync(read('data/chunks.json.gz'))),lsa}):engine
for(const t of JSON.parse(read('benchmark/cases.json')).cases){
 let ctx={}
 for(const h of t.history)ctx=live.ask(h,ctx).context||{}
 const result=live.ask(t.question,ctx)
 const proxy=score(t,result).passed?'pass':'fail'
 console.log(JSON.stringify({id:t.id,corpus:docs.sha256,question:[...t.history,t.question].join('\n'),result,proxy}))
}
