export async function showIncidentOverview(root,load) {
  if (root.querySelector('[data-incident-overview]')) return;
  const dialog = document.createElement('dialog');
  dialog.dataset.incidentOverview='';
  dialog.setAttribute('aria-label','Incident overview');
  const heading = document.createElement('h2');
  heading.textContent='Incident overview';
  const body = document.createElement('main');
  const close = document.createElement('button');
  close.textContent='Close';
  close.onclick=()=>dialog.close();
  const refresh = document.createElement('button');
  refresh.textContent='Refresh overview';
  async function render() {
    refresh.disabled=true;
    body.textContent='Loading…';
    try {
      const {rows}=await load();
      if (!dialog.open) return;
      body.replaceChildren();
      if (!rows.length) body.textContent='No incident work is visible to this desk.';
      for (const row of rows) {
        const entry=document.createElement('section');
        const title=document.createElement('h3');
        title.textContent=row.domain+(row.incident ? ' · Incident '+row.incident : '');
        entry.append(title);
        const list=document.createElement('dl');
        for (const [label,value] of [['Last confirmed',row.what],['Recorded',row.at],['Responsible now',row.who],['Outstanding action',row.action]]) {
          const term=document.createElement('dt'), detail=document.createElement('dd');
          term.textContent=label;detail.textContent=value;list.append(term,detail);
        }
        entry.append(list);body.append(entry);
      }
    } catch (error) {
      body.textContent=error.message;
    } finally { refresh.disabled=false; }
  }
  refresh.onclick=render;
  dialog.append(heading,close,refresh,body);
  dialog.addEventListener('close',()=>dialog.remove(),{once:true});
  root.append(dialog);dialog.showModal();await render();
}
