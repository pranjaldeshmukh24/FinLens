'use strict';
const $ = id => document.getElementById(id);
const examples = [
 "What was HDFC Bank's consolidated interest earned for the quarter ended June 30, 2023?",
 "What were Reliance Industries' consolidated total assets as of March 31, 2024?",
 "What were HUL's consolidated total assets as of March 31, 2024?",
 "What were TCS's consolidated total assets as of March 31, 2024?",
 "What was Maruti Suzuki's consolidated profit for the period for the quarter ended June 30, 2024?"
];
function element(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function suggestions(){ $('suggestions').replaceChildren(); for(const q of examples){const b=element('button',q,'suggest');b.type='button';b.addEventListener('click',()=>{$('question').value=q;$('question').focus();});$('suggestions').append(b);} }
suggestions();
const names={answer_as_reported:'AS REPORTED',answer_with_attribution:'ATTRIBUTED COMMENTARY',insufficient_evidence:'INSUFFICIENT EVIDENCE',clarify:'CLARIFICATION REQUIRED',restricted:'RESTRICTED REQUEST'};
function showAnswer(r){const box=element('article',undefined,'message answer');box.append(element('span',names[r.status]||r.status,'tag'+(r.status.startsWith('answer_')?'':' nonanswer')),element('p',r.answer),element('small',`Pilot inference: ${r.latency_ms.toFixed(2)} ms · Event ${r.event_id}`)); if(r.sources.length||r.supporting_spans.length){const d=element('details');d.append(element('summary','Supporting evidence and source locators'));for(const s of r.supporting_spans)d.append(element('p',s));for(const s of r.sources)d.append(element('pre',s.source_path+'\n'+JSON.stringify(s.locator,null,2)+'\nSHA-256: '+s.source_sha256));box.append(d);} $('chat').append(box);box.scrollIntoView({block:'nearest'});}
$('clear').addEventListener('click',()=>{$('chat').replaceChildren();$('status').textContent='Visible conversation cleared; local logs retained.';});
$('ask').addEventListener('submit',async e=>{e.preventDefault();const q=$('question').value.trim();if(!q||$('send').disabled)return;$('send').disabled=true;$('clear').disabled=true;$('status').textContent='Retrieving approved evidence and recording local shadow evaluation…';$('chat').append(element('article',q,'message user'));$('question').value='';try{const res=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json','X-FinLens-Token':document.querySelector('meta[name=finlens-token]').content},body:JSON.stringify({question:q}),cache:'no-store'});const r=await res.json();if(!res.ok)throw new Error(r.error||'Request failed.');showAnswer(r);$('status').textContent='';}catch(err){$('status').textContent=err.message||'Local request failed.';}finally{$('send').disabled=false;$('clear').disabled=false;$('question').focus();}});
