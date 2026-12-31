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
  if (id === 'cad-rectangle') ensure(args.p1.every((n,i) => Math.abs(n-args.p2[i]) >= 1e-12));
  if (id === 'cad-line') ensure(args.points[0].some((n,i) => n !== args.points[1][i]));
  if (id === 'cad-dimension') ensure(args.p1.some((n,i) => n !== args.p2[i]));
  const mutation = !['cad-inspect','cad-fit'].includes(id);
  return {title:'CADCraft',confirmLabel:'Continue',message:cmd.description,rows:[],
    details:mutation ? 'Use Save in CADCraft to keep changes.' : cmd.description,mutation};
}

const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const only = (value,...keys) => object(value) && Object.keys(value).every(key => keys.includes(key));
const decimal = value => typeof value === 'string' && /^(0|[1-9][0-9]{0,19})$/.test(value);
const pathOK = path => typeof path === 'string' && path.isWellFormed() && /\.dxf$/iu.test(path) &&
  new TextEncoder().encode(path).length <= 2048 && !/[\\:%?#*"<>\p{Cc}\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069|]/u.test(path) &&
  path.split('/').every(part => part && part.length <= 255 && part.trim() === part && !part.startsWith('.'));
const text = (value,isError=false) => ({content:[{type:'text',text:isError ? value : JSON.stringify(value)}],isError});
const changed = () => ({status:'document-changed',applied:false});

// Never send arbitrary engine commands to the account editor. Both interfaces
// use the exact same live-command names, parameters and native commit gate.
function drawingAction(id,input,path) {
  if (id !== 'cadcraft-mcp') return {command:id,args:input};
  ensure(only(input,'name','arguments') && object(input.arguments));
  const {name,arguments:args} = input;
  if (name === 'inspect_drawing') {
    ensure(only(args,'entities','limit') &&
      (!Object.hasOwn(args,'entities') || typeof args.entities === 'boolean') &&
      (!Object.hasOwn(args,'limit') || (Number.isSafeInteger(args.limit) && args.limit >= 0)));
    return {command:'cad-inspect',args:{},entities:args.entities !== false,limit:Math.min(5,args.limit ?? 5)};
  }
  if (name === 'save') {
    ensure(only(args,'path'));
    const destination = Object.hasOwn(args,'path') ? args.path : path;
    ensure(pathOK(destination));
    return {destination};
  }
  ensure(name === 'execute' && only(args,'command','params'));
  const params = Object.hasOwn(args,'params') ? args.params : {};
  switch (args.command) {
    case 'rectang': return {command:'cad-rectangle',args:params};
    case 'circle': return {command:'cad-circle',args:params};
    case 'line': return {command:'cad-line',args:params};
    case 'dimlinear': return {command:'cad-dimension',args:params};
    case 'zoom':
      ensure(only(params,'mode') && params.mode === 'extents');
      return {command:'cad-fit',args:{}};
    case 'u': case 'redo':
      ensure(only(params));
      return {command:'cad-history',args:{direction:args.command === 'u'?'undo':'redo'}};
    default: ensure(false);
  }
}

function summary(result,action) {
  const {entityCount,dirty,canUndo,canRedo,topEntities} = result;
  ensure(Number.isSafeInteger(entityCount) && entityCount >= 0 && [dirty,canUndo,canRedo].every(v => typeof v === 'boolean') &&
    Array.isArray(topEntities) && topEntities.length === Math.min(5,entityCount));
  const data = {entityCount,dirty,canUndo,canRedo};
  if (action.entities !== false) data.topEntities = topEntities.slice(0,action.limit ?? 5);
  return data;
}

async function digest(bytes) {
  ensure(bytes instanceof ArrayBuffer && bytes.byteLength > 0 && bytes.byteLength <= 128*1024*1024);
  const hash = await crypto.subtle.digest('SHA-256',bytes);
  return Array.from(new Uint8Array(hash),n => n.toString(16).padStart(2,'0')).join('');
}

export function connectDrawing({host,context,storage,native,frame,element,accountSession,signal,valid,identity,save}) {
  ensure(valid() && !context.files.temporary && (!host.w.ownerSub || host.w.ownerSub === context.owner));
  host.w.ownerSub = context.owner;
  const input = new EventTarget(), invocations = new WeakMap(), listeners = new Set();
  const events = new AbortController();
  let generation = 0, editInput = 0, writer;
  let frameInput = 0, shapeOffer, drawingShape = false;
  function humanInput(edit) {
    generation++;
    if (edit) editInput++;
    input.dispatchEvent(new Event('change'));
  }
  for (const target of [frame.contentWindow,element]) {
    for (const event of ['pointerdown','keydown','beforeinput','compositionstart','paste','cut','drop','wheel']) {
      target.addEventListener(event,interaction => {
        if (!interaction.isTrusted) return;
        if (target !== element) frameInput++;
        humanInput(!['pointerdown','wheel'].includes(event));
      },{capture:true,passive:true,signal:events.signal});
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

  function capture(expected,saveCaptured=false) {
    native.assertLive();
    const state = accountSession.currentProject(), {identity,binding,pending} = storage.inspect();
    ensure(valid() && !pending && state?.available && state.capturable && (saveCaptured || !state.operationPending) && !state.unfinishedEdit &&
      identity?.generation === state.generation && identity.documentId === state.documentId);
    const path = binding?.path ?? null, launch = host.w.launchContext;
    if (path) ensure(launch?.storage === 'account' && launch.owner === context.owner && launch.path === path &&
      launch.sha256 === binding.sha256 && launch.acceptedRevision === binding.acceptedRevision);
    const stamp = JSON.stringify([generation,state.generation,state.documentId,state.revision,state.dirty,binding]);
    ensure(expected === undefined || expected === stamp);
    return {stamp,documentId:state.documentId,revision:state.revision,path,resourceId:path || 'draft:'+state.documentId};
  }

  async function apply(id,args,stamp,check,onCommit) {
    const before = capture(stamp), review = plan(id,args);
    await check.refresh?.();
    const authorize = () => { check(); capture(stamp); };
    authorize();
    const reply = await native.liveDrawing({...before,command:id,args},() => { authorize(); onCommit?.(); });
    const after = capture();
    // Native drawing writes and the undo snapshot each advance the revision.
    // Compare the exact frame receipt, never guess the number of increments.
    ensure(reply.revision === after.revision && after.documentId === before.documentId && after.path === before.path &&
      (review.mutation ? BigInt(after.revision) > BigInt(before.revision) : after.revision === before.revision));
    return {stamp:after.stamp,revision:after.revision,result:reply.result};
  }

  async function openWriter(lifetime,attached,firstCheck) {
    ensure(!writer || writer.aborted);
    const win = frame.contentWindow, doc = frame.contentDocument;
    const {ownerId,workspaceId,instanceId,sessionId} = identity();
    const nativeDocument = {...storage.inspect().identity};
    ensure(win && doc && [ownerId,workspaceId,instanceId,sessionId].every(v => typeof v === 'string' && v));
    let retired = false, undo = 0, redo = 0;
    function live(check) {
      check();
      native.assertLive();
      const current = identity();
      ensure(!retired && !lifetime.aborted && !signal.aborted && attached() && valid() &&
        context.valid() && !context.files.temporary && context.owner === ownerId && host.w.ownerSub === ownerId &&
        frame.contentWindow === win && frame.contentDocument === doc && !frame.inert &&
        current.ownerId === ownerId && current.workspaceId === workspaceId &&
        current.instanceId === instanceId && current.sessionId === sessionId);
    }
    function snapshot(check,saveCaptured=false) {
      live(check);
      const {identity:document,binding} = storage.inspect();
      const state = capture(undefined,saveCaptured);
      ensure(document.generation === nativeDocument.generation && document.documentId === nativeDocument.documentId &&
        decimal(state.revision) && decimal(state.documentId) && typeof accountSession.currentProject().dirty === 'boolean' &&
        (!binding || (typeof binding.path === 'string' && /^[a-f0-9]{64}$/.test(binding.sha256) && binding.acceptedRevision)));
      return {...state,generation,editInput,dirty:accountSession.currentProject().dirty,
        sha256:binding?.sha256,pin:binding?.acceptedRevision,launch:host.w.launchContext};
    }
    function sameFile(a,b) {
      return a.path === b.path && a.sha256 === b.sha256 && a.pin === b.pin && a.launch === b.launch;
    }
    // Verify the source again after capturing bytes. Saving to a new path
    // cannot rely on Files' same-path conditional write for that check.
    async function verifyFile(state) {
      if (state.path === null) return;
      const stored = await context.files.version(state.path,{signal:lifetime});
      ensure(stored.sha256 === state.sha256 && stored.acceptedRevision === state.pin);
    }
    let target = snapshot(firstCheck);
    writer = lifetime;

    async function write(id,input,candidate,check) {
      const proof = invocations.get(candidate);
      invocations.delete(candidate);
      ensure(writer === lifetime && proof?.check === check && proof.request.command === id &&
        proof.request.documentId === target.documentId && proof.request.resourceId === target.resourceId);
      const mcp = id === 'cadcraft-mcp';
      const refuse = message => mcp ? text(message,true) : {applied:false,status:'refused'};
      let admitted = false, ticket;
      try {
        const before = snapshot(check);
        ensure(sameFile(before,target) && BigInt(before.revision) >= BigInt(target.revision));
        // The native stack has no author tag. Never count a pre-existing or
        // intervening human step as one this writer is entitled to undo.
        if (before.stamp !== target.stamp) undo = redo = 0;
        const needsRead = before.revision !== target.revision || before.dirty !== target.dirty ||
          before.editInput !== target.editInput;
        let action, mutation;
        try {
          action = drawingAction(id,structuredClone(input),before.path);
          if (!action.destination) mutation = plan(action.command,action.args).mutation;
        } catch {
          return refuse('Check the CADCraft command, drawing coordinates or relative DXF file name.');
        }
        if (needsRead && action.command !== 'cad-inspect') return changed();
        const history = action.command === 'cad-history' && action.args.direction;
        if (history && !(history === 'undo' ? undo : redo))
          return refuse('Only uninterrupted edits by this connection can be undone or redone here. Use CADCraft for shared history.');
        function current(captured=false) {
          const seen = snapshot(check,captured);
          ensure(seen.stamp === before.stamp && sameFile(seen,before));
        }
        if (action.destination) {
          const {documentId,revision} = before, path = action.destination;
          current();
          ticket = await native.captureSessionSave({documentId,revision,path});
          ensure(ticket?.outcome === 'captured' && ticket.generation === nativeDocument.generation && ticket.documentId === documentId &&
            ticket.reviewedRevision === revision && ticket.revision === revision && ticket.path === path &&
            decimal(ticket.ticket) && ticket.ticket !== '0');
          // Only our just-issued session-save ticket can hold operationPending.
          // Never leave one outstanding on cancellation before the write.
          current(true);
          const expected = await digest(ticket.bytes);
          current(true);
          await verifyFile(before);
          current(true);
          admitted = true;
          const outcome = await save(ticket);
          const binding = outcome?.binding;
          ensure(!outcome?.error && binding?.path === path && binding.sha256 === expected && binding.acceptedRevision);
          const adopted = () => {
            const seen = snapshot(check);
            ensure(seen.path === path && seen.sha256 === expected && seen.pin === binding.acceptedRevision &&
              seen.revision === revision && seen.generation === before.generation && seen.dirty === false);
            return seen;
          };
          await verifyFile(adopted());
          adopted();
          retired = true;
          return {...text({path}),status:'saved',savedPath:path};
        }
        const outcome = await apply(action.command,action.args,before.stamp,() => current(),() => {
          ensure(!admitted);
          admitted = true;
        });
        const after = snapshot(check);
        ensure(admitted && sameFile(before,after) && after.generation === before.generation && after.stamp === outcome.stamp);
        const data = summary(outcome.result,action);
        ensure(data.dirty === after.dirty);
        if (history === 'undo') { undo--; redo++; }
        else if (history === 'redo') { redo--; undo++; }
        else if (mutation) { undo++; redo = 0; }
        target = after;
        return mcp ? text(data) : data;
      } catch {
        undo = redo = 0;
        if (!admitted) return changed();
        retired = true;
        throw Object.assign(Error('Check the drawing and Files before continuing. Do not repeat this action automatically.'),{outcome:'unknown'});
      } finally {
        if (ticket && !admitted) await native.acknowledge(ticket,{outcome:'failed'});
      }
    }
    return Object.freeze({write});
  }

  // Only the local dimensions dialog receives these methods. Its own
  // keystrokes must not invalidate the drawing it was opened against.
  function shapeState() {
    const target = capture();
    const {ownerId,workspaceId,instanceId,sessionId} = identity();
    ensure(!events.signal.aborted && !host.signal.aborted && !signal.aborted && context.valid() &&
      host.w.ownerSub === ownerId && ownerId === context.owner && !context.files.temporary &&
      !frame.inert && frame.contentWindow && frame.contentDocument);
    const {identity:document,binding} = storage.inspect();
    const key = JSON.stringify([ownerId,workspaceId,instanceId,sessionId,document.generation,
      target.documentId,target.path,binding,frameInput]);
    return {key,revision:target.revision,stamp:target.stamp,binding};
  }

  function captureShape() {
    if (drawingShape) return null;
    shapeOffer = null;
    try {
      const token = Object.freeze({});
      shapeOffer = {...shapeState(),token,win:frame.contentWindow,doc:frame.contentDocument,launch:host.w.launchContext};
      return token;
    } catch { return null; }
  }

  async function applyShape(id,args,expectedStamp,stillActive,fit=false) {
    const offer = shapeOffer;
    ensure(!drawingShape && offer && offer.token === expectedStamp);
    shapeOffer = null;
    drawingShape = true;
    let admitted = false;
    try {
      ensure(typeof fit === 'boolean' && (id === 'cad-circle' || id === 'cad-rectangle'));
      const values = structuredClone(args);
      plan(id,values);
      function current(revision=offer.revision) {
        ensure(stillActive() === true && frame.contentWindow === offer.win && frame.contentDocument === offer.doc &&
          host.w.launchContext === offer.launch);
        const seen = shapeState();
        ensure(seen.key === offer.key && seen.revision === revision);
        return seen;
      }
      current();
      humanInput(true);
      const {stamp,binding} = current();
      async function verifyBinding() {
        if (!binding) return;
        const stored = await context.files.version(binding.path,{signal});
        ensure(stored.sha256 === binding.sha256 && stored.acceptedRevision === binding.acceptedRevision);
      }
      await verifyBinding();
      const outcome = await apply(id,values,stamp,() => current(),() => {
        ensure(!admitted);
        admitted = true;
      });
      const after = current(outcome.revision);
      ensure(admitted && after.stamp === outcome.stamp);
      const result = summary(outcome.result,{});
      if (!fit) return result;

      // The drawing is already committed. A missing view acknowledgement
      // must never invite the user to create that entity a second time.
      try {
        const same = () => ensure(current(outcome.revision).stamp === outcome.stamp);
        same();
        await verifyBinding();
        let requested = false;
        const view = await apply('cad-fit',{},outcome.stamp,same,() => {
          ensure(!requested);
          requested = true;
        });
        same();
        ensure(requested && summary(view.result,{}).entityCount === result.entityCount);
        return {...result,fitted:true};
      } catch {
        return {...result,fitted:false};
      }
    } catch {
      throw Error(admitted ? 'Check the drawing before repeating this shape.' :
        'Check the current drawing and dimensions. Open Draw to size again.');
    } finally {
      drawingShape = false;
    }
  }

  const editor = {
    ...(identity && save ? {openWriter} : {}),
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
  return {dispose,captureShape,applyShape,bindingChanged(){ for (const fn of listeners) fn(); }};
}
