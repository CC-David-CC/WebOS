/** Conditional account storage and native acknowledgement for Craft projects. */
export const MAX_BYTES = 128 * 1024 * 1024;
const sha = value => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
const generation = value => typeof value === 'string' && /^[0-9a-f]{32}$/.test(value);
const decimal = value => typeof value === 'string' && /^(0|[1-9][0-9]{0,19})$/.test(value);
const ticketFields = ['generation','documentId','revision','ticket','path'];
const key = path => 'mirror:/' + path;

export function craftProjectPath(path, extension, legacyExtensions = []) {
  if (typeof path !== 'string' || ![extension,...legacyExtensions].some(suffix=>path.toLowerCase().endsWith(suffix)) || new TextEncoder().encode(path).length > 2048 ||
      /[\\\u0000-\u001f\u007f-\u009f]/u.test(path) || path.split('/').some(part => !part || part === '.' || part === '..')) {
    throw Error(`Choose an account-relative ${extension} project path.`);
  }
  return path;
}

function exact(receipt, request) {
  return receipt && ticketFields.every(field => receipt[field] === request[field]);
}

function nativeIdentity(value, path, name) {
  if (!generation(value?.generation) || !decimal(value.documentId) || !decimal(value.revision) || value.path !== path) {
    throw Error(`${name} did not adopt the requested project.`);
  }
  return Object.freeze({generation:value.generation,documentId:value.documentId});
}

export function createCraftStorage({name, extension, legacyExtensions, files, operations, valid, trackRevision = false}) {
  const projectPath = path => craftProjectPath(path, extension, legacyExtensions);
  const pin = version => trackRevision && version?.acceptedRevision ? {acceptedRevision:version.acceptedRevision} : {};
  let identity = null, binding = null, pending = null, lastTicket = 0n;

  function check() {
    if (!valid()) throw new DOMException(`${name} account view closed.`, 'AbortError');
    files.check();
  }

  function inspect() {
    return {identity, binding, pending:pending?.state ?? null};
  }

  function attachBlank(native) {
    check();
    if (identity) throw Error(`This ${name} editor already owns a project.`);
    identity = nativeIdentity(native, null, name);
  }

  async function open(resource, adopt) {
    check();
    const path = projectPath(resource?.path), expected = resource?.sha256;
    if (identity || !sha(expected)) throw Error('An exact unopened account project revision is required.');
    const operation = operations.begin('open');
    if (!operation) throw Error('Another file operation is active.');
    try {
      if (!operation.claimDocument(key(path))) throw Error('This project is busy in another window.');
      const file = await files.read(path);
      check();
      if (!operation.current() || file?.sha256 !== expected || !(file.data instanceof Uint8Array) ||
          (trackRevision && resource.acceptedRevision && resource.acceptedRevision !== file.acceptedRevision) ||
          !file.data.byteLength || file.data.byteLength > MAX_BYTES) throw Error('The account project changed or could not be read.');
      const native = nativeIdentity(await adopt(path, file.data), path, name);
      check();
      if (!operation.setDocument(key(path))) throw Error('This account editor changed during Open.');
      identity = native;
      binding = Object.freeze({path, sha256:expected, ...pin(file)});
      return binding;
    } finally {
      operation.finish();
    }
  }

  async function restore(draft, adopt, {asCopy = false, signal} = {}) {
    check();
    if (identity) throw Error(`This ${name} editor already owns a project.`);
    const bytes = new Uint8Array(await draft.bytes.arrayBuffer());
    check();
    async function copy() {
      attachBlank(await adopt(null, bytes));
      if (!operations.setDocument(null)) throw Error(`This ${name} editor changed during recovery.`);
      return null;
    }
    if (asCopy || draft.path === null) return copy();
    const path = projectPath(draft.path);
    const operation = operations.begin('open');
    if (!operation) return copy();
    try {
      if (operation.claimDocument(key(path))) {
        let current;
        try {
          current = await files.version(path, {signal});
        } catch (error) {
          check();
          // A missing or unavailable server file leaves a usable local copy.
          if (signal?.aborted) throw error;
        }
        check();
        if (current?.sha256 === draft.revision && operation.current() &&
            (!trackRevision || current.acceptedRevision === draft.acceptedRevision)) {
          const admitted = nativeIdentity(await adopt(path, bytes), path, name);
          check();
          if (!operation.setDocument(key(path))) throw Error('This account editor changed during recovery.');
          identity = admitted;
          binding = Object.freeze({path, sha256:current.sha256, ...pin(current)});
          return binding;
        }
      }
    } finally {
      operation.finish();
    }
    return copy();
  }

  async function save(message, acknowledge) {
    check();
    if (pending) throw Error('Resolve the pending account save before starting another.');
    if (!identity || message?.generation !== identity.generation || message.documentId !== identity.documentId ||
        !decimal(message.revision) || !decimal(message.ticket) || BigInt(message.ticket) <= lastTicket) {
      throw Error(`${name} save did not identify this live project.`);
    }
    const request = Object.freeze(Object.fromEntries(ticketFields.map(field => [field,message[field]])));
    lastTicket = BigInt(request.ticket);
    const transaction = {state:'writing'};
    pending = transaction;
    let operation, durable = false;

    try {
      const path = projectPath(request.path);
      if (!(message.bytes instanceof ArrayBuffer) || !message.bytes.byteLength || message.bytes.byteLength > MAX_BYTES) {
        throw Error(`Invalid ${name} project bytes.`);
      }
      const bytes = new Blob([message.bytes]);
      const expected = binding?.path === path ? binding.sha256 : null;
      operation = operations.begin('save');
      if (!operation?.claimDocument(key(path))) throw Error('This project is busy in another window.');
      check();
      const previous = expected && binding.acceptedRevision;
      const result = await files.write(path, bytes, expected, {signal:operation.signal,...(previous && {previousRevision:previous})});
      durable = true;
      check();
      if (!operation.current() || !sha(result?.sha256)) throw Error('Could not verify the account write.');

      transaction.state = 'adopting';
      const receipt = await acknowledge(request, {outcome:'written'});
      check();
      if (!exact(receipt, request) || receipt.adopted !== true || !operation.setDocument(key(path))) {
        throw Error(`${name} did not accept the saved account revision.`);
      }
      binding = Object.freeze({path, sha256:result.sha256, ...pin(result)});
      pending = null;
      return binding;
    } catch (error) {
      if (durable || error?.outcome === 'unknown') {
        transaction.state = 'unknown';
        throw Object.assign(Error('The account save result is unconfirmed. Verify it before retrying.'), {outcome:'unknown',cause:error});
      }
      try {
        check();
        const detail = String(error?.message || 'Account write failed.').slice(0, 250);
        const receipt = await acknowledge(request, {outcome:'failed',message:detail});
        check();
        if (!exact(receipt, request) || receipt.adopted !== false) throw Error(`${name} did not acknowledge the failed write.`);
        pending = null;
      } catch (settlementError) {
        transaction.state = 'settlement-failed';
        throw settlementError;
      }
      throw error;
    } finally {
      operation?.finish();
    }
  }

  return Object.freeze({attachBlank,open,restore,save,inspect});
}
