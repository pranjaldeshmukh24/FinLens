import fs from 'node:fs'
import {score,summarizeResults} from './score.mjs'
const rows=fs.readFileSync(0,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse)
const scored=rows.map(r=>({...r, candidateScore:score(r.test,r.candidate,r.elapsedMs+r.baseline.latencyMs)}))
function group(records) {
 let attempts=records.filter(r=>r.attempted),success=attempts.filter(r=>r.generated)
 return {total:records.length,baseline:summarizeResults(records.map(r=>r.baseline)),candidate:summarizeResults(records.map(r=>r.candidateScore)),
 modelAttempted:attempts.length,generatedDisplayed:success.length,fallbacks:attempts.length-success.length,
 errors:attempts.filter(r=>r.error).length,regressions:records.filter(r=>r.baseline.passed&&!r.candidateScore.passed).length,
 improvements:records.filter(r=>!r.baseline.passed&&r.candidateScore.passed).length,
 modelLatencyMs:attempts.map(r=>r.elapsedMs),tokens:success.reduce((a,r)=>({input:a.input+(r.tokens?.input||0),output:a.output+(r.tokens?.output||0)}),{input:0,output:0})}
}
console.log(JSON.stringify({summary:{historical:group(scored.filter(r=>!r.test.id.startsWith('F'))),fresh:group(scored.filter(r=>r.test.id.startsWith('F')))},records:scored}))
