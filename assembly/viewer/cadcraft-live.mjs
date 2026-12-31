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
const pathOK = (path,suffix=/\.dxf$/iu) => typeof path === 'string' && path.isWellFormed() && suffix.test(path) &&
  new TextEncoder().encode(path).length <= 2048 && !/[\\:%?#*"<>\p{Cc}\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069|]/u.test(path) &&
  path.split('/').every(part => part && part.length <= 255 && part.trim() === part && !part.startsWith('.'));
const text = (value,isError=false) => ({content:[{type:'text',text:isError ? value : JSON.stringify(value)}],isError});
const changed = () => ({status:'document-changed',applied:false});

// A PDF is a source in the signed-in account. Only this host reads its
// pinned version and constructs the native payload. The caller cannot pass
// bytes or engine file parameters. The editor never learns the source path.
const maxPDF = 16*1024*1024;
const labelOK = value => typeof value === 'string' && value.isWellFormed() && value.trim() !== '' &&
  new TextEncoder().encode(value).length <= 128 && !/[\\\p{Cc}\p{Cf}\u2028\u2029]|%%|%<|>%/u.test(value);
const handleOK = value => typeof value === 'string' && /^[1-9A-F][0-9A-F]{0,15}$/.test(value);
function plotMultiplier(ratio) {
  if (typeof ratio !== 'string' || ratio.length > 33) return;
  const parts = ratio.split(':');
  if (parts.length !== 2 || !parts.every(p => p.length <= 16 && /^(?:0|[1-9]\d*)(?:\.\d+)?$/.test(p) && Number(p) > 0)) return;
  const scale = Number(parts[1]) / Number(parts[0]);
  if (scale >= 1e-6 && scale <= 1e6) return scale;
}
const plotSize = pair => Array.isArray(pair) && pair.length === 2 &&
  pair.every(n => Number.isFinite(n) && n >= 1e-6 && n <= 1e9);
function importPDF(params) {
  ensure(only(params,'path','page','scale','printedScale','expectedSizeMm','text','fills','lineweights') && Object.hasOwn(params,'path') &&
    pathOK(params.path,/\.pdf$/iu));
  const {path,page=1,text=true,fills=true,lineweights=true} = params;
  const ratio = Object.hasOwn(params,'printedScale');
  ensure(!ratio || !Object.hasOwn(params,'scale'));
  const scale = ratio ? plotMultiplier(params.printedScale) : (Object.hasOwn(params,'scale') ? params.scale : 1);
  ensure(Number.isSafeInteger(page) && page >= 1 && page <= 1000 &&
    Number.isFinite(scale) && scale >= 1e-6 && scale <= 1e6 &&
    [text,fills,lineweights].every(v => typeof v === 'boolean'));
  const args = {page,scale,text,fills,lineweights};
  if (Object.hasOwn(params,'expectedSizeMm')) {
    ensure(plotSize(params.expectedSizeMm));
    args.expectedSizeMm = params.expectedSizeMm;
  }
  return {command:'cad-pdf',source:path,args};
}

async function pdfBytes(files,path,signal,current) {
  const pin = {...await files.version(path,{signal})};
  current();
  ensure(typeof pin.acceptedRevision === 'string' && pin.acceptedRevision && /^[a-f0-9]{64}$/.test(pin.sha256) &&
    Number.isSafeInteger(pin.bytes) && pin.bytes > 0 && pin.bytes <= maxPDF);
  const matches = item => item?.sha256 === pin.sha256 && item.acceptedRevision === pin.acceptedRevision &&
    (item.path === undefined || item.path === path);
  ensure(matches(pin));
  const file = await files.read(path,{signal});
  current();
  ensure(matches(file) && file.data instanceof Uint8Array && file.data.length === pin.bytes);
  const bytes = Uint8Array.from(file.data);
  ensure(new TextDecoder().decode(bytes.subarray(0,5)) === '%PDF-' && await digest(bytes.buffer) === pin.sha256);
  current();
  const encoded = [];
  // Every non-final chunk is a multiple of three, so padding occurs only once.
  for (let i=0; i<bytes.length; i+=24576)
    encoded.push(btoa(String.fromCharCode(...bytes.subarray(i,i+24576))));
  const data = encoded.join('');
  const latest = await files.version(path,{signal});
  ensure(matches(latest) && latest.bytes === pin.bytes);
  current();
  return data;
}

const failure = new Map([
  ['no-vectors','This PDF page has no editable vector content. Scans need tracing. No drawing was imported.'],
  ['page','That page does not exist in the PDF. No drawing was imported.'],
  ['size','No closed PDF outline matches the requested size in millimetres. The drawing is unchanged. Check the page and copy the printed scale, for example printedScale "1:2". Never drop the size check on a retry.'],
  ['invalid','CADCraft could not import this PDF. Check the format and page. Passwords are unsupported.']
]);

// Both interfaces share the native commit gate. The source read is only
// available through the typed CADCraft MCP execute operation.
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
    case 'pdfimport': return importPDF(params);
    case 'texts':
      ensure(only(params,'contains') && labelOK(params.contains));
      return {command:'cad-texts',args:params,label:true};
    case 'textedit':
      ensure(only(params,'handle','text') && handleOK(params.handle) && labelOK(params.text));
      return {command:'cad-label',args:params,label:true};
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

function measurements(value,total,includeBounds) {
  const {insunits,counts,closedCount,closedBounds} = value;
  ensure(Number.isSafeInteger(insunits) && object(counts) && Object.keys(counts).length <= 64 &&
    Object.entries(counts).every(([kind,n]) => /^[A-Za-z0-9][A-Za-z0-9 ]{0,39}$/.test(kind) && Number.isSafeInteger(n) && n > 0 && n <= total) &&
    Object.values(counts).reduce((sum,n) => sum+n,0) === total);
  ensure(Number.isSafeInteger(closedCount) && closedCount >= 0 && closedCount <= total &&
    Array.isArray(closedBounds) && closedBounds.length <= Math.min(closedCount,8));
  const answer = {insunits,counts,closedCount};
  if (includeBounds) answer.closedBounds = closedBounds.map(({type,min,max}) => {
    ensure(['Polyline','Circle'].includes(type) && [min,max].every(p => Array.isArray(p) && p.length === 2 &&
      p.every(Number.isFinite)) && min.every((v,i) => v <= max[i]));
    const width = max[0] - min[0], height = max[1] - min[1];
    ensure(Number.isFinite(width) && Number.isFinite(height));
    return {type,min,max,width,height};
  });
  return answer;
}

function summary(result,action) {
  const {entityCount,dirty,canUndo,canRedo,topEntities} = result;
  ensure(Number.isSafeInteger(entityCount) && entityCount >= 0 && [dirty,canUndo,canRedo].every(v => typeof v === 'boolean') &&
    Array.isArray(topEntities) && topEntities.length === Math.min(5,entityCount));
  const data = {entityCount,dirty,canUndo,canRedo};
  if (action.entities !== false) data.topEntities = topEntities.slice(0,action.limit ?? 5);
  if (action.command === 'cad-texts') {
    const {matches,handle} = result.labels;
    ensure(Number.isSafeInteger(matches) && matches >= 0 && matches <= entityCount &&
      (handle === null || (matches === 1 && handleOK(handle))));
    data.labels = {matches,handle};
  }
  if (result.measurements !== undefined)
    data.measurements = measurements(result.measurements,entityCount,action.entities !== false && action.limit !== 0);
  if (action.source) {
    ensure(data.measurements);
    const {page,pages,scale,imported,warningCount,fitted,standardFont,omittedContent,approximate} = result.pdf;
    ensure([fitted,standardFont,omittedContent,approximate].every(v=>typeof v === 'boolean'));
    ensure(page === action.args.page && Number.isSafeInteger(pages) && pages >= page && scale === action.args.scale &&
      imported === entityCount && imported > 0 && Number.isSafeInteger(warningCount) && warningCount >= 0);
    data.pdf = {page,pages,scale,imported,warningCount,fitted,standardFont,omittedContent,approximate};
    if (action.args.expectedSizeMm) {
      const size = result.pdf.verifiedSizeMm;
      ensure(Array.isArray(size) && size.length === 2 && size.every((n,i) => {
        const requested = action.args.expectedSizeMm[i];
        return Number.isFinite(n) && Math.abs(n - requested) <= Math.min(0.05,requested * 0.01);
      }));
      data.pdf.verifiedSizeMm = size;
    }
  }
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

  async function apply(id,args,stamp,check,onCommit,importAction=false) {
    const before = capture(stamp), review = importAction ? {mutation:id !== 'cad-texts'} : plan(id,args);
    if (importAction) ensure(id === 'cad-texts' || (before.path === null && ['cad-pdf','cad-label'].includes(id)));
    await check.refresh?.();
    const authorize = () => { check(); capture(stamp); };
    authorize();
    const reply = await native.liveDrawing({...before,command:id,args},() => { authorize(); onCommit?.(); });
    const after = capture();
    if (id === 'cad-pdf' && failure.has(reply.result?.pdfError)) {
      ensure(after.stamp === before.stamp && reply.revision === before.revision);
      return {stamp:after.stamp,refusal:failure.get(reply.result.pdfError)};
    }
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
    let retired = false, undo = 0, redo = 0, emptyAfterPDF = false;
    let imported = false, labelMatch;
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
        if (before.stamp !== target.stamp) {
          undo = redo = 0;
          imported = false;
          labelMatch = undefined;
        }
        const needsRead = before.revision !== target.revision || before.dirty !== target.dirty ||
          before.editInput !== target.editInput;
        let action, mutation;
        try {
          action = drawingAction(id,structuredClone(input),before.path);
          if (!action.destination)
            mutation = action.label ? action.command === 'cad-label' : !!action.source || plan(action.command,action.args).mutation;
        } catch {
          return refuse('Check the CADCraft command, drawing coordinates or relative DXF or PDF file name.');
        }
        if (needsRead && action.command !== 'cad-inspect') return changed();
        const history = action.command === 'cad-history' && action.args.direction;
        if (history && !(history === 'undo' ? undo : redo))
          return refuse('Only uninterrupted edits by this connection can be undone or redone here. Use CADCraft for shared history.');
        function current(captured=false) {
          const seen = snapshot(check,captured);
          ensure(seen.stamp === before.stamp && sameFile(seen,before));
        }
        // Only a literal, unique label from this writer's own import may
        // be changed. Never expose a document's text to ambient inspection.
        const savedLookup = action.command === 'cad-texts' && before.path !== null && !before.dirty;
        if (action.label && !savedLookup && (!imported || !undo || before.path !== null))
          return refuse('Check a label in a clean saved DXF, or look up and edit a label on your uninterrupted PDF import.');
        if (action.command === 'cad-label') {
          if (labelMatch?.stamp !== before.stamp || labelMatch.handle !== action.args.handle)
            return refuse('Look up one exact, unique existing label with texts first.');
          if (labelMatch.value === action.args.text) return refuse('The label already has that value.');
          action.args.expected = labelMatch.value;
        }
        if (action.source) {
          if (before.path !== null || before.dirty || undo || redo)
            return refuse('Import the PDF into a new blank drawing. Keep the current drawing intact.');
          emptyAfterPDF = true;
          try {
            action.args.data = await pdfBytes(context.files,action.source,lifetime,current);
            current();
          } catch {
            current();
            return refuse('Could not verify an unchanged PDF in Files. Check the exact path and the 16 MiB limit.');
          }
        }
        if (action.destination) {
          if (emptyAfterPDF)
            return refuse('No PDF was imported. Nothing was saved.');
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
        },!!action.source || !!action.label);
        const after = snapshot(check);
        ensure(admitted && sameFile(before,after) && after.generation === before.generation && after.stamp === outcome.stamp);
        if (outcome.refusal) return refuse(outcome.refusal);
        const data = summary(outcome.result,action);
        // An import is always the first step. After undo, only redo restores it.
        if (action.source) imported = true;
        else if (mutation && !history && !undo) imported = false;
        if (emptyAfterPDF || imported) emptyAfterPDF = data.entityCount === 0;
        if (mutation || action.label) labelMatch = undefined;
        // A saved label can confirm a literal. It never conveys an edit handle.
        if (savedLookup) {
          ensure(after.stamp === before.stamp && !after.dirty);
          try {
            await verifyFile(after);
            current();
          } catch {
            return changed();
          }
          data.labels = {matches:data.labels.matches,uniqueExact:data.labels.handle !== null,handle:null};
        } else if (data.labels?.handle) {
          labelMatch = {stamp:after.stamp,handle:data.labels.handle,value:action.args.contains};
        }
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
