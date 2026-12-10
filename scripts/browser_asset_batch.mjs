// Bounded public-file acquisition through the already-authorized Chrome instance.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawn} from 'node:child_process';
import {connectChrome,download} from './browser_navigation_download.mjs';
const root=path.resolve(import.meta.dirname,'..');
const base=path.join(root,'data/fulltext');
const args={limit:100000,concurrency:3};for(let i=2;i<process.argv.length;i+=2)args[process.argv[i].replace(/^--/,'')]=process.argv[i+1];
const sdk=args['sdk-root'];const limit=Number(args.limit);const concurrency=Math.min(4,Math.max(1,Number(args.concurrency)));
const queue=fs.readFileSync(path.join(root,'output/full_library_acquisition/browser_queue.jsonl'),'utf8').trim().split('\n').map(JSON.parse).filter(j=>['supplement','figure'].includes(j.kind));
const journal=path.join(base,'browser_asset_results.jsonl');const previous=new Map();
if(fs.existsSync(journal))for(const line of fs.readFileSync(journal,'utf8').trim().split('\n')){try{const r=JSON.parse(line);previous.set(r.document_id+'\n'+r.url,r);}catch{}}
const jobs=queue.filter(j=>{const old=previous.get(j.document_id+'\n'+j.url);if(!old?.imported || !fs.existsSync(old.path))return true;return crypto.createHash('sha256').update(fs.readFileSync(old.path)).digest('hex')!==old.sha256;}).slice(0,limit);
const statePath=path.join(base,'browser_worker.json');let prior={};try{prior=JSON.parse(fs.readFileSync(statePath,'utf8'));}catch{}
let index=0,processed=0,imported=0,failed=0,consecutiveFailures=0,stop=false,cooldownUntil=0,importTail=Promise.resolve();
const started=new Date().toISOString();
function state(status){const data={...prior,state:status,pid:process.pid,transport:'authorized_browser_navigation_response',scope:jobs.length,processed,imported,failed,started_at:started,updated_at:new Date().toISOString()};const tmp=statePath+'.'+crypto.randomUUID()+'.tmp';fs.writeFileSync(tmp,JSON.stringify(data,null,2));fs.renameSync(tmp,statePath);}
function importer(result){return new Promise((resolve,reject)=>{const p=spawn(path.join(root,'.venv/bin/python'),[path.join(root,'scripts/import_browser_asset.py')],{stdio:['pipe','pipe','pipe']});let out='',err='';p.stdout.on('data',b=>out+=b);p.stderr.on('data',b=>err+=b);p.on('exit',c=>c===0?resolve(JSON.parse(out)):reject(new Error(err.slice(-700))));p.stdin.end(JSON.stringify(result));});}
async function importSerial(result){const task=importTail.then(()=>importer(result));importTail=task.catch(()=>{});return task;}
process.on('SIGTERM',()=>{stop=true;});process.on('SIGINT',()=>{stop=true;});
const browser=await connectChrome(sdk);state('running');console.log(JSON.stringify({event:'started',scope:jobs.length,concurrency}));
try{
 async function worker(){
  while(!stop && index<jobs.length){
   while(Date.now()<cooldownUntil && !stop)await new Promise(resolve=>setTimeout(resolve,1000));
   if(stop)break;
   const job=jobs[index++];const docHash=crypto.createHash('sha256').update(job.document_id).digest('hex').slice(0,16);
   const urlHash=crypto.createHash('sha256').update(job.url).digest('hex').slice(0,16);
   const name=decodeURIComponent(new URL(job.url).pathname.split('/').pop()||'asset').replace(/[^\w.\-]/g,'_').slice(0,150);
   const destination=path.join(base,'articles',docHash,'browser-assets',urlHash+'-'+name);
   let result={...job,...await download(browser,job.url,destination,{timeout:60000}),original_name:name,imported:false};
   if(result.ok){try{result.registration=await importSerial(result);result.imported=true;imported++;consecutiveFailures=0;}catch(e){result.error='validation/import: '+e.message;failed++;consecutiveFailures=0;}}
   else {failed++;if(/HTTP (404|410|429)|size limit/.test(result.error||''))consecutiveFailures=0;else consecutiveFailures++;}
   if(/HTTP 429/.test(result.error||'')){cooldownUntil=Date.now()+60000;if(!job._retried)jobs.push({...job,_retried:true});}
   processed++;fs.appendFileSync(journal,JSON.stringify(result)+'\n');state('running');console.log(JSON.stringify({id:job.document_id,kind:job.kind,imported:result.imported,bytes:result.bytes,error:result.error}));
   if([401,403].includes(result.httpStatus)){stop=true;console.log('Stopped on explicit access denial; no automatic retry.');}
   // Stop a sustained failed session rather than hammering a verification wall.
   if(consecutiveFailures>=8){stop=true;console.log('Stopped after repeated failures; session needs inspection.');}
  }
 }
 await Promise.all(Array.from({length:concurrency},worker));await importTail;
 state(stop?'stopped_requires_inspection':'finished');
}finally{await browser.disconnect();}
