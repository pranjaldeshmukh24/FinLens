import {gunzipSync} from 'node:zlib'
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
const read=s=>readFileSync(new URL(s,import.meta.url)),raw=gunzipSync(read('../data/chunks.json.gz')),chunks=JSON.parse(raw),model=JSON.parse(gunzipSync(read('../data/lsa.json.gz'))),cases=JSON.parse(read('probes.json'))
if(createHash('sha256').update(raw).digest('hex')!==model.sha256)throw Error('Please retrain vectors on the new index first')
const V=new Int8Array(Buffer.from(model.terms,'base64')),D=new Int8Array(Buffer.from(model.documents,'base64')),ix=new Map(model.words.map((x,i)=>[x,i]))
const norm=s=>s.toLowerCase().replace(/\s+/g,' ').trim()
const terms=s=>(norm(s).match(/[a-z]{3,}/g)||[]).filter(t=>!'was what which why how for where the and has from did who with its that are this during into were their'.split(' ').includes(t))
const mean=a=>a.reduce((x,y)=>x+y,0)/(a.length||1)
const methods=['BM25','LSA cosine','Rank fusion','BM25 · fixed 90 words']
const out=[]
for(const [slot,page,q,label] of cases){
 const ids=chunks.flatMap((c,i)=>c.slot===slot?[i]:[])
 const matching=ids.filter(i=>chunks[i].page===page&&norm(chunks[i].text).includes(norm(label)))
 if(!matching.length)console.log('no full chunk match',slot,page,label)
 const tokens=[...new Set(terms(q))]
 function lexical(arr){
  const docs=arr.map(t=>terms(t)),avg=mean(docs.map(t=>t.length))
  const freqs=docs.map(d=>tokens.map(t=>d.filter(k=>k===t).length))
  const idf=t=>Math.log(1+(docs.length+1)/(freqs.filter(a=>a[t]).length+.5)),idfArr=tokens.map((t,i)=>idf(i))
  return freqs.map((a,j)=>a.reduce((z,n,i)=>z+idfArr[i]*2.2*n/(n+1.2*(.25+.75*docs[j].length/avg)),0))
 }
 const bin=new Map
 for(const i of ids){let c=chunks[i];bin.set(c.page,(bin.get(c.page)||'')+' '+c.text)}
 let fixed=[]
 for(const [page,text] of bin){let words=text.trim().split(/\s+/g);for(let i=0;i<words.length;i+=90)fixed.push({page,text:words.slice(i,i+90).join(' ')})}
 const started=performance.now(),a=lexical(ids.map(i=>chunks[i].text)),lt=performance.now()-started
 const vStart=performance.now(),vec=new Float32Array(model.dim)
 for(const t of tokens)if(ix.has(t))for(let j=0;j<vec.length;j++)vec[j]+=V[ix.get(t)*vec.length+j]
 let scale=127*Math.hypot(...vec)||1
 const b=ids.map(i=>vec.reduce((z,x,j)=>z+x*D[i*vec.length+j],0)/scale),vt=performance.now()-vStart
 const order=a=>a.map((_,i)=>i).sort((i,j)=>a[j]-a[i])
 const x=order(a),y=order(b),u=performance.now(),fusion=order(a.map((_,i)=>1/(20+x.indexOf(i))+1/(20+y.indexOf(i)))),ft=performance.now()-u+lt+vt
 const start=performance.now(),f=order(lexical(fixed.map(c=>c.text))),ct=performance.now()-start
 const rank=(arr,d)=>arr.findIndex(i=>d[i].page===page&&norm(d[i].text).includes(norm(label)))+1||null
 out.push({slot,page,q,label,ranks:[x,y,fusion].map(arr=>rank(arr,ids.map(i=>chunks[i]))).concat(rank(f,fixed)),ms:[lt,vt,ft,ct]})
}
const summary=methods.map((name,i)=>{
 const t=out.map(x=>x.ms[i]).sort((a,b)=>a-b),r=out.map(x=>x.ranks[i]||Infinity)
 const recall=k=>mean(r.map(v=>+(v<=k)))
 return {name,total:r.length,recall1:recall(1),recall3:recall(3),recall5:recall(5),mrr:mean(r.map(v=>1/v)),p50:t[Math.ceil(t.length*.5)-1],p95:t[Math.ceil(t.length*.95)-1]}
})
const result={summary,cases:out,notes:'AI-authored queries with the report fixed. A hit must include the expected page and literal text. CPU times include query-time sparse tokenization but exclude model training and file I/O. These component timings differ from chat latency.'}
writeFileSync(new URL('retrieval.json',import.meta.url),JSON.stringify(result,null,2));console.table(summary)
