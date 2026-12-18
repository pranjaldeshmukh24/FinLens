// Local-only import of the six incomplete report slots. Verify the entire file before parsing.
function db(){
 return new Promise((resolve,reject)=>{
  const req=indexedDB.open('finlens-documents',1)
  req.onupgradeneeded=()=>req.result.createObjectStore('pages',{keyPath:'slot'})
  req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)
 })
}
async function operation(f){
 let d=await db()
 return new Promise((resolve,reject)=>{
  const tx=d.transaction('pages','readwrite'),q=f(tx.objectStore('pages'))
  tx.oncomplete=()=>{d.close();resolve(q.result)}
  tx.onabort=tx.onerror=()=>{d.close();reject(tx.error)}
 })
}
export const readPdfs=()=>operation(s=>s.getAll())
export const clearPdfs=()=>operation(s=>s.clear())
export async function importPdfs(files,catalog,progress){
 const pdf=await import('./pdf.min.mjs')
 pdf.GlobalWorkerOptions.workerSrc='/pdf.worker.min.mjs'
 const loaded=[],rejected=[]
 for(const file of files){
  let item=catalog.find(r=>r.packets&&r.slot+'.pdf'===file.name)
  if(!item)continue
  try {
   const data=await file.arrayBuffer()
   const sha=[...new Uint8Array(await crypto.subtle.digest('SHA-256',data))].map(v=>v.toString(16).padStart(2,'0')).join('')
   if(sha!==item.sha256)throw Error('different file version')
   const doc=await pdf.getDocument({data,isEvalSupported:false,useWorkerFetch:false,disableFontFace:true}).promise
   if(doc.numPages!==item.pages)throw Error('page count mismatch')
   const chunks=[];let count=0
   for(let i=1;i<=doc.numPages;i++){
    if(i%20===1)progress(file.name+' · page '+i+' of '+doc.numPages)
    const page=await doc.getPage(i),content=await page.getTextContent()
    let text=content.items.map(x=>x.str||'').join(' ').replace(/\s+/g,' ').trim()
    if(text.length>=32)count++
    while(text.length>18){
     let end=text.length>1200?text.lastIndexOf(' ',1100):text.length
     if(end<500&&text.length>1200)end=1100
     chunks.push({slot:item.slot,page:i,text:text.slice(0,end),method:'local PDF'})
     text=text.slice(end).trim()
    }
    page.cleanup()
   }
   await doc.destroy()
   if(!count)throw Error('no readable text')
   await operation(s=>s.put({slot:item.slot,sha,chunks,count}));loaded.push(file.name)
  }catch(e){rejected.push(file.name+' ('+e.message+')')}
 }
 return {loaded,rejected}
}
