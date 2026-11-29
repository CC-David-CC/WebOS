import puppeteer from 'puppeteer-core';
import assert from 'node:assert/strict';
import {randomBytes,createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {mkdir,writeFile} from 'node:fs/promises';
const origin=process.env.ORIGIN, out=process.env.OUT, standalone=process.env.STANDALONE;
if (!origin || !out || !standalone) throw Error('Set ORIGIN, OUT and STANDALONE');
const profile = await (await fetch(origin+'/viewer-profile.json')).json();
assert(profile.apps.includes('geolibre'),'GeoLibre is missing from the selected viewer');
await mkdir(out,{recursive:true});
const b=await puppeteer.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']});
const account={name:'geo'+randomBytes(5).toString('hex'),pw:randomBytes(14).toString('hex')};
const seed='Park.geojson', copy='Park.geolibre';
const dataset={type:'FeatureCollection',features:[{type:'Feature',properties:{site:'park-07'},geometry:{type:'Polygon',coordinates:[[[-101,40],[-99,40],[-99,42],[-101,42],[-101,40]]]}}]};
const source=JSON.stringify(dataset), hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const report={browser:await b.version(),input:dataset,sha256:hash(source)};
let p,ctx,filesId;
const scope=id=>'.window[data-window="'+id+'"] ';
async function button(text,parent=''){
  const handle=await p.waitForFunction((s,t)=>[...document.querySelectorAll(s+'button')].find(n=>
    !n.disabled && n.getClientRects().length && (n.querySelector('.row-text')||n).textContent.trim()===t),{},parent,text);
  if(p.viewport().hasTouch) await handle.asElement().tap(); else await handle.asElement().evaluate(n=>n.click());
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
    if(op==='import')args.blob=new Blob([args.content],{type:'application/json'});
    return document.querySelector('.window[data-window="'+id+'"]').appView.execute(op,args);
  },{op,args,id:filesId});
}
async function focus(id){await p.evaluate(id=>{for(const d of desktopLab.surfaces.values()){
  const w=d.windows.find(w=>String(w.id)===id);if(w)d.activateWindow(w);
}},id);}
async function open(name){
  await focus(filesId);await file('list',{path:''});
  const sel=scope(filesId)+'[data-chonky-context-file-id="'+name+'"]';await p.waitForSelector(sel);
  if(p.viewport().hasTouch) {
    await p.tap(sel);
    if (!await p.$('.binary-studio')) await button('Open',scope(filesId)+'.webos-files ');
  } else await p.click(sel,{count:2});
  return await model(name);
}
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

async function expandLayers(frame){
  await frame.evaluate(()=>document.querySelector('[aria-label="Expand Layers"]')?.click());
}
async function rename(frame,name){
  const selector='button[data-layer-select]';
  await frame.waitForSelector(selector);
  await frame.$eval(selector,n=>{n.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));});
  const input=await frame.waitForSelector('input[aria-label^="Rename"]');
  await input.click({count:3}); await input.type(name); await input.press('Enter');
  await frame.waitForFunction((sel,value)=>document.querySelector(sel)?.textContent===value,{},selector,name);
}
async function view(frame){
  const canvas=await frame.waitForSelector('canvas.maplibregl-canvas',{visible:true});
  assert(await canvas.evaluate(c=>!!c.getContext('webgl2')));
  return canvas.boundingBox();
}
async function snap(frame){
  return frame.evaluate(async()=>JSON.parse(new TextDecoder().decode((await wasmBindings.project_snapshot()).bytes)));
}
async function capture(label){await p.screenshot({path:out+'/'+label+'.png'});}
try{
  await page();await login(true);await files();await file('import',{name:seed,content:source});
  await menu('CAD','GeoLibre');let m=await model();await view(m.frame);
  const maximize=await p.$(scope(m.id)+'[aria-label="Maximize"]');if(maximize)await maximize.evaluate(n=>n.click());
  await button('Import',scope(m.id)+'.binary-studio-tools ');
  await (await p.waitForSelector('[data-picker-path="/'+seed+'"]')).evaluate(n=>n.click());
  await p.waitForFunction(()=>document.querySelector('.binary-studio-status').textContent==='Imported Park.geojson');
  await expandLayers(m.frame);
  await m.frame.waitForSelector('button[data-layer-select]');await rename(m.frame,'Protected park');
  const initial=(await snap(m.frame)).mapView;
  const rect=await view(m.frame);
  await p.mouse.move(rect.x+rect.width*.55,rect.y+rect.height*.53);
  await p.mouse.down();await p.mouse.move(rect.x+rect.width*.55+42,rect.y+rect.height*.53+28,{steps:10});await p.mouse.up();
  await m.frame.waitForFunction(async old=>{
    const current=JSON.parse(new TextDecoder().decode((await wasmBindings.project_snapshot()).bytes)).mapView;
    return Math.abs(current.center[0]-old.center[0])>.0001;
  },{},initial);
  await saveAs(m.id,copy);await saved(m.id,copy);
  const first=await bytes(copy);const doc=JSON.parse(first);
  assert.equal(doc.layers[0].name,'Protected park');assert(first.includes('park-07'));
  assert.equal(doc.basemapStyleUrl,'');assert.notDeepEqual(initial.center,doc.mapView.center);
  report.first={sha256:hash(first),version:doc.version,view:doc.mapView};
  await writeFile(out+'/first.geolibre',first);await (await m.frame.$('canvas.maplibregl-canvas')).screenshot({path:out+'/map.png'});await capture('desktop');await close(m.id);await closed(m.id);
  await ctx.close();await page();await login();await files();m=await open(copy);await expandLayers(m.frame);
  await m.frame.waitForFunction(()=>document.querySelector('[data-layer-select]')?.textContent==='Protected park');
  const restored=await snap(m.frame);
  assert.deepEqual(restored.layers[0],doc.layers[0]);
  for(const key of ['zoom','bearing','pitch'])assert(Math.abs(restored.mapView[key]-doc.mapView[key])<1e-5,key);
  assert(restored.mapView.center.every((n,i)=>Math.abs(n-doc.mapView.center[i])<1e-5));
  await rename(m.frame,'Park revision two');
  const existing='Existing.geolibre';await file('import',{name:existing,content:'occupied'});
  await saveAs(m.id,existing);await p.waitForFunction(id=>/changed|exists|conflict/i.test(document.querySelector('.window[data-window="'+id+'"] .binary-studio-status').textContent),{},m.id);
  assert.deepEqual(await state(m.id),{path:copy,dirty:true});
  assert.equal((await bytes(existing)).toString(),'occupied');assert.deepEqual(await bytes(copy),first);
  await button('Save',scope(m.id)+'.binary-studio-tools ');await saved(m.id,copy);
  const second=await bytes(copy);assert.equal(JSON.parse(second).layers[0].name,'Park revision two');
  assert.equal((await bytes(seed)).toString(),source);await writeFile(out+'/second.geolibre',second);
  report.second={sha256:hash(second),failedSavePreserved:true,originalUnchanged:true};
  await close(m.id);await closed(m.id);await ctx.close();await page(true);await login();await files();m=await open(copy);
  const touch=await view(m.frame);assert(touch.width>140&&touch.height>100);
  await p.touchscreen.tap(touch.x+touch.width*.5,touch.y+touch.height*.5);
  report.touch={canvas:touch,maxTouchPoints:await p.evaluate(()=>navigator.maxTouchPoints)};
  await capture('touch');await ctx.close();
  ctx=await b.createBrowserContext();p=await ctx.newPage();
  await p.goto(standalone+'/#geolibreProject='+gzipSync(second).toString('base64url'));
  await view(p);await expandLayers(p);await p.waitForFunction(()=>document.querySelector('[data-layer-select]')?.textContent==='Park revision two');
  assert.equal(await p.evaluate(()=>!!window.wasmBindings),false);
  await capture('standalone');report.standalone=true;await writeFile(out+'/receipt.json',JSON.stringify(report,null,2));
} catch(error){if(p&&!p.isClosed()){await capture('failure'); console.log((await p.evaluate(()=>document.body.innerText)).slice(-1800)); for(const f of p.frames().slice(1))console.log((await f.evaluate(()=>document.body.innerText)).slice(0,700));}throw error;}
finally{await b.close();}
