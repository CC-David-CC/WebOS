"""Run a published replacement and incident handover through separate named WebOS sessions.

Provide WEBOS_VIEWER_ORIGIN, PUBLIC_SAFETY_QA_ACCOUNTS, PUBLIC_SAFETY_STAFFING_CONFIG
(company and site labels). The admin owns that business and site. The three dispatchers
must be its workers and have access to Shifts. Creates an isolated training agency.
"""
import base64
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright


def click(root, name):
    root.get_by_role('button', name=name, exact=True).click()


def launch(page, app):
    page.locator('.app-menu-button').click()
    sections={'Shifts':'People & Projects','Legal Case Management':'Client Services','Fleet':'Assets & Inventory'}
    for label in (('Management',sections[app],app) if app in sections else ('Public Safety',app)):
        page.locator('button.menu-row:visible').filter(has=page.get_by_text(label, exact=True)).click()
    return page.locator('.window.focused')


def login(browser, account):
    page = browser.new_page(viewport={'width':1440,'height':940})
    page.goto(os.environ['WEBOS_VIEWER_ORIGIN'])
    page.locator('button.account').click()
    page.locator('[data-account-action=signin]').click()
    page.get_by_label('Username',exact=True).fill(account['username'])
    page.get_by_label('Password',exact=True).fill(account['password'])
    click(page.locator('.account-form'),'Sign in')
    expect(page.locator('.account-form')).to_have_count(0)
    return page


def panel(page, site=None, week=None):
    click(launch(page,'Shifts'),'Published staffing')
    dialog = page.get_by_role('dialog',name='Published staffing')
    if site:
        click(dialog,'Open '+site+' week of '+week)
    return dialog


def roster(site, team, boundary):
    monday = boundary.date()-timedelta(days=boundary.weekday())
    roles=[dict(id='dispatcher',name='Dispatcher',color=None)]
    employees=[dict(id=key,name=key,role='Dispatcher',active=True) for key in team]
    shifts=[]
    for key,start,end in [('dispatcher',boundary-timedelta(hours=1),boundary),('relief',boundary,boundary+timedelta(hours=1))]:
        shifts.append(dict(id=key,date=str(start.date()),start=start.strftime('%H:%M'),end=end.strftime('%H:%M'),
                           assigneeId=key,role='Dispatcher',note='Dispatch desk',breakMinutes=0))
    return str(monday),dict(app='shifts',version=1,schemaVersion=1,projectId=str(uuid4()),exportedAt=boundary.isoformat(),
                            location={'id':'communications','name':site,'zone':boundary.tzinfo.key},employees=employees,shifts=shifts,
                            settings=dict(roles=roles,publications=[],coverage=[],rules={}),swaps=[],attendance={},availability={})


def create_employer(browser,admin,accounts,agency,team):
    """Establish the business site and accepted work appointments through signed WebOS services."""
    company=agency+' staffing'
    site=agency+' communications'
    business=str(uuid4())
    def send(page,app,operation,**data):
        return page.evaluate("async ([op,payload])=>(await serverFileContext()).files.request(op,payload)",
                             [operation,dict(resource=app,**data)])
    send(admin,'shifts','business-create',business=business,name=company)
    send(admin,'account-management','business-change',business=business,reference=str(uuid4()),change=dict(action='branch',name=site))
    for key in team:
        invite=str(uuid4())
        send(admin,'account-management','business-change',business=business,reference=invite,
             change=dict(action='invite',recipient=accounts[key]['username'],kind='appointment',scope=business,assignment='work'))
        worker=login(browser,accounts[key])
        send(worker,'account-management','business-change',business=business,reference=str(uuid4()),
             change=dict(action='answer',invitation=invite,accept=True))
        worker.context.close()
    return dict(company=company,site=site)


def run(browser):
    accounts=json.loads(Path(os.environ['PUBLIC_SAFETY_QA_ACCOUNTS']).read_text())
    if prior:=os.environ.get('PUBLIC_SAFETY_STAFFING_REOPEN'):
        page=login(browser,accounts['outside'])
        win=launch(page,'Police Dispatch')
        win.locator('[data-op=named-desk]').filter(has_text=prior).click()
        row=win.locator('tr').filter(has_text='Store access check').first
        expect(row).to_contain_text('outside')
        expect(row).to_contain_text('Confirm the store is open')
        win.locator('select[name=tab]').select_option('handovers')
        expect(win.locator('article.police-card').filter(has_text='dispatcher to outside')).to_contain_text('Accepted')
        click(win,'Incident overview')
        view=page.get_by_role('dialog',name='Incident overview')
        dispatch=view.locator('section').filter(has_text='Store access check')
        expect(dispatch).to_contain_text('outside')
        expect(dispatch).to_contain_text('Confirm the store is open')
        print('PASS replacement reopened accepted relief, incident ownership and outstanding action in Dispatch and the WorldOS overview.',flush=True)
        return
    agency='Coverage '+uuid4().hex[:8]
    team=('dispatcher','relief','outside')
    admin=login(browser,accounts['admin'])
    if configured:=os.environ.get('PUBLIC_SAFETY_STAFFING_CONFIG'):
        config=json.loads(Path(configured).read_text())
    else:
        config=create_employer(browser,admin,accounts,agency,team)
    site=config['site']
    desk=launch(admin,'Police Dispatch')
    desk.get_by_text('Provision an agency',exact=True).click()
    form=desk.locator('form:has([data-add])')
    form.locator('[name=name]').first.fill(agency)
    form.locator('[name=profile]').fill('Training communications')
    form.locator('[name=mode]').select_option('training')
    for i,key in enumerate(team):
        if i: form.locator('[data-add=staff]').click()
        row=form.locator('[data-kind=staff]').nth(i)
        row.locator('[name=subject]').fill(accounts[key]['subject'])
        row.locator('[name=actor]').fill(key)
        row.locator('[name=role]').select_option('dispatcher')
    click(form,'Create agency')
    expect(form.locator('output')).to_contain_text('Created agency')

    def start(page):
        win=launch(page,'Police Dispatch')
        page.wait_for_selector('[data-op=named-desk],[data-op=start-shift]')
        if win.locator('[data-op=named-desk]').count():
            win.locator('[data-op=named-desk]').filter(has_text=agency).click()
        win.locator('[data-op=start-shift]').click()
        expect(win.locator('[data-op=end-shift]')).to_be_visible()
        return win

    outgoing=start(login(browser,accounts['dispatcher']))
    incident=outgoing.locator('form[data-action="Open call"]')
    incident.locator('[name=title]').fill('Store access check')
    incident.locator('[name=location]').fill(site)
    incident.locator('button').click()
    note=outgoing.locator('form[data-action=Handoff]')
    note.locator('[name=detail]').fill('Confirm the store is open')
    note.locator('button').click()
    expect(outgoing.locator('tr').filter(has_text='Store access check').first).to_contain_text('dispatcher')

    now=datetime.now(timezone.utc)
    zone=next(ZoneInfo(z) for z in ['UTC','America/New_York','Asia/Tokyo'] if 4<=now.astimezone(ZoneInfo(z)).hour<=19)
    boundary=(now.astimezone(zone)+timedelta(minutes=int(os.environ.get('PUBLIC_SAFETY_RELIEF_LEAD_MINUTES','2')))).replace(second=0,microsecond=0)
    week,document=roster(site,team,boundary)
    # Save a new native draft through the ordinary, signed Shifts project API.
    # Publishing it, changing the roster, and taking responsibility all use the UI.
    title=agency+' duty schedule'
    args=dict(resource='shifts',project=document['projectId'],title=title,expectedRevision=None,
              data=base64.b64encode(json.dumps(document).encode()).decode())
    admin.evaluate("async args=>(await serverFileContext()).files.request('project-save',args)",args)
    scheduler=panel(admin)
    click(scheduler,'Publish a roster to staff')
    def field(name):
        if name in ('Publication note','Week starting Monday'):
            return scheduler.get_by_label(name,exact=True)
        return scheduler.get_by_role('combobox',name=name,exact=True)
    field('Business').select_option(label=config['company'])
    field('Business site').select_option(label=site)
    field('Saved roster').select_option(label=title)
    field('Roster site').select_option(label=site)
    field('Week starting Monday').fill(week)
    for key in team:
        field('Account for '+key).select_option(accounts[key]['subject'])
    field('Publication note').fill('Scheduled coverage')
    click(scheduler,'Publish staffing week')
    expect(scheduler.get_by_role('status')).to_have_text('Staffing week published.')
    click(scheduler,'Close')

    manager=launch(admin,'Police Dispatch')
    manager.get_by_text('Dispatch coverage from Shifts',exact=True).click()
    cfg=manager.locator('form:has([name=board])')
    cfg.locator('[name=agency]').select_option(label=agency+' · training')
    cfg.locator('[name=board]').select_option(label=site+' · '+week)
    cfg.locator('[name=duty]').fill('Dispatcher')
    click(cfg,'Link published coverage')
    expect(cfg.locator('output')).to_have_text('Published staffing board linked.')
    outgoing.locator('[data-op=end-shift]').click()
    expect(outgoing.locator('[data-op=start-shift]')).to_be_visible()
    print('Roster published, linked, and the outgoing dispatcher ended duty.',flush=True)

    relieved=login(browser,accounts['relief'])
    swap=panel(relieved,site,week)
    swap.get_by_role('combobox',name='Request type',exact=True).select_option('swap')
    swap.get_by_role('combobox',name='My scheduled shift',exact=True).select_option('relief')
    swap.get_by_role('combobox',name='Proposed receiving worker',exact=True).select_option('outside')
    swap.get_by_label('Request note').fill('Request replacement at the desk')
    click(swap,'Send staffing request')
    expect(swap.get_by_role('status')).to_have_text('Staffing request saved.')
    click(swap,'Close')
    replacement=login(browser,accounts['outside'])
    consent=panel(replacement,site,week)
    click(consent,'Accept swap')
    expect(consent.get_by_role('status')).to_have_text('Swap response saved.')
    click(consent,'Close')
    decision=panel(admin,site,week)
    decision.get_by_label('Decision note').fill('Replacement confirmed')
    click(decision,'Approve and publish revision')
    expect(decision.get_by_role('status')).to_have_text('Approved revision published.')
    print('Replacement consented and the scheduler published the swap.',flush=True)

    old=start(relieved)
    old.locator('select[name=tab]').select_option('handovers')
    offer=old.locator('article.police-card').filter(has_text='dispatcher to outside')
    expect(offer).to_contain_text('published revision 2')
    expect(offer.locator('form')).to_have_count(0)
    new=start(replacement)
    board=new.locator('tr').filter(has_text='Store access check').first
    expect(board).to_contain_text('dispatcher · off duty')
    expect(board).to_contain_text('Confirm the store is open')
    new.locator('select[name=tab]').select_option('handovers')
    while datetime.now(zone)<boundary:
        replacement.wait_for_timeout(1000)
    new.locator('[data-op=refresh]').click()
    accept=new.locator('form[data-action="Accept shift handover"]')
    accept.locator('button').click()
    expect(new.locator('article.police-card').filter(has_text='dispatcher to outside')).to_contain_text('Accepted')
    new.locator('select[name=tab]').select_option('board')
    expect(board).to_contain_text('outside')
    expect(board).to_contain_text('Confirm the store is open')
    print('Reopen agency',agency,flush=True)
    print('PASS approved Shifts swap, original recipient excluded, outgoing ownership retained, replacement accepted and found the outstanding action.',flush=True)


if __name__=='__main__':
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/snap/chromium/current/usr/lib/chromium-browser/chrome'),
                               args=['--no-sandbox','--disable-dev-shm-usage']) as b:
            try:
                run(b)
            except Exception:
                for context in b.contexts:
                    for page in context.pages:
                        for dialog in page.locator('dialog[open]').all():
                            print('Staffing panel:',dialog.inner_text()[:2200],flush=True)
                raise
