"""Exercise signed order, transport and facility desks in an isolated training agency."""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

from playwright.sync_api import expect, sync_playwright
from public_safety_shifts import click, launch, login
from public_safety_custody import open_custody


def native(page, agency, app, title):
    click(launch(page,app),title)
    dialog=page.get_by_role('dialog',name=title)
    dialog.locator('select[name=agency]').select_option(label=agency+' · training')
    return dialog


def submit(root, action, **fields):
    form=root.locator('form').filter(has=root.page.get_by_role('button',name=action,exact=True))
    for key,value in fields.items():
        control=form.locator('[name='+key+']')
        if control.evaluate("el=>el.tagName")== 'SELECT':
            control.select_option(value=value)
        else:
            control.fill(value)
    click(form,action)


def expect_custody_denial(receiver, agency_name, owner, episode, transfer=None):
    """Check the independent training gateway while an unavailable action is hidden."""
    agency=receiver.locator('select[name=agency]').input_value()
    return receiver.page.evaluate("""async ({agency,name,owner,episode,transfer})=>{
        const ctx=await serverFileContext();
        async function request(operation,fields={}) {
            if (!ctx.valid() || ctx.owner!==owner) throw Error('Receiving account changed');
            const result=await ctx.files.request(operation,{resource:'custody-management',agency,...fields});
            if (!ctx.valid()) throw Error('Receiving session changed');
            return result;
        }
        const {desks}=await request('desks');
        if (!desks.some(d=>d.id===agency && d.name===name && d.mode==='training'))
            throw Error('Expected the isolated training desk');
        const state=await request('state');
        const row=state.episodes.find(e=>e.id===episode);
        const staffed=id=>state.facilities.some(f=>f.id===id && f.staffed);
        if (!row?.admitted || row.released_at || row.returning_job) throw Error('Expected an open episode');
        let action,data,expected;
        if (transfer!==null) {
            if (row.transfer!==transfer || !staffed(row.receiver) || row.sender!==row.responsible ||
                !row.job_accepted || !row.transport_job || row.transport_stage!=='collected')
                throw Error('Expected the collected trip at its receiving desk');
            action='Accept transfer';
            data={episode,transfer,reason:'Check arrival'};
            expected='Logistics must confirm arrival for this transport job.';
        } else {
            const orders=state.orders.filter(o=>o.episode===episode && o.purpose==='release');
            if (!staffed(row.responsible) || row.transfer || orders.length!==1 ||
                !row.items.some(i=>i.receipt===null && i.description==='Keys'))
                throw Error('Expected an issued order and the outstanding item');
            action='Release';
            data={episode,order:orders[0].id};
            expected='Account for every held item before release.';
        }
        const result=await request('command',{action,data,mutation:crypto.randomUUID()});
        if (result?.error!==expected) throw Error('Missing expected custody denial: '+expected);
        const after=(await request('state')).episodes.find(e=>e.id===episode);
        if (!after || after.responsible!==row.responsible || after.released_at ||
            after.transfer!==row.transfer || JSON.stringify(after.history)!==JSON.stringify(row.history))
            throw Error('Custody changed after a rejected command');
        return data.order??null;
    }""",dict(agency=agency,name=agency_name,owner=owner,episode=episode,transfer=transfer))


def run(browser):
    accounts=json.loads(Path(os.environ['PUBLIC_SAFETY_QA_ACCOUNTS']).read_text())
    pages={}
    def session(key):
        if key not in pages:
            pages[key]=login(browser,accounts[key])
        return pages[key]
    prior=os.environ.get('PUBLIC_SAFETY_TRANSPORT_REOPEN')
    agency=prior or 'Custody '+uuid4().hex[:8]
    if not prior:
        win=launch(session('admin'),'Police Dispatch')
        win.get_by_text('Provision an agency',exact=True).click()
        f=win.locator('form:has([data-add])')
        f.locator('[name=mode]').select_option('training')
        f.locator('[name=name]').first.fill(agency)
        f.locator('[name=profile]').fill('Two facilities with independent Legal and Fleet desks')
        specs=[('staff','officer',{'actor':'Field','role':'officer'}),('facilityDesks','clerk',{'facility':'Intake centre'}),
               ('facilityDesks','partner',{'facility':'Receiving centre'}),('issuingDesks','supervisor',{}),
               ('transportDesks','dispatcher',{'duty':'coordinator'}),('transportDesks','relief',{'duty':'driver'})]
        for kind,key,fields in specs:
            if kind!='staff':
                f.locator('[data-add='+kind+']').click()
            row=f.locator('[data-kind='+kind+']').last
            row.locator('[name=subject]').fill(accounts[key]['subject'])
            for field,value in fields.items():
                ctl=row.locator('[name='+field+']')
                if field in ('role','duty'):
                    ctl.select_option(value)
                else:
                    ctl.fill(value)
        click(f,'Create agency')
        expect(f.locator('output')).to_contain_text('Created agency')
        print('Agency',agency,flush=True)
        field=launch(session('officer'),'Police Dispatch')
        field.locator('[data-op=named-desk]').filter(has_text=agency).click()
        field.locator('[data-op=start-shift]').click()
        issue=field.locator('form[data-action="Open field incident"]')
        for key,value in [('title','Store-van referral'),('location','Store reception'),('detail','Request legal review of the incident')]:
            issue.locator('[name='+key+']').fill(value)
        issue.locator('button').click()
        expect(field.locator('output').last).to_contain_text('saved')
    legal=native(session('supervisor'),agency,'Legal Case Management','Custody orders')
    sender=open_custody(session('clerk'),agency)
    receiver=open_custody(session('partner'),agency)
    dispatch=native(session('dispatcher'),agency,'Fleet','Person transport')
    driver=native(session('relief'),agency,'Fleet','Person transport')
    if not prior:
        outsider=session('outside')
        refused=outsider.evaluate("""async agency=>{
            try { await (await serverFileContext()).files.request('order-state',{resource:'legal-case-management',agency});return false; }
            catch(error) { return [403,404].includes(error.status); }
        }""",legal.locator('select[name=agency]').input_value())
        assert refused, 'Unassigned account reached the issuing desk'
        field=open_custody(session('officer'),agency)
        expires=(datetime.now()+timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        incident=legal.locator('[name=incident] option').last.get_attribute('value')
        def issue_admission(reason):
            submit(legal,'Issue admission order',incident=incident,person=accounts['resident']['subject'],expires=expires,reason=reason)
            expect(legal.locator('article').filter(has_text=reason)).to_contain_text('Valid')
        def refer():
            click(field,'Refresh')
            issued=field.locator('form[data-command=Refer]:has(input[type=hidden][name=order])')
            issued.locator('select').select_option(label='Intake centre')
            click(issued,'Refer')
            expect(field.locator('output')).to_contain_text('Refer saved')
            click(sender,'Refresh')
        issue_admission('Initial order')
        refer()
        submit(legal.locator('article').filter(has_text='Initial order'),'Revoke order',reason='Correct the issuing decision')
        expect(legal.locator('article').filter(has_text='Initial order')).to_contain_text('Revoked')
        submit(sender,'Admit',reason='Verify the presented order')
        expect(sender.locator('output')).to_contain_text('has not verified')
        submit(sender,'Decline admission',reason='Issuing desk revoked the order')
        expect(sender.locator('output')).to_contain_text('Decline admission saved')
        issue_admission('Reviewed second order')
        refer()
        submit(sender,'Admit',reason='Verified with issuing desk')
        expect(sender.locator('output')).to_contain_text('Admit saved')
        submit(sender,'Assign housing',housing='Intake room')
        expect(sender.locator('output')).to_contain_text('Assign housing saved')
        submit(sender,'Receive item',description='Keys')
        expect(sender.locator('output')).to_contain_text('Receive item saved')
        submit(sender,'Record visit',visitor='Training visitor')
        expect(sender.locator('output')).to_contain_text('Record visit saved')
        def transport(reason):
            submit(sender,'Request transfer',reason=reason)
            expect(sender.locator('output')).to_contain_text('Request transfer saved')
            click(dispatch,'Refresh')
            trip=dispatch.locator('article').filter(has_text=reason)
            submit(trip,'Assign transport',driver=accounts['relief']['subject'],reason='Booked '+reason)
            expect(trip).to_contain_text('assigned')
            request_id=trip.get_attribute('data-transfer')
            fleet_agency=dispatch.locator('select[name=agency]').input_value()
            retry=session('dispatcher').evaluate('''async ([agency,transfer,driver,reason])=>{
                const files=(await serverFileContext()).files;
                const state=await files.request('transport-state',{resource:'fleet',agency});
                const job=state.requests.find(r=>r.id===transfer).job;
                const fields={resource:'fleet',agency,transfer,driver,reason,target:job};
                const replay=await files.request('transport-dispatch',fields);
                try { await files.request('transport-dispatch',{...fields,reason:'Conflicting instructions'}); }
                catch(error) { return replay.job===job && error.status===409; }
                return false;
            }''',[fleet_agency,request_id,accounts['relief']['subject'],'Booked '+reason])
            assert retry, 'Fleet must deduplicate the job and reject conflicting instructions'
            click(driver,'Refresh')
            assigned=driver.locator('article').filter(has_text=reason)
            submit(assigned,'Confirm collection',reason='Collected at intake')
            expect(assigned).to_contain_text('collected')
            return assigned,request_id

        def refresh_receiver():
            click(receiver,'Refresh')
            expect(receiver.locator('.custody-management')).to_have_attribute('aria-busy','false')
            expect(receiver.locator('output')).to_have_text('Desk updated.')

        def pending_offer(transfer):
            refresh_receiver()
            offer=receiver.locator('form[data-command="Refuse transfer"]')
            expect(offer).to_be_visible()
            expect(offer.locator('input[name=transfer]')).to_have_value(transfer)
            episode=str(UUID(offer.locator('input[name=episode]').input_value()))
            entry=receiver.locator('article[data-episode="'+episode+'"]')
            expect(entry).to_contain_text('Assigned Fleet driver to confirm arrival')
            expect(entry).to_contain_text('Acceptance requires a confirmed arrival')
            expect(entry.locator('[data-command="Accept transfer"]')).to_have_count(0)
            return episode,entry

        first,first_id=transport('First trip')
        pending_offer(first_id)
        submit(receiver,'Refuse transfer',reason='No placement available')
        expect(receiver.locator('output')).to_contain_text('Refuse transfer saved')
        click(sender,'Refresh')
        waiting=sender.locator('article').filter(has_text='Fleet driver to return')
        expect(waiting).to_contain_text('Intake centre')
        expect(waiting.locator('[data-command="Request transfer"]')).to_have_count(0)
        click(driver,'Refresh')
        submit(first,'Confirm return',reason='Returned to intake')
        expect(first).to_contain_text('returned')
        click(sender,'Refresh')
        second,second_id=transport('Second trip')
        episode,entry=pending_offer(second_id)
        owner=accounts['partner']['subject']
        expect_custody_denial(receiver,agency,owner,episode,second_id)
        pending_offer(second_id)
        submit(second,'Confirm arrival',reason='Arrived at receiving desk')
        expect(second).to_contain_text('arrived')
        refresh_receiver()
        accept=entry.locator('form[data-command="Accept transfer"]')
        expect(accept).to_be_visible()
        expect(accept.locator('input[name=transfer]')).to_have_value(second_id)
        submit(entry,'Accept transfer',reason='Accepted at the receiving desk')
        expect(receiver.locator('output')).to_contain_text('Accept transfer saved')
        click(legal,'Refresh')
        submit(legal,'Issue release order',expires=expires,reason='Authorized release after review')
        expect(legal.locator('article').filter(has_text='Authorized release')).to_contain_text('Valid')
        refresh_receiver()
        expect(entry.locator('[data-command="Accept transfer"]')).to_have_count(0)
        expect(entry).to_contain_text('Record a return receipt for every held item before release.')
        release=entry.locator('form[data-command="Release"]')
        held=entry.locator('form[data-command="Return item"]')
        expect(release).to_have_count(0)
        expect(held).to_contain_text('Keys')
        order=expect_custody_denial(receiver,agency,owner,episode)
        refresh_receiver()
        expect(release).to_have_count(0)
        expect(held).to_contain_text('Keys')
        submit(entry,'Return item',receipt='Signed receipt for keys')
        expect(receiver.locator('output')).to_contain_text('Return item saved')
        expect(held).to_have_count(0)
        expect(release).to_be_visible()
        expect(release.locator('select[name=order]')).to_have_value(order)
        submit(entry,'Release')
        expect(receiver.locator('output')).to_contain_text('Release saved')
    for desk in (sender,receiver):
        click(desk,'Refresh')
        released=desk.locator('article').filter(has=desk.page.get_by_text('Released',exact=True))
        expect(released).to_have_count(1)
        expect(released.locator('form')).to_have_count(0)
        expect(released.locator('summary')).to_have_text('Episode history')
        click(desk,'Incident overview')
        overview=desk.get_by_role('dialog',name='Incident overview')
        expect(overview).to_contain_text('Released')
    click(driver,'Refresh')
    expect(driver.locator('article').filter(has_text='First trip')).to_contain_text('returned')
    expect(driver.locator('article').filter(has_text='Second trip')).to_contain_text('Receiving facility accepted')
    expect(legal.locator('article').filter(has_text='Initial order')).to_contain_text('Revoked')
    print('Reopen agency',agency)
    print('PASS both facilities, Legal and Fleet agree on revoked authority, returned trip, accepted transfer and release.')

if __name__=='__main__':
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/snap/chromium/current/usr/lib/chromium-browser/chrome'),
                               args=['--no-sandbox','--disable-dev-shm-usage']) as browser:
            run(browser)
