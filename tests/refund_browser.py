"""Chromium against a disposable PostgreSQL database via the fixture's stdio."""
import json
import os
from pathlib import Path
import subprocess
import sys
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1] / 'apps'
origin = 'https://fixture.invalid/'
shell = """<style>body{height:100vh;margin:0}</style><script type=module>
import {mount} from './app.mjs';
const user = location.search.slice(1);
const storage={signedInSubject:()=>user,accountFileContext:async()=>({valid:()=>true,
 files:{request:(op,args)=>op==='self'?{username:user,subject:user,billingReview:true,
 permissions:user==='treasurer'?['billing.review']:[]}:invoke(user,op,args)}})};
document.body.append(mount({storage}).element);
</script>"""


def serve(route):
    path = route.request.url.removeprefix(origin).split('?')[0]
    if path in ('ledger/','account-management/'):
        route.fulfill(body=shell, content_type='text/html')
    elif (root/path).resolve().is_relative_to(root) and path.endswith(('.mjs','.css')):
        route.fulfill(path=root/path,content_type='text/css' if path.endswith('.css') else 'text/javascript')
    else:
        route.abort()


def rpc(*fields):
    print(json.dumps(fields),file=proc.stdin,flush=True)
    return json.loads(proc.stdout.readline())


def button(name):
    return page.get_by_role('button',name=name,exact=True)


def open_bill(admin):
    page.goto(origin+'account-management/?'+('treasurer' if admin else 'meterqa'))
    button('Billing review' if admin else 'Billing').click()
    if admin:
        page.get_by_label('Show',exact=True).select_option('all')
    page.locator('.billing-entries button').first.click()
    expect(page.locator('section > .billing-facts')).to_be_visible()


with subprocess.Popen(sys.argv[1:],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
    for line in proc.stdout:
        if line.strip()=='ready':
            break
    else:
        raise RuntimeError('Test database did not start')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chromium',executable_path=os.environ.get('BROWSER_BIN'),chromium_sandbox=True)
        page=browser.new_page(viewport={'width':390,'height':820})
        page.set_default_timeout(5000)
        page.expose_function('invoke',rpc)
        page.route('**/*',serve)
        open_bill(True)
        for val,net in [('200','800'),('150','650')]:
            page.get_by_label('Action',exact=True).select_option('partial')
            amount=page.get_by_label('Refund amount in whole CC')
            amount.fill('1001')
            reason=page.get_by_label('Explanation visible to the customer')
            reason.fill('Correcting a duplicate amount')
            button('Preview').click()
            expect(page.get_by_role('status')).to_contain_text('Enter a whole amount')
            amount.fill('1')
            button('Preview').click()
            confirm=button('Confirm partial refund')
            expect(confirm).to_be_visible()
            amount.fill(val)
            expect(confirm).to_have_count(0)
            button('Preview').click()
            expect(page.locator('.billing-preview')).to_contain_text('net charge will be '+net+' CC')
            confirm.click()
            expect(page.locator('section > .billing-facts')).to_contain_text('Net charge'+net+' CC')
        open_bill(False)
        expect(page.locator('section > .billing-facts')).to_contain_text('Total refunded350 CC')
        expect(page.locator('.billing-event')).to_have_count(2)
        assert 'treasurer' not in page.locator('main').inner_text()
        assert page.locator('main').evaluate('el=>el.scrollWidth<=el.clientWidth')
        page.goto(origin+'ledger/?meterqa')
        expect(page.get_by_text('Refunded 350 CC · Net charge 650 CC',exact=True)).to_be_visible()
        page.goto(origin+'ledger/?treasurer')
        button('CodiCoin Treasury').click()
        expect(page.get_by_text('Use Billing review',exact=False)).to_be_visible()
        expect(button('Review reversal for gpu:fixture')).to_have_count(0)
        open_bill(True)
        page.get_by_label('Action',exact=True).select_option('reverse')
        page.get_by_label('Explanation visible to the customer').fill('Return the remaining credits')
        button('Preview').click()
        button('Confirm refund remaining balance').click()
        expect(page.locator('section > .billing-facts')).to_contain_text('Net charge0 CC')
        open_bill(False)
        expect(page.locator('.billing-event')).to_have_count(3)
        expect(page.locator('section > .billing-facts')).to_contain_text('Total refunded1,000 CC')
        browser.close()
        print('PASS two partial refunds and final balance, customer history, payer and Treasury statements')
    proc.stdin.close()
    assert proc.wait(timeout=35)==0
