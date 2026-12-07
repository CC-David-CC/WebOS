import assert from 'node:assert/strict';

const root='.window.focused .vehicle-registry ';
export async function registryDesk(session,role,agency) {
  const page=await session(role,'Vehicle Registry');
  const select=root+'select[name=agency]';
  await page.waitForSelector(select);
  await page.waitForFunction(s=>document.querySelector(s)?.getAttribute('aria-busy')==='false',{},root.trim());
  const id=await page.$eval(select,(s,agency)=>[...s.options].find(o=>o.textContent===agency+' · training')?.value,agency);
  assert(id,'Missing registry jurisdiction for '+role);
  await page.select(select,id);
  await page.waitForFunction(s=>document.querySelector(s)?.getAttribute('aria-busy')==='false',{},root.trim());
  return page;
}
export async function registryCommand(page,action,data={},plate) {
  const f=await page.waitForFunction((root,action,plate)=>{
    const forms=document.querySelectorAll(root+'form[data-command="'+action+'"]');
    return [...forms].find(f=>!plate || f.closest('article').querySelector('h4').textContent===plate);
  },{},root,action,plate);
  await f.asElement().evaluate((form,values)=>{
    for(const [k,v] of Object.entries(values)) form.elements[k].value=v;
    if(!form.reportValidity()) throw Error('Registry form invalid');
    form.closest('.vehicle-registry').querySelector('output').textContent='';
    form.requestSubmit();
  },data);
  await page.waitForFunction(s=>document.querySelector(s)?.getAttribute('aria-busy')==='false' &&
    document.querySelector(s+' output')?.textContent,{},root.trim());
  assert.equal(await page.$eval(root+'output',n=>n.textContent),action+' saved.');
}
export async function registerVan(session,agency) {
  const applicant=await registryDesk(session,'resident',agency);
  const businesses=await applicant.$$eval(root+'select[name=business] option',opts=>opts.map(o=>[o.textContent,o.value]));
  const business=businesses.find(([name])=>name===process.env.PUBLIC_SAFETY_STORE_BUSINESS);
  assert(business,'Applicant must manage the named store business');
  await registryCommand(applicant,'Apply',{business:business[1],vin:'2FTHF25H8RCA12345',description:'Store delivery van',plate:'VAN-101'});
  const registrar=await registryDesk(session,'clerk',agency);
  await registryCommand(registrar,'Approve',{reason:'Original registration'});
  return registrar;
}
export async function consultVan(session,agency) {
  const page=await registryDesk(session,'officer',agency);
  await registryCommand(page,'Look up plate',{plate:'VAN-101'});
  assert.match(await page.$eval(root+'main',e=>e.innerText),/2FTHF25H8RCA12345.*consulted plate revision 1/);
  return page;
}
export async function checkPriorLookup(page) {
  await page.click(root+'[data-refresh]');
  await page.waitForFunction(s=>document.querySelector(s)?.textContent.includes('Corrected original plate transcription'),{},root+'main');
  const text=await page.$eval(root+'article',e=>e.innerText);
  assert.match(text,/VAN-101/);
  assert.match(text,/consulted plate revision 1/);
  assert.match(text,/Later revision 2 · VAN-101 · Replacement/);
  assert.match(text,/Later revision 3 · VAN-110 · Corrected original plate transcription/);
}
