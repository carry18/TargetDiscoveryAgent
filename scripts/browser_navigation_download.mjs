// Save the actual document response from a normal authorized browser navigation.
// Initial HTML checks are allowed to run normally. No cookies are read/exported,
// and no CAPTCHA controls or verification scripts are invoked by this downloader.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';

export async function connectChrome(sdkRoot){
 const {loadBrowser}=await import(pathToFileURL(path.join(sdkRoot,'out/Default/gen/src/third_party/index.js')).href);
 const {puppeteer}=await loadBrowser();return puppeteer.connect({channel:'chrome',defaultViewport:null});
}
export async function download(browser,url,destination,{timeout=90000,maxBytes=150000000}={}){
 const marker='about:blank#target-library-'+crypto.randomUUID();
 const browserSession=await browser.target().createCDPSession();
 let page,client,timer,claimed=false,fd,handle,part=destination+'.part',lastStatus;
 const start=Date.now();fs.mkdirSync(path.dirname(destination),{recursive:true});
 try{
  await browserSession.send('Target.createTarget',{url:marker,background:true});
  const target=await browser.waitForTarget(t=>t.url()===marker,{timeout:15000});page=await target.page();
  client=await page.createCDPSession();const tree=await client.send('Page.getFrameTree');const frameId=tree.frameTree.frame.id;
  let resolveDone,rejectDone;
  const done=new Promise((resolve,reject)=>{resolveDone=resolve;rejectDone=reject;});
  timer=setTimeout(()=>rejectDone(new Error('No downloadable document response before timeout')),timeout);
  const proceed=async id=>{try{await client.send('Fetch.continueResponse',{requestId:id});}catch{try{await client.send('Fetch.continueRequest',{requestId:id});}catch{}}};
  client.on('Fetch.requestPaused',async event=>{
   if(claimed || event.frameId!==frameId){await proceed(event.requestId);return;}
   const headers=event.responseHeaders||[];
   const ct=headers.find(h=>h.name.toLowerCase()==='content-type')?.value||'';
   const disposition=headers.find(h=>h.name.toLowerCase()==='content-disposition')?.value||'';
   const status=event.responseStatusCode||0;
   lastStatus=status;
   if([401,403,404,410,429].includes(status)){await proceed(event.requestId);rejectDone(new Error('HTTP '+status));return;}
   const binary=/pdf|octet-stream|zip|officedocument|msword|ms-excel|ms-powerpoint|image\/|csv|tab-separated|gzip/i.test(ct)||/attachment/i.test(disposition);
   if(status<200 || status>=300 || !binary || /text\/html|xhtml/i.test(ct)){await proceed(event.requestId);return;}
   claimed=true;
   try{
    ({stream:handle}=await client.send('Fetch.takeResponseBodyAsStream',{requestId:event.requestId}));
    fd=fs.openSync(part,'w');const hash=crypto.createHash('sha256');let size=0,head=Buffer.alloc(0);
    while(true){
     const chunk=await client.send('IO.read',{handle,size:1048576});
     const data=Buffer.from(chunk.data||'',chunk.base64Encoded?'base64':'utf8');
     if(head.length<64)head=Buffer.concat([head,data.subarray(0,64-head.length)]);
     size+=data.length;if(size>maxBytes)throw new Error('Document exceeds configured size limit');
     fs.writeSync(fd,data);hash.update(data);if(chunk.eof)break;
    }
    fs.closeSync(fd);fd=undefined;await client.send('IO.close',{handle});handle=undefined;
    if(!size)throw new Error('Empty document stream');
    if(/pdf/i.test(ct) && !head.subarray(0,5).equals(Buffer.from('%PDF-')))throw new Error('Response is not a PDF');
    if(/^\s*<(?:!doctype html|html)/i.test(head.toString('utf8')))throw new Error('Response is an HTML page');
    fs.renameSync(part,destination);
    try{await client.send('Fetch.failRequest',{requestId:event.requestId,errorReason:'Aborted'});}catch{}
    resolveDone({ok:true,url,eventUrl:event.request.url,path:destination,bytes:size,sha256:hash.digest('hex'),contentType:ct,contentDisposition:disposition,seconds:(Date.now()-start)/1000});
   }catch(e){try{await client.send('Fetch.failRequest',{requestId:event.requestId,errorReason:'Aborted'});}catch{}rejectDone(e);}
  });
  await client.send('Fetch.enable',{patterns:[{urlPattern:'*',resourceType:'Document',requestStage:'Response'}]});
  // A captured response intentionally aborts the duplicate UI navigation after saving.
  const navigation=page.goto(url,{waitUntil:'domcontentloaded',timeout:45000}).catch(()=>{});
  const result=await done;await Promise.race([navigation,Promise.resolve()]);return result;
 }catch(e){
  // Public visible page diagnostics only; never inspect browser credentials/storage.
  const diagnostic=page?await page.evaluate(()=>({finalUrl:location.href,title:document.title,pageExcerpt:document.body?.innerText?.slice(0,600)})).catch(()=>({})):{};
  return {ok:false,url,error:String(e.message),httpStatus:lastStatus,...diagnostic,seconds:(Date.now()-start)/1000};
 }
 finally{
  clearTimeout(timer);if(fd!==undefined)try{fs.closeSync(fd);}catch{}
  if(handle && client)try{await client.send('IO.close',{handle});}catch{}
  if(fs.existsSync(part))fs.unlinkSync(part);
  if(page)try{await page.close();}catch{}
  try{await browserSession.detach();}catch{}
 }
}
if(process.argv[1] && path.resolve(process.argv[1])===path.resolve(new URL(import.meta.url).pathname)){
 const args={};for(let i=2;i<process.argv.length;i+=2)args[process.argv[i].replace(/^--/,'')]=process.argv[i+1];
 const browser=await connectChrome(args['sdk-root']);
 try{const result=await download(browser,args.url,path.resolve(args.out));console.log(JSON.stringify(result));if(!result.ok)process.exitCode=2;}
 finally{await browser.disconnect();}
}
