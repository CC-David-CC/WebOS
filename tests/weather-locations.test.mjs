import assert from 'node:assert/strict';
import test from 'node:test';
import {createHash} from 'node:crypto';
import {openWeatherLocations} from '../assembly/viewer/weather-locations.mjs';

const saved = {places:[
  {id:'rome-it',name:'Rome',lat:41.9028,lon:12.4964,country:'Italy'},
  {id:'rome-us',name:'Rome',lat:34.26,lon:-85.16,admin1:'Georgia'},
  {id:'other',name:'Atlanta',lat:33.75,lon:-84.39}
],homeId:'rome-us',hiddenIds:['other']};
const hash = data => createHash('sha256').update(data).digest('hex');
function fixture() {
  let record, serial = 0, writes = 0, owner = 'qa', status, failAfterWrite, failRead;
  const files = {
    async version(name) {
      assert.equal(name,'Weather Places.json');
      if (status || !record) throw Object.assign(Error('Unavailable'),{status:status || 404});
      return record.meta;
    },
    async read(name) {
      if (failRead) throw Object.assign(Error('Unavailable'),{status:404});
      return {...await files.version(name),data:record.data};
    },
    async write(name, payload, previous, options) {
      assert.equal(name,'Weather Places.json');
      assert.ok(options.signal);
      if (previous !== (record?.meta.sha256 ?? null) ||
          options.previousRevision !== (record?.meta.acceptedRevision ?? null)) {
        throw Object.assign(Error('Stale'),{status:409});
      }
      writes++;
      put(payload);
      if (failAfterWrite) throw Error('Response interrupted');
      return record.meta;
    }
  };
  function put(payload) {
    const data = new TextEncoder().encode(payload);
    record = {data,meta:{bytes:data.byteLength,sha256:hash(data),acceptedRevision:'version.'+(++serial)}};
  }
  function window() {
    const abort = new AbortController();
    let inspect;
    const host = {
      storage: {signedInSubject:()=>owner,accountFileContext:async()=>({owner,files,valid:()=>owner==='qa'})},
      signal:abort.signal,
      commands:{register(spec,fn) {
        assert.equal(spec.id,'list-weather-places'); inspect=fn;
        return ()=>{inspect=undefined;};
      }}
    };
    return {...openWeatherLocations(host,'qa'),command:()=>inspect,close:()=>abort.abort()};
  }
  return {window,put,writes:()=>writes,body:()=>new TextDecoder().decode(record.data),
    deny:()=>{status=403;},end:()=>{owner='other';},lostReply:()=>{failAfterWrite=true;},
    disappear:()=>{failRead=true;}};
}

test('a fresh account starts without a write, then either app can reopen the ordered list',async()=>{
  const f=fixture(),weather=f.window(),maps=f.window();
  assert.equal(await weather.load(),null);
  assert.equal(f.writes(),0);
  await weather.save({...saved,keys:{unrelated:'private'}});
  assert.deepEqual(await maps.load(),saved);
  assert.doesNotMatch(f.body(),/private/);
  await maps.save({places:[],homeId:null,hiddenIds:[]});
  assert.deepEqual((await weather.load()).places,[]);
});

test('reading through a command never updates the write revision of another view',async()=>{
  const f=fixture(),a=f.window(),b=f.window();
  await Promise.all([a.load(),b.load()]);
  await a.save(saved);
  assert.deepEqual(await b.command()({}),{places:['Rome, Italy','Rome, Georgia'],home:'Rome, Georgia'});
  await assert.rejects(b.command()({target:'another'}),TypeError);
  await assert.rejects(b.save(saved),/another window/);
  await assert.rejects(b.save(saved),/Reload/);
  await b.load();
  f.put(f.body()); // same bytes, new accepted revision
  await assert.rejects(b.save(saved),/another window/);
  assert.equal(f.writes(),1);
  b.close(); assert.equal(b.command(),undefined);
  await assert.rejects(b.load(),/session ended/);
});

test('tampered or oversized files and read errors never become a new empty account',async()=>{
  const f=fixture(),a=f.window();
  for (const input of ['{','{}','x'.repeat(256*1024+1)]) {
    f.put(input); await assert.rejects(a.load()); await assert.rejects(a.save(saved),/Reload/);
  }
  f.put('{}'); f.disappear();
  await assert.rejects(a.load(),/Unavailable/);
  f.deny(); await assert.rejects(a.load(),/Unavailable/);
  assert.equal(f.writes(),0);
});

test('invalid coordinates, repeated IDs and hidden defaults cannot be saved',async()=>{
  const f=fixture(),a=f.window();
  await a.load();
  for (const patch of [{places:[saved.places[0],saved.places[0]]},{homeId:'unknown'},
    {hiddenIds:['rome-us']},{hiddenIds:['other','other']},{places:[{...saved.places[0],lat:100}]},
    {places:new Array(101).fill(saved.places[0])}]) {
    await assert.rejects(a.save({...saved,...patch}));
  }
  assert.equal(f.writes(),0);
});

test('an interrupted confirmation requires a reload, never an automatic write',async()=>{
  const f=fixture(),a=f.window();
  await a.load();f.lostReply();
  await assert.rejects(a.save(saved),/could not be confirmed/);
  await assert.rejects(a.save(saved),/Reload/);
  assert.equal(f.writes(),1);
  assert.deepEqual(await a.load(),saved);
  f.end();
  await assert.rejects(a.load(),/session ended/);
  await assert.rejects(a.save(saved),/session ended/);
});
