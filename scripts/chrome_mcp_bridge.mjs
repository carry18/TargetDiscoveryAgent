// Local adapter for the nature-downloader CLI and Chrome's authorized current session.
// Uses the official Chrome DevTools MCP client; never reads cookies/profile files.
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const root=path.resolve(import.meta.dirname,'..');
const log=fs.openSync(path.join(root,'data/fulltext/chrome_mcp.stderr.log'),'a');
const child=spawn('npx',['--yes','chrome-devtools-mcp@1.14.0','--autoConnect','--no-usage-statistics','--no-performance-crux','--no-source-maps'],{stdio:['pipe','pipe',log]});
let next=1;const pending=new Map();
createInterface({input:child.stdout}).on('line',line=>{
 let m;try{m=JSON.parse(line);}catch{return;}
 if(m.method==='roots/list'){child.stdin.write(JSON.stringify({jsonrpc:'2.0',id:m.id,result:{roots:[{uri:pathToFileURL(root+'/').href,name:'TargetDiscoveryAgent'}]}})+'\n');return;}
 if(m.id && pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(new Error(JSON.stringify(m.error))):p.resolve(m.result);}
});
child.on('exit',code=>{console.error('Chrome MCP exited',code);process.exitCode=1;for(const p of pending.values())p.reject(new Error('MCP exited'));});
function rpc(method,params={},timeout=120000){return new Promise((resolve,reject)=>{const id=next++;const timer=setTimeout(()=>{pending.delete(id);reject(new Error('MCP timeout: '+method));},timeout);pending.set(id,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:'2.0',id,method,params})+'\n');});}
await rpc('initialize',{protocolVersion:'2024-11-05',capabilities:{roots:{listChanged:false}},clientInfo:{name:'TargetLibraryDownloader',version:'1.0'}});
child.stdin.write(JSON.stringify({jsonrpc:'2.0',method:'notifications/initialized'})+'\n');
const listed=await rpc('tools/list');
fs.writeFileSync(path.join(root,'data/fulltext/chrome_mcp_tools.json'),JSON.stringify(listed,null,2));
console.log('Official client ready:',listed.tools.map(t=>t.name).join(', '));
async function tool(name,args={}){const r=await rpc('tools/call',{name,arguments:args});if(r.isError)throw new Error(r.content?.map(c=>c.text||'').join('\n'));return r;}
// Local-only compatibility routes for the installed download CLI. Adapter routes are configured
// from the official tool schemas, without granting any browser permissions.
function unpack(r){
 if(r.structuredContent!==undefined)return r.structuredContent;
 const text=(r.content||[]).map(c=>c.text||'').join('\n');
 const block=text.match(/```json\s*([\s\S]*?)```/);
 if(block)return JSON.parse(block[1]);
 return text;
}
function pagesFrom(r){
 const text=(r.content||[]).map(c=>c.text||'').join('\n');
 return text.split('\n').flatMap(line=>{
  const m=line.match(/^(\d+): (.*?) \((.*)\)( \[selected\])?$/);
  return m?[{targetId:m[1],title:m[2],url:m[3],selected:!!m[4]}]:[];
 });
}
async function pages(){return pagesFrom(await tool('list_pages'));}
async function evaluate(target,expression){return unpack(await tool('evaluate_script',{pageId:Number(target),function:'() => ('+expression+')',waitForStableDom:false,dialogAction:'dismiss'}));}
const owned=new Set();
const server=http.createServer(async(req,res)=>{
 try{
  // CLI clients have no Origin/Fetch metadata. Reject browser-origin requests
  // and DNS rebinding to prevent a visited site from controlling this adapter.
  if(req.headers.origin || req.headers['sec-fetch-site'] || !['127.0.0.1:3456','localhost:3456'].includes(req.headers.host)){
   res.writeHead(403);res.end('Local CLI clients only');return;
  }
  const url=new URL(req.url,'http://127.0.0.1:3456');let body='';for await(const c of req){body+=c;if(body.length>2000000)throw new Error('request too large');}
  const target=url.searchParams.get('target');let value;
  if(url.pathname==='/tools')value=listed;
  else if(url.pathname==='/mcp'){
   const call=JSON.parse(body);
   if(!['list_pages','evaluate_script','new_page','navigate_page','select_page','close_page','get_network_request','list_network_requests','take_snapshot','click','press_key'].includes(call.name))throw new Error('Tool is outside the download adapter scope');
   if(call.arguments?.requestFilePath)throw new Error('Request-body export is outside download scope');
   value=await tool(call.name,call.arguments);
   if(call.name==='get_network_request')for(const item of value.content||[])if(item.type==='text')item.text=item.text.split('\n').filter(line=>!/^\s*[-*]?\s*(?:cookie|set-cookie|authorization):/i.test(line)).join('\n');
  }
  else if(url.pathname==='/targets')value=await pages();
  else if(url.pathname==='/info')value={targetId:target,...await evaluate(target,'({url:location.href,title:document.title,ready:document.readyState})')};
  else if(url.pathname==='/eval')value={value:await evaluate(target,body)};
  else if(url.pathname==='/new'){
   const parsed=new URL(body);if(!['https:','http:','about:'].includes(parsed.protocol))throw new Error('Unsupported navigation scheme');
   const before=new Set((await pages()).map(p=>p.targetId));
   try{await tool('new_page',{url:body,background:true,timeout:30000});}catch(e){console.error('New page navigation:',e.message.slice(0,160));}
   const created=(await pages()).find(p=>!before.has(p.targetId));
   if(!created)throw new Error('Browser did not create the requested page');
   owned.add(created.targetId);value=created;
  }
  else if(url.pathname==='/navigate'){
   await tool('navigate_page',{pageId:Number(target),type:'url',url:body,timeout:30000});value={targetId:target};
  }
  else if(url.pathname==='/close'){
   if(!owned.has(target))throw new Error('Refusing to close a pre-existing browser tab');
   value=await tool('close_page',{pageId:Number(target)});owned.delete(target);
  }
  else {res.writeHead(404);res.end('unknown adapter route');return;}
  res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify(value));
 }catch(e){res.writeHead(500,{'Content-Type':'application/json'});res.end(JSON.stringify({error:String(e.message)}));}
});
server.listen(3456,'127.0.0.1',()=>console.log('Local adapter listening on 127.0.0.1:3456'));
process.on('SIGTERM',()=>{child.kill();server.close();process.exit();});
