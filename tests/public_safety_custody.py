"""Exercise referral privacy and the unavailable-authority path in the actual desktop."""
import json
import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from public_safety_shifts import click, launch, login


def open_custody(page, agency):
    win=launch(page,'Custody Management')
    jurisdiction=win.locator('select[name=agency]')
    jurisdiction.select_option(label=agency+' · training')
    expect(win.locator('.custody-management')).to_have_attribute('aria-busy','false')
    return win


def run(browser):
    accounts=json.loads(Path(os.environ['PUBLIC_SAFETY_QA_ACCOUNTS']).read_text())
    prior=os.environ.get('PUBLIC_SAFETY_CUSTODY_REOPEN')
    agency=prior or 'Intake '+uuid4().hex[:8]
    if prior:
        from_field=open_custody(login(browser,accounts['officer']),agency)
        expect(from_field.locator('article')).to_contain_text('Admission declined')
        desk=open_custody(login(browser,accounts['clerk']),agency)
        expect(desk.locator('article')).to_contain_text('Admission declined')
        click(desk,'Incident overview')
        view=desk.get_by_role('dialog',name='Incident overview')
        expect(view.locator('section')).to_have_count(1)
        expect(view).to_contain_text('Admission declined')
        expect(view).to_contain_text('Referring desk')
        print('PASS fresh named referring and facility sessions reopened the same admission decision, including scoped WorldOS overview.')
        return

    admin=launch(login(browser,accounts['admin']),'Police Dispatch')
    admin.get_by_text('Provision an agency',exact=True).click()
    f=admin.locator('form:has([data-add])')
    f.locator('[name=name]').first.fill(agency)
    f.locator('[name=profile]').fill('Facility coordination')
    staff=f.locator('[data-kind=staff]')
    staff.locator('[name=actor]').fill('Field')
    staff.locator('[name=role]').select_option('officer')
    staff.locator('[name=subject]').fill(accounts['officer']['subject'])
    for i,(facility,key) in enumerate([('Intake centre','clerk'),('Receiving centre','partner')]):
        f.locator('[data-add=facilityDesks]').click()
        row=f.locator('[data-kind=facilityDesks]').nth(i)
        row.locator('[name=facility]').fill(facility)
        row.locator('[name=subject]').fill(accounts[key]['subject'])
    click(f,'Create agency')
    expect(f.locator('output')).to_contain_text('Created agency')
    officer=login(browser,accounts['officer'])
    field=launch(officer,'Police Dispatch')
    field.locator('[data-op=named-desk]').filter(has_text=agency).click()
    field.locator('[data-op=start-shift]').click()
    issue=field.locator('form[data-action="Open field incident"]')
    issue.locator('[name=title]').fill('Store-van referral')
    issue.locator('[name=location]').fill('Store reception')
    issue.locator('[name=detail]').fill('Person referred from the incident')
    issue.locator('button').click()
    expect(field.locator('output').last).to_contain_text('saved')
    desk=open_custody(officer,agency)
    desk.get_by_text('Enter a referral by reference',exact=True).click()
    referral=desk.locator('[data-command=Refer]')
    referral.locator('[name=person]').fill(accounts['resident']['subject'])
    referral.locator('[name=facility]').select_option(label='Intake centre')
    referral.locator('[name=order]').fill(str(uuid4()))
    click(referral,'Refer')
    expect(desk.locator('output')).to_contain_text('Refer saved')
    recipient=open_custody(login(browser,accounts['clerk']),agency)
    expect(recipient.locator('article')).to_contain_text('Receiving facility to verify admission authority')
    admit=recipient.locator('[data-command=Admit]')
    admit.locator('[name=reason]').fill('Order presented for verification')
    click(admit,'Admit')
    expect(recipient.locator('output')).to_contain_text('has not verified this admission order')
    expect(recipient.locator('[data-command="Assign housing"]')).to_have_count(0)
    unrelated=open_custody(login(browser,accounts['partner']),agency)
    expect(unrelated.locator('main')).to_contain_text('No referrals for this desk.')
    decline=recipient.locator('[data-command="Decline admission"]')
    decline.locator('[name=reason]').fill('Issuing authority could not verify the admission order')
    click(decline,'Decline admission')
    expect(recipient.locator('output')).to_contain_text('Decline admission saved')
    click(desk,'Refresh')
    expect(desk.locator('article')).to_contain_text('Admission declined')
    print('Reopen agency',agency)
    print('PASS field referral, receiving facility visibility, unrelated facility isolation, unverified authority denial, and shared refusal.')


if __name__=='__main__':
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/snap/chromium/current/usr/lib/chromium-browser/chrome'),
                               args=['--no-sandbox','--disable-dev-shm-usage']) as browser:
            run(browser)
