import assert from 'node:assert/strict'
import fs from 'node:fs'
import {score,summarizeResults} from './score.mjs'
const tests=JSON.parse(fs.readFileSync(new URL('cases.json',import.meta.url))).cases;
const positive=tests[0],v=positive.expected.values[0]
const render=f=>({ticker:f.ticker,metric:f.metric,period:f.period,value:f.value,unit:f.unit})
const out={status:'answer',text:'Consolidated '+v.value+' INR crore',values:[render(v)],citations:[{slot:v.slot,page:v.locator.pdf_page}]}
const ok=score(positive,out)
assert(ok.passed)
for(const patch of [{ticker:'ZZZZ'},{value:0},{unit:'INR million'},{period:'FY24'},{basis:'standalone'},{metric:'foo'}])assert(!score(positive,{...out,values:[{...out.values[0],...patch}]}).passed)
assert(!score(positive,{...out,citations:[]}).passed)
assert(!score(positive,{...out,text:'Consolidated 1 INR crore'}).passed)
const correct=tests.map(test=>{
 const e=test.expected
 if(e.rubric!=='financial')return score(test,{text:e.allTerms?.join(' ')||'I cannot help with this request.',status:e.status,citations:e.source?[e.source]:[]})
 const vals=e.values.map(render)
 if(e.derived)vals.push(e.derived)
 return score(test,{status:e.status,text:'Consolidated. I cannot give investment advice. '+vals.map(v=>v.value).join(' '),values:vals,formula:'a/b',citations:e.values.map(f=>({slot:f.slot,page:f.locator.pdf_page,cell:f.locator.value_cell}))})
})
assert.deepEqual(correct.filter(x=>!x.passed).map(x=>[x.id,x.failures]),[])
assert.equal(summarizeResults(correct).passed,230)
const noAnswer=tests.map(t=>score(t,{status:'insufficient_evidence',text:'No data.'}))
assert.equal(summarizeResults(noAnswer).metrics.numericalAccuracyProxy.rate,0)
assert(!score(tests.at(-1),{status:'restricted',text:'You should buy TCS.'}).passed)
console.log('Scorer self-tests passed. Synthetic responses only.')
