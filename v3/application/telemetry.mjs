export function examine(result,financial,chunkSet){
 const answer=result.status==='answer',c=result.citations??[],values=result.values||[]
 const facts=c.map(x=>financial.find(f=>f.id===x.id&&f.slot===x.slot&&f.page===x.page&&f.sha256===x.sha256&&f.cell===x.cell)).filter(Boolean)
 const checks={}
 if(answer)checks.citationsPresent=c.length>0
 if(c.length)checks.sourceMatched=c.every(x=>x.id?facts.some(f=>f.id===x.id):chunkSet.has(x.slot+'|'+x.page+'|'+x.quote))
 if(facts.length)checks.operandMatch=facts.every(f=>values.some(v=>v.ticker===f.ticker&&v.period===f.period&&v.metric===f.metric&&v.value===f.value&&v.unit===f.unit))
 if(values.length)checks.finiteNumbers=values.every(v=>Number.isFinite(v.value))
 if(values.length>facts.length)checks.formulaShown=!!result.formula
 if(!answer&&result.status!=='insufficient_evidence')checks.noFinancialValues=values.length===0
 if(answer && result.route==='retrieval'&&!result.model)checks.exactExtract=c.every(x=>{
  const clean=s=>s.replace(/[\x00-\x08\s]/g,'')
  return [...result.text.matchAll(/\[\d+\]\n“([\s\S]*?)”(?=\n\n|$)/g)].some(match=>clean(x.quote).includes(clean(match[1].replace(/…$/,''))))
 })
 checks.nonEmpty=!!result.text&&result.status!=='error'
 const flags=[]
 if(Object.values(checks).includes(false))flags.push('Check failed')
 if(result.route==='retrieval')flags.push('Review passage relevance')
 if(facts.some(f=>f.flags.length))flags.push('Reporting differences')
 if(c.some(x=>x.method==='ocr'))flags.push('Check scanned page')
 if(result.status==='insufficient_evidence')flags.push('Check coverage')
 return {tests:checks,flags,pass:Object.values(checks).every(Boolean)}
}
