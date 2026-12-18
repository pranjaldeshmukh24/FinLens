import I from '../application/web/icons.mjs'
const $=s=>document.querySelector(s),root=$('#root')
const firms={HDFCBANK:'HDFC Bank',TCS:'TCS',HINDUNILVR:'HUL',RELIANCE:'Reliance',MARUTI:'Maruti Suzuki'}
const btn=(id,content,cl='',attr='')=>`<button type="button" class="${cl}" data-act="${id}" ${attr}>${content}</button>`
const prompts=[
 ['ChartLine','Profit trend','How has HDFC Bank’s profit grown over the last 1.5 years?'],
 ['Scale','Comparison','Compare TCS and Reliance revenue from operations in FY25.'],
 ['BookOpen','Report insight','What does TCS say about Project Aalingana in its FY24 annual report?'],
 ['Calculator','Calculation','What was Maruti Suzuki’s net profit margin in FY26?']
]
let view='chat',draft='',save=false,timer
function notify(t){const el=$('#toast');el.textContent=t;el.hidden=false;clearTimeout(timer);timer=setTimeout(()=>el.hidden=true,4800)}
function render(){
 root.innerHTML=`<header><div class="nav"><button class="logo" data-act="chat"><img src="../application/web/favicon.svg" width="34" height="34" alt="">FinLens</button>
 <nav aria-label="Main navigation">${[['chat','Research','MessageSquareText'],['reports','Reports','Library'],['eval','Evaluations','ChartNoAxesCombined']].map(([v,l,i])=>btn(v,I[i]+l,view===v?'on':'',view===v?'aria-current="page"':'')).join('')}</nav>
 ${btn('new',I.SquarePen+'New chat','outline new')}</div></header>
 <main class="${view} ${view==='chat'?'home':''}">${view==='chat'?chat():preview(view)}</main>
 <dialog id="detail"></dialog><div id="toast" hidden role="status"></div>`
 if(view==='chat')$('#question').value=draft
}
function composer(){
 return `<form id="ask"><textarea rows="2" id="question" maxlength="2000" aria-label="Ask a question" placeholder="Ask about a company, metric or disclosure…"></textarea>
 <div class="line" style="justify-content:flex-end"><button type="submit" class="primary">Ask ${I.Send}</button></div></form>
 <div class="consent"><label><input type="checkbox" id="save" ${save?'checked':''}> Save chats for evaluation</label>${btn('privacy',I.CircleHelp,'square','aria-label="Privacy and evaluation details"')}<span>${save?'Preview only':'Session only'}</span></div>`
}
function chat(){
 return `<div class="welcome"><div class="eyebrow"><span></span> Financial research <span></span></div>
 <h1>What are you <em>researching?</em></h1>
 <p class="lede">Explore historical filings from five Indian companies, with sources for every answer.</p>
 ${composer()}
 <div class="firms">${Object.entries(firms).map(([t,n],i)=>btn('firm:'+t,`<i class="f${i}"></i>${n}`,'chip')).join('')}</div>
 <section class="ideas"><h2>Try a question</h2><div class="tiles">${prompts.map(([icon,l,q],i)=>btn('example:'+i,`<span>${I[icon]} ${l}</span>${q}`,'tile')).join('')}</div></section></div>`
}
function preview(v){
 const isReports=v==='reports'
 const title=isReports?'Report library':'Evaluations'
 const description=isReports?'The report catalog, original filings and source details are available in the working FinLens chatbot.':'Benchmark results, evaluation metrics and experiments are available in the working FinLens chatbot.'
 return `<div class="page"><h1>${title}</h1><div class="list" style="margin-top:24px"><div class="empty">
 ${I[isReports?'Library':'ChartNoAxesCombined']}<h2>Design prototype only</h2><p class="lede" style="max-width:540px;margin:10px auto 24px">${description}</p>
 <a class="outline" href="./" style="text-decoration:none;display:inline-flex">Open working chatbot ${I.ExternalLink}</a>
 </div></div></div>`
}
function ask(q){if(q.trim())notify('Design prototype only. Open the working chatbot to receive answers.')}
function privacy(){
 const d=$('#detail')
 d.innerHTML=`<div class="dialogHead"><h2>Save chats for evaluation</h2>${btn('close',I.X,'square','aria-label="Close"')}</div><section><p>This checkbox demonstrates the evaluation consent control. The design prototype does not save questions or run models.</p></section>`
 d.showModal()
}
document.addEventListener('input',e=>{
 if(e.target.id==='question'){draft=e.target.value;e.target.style.height='auto';e.target.style.height=Math.min(180,e.target.scrollHeight)+'px'}
})
document.addEventListener('change',e=>{
 if(e.target.id==='save'){save=e.target.checked;render()}
})
document.addEventListener('keydown',e=>{if(e.target.id==='question'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(draft)}})
document.addEventListener('submit',e=>{if(e.target.id==='ask'){e.preventDefault();ask(draft)}})
document.addEventListener('click',e=>{
 const action=e.target.closest('[data-act]')?.dataset.act;if(!action)return
 const [a,id]=action.split(':')
 if(['chat','reports','eval','new'].includes(a)){
  if(a==='new')draft=''
  view=a==='new'?'chat':a;render();scrollTo(0,0);return
 }
 if(a==='example'){draft=prompts[id][2];render();$('#question').focus()}
 if(a==='firm'){draft=(draft.trim()?draft.trim()+' ':'')+firms[id]+' ';render();$('#question').focus()}
 if(a==='privacy')privacy()
 if(a==='close')$('#detail').close()
})
render()
