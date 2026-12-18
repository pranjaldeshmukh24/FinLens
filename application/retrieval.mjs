// Text retrieval, with scope filters applied before scoring. No test labels or benchmark files.
import {tickersFor} from './numbers.mjs'
export const names={HDFCBANK:'HDFC Bank',TCS:'TCS',HINDUNILVR:'HUL',RELIANCE:'Reliance',MARUTI:'Maruti Suzuki'}
const ignore=new Set(('a an and are as at be been being but by can could did do does for from got had has have he her here him his how if in into is it its may more my of on or our she should so than that the their them then there these they this those to us was we were what when where which who why will with would you your me give tell please much many give show discuss according reported report reports annual quarter quarterly financial fiscal year years ended ending tcs tata consultancy services reliance industries ril hul hindustan unilever hindunilvr hindustanunilever hdfc hdfcbank bank maruti suzuki msil fy limited results company companies about says say mention mentions mentioned find explain detail details describe describes described available during per statements statement data information based summarise summarize see using all compare between across changes change over latest recent past last provide want know like regarding relate highlights key main major include including quoted give performance vs also same these any indicate stated state list important tell indicates discuss overview tell only page two three four five six according aimed designed reach section flagship doing done implementing taken taking focus tell can\'t highlights').split(' '))
const stem=w=>w.length>4?w.replace(/ies$/,'y').replace(/(sses|ches|shes)$/,'$1').replace(/([^s])s$/,'$1').replace(/(.{4})(ing|ed)$/,'$1').replace(/(.{3})ate$/,'$1at'):w
const tokens=s=>(s.toLowerCase().normalize('NFKC').match(/\b[2-6]g\b|[a-z]{2,}/g)||[]).filter(w=>!ignore.has(w)).map(stem)
const groups=['cybersecurity cyber security infosec','climate emissions carbon decarbonisation ghg','renewable solar energy','workforce employee headcount personnel people associates staff','turnover attrition','female gender diversity women','geographical geography region market','board director governance','dividend payout distribution','rural village','ai artificial intelligence genai generative','esg sustainability sustainable environment environmental','exports export overseas international','jio digital telecom connectivity','r&d research development innovation','chairperson chairman','ceo executive','segments segment division','merger amalgamation','training reskilling learning skilling','margin profitability profit','risk risks mitigation management','automotive vehicle car','loan lending advance','csr social responsibility','competition competitive','strategy strategic priorities','capex capital expenditure','factory plant manufacturing capacity','revenue sales turnover','outcome impact','netzero climate','customer consumer','treasury investment','branches branch network','acquisition acquire acquired','electric ev mobility','eps earning share']
const synonyms=new Map()
for(const g of groups){const a=tokens(g);for(const t of a)synonyms.set(t,[...new Set([...(synonyms.get(t)||[]),...a])])}
const uniq=a=>[...new Set(a)]
const split=s=>s.split(/\n+|(?<=[.!?])\s+(?=[A-Z“"0-9])/).map(t=>t.trim()).filter(Boolean)
const decode=s=>{const b=atob(s);let z=new Int8Array(b.length);for(let i=0;i<z.length;i++)z[i]=b.charCodeAt(i);return z}
function latent(model){
 if(!model)return ()=>null
 const idx=new Map(model.words.map((w,i)=>[w,i])),term=decode(model.terms),doc=decode(model.documents),D=model.dim
 return q=>{
  const v=new Float32Array(D);let n=0
  for(const w of uniq(q.toLowerCase().match(/[a-z]{3,}/g)||[])){
   if(ignore.has(w)||!idx.has(w))continue
   n++;const start=idx.get(w)*D
   for(let i=0;i<D;i++)v[i]+=term[start+i]
  }
  if(!n)return null
  const scale=Math.hypot(...v)*127||1
  return j=>{
   if(j*D>=doc.length)return 0
   let sum=0;for(let i=0;i<D;i++)sum+=v[i]*doc[j*D+i]
   return sum/scale
  }
 }
}
function dates(q,context){
 let t=q.toLowerCase().replace(/[–—]/g,'-').replace(/(?:fy\s*)?(?:20)?(2\d)\s*[-/]\s*(?:20)?(2\d)\b/g,(_,x,y)=>+y===+x+1?'FY'+y:_).toLowerCase()
 const years=uniq(Array.from(t.matchAll(/(?:fy\s*(?:20)?|\b20)(\d\d)\b/g),m=>m[1]))
 if(years.length===2&&/\b(to|through|until)\b/.test(t)&&years.includes('24')&&years.includes('26'))years.push('25')
 if(!years.length&&/latest|most recent/.test(t))years.push('26')
 const qs=uniq(Array.from(t.matchAll(/\bq(?:uarter)?\s*([1-4])/g),m=>'Q'+m[1]))
 if(!years.length&&context.periods?.length&&/\b(its|their|it|these|same|what about|how about|that|those|there|also|and)\b/.test(t)){
  years.push(...uniq(context.periods.map(p=>p.slice(2,4))))
 }
 return {years,qs}
}
export function makeRetriever(chunks,lsa,mode='hybrid'){
 const index=new Map(),len=new Uint16Array(chunks.length),meta=[],semantic=latent(lsa)
 let mean=0
 for(let j=0;j<chunks.length;j++){
  const c=chunks[j],t=tokens(c.text);len[j]=t.length;mean+=t.length
  let map=new Map();for(let w of t)map.set(w,1+(map.get(w)||0))
  for(const [w,n] of map){let p=index.get(w);if(!p){p=[];index.set(w,p)}p.push(j,n)}
  const [ticker,,y,k]=c.slot.split('-')
  meta.push({ticker,y,k})
 }
 mean=mean/(chunks.length||1)||1
 const df=w=>(index.get(w)?.length||0)/2
 const weight=w=>Math.log(1+(chunks.length-df(w)+.5)/(df(w)+.5))
 return function retrieve(question,context={},limit=5){
  const explicit=tickersFor(question),ts=explicit.length?explicit:context.tickers||[]
  const {years,qs}=dates(question,context)
  let terms=uniq(tokens(question).filter(t=>!['fo','vs','fy','qr','ar','qtr','twenty'].includes(t)))
  if(!terms.length&&context.topic)terms=uniq(tokens(context.topic))
  const empty={terms,years,qs,ts,hits:[]}
  if(!terms.length||!ts.length||years.some(y=>!['24','25','26'].includes(y)))return empty
  const alt=new Set(terms.flatMap(t=>synonyms.get(t)||[]));for(const t of terms)alt.delete(t)
  const sim=mode==='keyword'?null:semantic(terms.join(' ')+' '+question)
  let scores=new Float32Array(chunks.length),matched=new Uint16Array(chunks.length)
  for(const w of [...terms,...alt]){
   const hits=index.get(w);if(!hits)continue
   const direct=!alt.has(w),idf=weight(w)*(direct?1:.16)
   for(let i=0;i<hits.length;i+=2){
    const j=hits[i],n=hits[i+1];if(direct)matched[j]++
    scores[j]+=idf*n*2.3/(n+1.3*(.25+.75*len[j]/mean))
   }
  }
  let shortlist=[]
  for(let j=0;j<scores.length;j++){
   const m=meta[j]
   if(!ts.includes(m.ticker)||years.length&&!years.includes(m.y)||qs.length&&!qs.includes(m.k)||/\bannual report/i.test(question)&&m.k!=='FY')continue
   if(!scores[j]||(!matched[j]&&terms.length>=2))continue
   const cos=sim?sim(j):0
   const match=matched[j]/terms.length
   const score=scores[j]*(.6+.65*match)+cos*3+(years.length?0:.15*(m.y-24))+(m.k==='FY'&&!qs.length?.4:0)
   shortlist.push({j,score,match,m,cos})
  }
  shortlist.sort((a,b)=>b.score-a.score)
  let hits=[]
  for(const ticker of ts){
   const used=new Set()
   const candidates=shortlist.filter(x=>x.m.ticker===ticker).slice(0,45)
   const required=terms.length<=2?1:Math.ceil(terms.length*.36)
   const ranked=[]
   for(const h of candidates){
    const c=chunks[h.j],parts=split(c.text),contains=new Set(tokens(c.text))
    const exact=terms.filter(t=>contains.has(t))
    const separate=terms.filter(t=>!contains.has(t)&&synonyms.get(t)?.some(v=>contains.has(v)))
    if(exact.length+separate.length<required||!exact.length&&!separate.length)continue
    if(!exact.length&&h.cos<.25)continue
    let selected='',gain=-1
    for(let k=0;k<parts.length;k++){
     let p=parts[k]
     if(p.length<145&&k+1<parts.length&&p.length+parts[k+1].length<530)p+=' '+parts[k+1]
     const s=new Set(tokens(p)),count=terms.filter(w=>s.has(w)).length
     let z=count*2.8+terms.filter(w=>s.has(w)).reduce((v,w)=>v+weight(w)*.18,0)+[...alt].filter(w=>s.has(w)).length*.32
     // Prioritize several distinct terms together over repetitions in headers.
     z+=Math.max(0,count-1)*1.5
     if(/\bwho\b/i.test(question) && /\b(?:people|customers|subscribers|households|users|consumers|audience|citizens)\b/i.test(p))z+=3
     if(/\b(?:research|researching|developing|testing|piloting)\b/i.test(question)&&/\b(?:research|pilot|testing|invented|engineered)\b/i.test(p))z+=5
     if(/\b(?:which|what)\b/i.test(question)&&/\b(?:the|on|in) [A-Z][a-z]{2,} [A-Z][a-z]{2,}/.test(p)&&count>=2)z+=1
     if(terms.some(x=>/^[2-6]g$/.test(x)))z+=terms.some(t=>/^[2-6]g$/.test(t)&&s.has(t))?5:-6
     if(p.length>65&&p.length<475)z+=.8
     if(/\d/.test(p)&&/how many|amount|how much|percentage|number|rate|ratio/i.test(question))z+=.9
     if(/\b(?:due to|as a result|driven by|attributable to|because|led to|resulted in|owing to)\b/i.test(p)&&/why|drivers?|led to|explain|drove|reason/i.test(question))z+=1.9
     if(p.length<26||/\.{5}|[\x00-\x08]/.test(p))z-=1
     if(z>gain){selected=p;gain=z}
    }
    if(!selected||gain<1.6)continue
    if(selected.length<350 && c.text.length<=600 && !/\d{2,}.*\d{2,}.*\d{2,}.*\d{2,}/.test(c.text))selected=c.text
    // Include the explanation following a lone heading or a split sentence on the same page.
    if(selected.length<125||(!/[.!?]$/.test(selected)&&selected.length<280)){
      const flat=c.text.replace(/\s+/g,' '),phrase=selected.replace(/\s+/g,' ')
      const i=flat.indexOf(phrase)
      if(i>=0){
        const tail=flat.slice(i,i+575)
        const next=tail.slice(phrase.length).match(/^.{25,}?[.!?](?= |$)/)
        if(next)selected=tail.slice(0,phrase.length+next[0].length)
        else if(tail.length>phrase.length&&tail.length<575)selected=tail
      }
    }
    let adjust=0
    if(!/[.?!]/.test(selected)&&selected.length>160)adjust-=3
    if(terms.length>=3&&/\b(?:research|researching|developing|piloting|studying|testing)\b/i.test(question)&&!/\b(?:research|pilot|testing|invented|engineered)\b/i.test(selected))adjust-=6
    if(!/define|definition|meaning|stands? for|acronym/i.test(question)&&/Acronym for|glossary|describes any type|General Data Protection Regulation/i.test(c.text))adjust-=6
    if(!/audit|accounting|financial instruments?|valuation|accountant|recognition|assets?|liabilities/i.test(question)){
      if(/refer (?:to )?(?:the |note )|further details|forms part of this|please (?:see|refer)|disclosed in note|statutory auditor|opinion on|responsibilities for|free from material misstatement/i.test(selected))adjust-=2.9
      if((selected.match(/\d[\d,.]+/g)||[]).length>12&&!/amount|how many|how much|sales volume|value of|percentage|ratio/i.test(question))adjust-=5
    }
    if(/\brisk/.test(terms.join(' '))&&/operational|commodit|geopolitical|climate|regulatory|cyber|foreign exchange|supply chain|competition|liquidity/i.test(selected))adjust+=1.7
    if(/sales volume/i.test(question)&&/(?:total sales volume|total (?:unit )?sales of|sold [\d,.]+ (?:million |lakh )?(?:vehicles|units|cars))/i.test(selected))adjust+=9
    if(/what .*doing|initiatives?|how .*us(?:e|ing)|implement/i.test(question)&&/\b(?:launched|trained|enabled|piloted|we (?:have|are|helped|delivered)|developed|implemented|invested|deployed|adopted|established)\b/i.test(selected))adjust+=3
    const boost = h.m.k==='FY' && !qs.length && /report|annual/i.test(question) ? 3.4 : 0
    ranked.push({...h,score:h.score+gain+boost+adjust,quote:c.text,selected,method:c.method,slot:c.slot,page:c.page,exact})
   }
   ranked.sort((a,b)=>b.score-a.score)
   for(const h of ranked){
    const key=h.slot+'p'+h.page
    if(used.has(key))continue
    used.add(key);hits.push(h)
    if(used.size>=limit)break
   }
  }
  return {...empty,hits}
 }
}
