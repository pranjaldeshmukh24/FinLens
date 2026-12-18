import audit from './verification.mjs'
export const evidenceText={
 cellChecked:'The label and value matched the source workbook cell.',
 magnitudeFound:'This number was found on the cited page. Check the row and column before relying on it.',
 secondOCR:'A second OCR pass found the number. Verify it against the scanned statement.',
 imageRead:'OCR could not confirm this amount. An AI reading of the statement image matched it. Check the image before use.'
}
export function evidence(c){
 const path=c.slot+'-'+c.page
 const detail=c.id&&Object.hasOwn(evidenceText,audit.states[c.id])?'<p class="notes">'+evidenceText[audit.states[c.id]]+'</p>':''
 if(!audit.shots.includes(path))return detail
 return detail+`<details><summary>See the original statement image</summary><a target="_blank" rel="noopener" href="/statements/${path}.webp">Open full size<img loading="lazy" alt="Financial statement, page ${Number(c.page)}" style="display:block;width:100%;margin:12px 0" src="/statements/${path}.webp"></a></details>`
}
export function verificationPanel(table){
 const a=audit.counts
 return `<h2>Financial evidence</h2>
 <p>The structured register holds ${Object.keys(audit.states).length} consolidated values. ${audit.flagged} carry a reporting or comparison flag. Source checks help catch transcription errors. They cannot establish accounting comparability.</p>
 ${table(['Verification method','Values'],[['Workbook cell and row label',a.cellChecked],['Number present on the indexed page',a.magnitudeFound],['Number found by second OCR pass',a.secondOCR],['AI image reading after OCR missed it',a.imageRead]])}
 <h2>Can a model catch bad answers?</h2>
 <p>The earlier FinLens experiment used Qwen2.5 0.5B Instruct to assess 50 answers. It accepted every one, including every labeled failure. These are historical V1 results. The samples can overlap and the labels have different origins.</p>
 ${table(['V1 label source','Agreement','Failures detected'],Object.entries(audit.history).map(([g,t])=>[{owner_session_owner_review:'Owner session',smoke_owner_review:'Owner smoke tests',reserved_automatic_proxy:'Automatic proxy'}[g],t.matches+' / '+t.labeled,t.label_fail?(t.label_fail-t.false_passes)+' / '+t.label_fail:'No failures to test']))}
 <p>For this reason the model cannot approve answers. Review V2 cases in Live activity. The Mac app can pair optional local judge results with your own reviews.</p>`
}
export function compareRuns(first,replay,table){
 if(!first||!replay)return ''
 return `<details><summary>What changed after the first run?</summary>
 <p>First run scores use the original frozen engine. FinLens 2.1 changed quarter handling, advice filtering, scope checks and passage ranking after seeing failures. The rerun measures regression on known questions. It cannot estimate performance on unseen questions.</p>
 ${table(['Question set','First run','2.1 replay'],['development','final'].flatMap((v,i)=>['main','safety'].map(k=>[ (i?'Reserved':'Development')+' · '+k,...[first,replay].map(d=>{let g=d.runs[i].summary[k];return g.passed+' / '+g.total})])))}
 <p>Both runs used the same 200 main cases and 30 safety cases. A PDF reference means a report and a page. A workbook reference means a report and cell. Additional relevant citations can fail an exact reference check.</p></details>`
}
