// Account file shared by Weather and Weather Maps. Never request a device
// position, persist provider credentials or store a copy in browser storage.
const path = 'Weather Places.json';
const schema = 'webos-weather-places/1';
const maxBytes = 256 * 1024;
const changed = () => Error('Weather places changed in another window. Reload places before saving.');
function requireValue(ok) {
  if (!ok) throw Error('Check Weather Places.json in Files. It has an unsupported format.');
}
function text(value, max) {
  requireValue(typeof value === 'string' && value.length <= max && !/[\u0000-\u001f\u007f]/.test(value));
  return value.trim();
}
function list(value) {
  requireValue(value && Array.isArray(value.places) && value.places.length <= 100 &&
    Array.isArray(value.hiddenIds) && value.hiddenIds.length <= value.places.length);
  const known = new Set();
  const places = value.places.map(item => {
    requireValue(item && typeof item === 'object');
    const id = text(item.id, 256), name = text(item.name, 120);
    const {lat, lon} = item;
    requireValue(name && id && id === item.id && !known.has(id) && Number.isFinite(lat) &&
      Math.abs(lat) <= 90 && Number.isFinite(lon) && Math.abs(lon) <= 180);
    known.add(id);
    const place = {id, name, lat, lon};
    for (const [field, max] of [['country',120],['countryCode',8],['admin1',120],['timezone',80]]) {
      if (item[field] != null) place[field] = text(item[field], max);
    }
    return place;
  });
  const {homeId, hiddenIds} = value;
  requireValue(hiddenIds.every(id => known.has(id)) && new Set(hiddenIds).size === hiddenIds.length);
  requireValue(homeId === null || (known.has(homeId) && !hiddenIds.includes(homeId)));
  return {places, homeId, hiddenIds:[...hiddenIds]};
}
function version(result) {
  requireValue(/^[0-9a-f]{64}$/.test(result?.sha256) && Number.isSafeInteger(result.bytes) &&
    result.bytes > 0 && result.bytes <= maxBytes);
  return {sha:result.sha256, stamp:result.acceptedRevision ?? null};
}

export function openWeatherLocations(host, owner) {
  const {storage, signal} = host;
  let base, writing = false, generation = 0;
  function check(ctx) {
    if (!owner || signal?.aborted || storage.signedInSubject() !== owner ||
        (ctx && (ctx.owner !== owner || !ctx.valid()))) {
      throw Error('This session ended. Reopen Weather after signing in.');
    }
  }
  async function context() {
    check();
    const ctx = await storage.accountFileContext();
    check(ctx);
    return ctx;
  }
  async function read() {
    const ctx = await context();
    let description;
    try { description = await ctx.files.version(path); }
    catch (error) {
      check(ctx);
      if (error.status === 404) return {value:null, base:{sha:null,stamp:null}};
      throw error;
    }
    check(ctx);
    const expected = version(description);
    const file = await ctx.files.read(path);
    check(ctx);
    if (file.sha256 !== expected.sha || file.data.byteLength !== description.bytes ||
        (file.acceptedRevision ?? null) !== expected.stamp) throw changed();
    let json;
    try { json = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(file.data)); }
    catch { throw Error('Weather Places.json is unreadable. Check the file before saving.'); }
    requireValue(json?.schema === schema && Object.keys(json).length === 4);
    return {value:list(json),base:expected};
  }
  async function load() {
    if (writing) throw Error('Wait for the current save to finish.');
    base = undefined;
    const turn = ++generation;
    const result = await read();
    check();
    if (turn !== generation) throw changed();
    base = result.base;
    return result.value;
  }
  async function save(value) {
    check();
    if (writing) throw Error('Wait for the current save to finish.');
    if (!base) throw Error('Reload places before saving.');
    const payload = JSON.stringify({schema,...list(value)},null,2) + '\n';
    if (new TextEncoder().encode(payload).length > maxBytes) throw Error('Shorten the list of weather places.');
    const before = base;
    writing = true;
    try {
      const ctx = await context();
      const receipt = await ctx.files.write(path,payload,before.sha,{previousRevision:before.stamp,signal});
      check(ctx);
      base = version(receipt);
    } catch (error) {
      // Do not retry any write or take a new revision on behalf of a stale view.
      base = undefined;
      check();
      if (error.status === 409 || error.status === 412) throw changed();
      throw Error('Save could not be confirmed. Reload your places to check before trying again.');
    } finally { writing = false; }
  }

  if (host.commands && signal && !signal.aborted) {
    const unregister = host.commands.register({
      id:'list-weather-places', description:'List visible, saved weather places and the default name for this account.',
      parameters:{}
    }, async args => {
      if (!args || typeof args !== 'object' || Array.isArray(args) || Object.keys(args).length) {
        throw TypeError('List weather places takes no arguments.');
      }
      const {value} = await read();
      check();
      // An inspection cannot refresh an editor's write token. No coordinates,
      // geocoding IDs, hidden places or account details leave the command.
      const items = value?.places.filter(p => !value.hiddenIds.includes(p.id)) ?? [];
      const labels = items.map(place => {
        const duplicates = items.filter(item => item.name.toLowerCase() === place.name.toLowerCase());
        return duplicates.length === 1 ? place.name :
          [place.name, place.admin1, place.country || place.countryCode].filter(Boolean).join(', ');
      });
      const names = labels.map((label,i) => {
        const number = labels.slice(0,i+1).filter(other => other === label).length;
        return labels.indexOf(label) === labels.lastIndexOf(label) ? label : label + ' (' + number + ')';
      });
      return {places:names,home:names[items.findIndex(p => p.id === value?.homeId)] ?? null};
    });
    signal.addEventListener('abort',unregister,{once:true});
  }
  return Object.freeze({load,save});
}
