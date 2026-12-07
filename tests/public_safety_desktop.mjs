// Run against an isolated upgraded WebOS desktop. All identities are fixture accounts.
import {registryDesk,registerVan,consultVan,registryCommand,checkPriorLookup} from './vehicle_registry.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const {browser,open,launch,button}=await import(pathToFileURL(process.env.WEBOS_BROWSER_HELPERS));
const accounts=JSON.parse(fs.readFileSync(process.env.PUBLIC_SAFETY_QA_ACCOUNTS));
const b=await browser();
const root='.window.focused .police-workspace ';
const resume=process.env.PUBLIC_SAFETY_REOPEN ? JSON.parse(fs.readFileSync(process.env.PUBLIC_SAFETY_REOPEN)) : null;
const tag=resume?.tag??Date.now().toString();
const agency='Qualification '+tag;
async function session(role,app){
  const ctx=await b.createBrowserContext(), page=await ctx.newPage();
  await open(page);
  if (!role) { await launch(page,'Public Safety',app);return page; }
  const user=accounts[role];
  await page.click('button.account');
  await page.click('[data-account-action=signin]');
  await page.type('[aria-label="Username"]',user.username);
  await page.type('[aria-label="Password"]',user.password);
  await button(page,'Sign in','.account-form ');
  await page.waitForFunction(()=>document.querySelector('button.account')?.ariaLabel?.startsWith('Session: qa'));
  await launch(page,'Public Safety',app);
  return page;
}
async function duty(page){
  await page.waitForFunction(()=>document.querySelector('[data-op=named-desk]')||document.querySelector('[data-op=start-shift]')||document.querySelector('[data-op=end-shift]'));
  const choice=await page.$$('[data-op=named-desk]');
  for(const btn of choice) if((await btn.evaluate(el=>el.textContent)).startsWith(agency+' ·')){await btn.click();break;}
  await page.waitForFunction(()=>document.querySelector('[data-op=start-shift]')||document.querySelector('[data-op=end-shift]'));
  if(await page.$('[data-op=start-shift]'))await page.click('[data-op=start-shift]');
  await page.waitForSelector('[data-op=end-shift]');
}
async function idle(page) {
  await page.waitForFunction(selector => {
    const workspace = document.querySelector(selector);
    return workspace && workspace.getAttribute('aria-busy') !== 'true';
  }, {}, root.trim());
}
async function refresh(page) {
  await page.click(root+'[data-op=refresh]');
  await idle(page);
}
async function submit(page,action,data={}){
  await idle(page);
  const selector=root+'form[data-action="'+action+'"]';
  await page.waitForSelector(selector,{timeout:12000});
  await page.$eval(selector,(f,fields)=>{
    const status=f.closest('.police-workspace').querySelector('output');
    status.textContent='';
    for(const [k,v] of Object.entries(fields))f.elements[k].value=v;
    f.requestSubmit();
  },data);
  await page.waitForFunction(()=>{const msg=document.querySelector('.window.focused .police-workspace output')?.textContent;return msg && msg!=='Saving…';},{timeout:15000});
  await idle(page);
  const msg=await page.$eval(root+'output',el=>el.textContent);
  assert.match(msg,/saved|confirmed|acknowledged|updated/i,action+' '+msg);
}
async function reopenReceipt(info) {
  const page=await session(null,'Public Safety Portal');
  const dest=info.exercise+'|resident';
  await page.waitForSelector('select[name=destination] option[value="'+dest+'"]');
  await page.select('select[name=destination]',dest);
  await page.$eval('form[data-action=lookup]',(f,data)=>{
    f.elements.intake.value=data.intake;f.elements.receipt_code.value=data.receipt;f.requestSubmit();
  },info);
  await page.waitForFunction(()=>document.querySelector('[data-role=public-release]')?.textContent.includes('Registration reviewed and incident resolved.'));
}
async function reopenStore(info) {
  const registry=await registryDesk(session,'officer',agency);
  await checkPriorLookup(registry);
  const records=await session('supervisor','Police Records');await duty(records);
  const summary=await records.$eval(root+'article',e=>e.innerText);
  for(const detail of ['Vehicle Registry lookups','VAN-101','2FTHF25H8RCA12345',info.business,'Corrected original plate transcription']) {
    assert(summary.includes(detail),'Missing case lookup evidence: '+detail);
  }
  await reopenReceipt(info);
  console.log('PASS fresh sessions reopened the reviewed resident outcome, original registry lookup, and linked Records history.');
}
try{
  if (resume) {await reopenStore(resume);} else {
  const admin=await session('admin','Police Dispatch');
  await admin.waitForSelector('summary::-p-text(Provision an agency)');
  await admin.click('summary::-p-text(Provision an agency)');
  await admin.$eval('details form:has([data-add])',(form,{agency,accounts,registry})=>{
    form.querySelector('[name=name]').value=agency;
    form.querySelector('[name=profile]').value='General service area';
    form.querySelector('[name=mode]').value='training';
    const staff=['dispatcher','relief','officer','partner','supervisor','clerk'];
    staff.forEach((actor,i)=>{
      if(i)form.querySelector('[data-add=staff]').click();
      const row=form.querySelectorAll('[data-kind=staff]')[i];
      row.querySelector('[name=actor]').value=actor;
      row.querySelector('[name=role]').value=({partner:'officer',relief:'dispatcher'})[actor]??actor;
      row.querySelector('[name=subject]').value=accounts[actor].subject;
    });
    form.querySelector('[data-add=units]').click();
    form.querySelector('[data-kind=units] [name=name]').value='Unit A';
    form.querySelector('[name=officer]').value='officer';
    if (registry) form.querySelector('[name=publicIntake]').checked=true;
    if (registry) for (const [role,account] of [['applicant','resident'],['registrar','clerk']]) {
      form.querySelector('[data-add=registryGrants]').click();
      const desk=[...form.querySelectorAll('[data-kind=registryGrants]')].at(-1);
      desk.querySelector('[name=role]').value=role;desk.querySelector('[name=subject]').value=accounts[account].subject;
    }
    form.requestSubmit();
  },{agency,registry:!!process.env.PUBLIC_SAFETY_STORE_BUSINESS,accounts:Object.fromEntries(Object.entries(accounts).map(([k,v])=>[k,{subject:v.subject}]))});
  await admin.waitForFunction(()=>document.querySelector('details form:has([data-add]) output')?.textContent.startsWith('Created agency'));
  const created=await admin.$eval('details form:has([data-add]) output',n=>n.textContent);
  console.log(created);
  const registrar=process.env.PUBLIC_SAFETY_STORE_BUSINESS ? await registerVan(session,agency) : null;
  const d=await session('dispatcher','Police Dispatch');await duty(d);
  await d.waitForSelector(root+'form[data-action="Open call"]');
  assert.match(await d.$eval(root.trim(),n=>n.innerText),/No calls to show/);
  const info={tag,exercise:created.split(' ').at(-1),business:process.env.PUBLIC_SAFETY_STORE_BUSINESS};
  if (registrar) {
    const resident=await session(null,'Public Safety Portal');
    const dest=info.exercise+'|resident';
    await resident.waitForSelector('select[name=destination] option[value="'+dest+'"]');
    await resident.select('select[name=destination]',dest);
    await resident.$eval('form[data-action=submit-intake]',(f,info)=>{
      f.elements.title.value='Inspection '+info.tag;f.elements.location.value=info.business;
      f.elements.statement.value='Store delivery van VAN-101 at reception.';f.requestSubmit();
    },info);
    await resident.waitForSelector('[data-role=receipt-code]');
    info.receipt=await resident.$eval('[data-role=receipt-code]',e=>(e.value||e.textContent).trim());
    info.intake=await resident.$eval('[data-role=intake-id]',e=>(e.value||e.textContent).trim());
    await refresh(d);await d.select(root+'select[name=tab]','intake');
    await submit(d,'Review intake',{resolution:'Store incident accepted'});
    await d.select(root+'select[name=tab]','board');
  } else await submit(d,'Open call',{title:'Inspection '+tag,location:'Service desk'});
  await submit(d,'Assign',{unit:'Unit A'});
  await submit(d,'Open call',{title:'Returned property '+tag,location:'Reception'});
  await submit(d,'Handoff',{detail:'Confirm receipt at Reception'});
  const officer=await session('officer','Police Dispatch');await duty(officer);
  await officer.waitForSelector(root+'form[data-action="Unit status"]');
  await submit(officer,'Unit status',{state:'Acknowledged'});
  const vehicleDesk=registrar ? await consultVan(session,agency) : null;
  await submit(officer,'Field update',{detail:'Inspection completed'});
  await submit(officer,'Unit status',{state:'Cleared'});
  await officer.click('[data-app=police-records][data-field=call]');
  await officer.waitForSelector(root+'form[data-action="Start report"]');
  await submit(officer,'Start report',{title:'Inspection '+tag});
  await submit(officer,'Register evidence',{label:'Item A',description:'Fictional item'});
  assert.equal(await officer.$(root+'form[data-action="Assign follow-up"]'),null);
  await submit(officer,'Submitted',{body:'Initial fictional report'});
  const supervisor=await session('supervisor','Police Records');await duty(supervisor);
  await submit(supervisor,'Assign follow-up',{assignee:'partner',instruction:'Check the intake receipt number'});
  await d.select(root+'select[name=tab]','handovers');
  await submit(d,'Send shift handover',{recipient:'relief',note:'Confirm receipt at Reception'});
  await d.click(root+'[data-op=end-shift]');
  await d.waitForSelector(root+'[data-op=start-shift]');
  const relief=await session('relief','Police Dispatch');await duty(relief);
  await relief.select(root+'select[name=tab]','handovers');
  await submit(relief,'Accept shift handover');
  const received=await relief.$eval(root+'article',n=>n.innerText);
  for(const expected of ['Inspection '+tag,'Returned property '+tag,'Confirm receipt at Reception','Accepted']) {
    assert(received.includes(expected),'Missing in incoming dispatch handover: '+expected);
  }
  const partner=await session('partner','Police Records');await duty(partner);
  assert.match(await partner.$eval(root+'article',n=>n.innerText),/Check the intake receipt number/);
  await submit(partner,'Complete follow-up',{outcome:'Reception verified the intake receipt'});
  assert.match(await partner.$eval(root+'article',n=>n.innerText),/No open follow-ups/);
  await refresh(supervisor);
  assert.match(await supervisor.$eval(root+'article',n=>n.innerText),/Reception verified the intake receipt/);
  await submit(officer,'Transfer evidence',{custodian:'partner',note:'Received at desk'});
  await submit(supervisor,'Returned',{body:'Specify the location'});
  await refresh(officer);
  await submit(officer,'Submitted',{body:'Inspection completed at service desk'});
  await refresh(supervisor);
  await submit(supervisor,'Approved',{body:'Reviewed and approved'});
  await refresh(officer);
  await submit(officer,'Supplement',{body:'Reference recorded after approval'});
  await relief.select(root+'select[name=tab]','board');
  await submit(relief,'Close',{disposition:'Receipt confirmed'});
  const inspection=await relief.$eval(root+'select[name=call]',(s,title)=>[...s.options].find(o=>o.textContent.includes(title)).value,'Inspection '+tag);
  await relief.select(root+'select[name=call]',inspection);
  await submit(relief,'Close',{disposition:'Resolved'});
  if (registrar) {
    const clerk=await session('clerk','Police Records');await duty(clerk);
    await submit(clerk,'Prepare resident release',{intake:info.intake,public_text:'Registration reviewed and incident resolved.'});
    await submit(clerk,'Publish resident release');
    await reopenReceipt(info);
    await registryCommand(registrar,'Replace plate',{plate:'VAN-202',reason:'Replacement'},'VAN-101');
    await registryCommand(registrar,'Correct plate',{plate:'VAN-110',reason:'Corrected original plate transcription'},'VAN-101');
    await checkPriorLookup(vehicleDesk);
    if (process.env.PUBLIC_SAFETY_RESUME_FILE) fs.writeFileSync(process.env.PUBLIC_SAFETY_RESUME_FILE,JSON.stringify(info),{mode:0o600,flag:'wx'});
    console.log('PASS signed applicant, registrar, incident-time lookup, replacement and correction; officer reopened original revision.');
  }
  const outside=await session('outside','Police Dispatch');
  await outside.waitForFunction(()=>document.body.innerText.includes('No named desks'));
  assert.doesNotMatch(await outside.$eval(root.trim(),n=>n.innerText),/Inspection/);
  console.log('PASS new agency, two incidents, accepted dispatch relief, supervisor-assigned case follow-up, incoming officer completion, custody, correction, approval, amendment, both dispositions and unrelated-account isolation.');
  }
 } catch(error){
  for(const page of await b.pages()){
    const content=await page.$eval(".window.focused",el=>el.innerText).catch(()=>null);
    if(content)console.error("Visible desk:",content.slice(0,700));
  }
  throw error;
} finally {await b.close();}
