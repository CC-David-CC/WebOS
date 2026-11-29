import puppeteer from 'puppeteer-core';
import assert from 'node:assert/strict';
import {randomBytes,createHash} from 'node:crypto';
import {mkdir,writeFile} from 'node:fs/promises';
const origin=process.env.ORIGIN, out=process.env.OUT, standalone=process.env.STANDALONE;
if (!origin || !out || !standalone) throw Error('Set ORIGIN, OUT and STANDALONE');
const profile=await (await fetch(origin+'/viewer-profile.json')).json();
assert(profile.apps.includes('kritzel'),'Kritzel is missing from the selected viewer');
await mkdir(out,{recursive:true});
const b=await puppeteer.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--disable-dev-shm-usage']});
const account={name:'ink'+randomBytes(5).toString('hex'),pw:randomBytes(14).toString('hex')};
const seed='Source.png',copy='Marked.png',touchCopy='Touch.png';
const width=144,height=96,hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const report={browser:await b.version(),size:[width,height]};
let p,ctx,filesId;
const scope=id=>'.window[data-window="'+id+'"] ';
async function button(text,parent=''){
  const handle=await p.waitForFunction((s,t)=>[...document.querySelectorAll(s+'button')].find(n=>
    !n.disabled && n.getClientRects().length && (n.querySelector('.row-text')||n).textContent.trim()===t),{},parent,text);
  if(p.viewport().hasTouch) await handle.asElement().tap();
  else await handle.asElement().evaluate(n=>n.click());
}
async function page(narrow=false){
  ctx=await b.createBrowserContext();p=await ctx.newPage();p.on('pageerror',e=>console.log('PAGE',e.message));
  await p.setRequestInterception(true);
  p.on('request',r=>/^https?:/.test(r.url()) && new URL(r.url()).origin!==origin ? r.abort() : r.continue());
  await p.setViewport(narrow?{width:390,height:844,deviceScaleFactor:2,isMobile:true,hasTouch:true}:{width:1440,height:1000});
  await p.evaluateOnNewDocument(()=>localStorage.setItem('webos:guest-weather-maps-dismissed','1'));
  await p.goto(origin);await p.waitForFunction(()=>!!window.desktopLab?.session);
  console.log('session',await p.evaluate(()=>desktopLab.session.kind));filesId=null;
}
async function login(reg=false,who=account){
  await p.click('button.account');await p.click('[data-account-action="'+(reg?'register':'signin')+'"]');
  const form='.account-popup .account-form ';
  await p.type(form+'input[name=username]',who.name);await p.type(form+'input[name=password]',who.pw);
  if(reg)await p.type(form+'input[name=confirmation]',who.pw);
  await p.click(form+'button[type=submit]');await p.waitForFunction(()=>window.desktopLab?.session?.kind==='registered'&&!document.querySelector('.account-popup'));
}
async function menu(group,name){
  await p.click('.app-menu-button');await button(group,'.menu-pane ');await button(name,'.menu-pane ');
}
async function files(){
  if(!await p.$('.webos-files'))await menu('System Tools','Files');
  await p.waitForSelector('.webos-files');
  filesId=await p.$eval('.webos-files',n=>n.closest('.window').dataset.window);
  await p.waitForFunction(()=>/Showing account files|Temporary files in this tab/.test(document.querySelector('.webos-files-status')?.textContent));
  await file('list',{path:''});
}
async function file(op,args={}){
  return p.evaluate(async({op,args,id})=>{
    if(op==='import')args.blob=new Blob([Uint8Array.from(atob(args.content),c=>c.charCodeAt(0))],{type:'image/png'});
    return document.querySelector('.window[data-window="'+id+'"]').appView.execute(op,args);
  },{op,args,id:filesId});
}
async function focus(id){await p.evaluate(id=>{for(const d of desktopLab.surfaces.values()){
  const w=d.windows.find(w=>String(w.id)===id);if(w)d.activateWindow(w);
}},id);}
async function model(name=null){
  const h=await p.waitForFunction(n=>[...document.querySelectorAll('.binary-studio')].find(s=>{
    const content=s.querySelector('iframe')?.contentWindow;
    return content?.wasmBindings?.workspace_ready() && (!n || s.closest('.window').appView.inspect().path===n) &&
      !s.querySelector('.binary-studio-tools button')?.disabled;
  }),{timeout:60000},name);
  const id=await h.evaluate(s=>s.closest('.window').dataset.window);
  const frame=await (await p.$(scope(id)+'iframe')).contentFrame();
  return {id,frame};
}
async function close(id){
  await focus(id);await p.$eval(scope(id)+'[aria-label="Close"]',b=>b.click());
}
async function closed(id){await p.waitForSelector(scope(id).trim(),{hidden:true});}
async function saveAs(id,name){
  await focus(id);await button('Save as',scope(id)+'.binary-studio-tools ');
  await button('Use this folder','.codi-file-picker ');
  await p.waitForSelector('.codi-confirm-dialog input');
  await p.$eval('.codi-confirm-dialog input',(n,x)=>{n.value=x;},name);
  await button('Save','.codi-confirm-dialog ');
}
async function saved(id,path){
  await p.waitForFunction(({id,path})=>{
    const win=document.querySelector('.window[data-window="'+id+'"]');
    return win?.appView?.inspect().path===path && !win.appView.inspect().dirty &&
      win.querySelector('.binary-studio-status').textContent==='Saved '+path;
  },{},{id,path});
}
async function bytes(name){
  await file('list',{path:''});const info=await file('snapshot',{path:name});
  const result=await file('download',{path:name,expectedRevision:info.sha256});
  const buf=Buffer.from(Object.values(result.data));assert.equal(hash(buf),info.sha256);return buf;
}
async function state(id){return await p.$eval(scope(id).trim(),w=>w.appView.inspect());}


async function screen(frame){
  await frame.waitForSelector('#screen');
  return frame.$('#screen');
}
async function fixture(){
  return p.evaluate(({width,height})=>{
    const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
    const c=canvas.getContext('2d');c.fillStyle='rgb(31,173,107)';c.fillRect(0,0,width,height);
    c.fillStyle='#ffe002';c.fillRect(0,0,6,6);
    return canvas.toDataURL('image/png').split(',')[1];
  },{width,height});
}
async function decoded(base64){
  return p.evaluate(async b64=>{
    const blob=new Blob([Uint8Array.from(atob(b64),c=>c.charCodeAt(0))],{type:'image/png'});
    const image=await createImageBitmap(blob);
    const c=document.createElement('canvas');c.width=image.width;c.height=image.height;
    const ctx=c.getContext('2d');ctx.drawImage(image,0,0);image.close();
    return {width:c.width,height:c.height,rgba:Array.from(ctx.getImageData(0,0,c.width,c.height).data)};
  },base64);
}
// Find the synthetic source color in the actual JFLib framebuffer. This locates
// the displayed image independently of window chrome, scaling and phone DPI.
async function imageBounds(frame){
  const h=await frame.waitForFunction(()=>{
    const c=document.querySelector('#screen'), d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
    let x0=c.width,y0=c.height,x1=-1,y1=-1;
    for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){
      const i=4*(y*c.width+x);if(d[i]===31&&d[i+1]===173&&d[i+2]===107){
        x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);
      }
    }
    return x1-x0>15&&y1-y0>10&&{x0,y0,x1,y1,w:c.width,h:c.height};
  },{timeout:45000,polling:350});
  return h.jsonValue();
}
async function draw(frame,touch=false){
  const r=await imageBounds(frame),box=await (await screen(frame)).boundingBox();
  const point=(x,y)=>({x:box.x+(r.x0+x*(r.x1-r.x0))*box.width/r.w,y:box.y+(r.y0+y*(r.y1-r.y0))*box.height/r.h});
  const from=point(.32,.5),to=point(.68,.5);
  if(touch){
    const c=await p.createCDPSession();
    await c.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[from]});
    for(let i=1;i<=8;i++)await c.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:from.x+(to.x-from.x)*i/8,y:from.y}]});
    await c.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await c.detach();
  }else{
    await p.mouse.move(from.x,from.y);await p.mouse.down();await p.mouse.move(to.x,to.y,{steps:12});await p.mouse.up();
  }
  return {from,to,canvas:box};
}
async function checkPixels(source,output){
  const image=await decoded(output.toString('base64'));
  assert.equal(image.width,width);assert.equal(image.height,height);
  let changed=0,mid=0;
  for(let i=0;i<width*height;i++){
    if(image.rgba.slice(4*i,4*i+4).some((v,k)=>v!==source.rgba[4*i+k])){
      changed++;const x=i%width,y=Math.floor(i/width);
      assert(x>width*.15&&x<width*.85&&y>height*.25&&y<height*.75,'Changed pixel outside the stroke region');
      if(Math.abs(x-width*.5)<5&&Math.abs(y-height*.5)<5)mid++;
    }
  }
  assert(mid>=4 && changed>15,'Brush missed the expected center pixels');
  assert.deepEqual(image.rgba.slice(0,4),[255,224,2,255]);return {changed,centerPixels:mid};
}
async function openWith(path){
  await file('list',{path:''});const info=await file('snapshot',{path});
  await file('open',{path,openWith:'kritzel',expectedRevision:info.sha256});return model(path);
}
async function capture(name){await p.screenshot({path:out+'/'+name+'.png'});}
try{
  await page();await login(true);await files();const initial=await fixture();
  const source=await decoded(initial);await writeFile(out+'/source.png',Buffer.from(initial,'base64'));
  await file('import',{name:seed,content:initial});
  await menu('Graphics','Kritzel');let m=await model();await button('Open',scope(m.id)+'.binary-studio-tools ');
  await (await p.waitForSelector('[data-picker-path="/'+seed+'"]')).evaluate(n=>n.click());
  await imageBounds(m.frame);report.stroke=await draw(m.frame);
  await m.frame.waitForFunction(()=>wasmBindings.project_dirty());
  await button('Save as',scope(m.id)+'.binary-studio-tools ');await button('Cancel','.codi-file-picker ');
  assert.deepEqual(await state(m.id),{path:seed,dirty:true});
  await saveAs(m.id,copy);await saved(m.id,copy);
  const marked=await bytes(copy);report.desktop=await checkPixels(source,marked);
  assert.equal(hash(await bytes(seed)),hash(Buffer.from(initial,'base64')));
  await writeFile(out+'/marked.png',marked);report.originalSHA256=hash(Buffer.from(initial,'base64'));report.markedSHA256=hash(marked);
  await capture('desktop');await close(m.id);await closed(m.id);await ctx.close();
  await page();await login();await files();m=await openWith(copy);await imageBounds(m.frame);
  const flattened=Buffer.from(await m.frame.evaluate(async()=>Array.from((await wasmBindings.project_snapshot()).bytes)));
  assert.deepEqual((await decoded(flattened.toString('base64'))).rgba,(await decoded(marked.toString('base64'))).rgba);
  assert.equal(hash(await bytes(seed)),report.originalSHA256);report.freshSignIn=true;
  await capture('reopened');await close(m.id);await closed(m.id);await ctx.close();
  await page(true);await login();await files();m=await openWith(seed);report.touchStroke=await draw(m.frame,true);
  await m.frame.waitForFunction(()=>wasmBindings.project_dirty());
  await capture('touch-stroke');
  // Chromium suppresses a tap immediately following a drag across iframe boundaries.
  await new Promise(resolve=>setTimeout(resolve,650));
  await saveAs(m.id,touchCopy);await saved(m.id,touchCopy);
  const touch=await bytes(touchCopy);report.touch=await checkPixels(source,touch);await writeFile(out+'/touch-output.png',touch);await capture('touch');
  await ctx.close();ctx=await b.createBrowserContext();p=await ctx.newPage();await p.setViewport({width:1200,height:800});
  await p.goto(standalone+'/?agent=1&gpu=0');await p.waitForFunction(()=>document.body.dataset.compute==='scalar' && !!window.jfguiAgent);
  assert.equal(await p.evaluate(()=>!!window.wasmBindings),false);
  const inspect=()=>p.evaluate(async()=> (await jfguiAgent.request({jsonrpc:'2.0',id:1,method:'state/inspect',params:{domain:'image'}})).result);
  const before=await inspect();const screenBox=await (await screen(p)).boundingBox();
  const x=screenBox.x+screenBox.width*.5,y=screenBox.y+screenBox.height*.55;
  await p.mouse.move(x,y);await p.mouse.down();await p.mouse.move(x+60,y+12,{steps:12});await p.mouse.up();
  await p.waitForFunction(async revision=>(await jfguiAgent.request({jsonrpc:'2.0',id:2,method:'state/inspect',params:{domain:'image'}})).result.revision!==revision,{},before.revision);
  report.standaloneRevisions=[before.revision,(await inspect()).revision];
  await capture('standalone');report.standalone=true;report.cancelPreserved=true;
  await writeFile(out+'/receipt.json',JSON.stringify(report,null,2)+'\n');
}catch(error){if(p&&!p.isClosed()){await capture('failure');console.log((await p.evaluate(()=>document.body.innerText)).slice(-1000));}throw error;}
finally{await b.close();}
