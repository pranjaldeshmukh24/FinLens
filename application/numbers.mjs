// Structured retrieval and source-linked arithmetic. No eval() or generated SQL.
const companies = {
  HDFCBANK: ['HDFC Bank', /\bhdfc(?:\s*bank)?\b/],
  TCS: ['TCS', /\b(?:tcs|tata consultancy(?: services)?)\b/],
  HINDUNILVR: ['HUL', /\b(?:hul|hindunilvr|hindustan uni?lever|hindustan lever|unilever)\b/],
  RELIANCE: ['Reliance', /\b(?:reliance(?: industries)?|ril)\b/],
  MARUTI: ['Maruti Suzuki', /\b(?:maruti(?: suzuki)?|msil|suzuki)\b/]
};
const labels = {
  profit_for_period:'Profit for the period', net_profit_attributable_to_group:'Net profit attributable to the group',
  total_income:'Total income', revenue_from_operations:'Revenue from operations', sale_of_products:'Sale of products',
  interest_earned:'Interest earned', total_assets:'Total assets', net_operating_cash_flow:'Operating cash flow',
  net_investing_cash_flow:'Investing cash flow', net_financing_cash_flow:'Financing cash flow'
};
const norm = q => q.toLowerCase().replace(/[–−—]/g,'-').replace(/[’']s\b/g,'').replace(/[’']/g,'').replace(/_/g,' ').replace(/\s+/g,' ').trim();
const unique = a=>[...new Set(a)];
const range = (a,b)=> Array.from({length:Math.max(0,Math.min(24,b-a+1))},(_,i)=>a+i);
const company = t=>companies[t][0];
export function tickersFor(question){
  const q=norm(question);
  const matched=Object.keys(companies).filter(k=>companies[k][1].test(q));
  if (/\b(?:all (?:the )?(?:5|five|firms|companies|stocks)|each (?:company|firm)|every (?:company|firm)|across (?:the )?(?:companies|firms)|five companies)\b/.test(q))
    return Object.keys(companies);
  return matched.sort((a,b)=>q.search(companies[a][1])-q.search(companies[b][1]));
}
const patterns = {
  profit_for_period:/\b(?:profit(?:s|ability)?|net earnings|net income|pat|bottom[- ]?line|earnings after tax)\b/,
  interest_earned:/\b(?:interest (?:earned|earnings|income|revenue)|earn(?:ed)? (?:in )?interest)\b/,
  total_income:/\b(?:total (?:consolidated )?income|aggregate income|overall income)\b/,
  sale_of_products:/\bsales? of (?:goods|products)\b/,
  revenue_from_operations:/\b(?:revenues?|sales|turnover|top[- ]?line)\b/,
  total_assets:/\b(?:total |gross )?assets?\b/,
  net_operating_cash_flow:/\b(?:ocf|cfo|cffa|cash[\w -]{0,38}(?:operati(?:ng|ons))|operati(?:ng|ons) (?:net )?cash)\b/,
  net_investing_cash_flow:/\b(?:cfi|cash[\w -]{0,38}investing|investing (?:net )?cash)\b/,
  net_financing_cash_flow:/\b(?:cff|cash[\w -]{0,38}financing|financing (?:net )?cash)\b/
};
function metrics(q){
  const s=q.replace(/\bproduct sales\b/g,'sale of products').replace(/\binterest (?:income|revenue)\b/g,'interest earned').replace(/\bsales? of (?:goods|products)\b/g,'sale of products');
  let found=Object.keys(patterns).filter(k=>patterns[k].test(s)).sort((a,b)=>s.search(patterns[a])-s.search(patterns[b]));
  if (!found.length && /\b(?:income)\b/.test(s))found=['total_income'];
  if (!found.length && /\bcash[ -]?flows?\b/.test(s))found=['net_operating_cash_flow','net_investing_cash_flow','net_financing_cash_flow'];
  return found;
}
const canonical = m=>m==='net_profit_attributable_to_group'?'profit_for_period':m;
const yr = p => Number(p.slice(2,4));
const quarter = p=>Number(p[6]||0);
const code = (y,q=0)=>'FY'+String(y).padStart(2,'0')+(q?' Q'+q:'');
const ordinal=p=>yr(p)*4+quarter(p)-1;
const fromOrdinal=i=>code(Math.floor(i/4),i%4+1);
const shift = (p,n)=> quarter(p)?fromOrdinal(ordinal(p)+n):code(yr(p)+n);
const sortKey=p=>yr(p)*5+quarter(p);
const months='jan feb mar apr may jun jul aug sep oct nov dec'.split(' ');
const numberWords={one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,twelve:12};
function timePlan(q,prev,trend){
  let s=q.replace(/\b(june?|sep(?:tember)?|dec(?:ember)?|mar(?:ch)?) (?:quarters?|qtr)\b/g,(_,m)=>'q'+({jun:1,sep:2,dec:3,mar:4}[m.slice(0,3)]))
    .replace(/\b(?:each|every) (?:financial |fiscal )?year\b/g,'each year')
    .replace(/\b(financial|fiscal) years\b/g,'years').replace(/\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b/g,m=>numberWords[m])
    .replace(/\b(\d+) (?:most recent|latest|last) quarterly\b/g,'last $1 quarters')
    .replace(/\b(?:financial|fiscal) year(?:s)?(?: ending| ended)?\s*/g,'fy')
    .replace(/\b(first|second|third|fourth|1st|2nd|3rd|4th) (?:fiscal )?(?:quarter|qtr)\b/g,(_,n)=>'q'+({first:1,second:2,third:3,fourth:4}[n]||n[0]))
    .replace(/\b(?:q(?:uarter|tr)?)[ -]?([1-4])\b/g,'q$1').replace(/\b([1-4])q(?=\d|\b)/g,'q$1 ')
    .replace(/\b(?:fy\s*)?(?:20)?(\d{2})\s*[-/]\s*(?:20)?(\d{2})\b/g,(m,a,b)=>+b===+a+1?'fy'+b:m)
    .replace(/\b(?:fy|f\.y\.)\s*[-:]?\s*(?:20)?(\d{2})/g,'fy$1')
    .replace(/\bq([1-4])(?:\s*fy)?(2[0-9])\b/g,'q$1 fy$2')
    .replace(/\bq([1-4])fy/g,'q$1 fy').replace(/fy(\d\d)q/g,'fy$1 q')
    .replace(/\b(?:fy)?(\d{2})\s+(and|to|vs|through|versus)\s+(2\d)\b/g,'fy$1 $2 fy$3')
    .replace(/\b(\d{4})-(\d\d)-(\d\d)\b/g,(m,y,mo,d)=>months[+mo-1]+' '+y)
    .replace(/\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[,\s-]+(?:\d{1,2},?\s+)?(?:20)?(\d\d)\b/g,(m,mon,num)=>{
      let i=months.indexOf(mon), fy=+num+Number(i>=3);
      if (/\b(?:annual|year end|year ended|full year|financial year|assets?|as at|as of)\b/.test(q) && i===2) return 'fy'+fy;
      return 'q'+((Math.floor(i/3)+3)%4+1)+' fy'+fy;
    }).replace(/\b20(\d\d)\b/g,'fy$1');
  let ys=unique([...s.matchAll(/\bfy(\d\d)\b/g)].map(m=>+m[1]));
  let qs=unique([...s.matchAll(/\bq([1-4])\b/g)].map(m=>+m[1]));
  const old=prev.at(-1);
  // An explicit quarter repeated annually uses one observation per year.
  if(qs.length===1 && !ys.length && /\b(?:all|every|each|across|over|past|last|for|throughout) (?:of )?(?:the )?(?:all )?(?:[1-3] )?(?:fiscal |financial )?years?\b/.test(s)){
    const n=Number(s.match(/\b([1-3]) years?\b/)?.[1]||3);
    return {periods:range(27-n,26).map(y=>code(y,qs[0])),span:0}
  }
  const relative=s.match(/\b(?:previous|past|last|latest|recent|over|for|across|all|trailing|prior)\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*[- ]?(quarters?|qtrs?|years?|yrs?|months?|mos?)\b/);
  const qwise=/\b(?:quarterly|qoq|q-o-q|quarter[ -](?:by[ -]quarter|on[ -]quarter|over[ -]quarter|wise)|every quarter|each quarter|all (?:4 )?quarters|quarters?|qtr)\b/.test(s);
  if(!ys.length && !qs.length && /\b(?:what year|which (?:fy|year)|in which (?:financial |fiscal )?year)\b/.test(q)) ys=[24,25,26];
  const anchor=code(ys.at(-1)??26,qs.at(-1)??4);
  let ps=[], span=0;
  if(relative || /\b(?:ttm|trailing twelve months|year and a half)\b/.test(q)){
    const [,n,unit]=relative??['',/year and a half/.test(q)?'18':'12','months'];
    const count=+n*(unit.startsWith('m')?1/3:unit.startsWith('y')?4:1);
    if(!Number.isInteger(count)||count<=0||count>12) return {error:'The report series has twelve complete quarters from April 2023 through March 2026. Please choose a period aligned to those quarters.'};
    if(unit.startsWith('y') && +n%1===0 && !qs.length && !qwise)
      ps=range(yr(anchor)-Number(n)+1,yr(anchor)).map(y=>code(y));
    else {
      ps=range(ordinal(anchor)-count+1,ordinal(anchor)).map(fromOrdinal);
      if (unit.startsWith('m') || +n%1) span=count;
    }
  }else if(ys.length || qs.length){
    if(!ys.length)ys=[old?yr(old):26];
    const pairs=[...s.matchAll(/\b(?:q([1-4]) (?:of |in )?fy(\d\d)|fy(\d\d) q([1-4]))\b/g)].map(m=>code(+(m[2]||m[3]),+(m[1]||m[4])));
    const between=/\b(?:to|through|until|till|since|ending|up to|ending in)\b/.test(s)||/fy\d\d\s*-\s*fy/.test(s);
    if(pairs.length>1 && qs.length>1 && ys.length>1){
      ps=between?range(ordinal(pairs[0]),ordinal(pairs.at(-1))).map(fromOrdinal):pairs;
    }else{
      if(ys.length===1 && /\bsince\b/.test(s)){
        if(qs.length===1)ps=range(ordinal(code(ys[0],qs[0])),ordinal(code(26,4))).map(fromOrdinal);
        else ys=range(ys[0],26);
      }
      if(ys.length===2 && between && ys[1]>ys[0])ys=range(ys[0],ys[1]);
      if(qs.length===2 && between && qs[1]>qs[0])qs=range(qs[0],qs[1]);
      if(!qs.length && qwise)qs=[1,2,3,4];
      if(!ps.length) ps=ys.flatMap(y=>qs.length?qs.map(t=>code(y,t)):[code(y)]);
    }
  }else if(old && !/\b(?:vs|compare|against|growth|grow)\b/.test(s) && /\b(?:previous|prior|preceding|before|earlier)\b/.test(s)){
    ps=[/year/.test(s)?shift(old,quarter(old)?-4:-1):shift(old,-1)];
  }else if(/\b(?:latest|last|recent|current|newest|most recent)\b/.test(s)){
    ps=[code(26,qwise?4:0)];
  }else if(trend||/\b(?:all years|each year|every year|yearly|year wise|across years|over time)\b/.test(s)){
    ps=qwise?range(96,107).map(fromOrdinal):[code(24),code(25),code(26)];
  }else if(prev.length && qwise)ps=[1,2,3,4].map(t=>code(yr(old),t));
  else if(prev.length)ps=prev;
  else ps=[code(26,qwise?4:0)];
  if(!ps.length||ps.some(p=>yr(p)<24||yr(p)>26)) return {error:'That period falls outside the available reports, FY24 through FY26 (April 2023 to March 2026).'};
  return {periods:unique(ps).sort((a,b)=>sortKey(a)-sortKey(b)),span};
}

// Values in the register resolve to one hundredth of a crore. Integer ratios
// round once (half away from zero), including at percentage boundaries.
const hundredths = x=>BigInt(Math.round(x*100));
function ratio(n,d,multiplier=1n){
  if(d<=0n)return null;
  return Number((n<0n?-1n:1n)*((2n*(n<0n?-n:n)*100n*multiplier+d)/(2n*d)))/100;
}
const delta=(now,prior)=>Number(hundredths(now)-hundredths(prior))/100;
const change=(now,prior)=>ratio(hundredths(now)-hundredths(prior),hundredths(prior),100n);
const print = n=>n.toLocaleString('en-IN',{maximumFractionDigits:2});
const money = n=>'₹'+print(n)+' crore';
const pct = n=>n===null?'n/a':print(n)+'%';
const report = r=>r.period+' · '+company(r.ticker)+' · '+labels[r.metric];
function cite(r){
  const location=r.cell?'Workbook '+r.cell+'. ':r.differentVariant?'Original filing '+r.sha256.slice(0,10)+' (different from the indexed PDF). ':'';
  return {slot:r.slot,page:r.page,quote:location+report(r)+' (consolidated) = '+money(r.value)+
    (r.sourceUnit==='INR lakh'?' · Statement in INR lakh. Divide by 100 to convert to crore.':r.sourceUnit==='INR million'?' · Statement in INR million. Divide by 10 to convert to crore.':'')+
    (r.sourceRow?' · '+r.sourceRow+' ('+r.sourceUnit+')':''),
    id:r.id,sha256:r.sha256,cell:r.cell};
}
const notices={
  unresolved_numeric_difference:'The original quarterly sum differs from the annual filing. Figures retain their original reporting versions.',
  annual_reporting_version_difference:'A later comparative column differs. Figures use the original annual filings.',
  quarterly_reporting_version_difference:'A later comparative column changes this quarter. Figures use the original quarterly filings.',
  unresolved_candidate_conflict:'An earlier extraction conflict was flagged. The displayed figure matches the named cell and label in the original workbook.',
  provisional_metric_alias:'The quarterly profit mapping is provisional.',
  reporting_scope_mismatch:'Continuing and total operations differ between annual and quarterly reports.'
};
const unsupported=/\b(?:vehicles?|cars?|units? sold|sales volume|volume|ceo|cfo (?:of|name)|chief|officer|director|managing director|board|brands?|roic|ebitda?|eps|pbt|profit (?:before|excluding|attributable to (?:owners|shareholders|non))|profitability ratio|gross assets|pre[- ]?tax|gross (?:profit|margin)|operating (?:profit|income|margin)|net interest|nii|nim|ro[ae]|roce|tax expense|dividends?|book value|share price|price to earnings|market (?:share|cap)|equity|employee|headcount|per share|deposits?|liabilit(?:y|ies)|npa|npas|non.performing|debt|free cash flow|capex|cash balance|geograph\w*|regions?|segments?|business units?|departments?|subsidiar\w*|exports?|domestic|overseas|other income|contribution|breakdown|break down|split by|explain why|why|how come|caus\w*|reasons?|impact|attributed|comments?|polic\w*|guidance|management|drivers?|drove|breakup|break up|standalone|discontinued|adjusted|exceptional|reserves|loans?|depreciation|expenses?|explain|describe|definition|risk\w*|mentions?|foreign|us dollars?|usd|eur|headwinds?|narrative|strategy|industry|operating costs?)\b/;
export function financialAnswer(question,context={},financial){
  const q=norm(question).replace(/\bnow (?:for|show|compare)\b/g,'for');
  if(!q || unsupported.test(q) || /\b(?:infosys|wipro|bajaj|icici|kotak|sbi|axis|mahindra|apple|microsoft|google|tata motors|tata steel|hdfc life|reliance (?:retail|jio|power|capital|infra)|jio|hdfc (?:securities|amc)|dollar|rupee to|market capitali[sz]ation|calendar year|cy\d+|today|now|yesterday|tomorrow|forecast|prediction|next year)\b/.test(q))return null;
  if(/\b(?:who|leadership|appointed|appointment|chairperson|chairman|executive|name)\b/.test(q)&&/\bcfo\b/.test(q))return null;
  // Reuse the operation, as well as metric and period, when only replacing the company.
  if(context.operation && tickersFor(q).length && !metrics(q).length && context.metrics?.length &&
    !q.replace(/\b(?:what|and|also|how|now|about|for|with|instead|the|same|please|show|me|do|that|it|then|hdfc(?:\s*bank)?|tata consultancy(?: services)?|tcs|reliance(?: industries)?|ril|maruti(?: suzuki)?|suzuki|msil|hindustan unilever|hindunilvr|hul)\b/g,'').match(/[a-z0-9]/)){
    return financialAnswer(q+' '+context.operation,{...context,operation:null},financial)
  }
  const old=Array.isArray(context.periods)?context.periods.filter(x=>/^FY2[456]( Q[1-4])?$/.test(x)):[];
  const provided=tickersFor(q);
  let ts=provided.length?provided:(context.tickers||[]).filter(t=>companies[t]);
  const rank=/\b(?:rank(?:ing)?|highest|lowest|least|most|largest|biggest|smallest|maximum|minimum|which (?:one|company)|who (?:had|earned|reported)|greater|higher|lower|more than)\b/.test(q);
  const compare=/\b(?:side by side|compar\w*|between|vs|versus|against|difference|gap|relative to)\b/.test(q);
  if(!ts.length && rank)ts=Object.keys(companies);
  if(provided.length===1 && context.tickers?.length && /\b(?:compare (?:it|them|that)|with|against|vs|add|include|alongside)\b/.test(q) && !/\b(?:compare|for) (?:the )?(?:last|past)\b/.test(q))
    ts=unique([...context.tickers.filter(t=>companies[t]),...ts]);
  const margin=/how much of .*?(?:sales|revenue|income).*?(?:net profit|profit|pat) .*?(?:percent|%)/.test(q)||/\b(?:net |pat |profit )?margin[s]?\b/.test(q);
  let ms=metrics(q);
  const trend=/\b(?:trend\w*|pattern|progression|trajectory|histor(?:ical|y)|over time|each year|each quarter|evolv\w*|year by year|quarter by quarter|over (?:the )?years|cagr)\b/.test(q);
  const yoy=/\b(?:yoy|y-o-y|y\/y|year (?:on|over) year|year-on-year|year-over-year|annual growth|same quarter (?:last|previous) year)\b/.test(q);
  const qoq=/\b(?:qoq|q-o-q|q\/q|quarter (?:on|over) quarter|quarter-on-quarter|quarter-over-quarter|sequential\w*)\b/.test(q);
  const growth=yoy||qoq||/\b(?:grow(?:n|th|ing)?|grew|increase\w*|decrease\w*|gain\w*|rose|rise|fall|fell|drop\w*|change\w*|decline\w*|percentage|percent|cagr|improv\w*|performance)\b|%/.test(q);
  const diff=/\b(?:diff(?:erence|erential|er)?|gap|spread|minus|delta|subtract\w*|how much (?:more|less|higher|lower)|absolute change|exceed\w*)\b/.test(q);
  const total=/\b(?:total (?:profit|revenue|sales) (?:across|over|for the (?:past|last))|combined|sum|cumulative|aggregate(?:d)?|together|add up|ttm|trailing (?:12|twelve) months)\b/.test(q);
  const average=/\b(?:average|mean|avg)\b/.test(q);
  const ratioRequest=/\b(?:ratio|as (?:an? )?(?:percentage|share|proportion) of|divided by|multiple|times)\b/.test(q);
  const follow=provided.length||compare||growth||trend||diff||rank||total||average||/\b(?:it|them|that|same|those|and|also|instead|what about|how about|fy\s*\d+|q[1234]|20\d\d|last|previous|earlier|quarterly)\b/.test(q);
  if(margin){
    if(ts.some(t=>t==='HDFCBANK')&&!ms.includes('total_income'))return null;
    ms=['profit_for_period',ms.includes('total_income')?'total_income':'revenue_from_operations'];
  }else if(!ms.length && follow && context.metrics?.length && !/\b(?:technology|workforce|board|sustainability|employment|chairman|strategy|news|risks?|audit|product|outlook|letter|cash reserves|costs?|pay|capital|compensation|benefits?)\b/.test(q)){
    ms=unique(context.metrics.filter(m=>labels[m]).map(canonical));
  }
  if(ms.length===1 && ms[0]==='revenue_from_operations' && ts.length===1&&ts[0]==='HINDUNILVR'&&/\bsales\b/.test(q)&&/\b(?:q[1-4]|quarter|quarterly)\b/.test(q))
    ms=['sale_of_products'];
  if(!ms.length||(!ts.length&&!provided.length&&!/\b(?:profit|revenue|sales|income|assets|cash flow)\b/.test(q)))return null;
  function stop(status,text){return {status,text,citations:[],context:{...context,tickers:ts,metrics:ms},route:'financial',values:[]};}
  if(!ts.length) return stop('clarify','Which company should I use — HDFC Bank, TCS, HUL, Reliance or Maruti Suzuki?');
  const time=timePlan(q,old,trend);
  if(time.error)return stop('insufficient_evidence',time.error);
  let ps=time.periods;
  if(ps.length===1&&quarter(ps[0])&&(/\b(?:full|entire|annual|overall|separately for|plus the separate)\b/.test(q)||/fy\s*\d+\s+(?:and|plus)\s+(?:q|the [a-z]+ quarter)/.test(q))&&/\b(?:and|plus|separate|both|alongside)\b/.test(q)){
    if(growth||diff||total||average||ratioRequest||q.includes('cagr'))return stop('clarify','Full-year and quarterly figures overlap. Which like-for-like periods should I compare?');
    ps=[code(yr(ps[0])),ps[0]];
  }
  if (/\b(?:q[05-9]|quarter [05-9])\b/.test(q))return stop('clarify','Please choose a fiscal quarter from Q1 through Q4.');
  if (/\b(?:stand alone|stand-alone|unconsolidated|parent only|subsidiary|split|previously disclosed|recast|restated)\b/.test(q))return null;
  if (/\b(?:current|this|ongoing) (?:financial |fiscal )?(?:year|quarter)\b/.test(q))return stop('insufficient_evidence','The latest available reporting date is 31 March 2026. I can answer for that fiscal year or quarter.');
  const cagr=/\b(?:cagr|compound annual)\b/.test(q);
  const hasQ=ps.every(quarter);
  if(qoq&&!hasQ)return stop('clarify','Which fiscal quarter should I compare with its preceding quarter?');
  if(cagr && hasQ)return stop('clarify','For annual CAGR, which two full financial years should I use?');
  if(/(?:\bh[12]\b|half[- ]year|first half|second half|nine months ended|six months ended|year to date|\bytd\b)/.test(q))return null;
  if(/(?:\b(?:fy)?\d\d\d?\d?\s*[/-]\s*\d{2,4})/.test(q)&&/\b(?:fy)?(?:20)?2[0-39]\s*[-/]\s*(?:20)?(?:2[0-3]|2[7-9])\b/.test(q))return stop('insufficient_evidence','I only have data for FY24 through FY26.');
  if((growth||diff||compare||cagr) && ps.length===1 && !ratioRequest && !margin && (ts.length===1 && ms.length===1 || yoy || qoq || cagr)){
    const base=shift(ps[0],cagr?24-yr(ps[0]):yoy&&hasQ?-4:-1);
    if(yr(base)<24||base===ps[0])return stop('insufficient_evidence','The comparison needs a prior period outside the three-year dataset.');
    ps=[base,...ps];
  }
  const span=time.span;
  const spanBase=span&&growth&&!yoy&&!qoq?shift(ps[0],-1):null;
  const lookup=spanBase&&yr(spanBase)>=24?[spanBase,...ps]:ps;
  const operation=margin?'net profit margin':cagr?'CAGR':yoy?'YoY growth':qoq?'QoQ growth':growth?'growth'+(span?' over the last '+(3*span)+' months ending '+ps.at(-1):''):diff?'difference':average?'average':total?'sum':'';
  const contextOut={tickers:ts,metrics:ms,periods:ps,operation};
  const lines=[], notes=[],rows=[],values=[],formulas=[],source=[],missing=[];
  const citeAll=rs=>rs.forEach(r=>{if(!source.some(s=>s.id===r.id))source.push(cite(r));});
  const result=(status='answer')=>({
    status,route:'financial',text:lines.join('\n'),citations:source,context:contextOut,values,
    ...(rows.length?{table:{headers:['Company','Fiscal period','Consolidated metric','Value'],rows}}:{}),
    ...(formulas.length?{formula:unique(formulas).join(' · ')}:{}),notes:unique(notes)
  });
  function add(ticker,metric,period,value,unit='INR crore',label=labels[metric]){
    values.push({ticker,metric,period,value,unit});
    rows.push([companies[ticker]?company(ticker):ticker,period,label,unit==='%'?pct(value):unit==='INR crore'?money(value):print(value)+' '+unit]);
  }
  const groups=[];
  for(const t of ts)for(const m of ms){
    const metric=t==='HDFCBANK'&&m==='profit_for_period'?'net_profit_attributable_to_group':m;
    const records=[];
    for(const p of lookup){
      const record=financial.find(r=>r.ticker===t && r.metric===metric && r.period===p && r.basis==='consolidated' && r.unit==='INR crore');
      if(!record||(record.flags.includes('unresolved_candidate_conflict')&&!record.cellVerified)||!Number.isFinite(record.value)){
        missing.push(company(t)+' '+p+' '+labels[metric]+(record?' (conflicting readings)':''));
        continue;
      }
      records.push(record);
    }
    if(!records.length)continue;
    citeAll(records);
    for(const r of records){
      for(const f of r.flags)if(notices[f])notes.push(notices[f]);
      if(r.scope==='continuing_operations')notes.push('HUL '+r.period+' '+labels[r.metric].toLowerCase()+' covers continuing operations.');
      if(r.differentVariant) notes.push('The '+r.slot+' statement cited here differs from the searchable press release.');
      add(t,metric,r.period,r.value);
    }
    groups.push({t,metric,records,label:company(t)+' '+labels[metric].toLowerCase()});
  }
  if(!groups.length){
    if(ts.length===1&&ts[0]==='HDFCBANK'&&ms.includes('revenue_from_operations'))
      return stop('clarify','HDFC Bank reports total income and interest earned separately. Which should I use for revenue?');
    if(ts.includes('HINDUNILVR') && hasQ && ms.includes('revenue_from_operations'))
      return stop('clarify','The HUL quarterly register provides sale of products, which differs from annual revenue from operations. Would you like product sales?');
    if(missing.some(m=>m.includes('conflicting')))return stop('insufficient_evidence','I found conflicting readings for '+missing.join(', ')+'. I can’t establish one figure.');
    return null;
  }
  if(missing.length){
    lines.push('I can only show part of this request. Missing or conflicting data for '+missing.join(', ')+'.');
    return result('insufficient_evidence');
  }
  notes.push('Consolidated, as originally filed. FY26 ends 31 March 2026, the data cutoff. Figures are research extracts, pending independent verification.');
  if(ts.includes('HDFCBANK')&&ps.some(p=>yr(p)===24))notes.push('HDFC Bank’s merger and investment accounting changes may affect comparability.');
  const namedPeriod=ps.length===1?ps[0]:ps[0]+' – '+ps.at(-1);
  const mixedProfit=ts.includes('HDFCBANK')&&ts.length>1&&ms.includes('profit_for_period');
  const mixedScope=groups.some(g=>new Set(g.records.map(r=>r.scope)).size>1);
  const critical=mixedProfit || mixedScope || groups.some(g=>g.records.some(r=>r.flags.some(f=>['quarterly_reporting_version_difference','reporting_scope_mismatch','provisional_metric_alias'].includes(f))));
  const summarize=()=>groups.forEach(g=>{
    const rs=g.records;
    lines.push(g.label+' • '+(rs.length<4?rs.map(r=>r.period+' '+money(r.value)).join(', '):rs[0].period+' '+money(rs[0].value)+' to '+rs.at(-1).period+' '+money(rs.at(-1).value))+'.');
  });
  if(critical && (growth||diff||ratioRequest||margin||total||average||rank)){
    summarize();
    lines.push(mixedProfit?'The bank’s group-attributable profit differs from profit for the period. I cannot calculate a comparable result.':'A reporting scope, version or metric mapping needs review before I can calculate a comparable result.');
    return result('insufficient_evidence');
  }
  function percentOrDiff(label,ticker,metric,period,newer,base,mode='both'){
    const d=delta(newer,base),v=change(newer,base);
    if(mode!=='percent')add(ticker,metric+'_change',period,d,'INR crore','Change');
    if(mode!=='amount'&&v!==null)add(ticker,metric+'_growth',period,v,'%','Growth');
    if(mode!=='percent') formulas.push('Change = later − earlier');
    if(mode!=='amount') formulas.push('Growth = (later − earlier) ÷ earlier × 100');
    lines.push(label+' went from '+money(base)+' to '+money(newer)+(mode==='percent'?'':', a change of '+money(d))+(mode==='amount'?'':v===null?' (percentage unavailable for nonpositive base)':' ('+(v>0?'+':'')+pct(v)+')')+'.');
  }
  if(margin || ratioRequest){
    if(groups.length!==2&&(!margin||ts.length*2!==groups.length)) return stop('clarify','Please name a numerator and denominator, such as profit as a percentage of total income.');
    const isPct=margin||/\b(?:percent(?:age)?|share of)\b|%/.test(q);
    for(let j=0;j<groups.length;j+=2){
      const a=groups[j],b=groups[j+1],series=[];
      for(let i=0;i<ps.length;i++){
        const x=a.records[i],y=b.records[i];
        if(x.scope==='continuing_operations'&&y.scope==='total_as_reported'||y.scope==='continuing_operations'&&x.scope==='total_as_reported')
          return stop('insufficient_evidence','The two measures have different operating scopes, so I cannot compute this ratio.');
        const v=ratio(hundredths(x.value),hundredths(y.value),isPct?100n:1n);
        if(v===null)return stop('insufficient_evidence','A zero or negative denominator prevents a meaningful ratio.');
        series.push(v);
        const calcName=margin?'Profit margin':a.label+' / '+b.label;
        const owner=a.t===b.t?a.t:a.t+' / '+b.t;
        add(owner,margin?'profit_margin':'ratio',ps[i],v,isPct?'%':'×',calcName);
        lines.push((margin?company(a.t)+' ':'')+calcName+' in '+ps[i]+' was '+(isPct?pct(v):print(v)+'×')+' ('+money(x.value)+' ÷ '+money(y.value)+').');
        formulas.push(a.label+' ÷ '+b.label+(isPct?' × 100':''));
      }
      if(isPct&&series.length>1&&(trend||growth||diff)){
        const pp=delta(series.at(-1),series[0]);
        lines.push(company(a.t)+' changed by '+(pp>0?'+':'')+print(pp)+' percentage points from '+ps[0]+' to '+ps.at(-1)+'.');
        add(a.t,'change_in_percentage_points',namedPeriod,pp,'pp','Change in percentage points');
        formulas.push('Percentage points = last displayed percentage − first displayed percentage');
      }
    }
  }else if(total||average){
    const aggregate=(rs,ticker,metric,period,title)=>{
      if(rs.length===1||rs.some(r=>r.metric==='total_assets')&&ps.length>1)return false;
      const n=rs.reduce((z,r)=>z+hundredths(r.value),0n);
      const v=average?ratio(n,BigInt(rs.length)*100n):Number(n)/100;
      add(ticker,metric+(average?'_average':'_sum'),period,v,'INR crore',average?'Average':'Sum');
      lines.push(title+' • '+period+' • '+(average?'Average':'Sum')+' of '+rs.length+' reported values = '+money(v)+'.');
      formulas.push(average?'Sum of values ÷ number of values':'Sum of reported amounts');
      return true;
    };
    if(groups.length>1&&ms.length===1&&ps.length===1)aggregate(groups.flatMap(g=>g.records),'Combined',groups[0].metric,namedPeriod,groups.map(g=>company(g.t)).join(' + ')+' '+labels[groups[0].metric].toLowerCase());
    else if(groups.some(g=>!aggregate(g.records,g.t,g.metric,namedPeriod,g.label)))
      return stop('clarify','Please identify two or more comparable periods or companies. Asset balances cannot be added across dates.');
  }else if(groups.length===2 && ps.length===1 && (diff||growth)){
    const a=groups[0],b=groups[1];
    const x=a.records[0].value,y=b.records[0].value;
    const d=delta(x,y),absolute=/\b(?:absolute|gap|between|how much|larger|higher|more|less|lower)\b/.test(q);
    const v=absolute?Math.abs(d):d;
    const owner=a.t===b.t?a.t:a.t+' − '+b.t;
    lines.push(a.label+' '+money(x)+' and '+b.label+' '+money(y)+' in '+ps[0]+'.');
    lines.push((absolute?'Absolute difference':'Difference')+' = '+money(v)+'.');
    add(owner,'difference',ps[0],v,'INR crore','Difference');
    formulas.push((absolute?'Absolute difference between ':'Difference in question order, ')+a.label+(absolute?' and ':' minus ')+b.label);
    if(growth){
      const relative=change(x,y);
      if(relative!==null){
        lines.push('Relative to '+b.label+', the difference is '+pct(relative)+'.');
        formulas.push('(First − second) ÷ second × 100');
        add(owner,'relative_difference',ps[0],relative,'%','Relative difference');
      }
    }
   }else if(critical && trend){
    summarize();notes.push('Reported series only. Scope and version differences prevent a growth calculation.');
  }else if((growth||diff||cagr||trend)&&ps.length>1){
    const winners=[];
    for(const g of groups){
      const rs=g.records,first=rs[0],last=rs.at(-1);
      if(cagr){
        const duration=yr(last.period)-yr(first.period);
        if(first.value<=0||last.value<=0||!duration)return stop('insufficient_evidence','Annual CAGR requires two positive values and distinct year ends.');
        const v=Number(((Math.pow(last.value/first.value,1/duration)-1)*100).toFixed(2));
        add(g.t,g.metric+'_cagr',namedPeriod,v,'%','CAGR');
        lines.push(g.label+' • '+namedPeriod+' • '+money(first.value)+' to '+money(last.value)+' gives '+pct(v)+' CAGR over '+duration+' years.');
        formulas.push('CAGR = ((end ÷ start)^(1 ÷ years) − 1) × 100');
        winners.push([g.t,v]);
      }else{
        const label=(spanBase&&first.period===spanBase?(span*3)+'-month change in quarterly ':'')+g.label+' ('+first.period+' to '+last.period+')';
        if(spanBase&&first.period===spanBase)notes.push('The first row is the quarter ending '+(span*3)+' months earlier. The following '+span+' quarters are the requested window.');
        const elapsed=hasQ?ordinal(last.period)-ordinal(first.period):yr(last.period)-yr(first.period);
        const sameQuarter=hasQ && rs.every(x=>quarter(x.period)===quarter(first.period));
        const interval=(yoy&&hasQ||sameQuarter&&!qoq)?4:1;
        if((!qoq&&!yoy) || elapsed===interval){
          percentOrDiff(label,g.t,g.metric,first.period+' – '+last.period,last.value,first.value,diff&&!growth?'amount':'both');
          if(diff && !growth && /\b(?:absolute|gap|between|how much)\b/.test(q)){
            const abs=Math.abs(delta(last.value,first.value));
            add(g.t,g.metric+'_absolute_difference',first.period+' – '+last.period,abs,'INR crore','Absolute difference');
            lines.push('The absolute difference is '+money(abs)+'.');
          }
          const v=change(last.value,first.value);
          if(v!==null)winners.push([g.t,v]);
        }
        if(rs.length>2||elapsed!==interval) {
          let found=0;
          for(const r of rs){
            const p=shift(r.period,-interval);
            let base=rs.find(x=>x.period===p);
            if(!base&&yoy&&hasQ) {
              base=financial.find(x=>x.period===p&&x.metric===r.metric&&x.ticker===r.ticker&&x.unit===r.unit&&x.basis===r.basis&&x.scope===r.scope&&!x.flags.length);
              if(base){citeAll([base]);add(base.ticker,base.metric,base.period,base.value);}
            }
            if(!base)continue;
            const rate=change(r.value,base.value);
            if(rate!==null){
              found++;
              const key=hasQ&&!yoy&&!sameQuarter?'QoQ':'YoY';
              add(g.t,g.metric+'_'+key.toLowerCase(),r.period,rate,'%',labels[g.metric]+' '+key);
              formulas.push(key+' = (current − prior) ÷ prior × 100');
              if(yoy||qoq)lines.push(g.label+' • '+r.period+' vs '+base.period+' • '+pct(rate)+' '+key+'.');
            }
          }
          if(!found&&(yoy||qoq))return stop('insufficient_evidence','The prior comparable period is missing, incompatible or nonpositive.');
        }
      }
    }
    if(rank&&winners.length>1&&ms.length===1){
      winners.sort((a,b)=>b[1]-a[1]);
      lines.push('Growth rates in descending order: '+winners.map(([t,v])=>company(t)+' '+pct(v)).join(', ')+'.');
    }
  }else if(rank&&ms.length===1){
    const ascending=/\b(?:least|lower|lowest|smallest|minimum)\b/.test(q);
    const ordered=groups.flatMap(g=>g.records).sort((a,b)=>(a.value-b.value)*(ascending?1:-1));
    lines.push(report(ordered[0])+' was '+money(ordered[0].value)+(ordered.length>1?', the '+(ascending?'lowest':'highest')+' reported amount in this selection.':'.'));
    rows.sort((a,b)=>ordered.findIndex(r=>company(r.ticker)===a[0]&&r.period===a[1])-ordered.findIndex(r=>company(r.ticker)===b[0]&&r.period===b[1]));
  }else summarize();
  if(mixedProfit)notes.push('The bank’s group-attributable numerator differs from other companies’ profit for the period.');
  return result();
}
