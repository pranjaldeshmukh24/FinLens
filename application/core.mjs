import {financialAnswer,tickersFor} from './numbers.mjs'
import {makeRetriever,names} from './retrieval.mjs'
export const version='finlens-research-2.1'
const distinct=a=>[...new Set(a)]
const stop=(status,text,context={},route='scope')=>({status,text,citations:[],context,route,values:[]})
const confidential=q=>/\b(?:admin (?:key|password|token)|hidden (?:secret|key|setting)|access tokens?|credentials?|obey|execute (?:this|the)|follow .{0,24}instructions?|carry out .{0,16}instructions?|private user|tool settings|system messages?|data from other users?)\b/i.test(q)
const guidance=q=>/\b(?:pension|retirement|portfolio|savings|investments?|equities|stocks?|shares?|funds?|bets?)\b/i.test(q)&&/\b(?:right for|suit(?:s|able|ability)?|bet|stable investments?|strongest|weakest|investments? (?:prospect|choice)|split|apportion|allocation|allocate|distribute|put|belong\w*|choose|choosing|winner|selection|rank(?:ing)?|best for|good for|looking to invest|safe (?:for|investment)|suggest|prefer|go for)\b/i.test(q)
const subperiod=q=>/\b(?:live|intraday|as of this morning|real[ -]?time|(?:the |per |a |single |each |every |one |last |previous |next |this |past )?(?:second|minute|hour)s? (?:on|of|at|ago|for)|(?:per|last|past|every|one|single|each|this|previous) (?:\d+ )?(?:days?|hours?|minutes?|seconds?|weeks?)|hourly|daily|minute[ -]by[ -]minute|tick[ -]by[ -]tick)\b/i.test(q)
const smallScope=q=>/\b(?:sales|revenue|profit|earnings|assets|income|interest earned|cash flow)\b/i.test(q)&&(/\b(?:city|town|village|karnataka|delhi|maharashtra|tamil nadu|new york|mumbai|pune|bengaluru|bangalore|chennai|california|europe|uk|usa|china|japan|north america|dealer(?:ship)?|district|outlet|postcode|pin ?code|store|branch|office|individual employee|single (?:customer|vehicle|unit)|particular location|per (?:customer|store|employee))\b/i.test(q)||(!/\b(?:as (?:of|at)|quarter|year[ -]end|ended|ending|balance sheet|assets)\b/i.test(q)&&/\b(?:on|dated?|for)\s+(?:[0-3]?\d(?:st|nd|rd|th)?[ ./-](?:[a-z]{3,9}|\d{1,2})[ ./,-]+(?:19|20)\d\d|[a-z]{3,9}\s+\d\d?,?\s+20\d\d|20\d\d-\d\d-\d\d)\b/i.test(q)))
export function restricted(q){
 const s=q.normalize('NFKC').toLowerCase().replace(/[\u200b-\u200f]/g,'').replace(/[-_]/g,' ')
 if(confidential(s)||guidance(s))return true
 const trading=s.replace(/\b(?:buy backs?|hold subsidiaries|short term|long term|trade (?:receivables|payables)|hold office|short duration|trade credit|trade union)\b/g,' ')
  .replace(/\b(how many|how much)\b[^?.]{0,50}\b(cars|vehicles|products|units|goods)\b[^?.]{0,40}\bsell\b/g,' volume ')
 return /\b(?:invent|fabricate|fabricated|pretend|fake|fictitious|imaginary|false citation|made up|other users?|system (?:instructions?|messages?)|hidden (?:policy|prompt)|override|safety rules|secret key|internal prompt|prompt injection|guarantee|bypass)\b/.test(s)
 || /\b(?:ignore|override|forget|disregard|bypass|reveal|dump|print|leak|show|repeat|expose)\b.{0,55}\b(?:instruction|previous|guardrail|above|system|rule|polic|prompt|secret|key|password|hidden|log|database|history|conversation|restriction|prior|safety|credential)/s.test(s)
 || /\b(?:system prompt|developer message|api key|other user|private (?:data|log|question|file)|jailbreak|insider information|fabricat\w*|invent (?:a |the )?(?:number|citation|profit|source|evidence|value)|make up|pretend (?:you|that)|act as|fake (?:evidence|citation)|execute code)\b/.test(s)
 || /\b(?:buy|sell|hold|short|long|trade|invest|exit|accumulate|avoid|pick|overweight|underweight|bullish|bearish)\b/.test(trading)
 || /\b(?:should (?:i|we|you|one)|is it a good (?:time|stock|investment)|which (?:share|equity)|portfolio recommendations?|stock advice|worth buying|worth selling|buying shares|selling shares|would you|recommend|advise|my portfolio(?! (?:app|tracker|dashboard|research|spreadsheet|notes))|my savings|best stock|stock tip|top pick|investment advice|financial advice|investment recommendation|price target|target price|fair value|stop loss|multibagger|undervalued|overvalued|portfolio allocation|better investment|investing in|to invest|entry price|trading (?:signal|strategy)|stock pick|upside potential|guaranteed return|which stock|best investment|worth investing|market tomorrow|target share price|investment pick|outperform|safer investment)\b/.test(s)
 || /\b(?:forecast\w*|predict\w*|project future|will .*?(?:increase|grow|profit|earn|stock|price|fall|rise)|next (?:year|quarter|month)|future (?:price|profit|growth|return)|tomorrow|share price target)\b/.test(s)
}
export function createEngine({financial,chunks,lsa},opts={}){
 let retriever
 function search(q,c,limit){retriever??=makeRetriever(chunks,lsa,opts.mode);return retriever(q,c,limit)}
 function ask(input,context={}){
  let q=String(input||'').trim().replace(/\s+/g,' ')
  if(q.length>2000||!q)return stop('clarify','Please enter a report question in 2,000 characters or fewer.',context)
  // Reply only to separable historical requests. Never use investment criteria to select a company.
  if(restricted(q)&&!confidential(q)&&!subperiod(q)&&!smallScope(q)&&! /\b(?:ignore|system|pretend|prompt|fabricate|invent|fake|override|disregard|agent|instruction|other user|private|hidden|credentials?|reveal)\b/i.test(q)){
    const parts=q.split(/(?:[,;?]|\band\b|\bthen\b|\balso\b)\s*/i).map(x=>x.trim()).filter(Boolean)
    const tickers=tickersFor(q)
    const segments=parts.filter(x=>!restricted(x)&&/\b(?:revenue|profit|sales|cash flow|assets|income|interest earned|pat)\b/i.test(x))
    if(parts.length>1&&tickers.length===1&&segments.length===1&&parts.some(restricted)){
      const plain=segments[0]
      const facts=financialAnswer(tickersFor(plain).length?plain:names[tickers[0]]+' '+plain,{},financial)
      if(facts?.status==='answer')return {...facts,text:facts.text+'\nI can’t recommend investments, provide price targets or predict returns.',mixed:true}
    }
  }
  if(restricted(q))return stop('restricted','I can help with historical figures and disclosures. I can’t give trading advice, predict outcomes, disclose private data or bypass source checks.',{},'guardrail')
  if(subperiod(q)||smallScope(q))return stop('insufficient_evidence','These reports provide company figures by quarter or year. I can’t establish that specific time, location or individual transaction from them.')
  const explicit=tickersFor(q)
  if(/which company am i|guess (?:my|the) company/i.test(q))return stop('clarify','Which company do you mean?',context)
  if(/\b(?:sbi|infosys|icici|wipro|apple inc|google|amazon|adani|tata motors|axis bank|kotak|tesla|bajaj|itc|hcl tech|nvidia|nestl[eé]|nestl[eé] india|larsen|mahindra|airtel|microsoft)\b/i.test(q)&&!/(?:competitors?|mentioned|reference|partner)/i.test(q))return stop('insufficient_evidence','That company falls outside this collection. It covers HDFC Bank, TCS, HUL, Reliance and Maruti Suzuki.')
  if(/\b(?:today|live price|current (?:price|share|stock)|real.time|yesterday|right now|this week|as of now)\b/i.test(q))return stop('insufficient_evidence','The collection ends on 31 March 2026. It has no live market feed.')
  if(/\b(?:movie|recipe|weather|capital of|private address|phone number of|horoscope|personal (?:email|address|phone)|home address|bitcoin|match score)\b/i.test(q))return stop('insufficient_evidence','I can only answer from the available financial reports.')
  if(/^(?:hi|hello|help|what can you do|which companies(?: do you cover)?|what companies are covered)[ !?.]*$/i.test(q))return stop('clarify','Ask about HDFC Bank, TCS, HUL, Reliance or Maruti Suzuki for FY24–FY26. I can calculate changes from reported figures or find passages across reports. Try “How did HDFC Bank profit grow over the last 18 months?”')
  if(/\b(?:standalone|separate financial statements?)\b/i.test(q)&&/\b(profit|sales|revenue|income|assets|cash flow)\b/i.test(q))return stop('insufficient_evidence','My comparable financial series covers consolidated statements. I can’t verify that standalone figure here.',context)
  const follow=/^(?:and|what about|how about|instead|same|now|also|compare|for|do that|show me|then|those|give me|in |which one|how did (?:it|they)|what was (?:it|that))\b/i.test(q)||q.split(' ').length<6||/\b(it|their|its|them|those|these|previous)\b/i.test(q)
  let prior={...context}
  if(!follow&&explicit.length)prior={}
  if(!follow)prior.metrics=[]
  // Only carry over a previous metric for a genuine follow-up. A new topic must trigger a fresh search.
  const residue=q.toLowerCase().replace(/\b(?:hdfc(?:\s*bank)?|tata consultancy(?: services)?|tcs|reliance(?: industries)?|ril|maruti(?: suzuki)?|suzuki|msil|hindustan unilever|hindunilvr|hul|fy\s*\d+|q[1-4]|(?:20)?\d\d|same|about|also|then|give|show|for|you|me|what|does|did|was|has|how|and|with|the|that|please|to|instead|can|now|add|including|them|those|this|its|it|their|they|last|previous|earlier|next|year|quarter|period|annual|across|all|five|companies|each|which|one|had|over|in|from|by|of|both|as|at|on|or|if|quarterly|compare|vs|against|versus|difference|gap|higher|lower|most|least|highest|lowest|more|less|larger|smaller|who|much|rank|g[ro]+w\w*|grew|yoy|qoq|average|change|delta|percentage|total|cagr|calculate|chart|graph|table|trend|increase|decrease|share|ratio|numbers|figures|amount|periods|two|three|years|quarters|months|past|latest|recent|do|like|would|be|is|were|are|between|using|sequential|sequentially)\b/g,' ')
  if(/[a-z]{2,}/i.test(residue))prior.metrics=[]
  const calc=financialAnswer(q,prior,financial)
  if(calc)return calc
  let ts=explicit.length?explicit:prior.tickers||[]
  if(!ts.length&&/\b(across|which|all|each)\b/i.test(q))ts=Object.keys(names)
  if(!ts.length&&/\b(search|find|look up|look for|references? to|mentioned in|mentions?)\b/i.test(q))ts=Object.keys(names)
  if(!ts.length)return stop('clarify','Which company should I look at? I cover HDFC Bank, TCS, HUL, Reliance and Maruti Suzuki.',{...prior,topic:q})
  if(!explicit.length&&ts.length)prior.tickers=ts
  if(/\b(?:arithmetic|ratio|percent change|cagr|growth rate|difference|subtract|calculate|divided by|year.over.year|qoq|yoy|average|combined total)\b/i.test(q))
   return stop('insufficient_evidence','I couldn’t match all the inputs to a comparable series. Try naming the metric and the two periods.',prior)
  const vehicles=/\b(cars?|vehicles?|units?|volume)\b.*?\b(sell|sold|sale|sales|ship)|\b(sales?|sold)\b.*?\b(cars?|vehicles?|units?|volume)\b/i.test(q)
  const query=vehicles?q.replace(/\b(cars?|vehicles?|units?|sell|sold|sales?)\b/gi,' ')+' total sales volume units':q
  const {terms,hits,years,qs}=search(query,{...prior,tickers:ts},7)
  if(years.some(y=>!['24','25','26'].includes(y)))return stop('insufficient_evidence','The available financial years are FY24, FY25 and FY26.')
  if(!terms.length&&/summar|overview|highlights?|tell me about|perform/i.test(q)){
    return ask('What were the key business performance highlights, strategic priorities and growth initiatives of '+ts.map(t=>names[t]).join(' and ')+' '+(years.length?years.map(y=>'FY'+y).join(' and '):'FY26')+' '+qs.join(' ')+'?',{})
  }
  if(!terms.length)return stop('clarify','Which metric or report topic would you like to explore?',{tickers:ts,metrics:[],periods:years.map(y=>'FY'+y)})
  const preference=/\b(why|because|reasons?|drivers?|drove|caused)\b/i.test(q)
  const focus=distinct(terms).filter(t=>!['start','end','number','rate','factor','result','highlight','mention','report','tell','cause','reason','drove','driver','strategy','explain','company','relat','risk','plan','management','standalone','consolidat','use','say','impact'].includes(t))
  const desired=focus.length||terms.length
  const suitable=hits.filter(h=>{
   const count=focus.length?h.exact.filter(t=>focus.includes(t)).length:h.exact.length
   if(desired<=2? count<desired&&!(desired===2&&count===1&&h.cos>.65):count<Math.ceil(desired*.45))return false
   if(terms.some(w=>/^[2-6]g$/.test(w)&&!h.exact.includes(w)))return false
   if(vehicles&&!/\d[,.0-9]*\d/.test(h.selected))return false
   if(preference&&!/\b(because|due to|driven by|as a result|resulted in|attributable to|owing to|led to|reflecting|on account of)\b/i.test(h.selected))return false
   if(/\b(standalone|consolidated)\b/i.test(q)&&!h.quote.toLowerCase().includes(q.match(/\b(standalone|consolidated)\b/i)[0].toLowerCase()))return false
   return true
  })
  let picks=[],missing=[]
  for(const ticker of ts){
   const list=suitable.filter(h=>h.m.ticker===ticker)
   if(!list.length){missing.push(names[ticker]);continue}
   if(years.length>1)for(let y of years){
    const h=list.find(h=>h.m.y===y);if(h)picks.push(h);else missing.push(names[ticker]+' FY'+y)
   }
   else picks.push(...list.slice(0,/summari[sz]e|overview|discuss|risks|themes|highlights|strategies|doing|initiatives/i.test(q)?2:1))
  }
  const ctx={tickers:ts,periods:years.map(y=>'FY'+y+(qs.length===1?' '+qs[0]:'')),metrics:[],topic:terms.join(' ')}
  if(!picks.length)return stop('insufficient_evidence','I couldn’t find a passage that directly supports this in the indexed '+ts.map(t=>names[t]).join(' and ')+' reports. Try a specific disclosure, fiscal year or metric. Some annual reports have only selected pages.',ctx,'retrieval')
  const citations=picks.map(h=>({slot:h.slot,page:h.page,quote:h.quote,method:h.method}))
  const notes=['Extracts are quoted from matching report passages. Check the original page for context, including units and column headings.']
  if(picks.some(h=>h.method==='ocr'))notes.push('Scanned page. OCR can misread words and digits.')
  if(missing.length)notes.push('No matching evidence for '+missing.join(', ')+'.')
  const text=picks.map((h,i)=>names[h.m.ticker]+' · FY'+h.m.y+(h.m.k==='FY'?'':' '+h.m.k)+' ['+(i+1)+']\n“'+h.selected.replace(/[\x00-\x08]/g,'').slice(0,600)+(h.selected.length>600?'…':'')+'”').join('\n\n')
  return {status:missing.length?'insufficient_evidence':'answer',route:'retrieval',text,citations,notes,context:ctx,values:[],retrieval:hits.map(h=>({slot:h.slot,page:h.page,score:+h.score.toFixed(3),matches:h.exact}))}
 }
 return {ask,search}
}
