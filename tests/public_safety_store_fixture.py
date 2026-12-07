"""Create a fictional store using signed Inventory, Property Management and EarthCraft commands."""
import base64
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from playwright.sync_api import sync_playwright
from public_safety_shifts import login


def prepare(page,worker_page,worker,tag):
    name='Training Market '+tag
    site=name+' reception'
    def ident(label):
        return str(uuid5(NAMESPACE_URL,os.environ['WEBOS_VIEWER_ORIGIN']+'/training-store/'+tag+'/'+label))
    def send(app,operation,as_page=page,**data):
        return as_page.evaluate("""async ([op,payload])=>(await serverFileContext()).files.request(op,payload)""",
                             [operation,dict(resource=app,**data)])
    def project(app,label,doc):
        key=ident(label)
        found=send(app,'project-list',after=None)
        while True:
            if row:=next((r for r in found['projects'] if r['id']==key),None):
                return row
            if not found['next']:
                break
            found=send(app,'project-list',after=found['next'])
        encoded=base64.b64encode(json.dumps(dict(doc,projectId=key)).encode()).decode()
        return send(app,'project-save',project=key,title=name+' '+label,expectedRevision=None,data=encoded)

    business=ident('business')
    send('inventory','team-create',business=business,name=name)
    now=datetime.now(timezone.utc)
    stamp=int(now.timestamp()*1000)
    location=dict(id='reception',name='Reception',note='',createdAt=stamp)
    inventory=dict(version=1,app='inventory',files={},photos=[],workspace=dict(restorePoints=[],stocktake=None,takeout=None),
        backup=dict(app='webos-inventory',version=1,exportedAt=stamp,data=dict(products=[],families=[],orders=[],activity=[],
            locations=[location],settings=dict(theme='system',currency='USD',onboarded=True,sampleData=False),snapshots=[],suppliers=[],stocktakes=[])))
    stock=project('inventory','stockroom',inventory)
    invite=ident('stockroom worker')
    send('account-management','business-change',business=business,reference=invite,
         change=dict(action='invite',recipient=worker['username'],kind='appointment',scope=business,assignment='work'))
    send('account-management','business-change',as_page=worker_page,business=business,reference=ident('accept appointment'),
         change=dict(action='answer',invitation=invite,accept=True))
    binding=send('inventory','team-app-share',business=business,item=stock['id'],revision=stock['acceptedRevision'],
                 worker=worker['subject'],permission='read')['project']
    prop=dict(id='market',name=site,type='retail',singleUnit=True,active=True,owners=[],timeZone='America/New_York',
        address=dict(street='Training Market Square',city='Marietta',state='GA',country='United States'),
        coordinates={'latitude':33.9526,'longitude':-84.5499},bankAccountId=None)
    portfolio=project('property-management','premises',dict(app='property-management',version=1,format='property-management-backup',
        exportedAt=now.isoformat(),files={},settings={},collections=dict(properties=[prop],units=[dict(id='floor',name='Sales floor',propertyId='market',marketRent=0)])))
    send('earthcraft','save-store-link',business=business,project=portfolio['id'],book='default',property='market',
         plan=None,stockroom=binding,locations=['reception'])
    places=send('earthcraft','managed-sites')['sites']
    assert any(s['name']==site for s in places)
    return dict(business=name,place=site)


if __name__=='__main__':
    accounts=json.loads(Path(os.environ['PUBLIC_SAFETY_QA_ACCOUNTS']).read_text())
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/snap/chromium/current/usr/lib/chromium-browser/chrome'),
                               args=['--no-sandbox','--disable-dev-shm-usage']) as browser:
            print(json.dumps(prepare(login(browser,accounts['resident']),login(browser,accounts['outside']),accounts['outside'],os.environ['PUBLIC_SAFETY_STORE_TAG'])))
