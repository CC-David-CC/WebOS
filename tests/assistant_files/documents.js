// Simulated account mirror and picker. Real mounted apps own their commands.
window.officeFixture = {
  supports: id => ['document-editor','spreadsheet'].includes(id),
  attach(host) {
    const items = new Map();
    const put = (path, data) => {
      const row = {data,version:crypto.randomUUID(),status:'synced'};
      items.set(path, row);
      return row;
    };
    for (const key of ['North','South']) {
      const name = '/'+key+'/Budget';
      const report = {format:'codi-document/1',document:{type:'doc',content:[
        {type:'paragraph',content:[{type:'text',text:'Report '+key}]}]}};
      const workbook = {format:'codi-spreadsheet/1',sheets:[{
        name:'Costs',data:[['Expense '+key,4,46374]],
        xlsx:{date1904:false,cells:[{row:0,column:2,type:'n',format:'yyyy-mm-dd'}]}
      }]};
      for (const [ext,item] of [['.codidoc',report],['.codisheet',workbook]]) {
        put(name+ext, new TextEncoder().encode(JSON.stringify(item)));
      }
    }
    const files = {
      async read(path) {
        if (!items.has(path)) throw Error('File not found.');
        return items.get(path);
      },
      async stat(path) { return this.read(path); },
      async write(path,data,expected) {
        if (expected !== null || items.has(path)) throw Error('Unexpected overwrite');
        state.writes++;
        return put(path,data);
      },
      subscribe(){return ()=>{};}
    };
    const context = {files,valid:()=>true,owner,storage:'mirror',path:p=>p.startsWith('/')?p:'/'+p};
    host.storage = {...host.storage,mirrorFileContext:async()=>context,
      pickFile:()=>new Promise(resolve=>{state.picker=resolve;})};
    const appInput=(label,value)=>{
      const input=make('input');
      input.value=value;
      input.setAttribute('aria-label',label);
      return input;
    };
    host.ui = {...host.ui,make,appInput,textButton};
    host.onDispose=callback=>host.signal.addEventListener('abort',callback,{once:true});
  }
};
