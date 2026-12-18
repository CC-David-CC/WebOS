import {bindCraftChat} from './craft-chat.mjs';

const number = {type:'number',minimum:-1e9,maximum:1e9};
const pair = items => ({type:'array',minItems:2,maxItems:2,items});
const point = pair(number);
const corners = {p1:point,p2:point};
const action = (id,description,properties) => ({
  id, description, parameters:{type:'object',properties,required:Object.keys(properties),additionalProperties:false}
});
const commands = [
  action('cad-inspect','Read the model space count, history availability and up to five topmost entities. Coordinates are in drawing units.',{}),
  action('cad-line','Draw one line between two distinct [x,y] points.',{points:pair(point)}),
  action('cad-circle','Draw one circle given its [x,y] center and positive radius.',{center:point,radius:{type:'number',exclusiveMinimum:0,maximum:1e9}}),
  action('cad-rectangle','Draw one closed rectangular polyline from two opposite corners.',corners),
  action('cad-dimension','Add a linear dimension between two points, with the dimension line at a third point.',{...corners,at:point}),
  action('cad-fit','Fit the drawing in the window without changing its geometry.',{}),
  action('cad-history','Undo or redo a step in the drawing’s shared history.',{direction:{type:'string',enum:['undo','redo']}})
];

function ensure(ok) {
  if (!ok) throw new DOMException('Check the current CADCraft drawing and its coordinates.', 'AbortError');
}

function validate(value,schema) {
  if (schema.type === 'array') return Array.isArray(value) && value.length === 2 && value.every(item => validate(item,schema.items));
  if (schema.type === 'number') return Number.isFinite(value) && value <= schema.maximum &&
    (schema.exclusiveMinimum === 0 ? value > 0 : value >= schema.minimum);
  if (schema.type === 'string') return schema.enum.includes(value);
  return value && typeof value === 'object' && !Array.isArray(value) && Object.keys(value).length === schema.required.length &&
    schema.required.every(key => Object.hasOwn(value,key) && validate(value[key],schema.properties[key]));
}

function plan(id,args) {
  const cmd = commands.find(command => command.id === id);
  ensure(cmd && validate(args,cmd.parameters));
  if (id === 'cad-rectangle') ensure(args.p1.every((n,i) => n !== args.p2[i]));
  if (id === 'cad-line') ensure(args.points[0].some((n,i) => n !== args.points[1][i]));
  if (id === 'cad-dimension') ensure(args.p1.some((n,i) => n !== args.p2[i]));
  const mutation = !['cad-inspect','cad-fit'].includes(id);
  return {title:'CADCraft',confirmLabel:'Continue',message:cmd.description,rows:[],
    details:mutation ? 'Use Save in CADCraft to keep changes.' : cmd.description,mutation};
}

export function connectDrawing({host,context,storage,native,frame,element,accountSession,signal,valid}) {
  ensure(valid() && !context.files.temporary && (!host.w.ownerSub || host.w.ownerSub === context.owner));
  host.w.ownerSub = context.owner;
  const input = new EventTarget(), invocations = new WeakMap(), listeners = new Set();
  const events = new AbortController();
  let generation = 0;
  function takeover(event) {
    if (!event.isTrusted) return;
    generation++;
    input.dispatchEvent(new Event('change'));
  }
  for (const target of [frame.contentWindow,element]) {
    for (const event of ['pointerdown','keydown','beforeinput','compositionstart','paste','cut','drop','wheel']) {
      target.addEventListener(event,takeover,{capture:true,passive:true,signal:events.signal});
    }
  }
  const fileBinding = {
    snapshot() {
      const {identity,binding} = storage.inspect();
      return {loaded:!!identity,documentId:identity?.documentId,path:binding?.path ?? null,
        revision:binding?.sha256 ?? null,acceptedRevision:binding?.acceptedRevision};
    },
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); }
  };

  function capture(expected) {
    native.assertLive();
    const state = accountSession.currentProject(), {identity,binding,pending} = storage.inspect();
    ensure(valid() && !pending && state?.available && state.capturable && !state.operationPending && !state.unfinishedEdit &&
      identity?.generation === state.generation && identity.documentId === state.documentId);
    const path = binding?.path ?? null, launch = host.w.launchContext;
    if (path) ensure(launch?.storage === 'account' && launch.owner === context.owner && launch.path === path &&
      launch.sha256 === binding.sha256 && launch.acceptedRevision === binding.acceptedRevision);
    const stamp = JSON.stringify([generation,state.generation,state.documentId,state.revision,state.dirty,binding]);
    ensure(expected === undefined || expected === stamp);
    return {stamp,documentId:state.documentId,revision:state.revision,path,resourceId:path || 'draft:'+state.documentId};
  }

  async function apply(id,args,stamp,check) {
    const before = capture(stamp), review = plan(id,args);
    await check.refresh?.();
    const authorize = () => { check(); capture(stamp); };
    authorize();
    const reply = await native.liveDrawing({...before,command:id,args},authorize);
    const after = capture();
    ensure(reply.revision === after.revision && after.documentId === before.documentId && after.path === before.path &&
      (!review.mutation || BigInt(after.revision) > BigInt(before.revision)));
    return {stamp:after.stamp,result:reply.result};
  }
  const editor = {
    commands,generation:() => generation,capture:() => capture(),
    review(id,args,stamp) { capture(stamp); return plan(id,args); },
    async execute(id,args,stamp,candidate,check) {
      const proof = invocations.get(candidate), before = capture(stamp);
      invocations.delete(candidate);
      ensure(proof?.check === check && proof.request.command === id && proof.request.documentId === before.documentId &&
        proof.request.resourceId === before.resourceId);
      return apply(id,structuredClone(args),stamp,check);
    },
    history:(direction,stamp,check) => apply('cad-history',{direction},stamp,check)
  };
  const disconnect = bindCraftChat({editor,view:{fileBinding,lifecycle:accountSession},host,context,valid,invocations,input});
  const dispose = () => { events.abort(); disconnect(); };
  signal.addEventListener('abort',dispose,{once:true});
  return {dispose,bindingChanged(){ for (const fn of listeners) fn(); }};
}
