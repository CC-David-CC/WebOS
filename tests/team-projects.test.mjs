import assert from 'node:assert/strict';
import test from 'node:test';
import {installTeamProjects} from '../assembly/viewer/team-projects.mjs';

test('a project toolbar is installed only after the owning app confirms current team access',async t=>{
  const buttons=[],requests=[];
  let valid=true,reply=async()=>({});
  globalThis.document={createElement:()=>({addEventListener(){}})};
  t.after(()=>delete globalThis.document);
  const studio={element:{querySelector:()=>({append:button=>buttons.push(button)})}};
  const context={valid:()=>valid,files:{request:async(op,payload)=>{
    requests.push([op,payload]);return reply();
  }}};
  const app={id:'records',extension:'.records'};
  const signal=new AbortController().signal;
  reply=async()=>{throw Object.assign(Error('Denied'),{status:403});};
  await assert.rejects(installTeamProjects(studio,context,signal,app),{status:403});
  reply=async()=>{valid=false;return {};};
  await assert.rejects(installTeamProjects(studio,context,signal,app),{name:'AbortError'});
  assert.deepEqual(buttons,[]);
  valid=true;reply=async()=>({});
  await installTeamProjects(studio,context,signal,app);
  assert.equal(buttons[0].textContent,'Team projects');
  assert.deepEqual(requests,Array.from({length:3},()=>['team-list',{resource:'records'}]));
});
