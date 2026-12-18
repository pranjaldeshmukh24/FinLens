/** Run a fresh regression, safely preserving the first run. */
import {readFileSync,existsSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {createHash} from 'node:crypto'
import {spawnSync} from 'node:child_process'
import {gunzipSync} from 'node:zlib'
import path from 'node:path'
const root=fileURLToPath(new URL('../',import.meta.url))
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const file=n=>readFileSync(path.join(root,n))
const vectors=JSON.parse(gunzipSync(file('data/lsa.json.gz')))
if(vectors.sha256!==sha(gunzipSync(file('data/chunks.json.gz'))))throw Error('Run python3 train.py before testing a modified index.')
const out=path.resolve(process.argv[2]||path.join(root,'reruns',String(Date.now())))
if(existsSync(out))throw Error('Choose a new folder for this replay.')
for(const part of ['development','final']){
 const proc=spawnSync(process.execPath,['benchmark/run.mjs',part,out,'--replay'],{cwd:root,stdio:'inherit'})
 if(proc.status!==0)process.exit(1)
}
console.log('Regression and per-case comparisons saved in',out)
