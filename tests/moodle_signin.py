"""Test direct and desktop login with a registered training account and a fresh browser.

Set WEBOS_VIEWER_ORIGIN and MOODLE_QA_ACCOUNT_FILE (JSON containing username and password).
The first successful launch provisions the account's ordinary Moodle profile.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

base = os.environ['WEBOS_VIEWER_ORIGIN'].rstrip('/')
account = json.loads(Path(os.environ['MOODLE_QA_ACCOUNT_FILE']).read_text())
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    context = browser.new_context()
    page = context.new_page()
    page.goto(base+'/moodle/login/index.php?loginredirect=0')
    expect(page.locator('#login input[name=password]')).to_be_visible()
    page.goto(base+'/moodle/login/index.php')
    username = page.get_by_label('WebOS username')
    password = page.get_by_label('Password', exact=True)
    submit = page.get_by_role('button', name='Sign in with WebOS')
    username.fill('classroom-qa-'+uuid4().hex)
    password.fill('invalid')
    submit.click()
    expect(page.get_by_role('status')).to_contain_text('Sign-in failed', timeout=20000)
    username.fill(account['username'])
    password.fill(account['password'])
    submit.click()
    page.wait_for_url('**/my/courses.php', timeout=30000)
    expect(page.locator('body')).to_contain_text('My courses')
    page.close()
    context.clear_cookies(name='MoodleSessionClassroom')
    page = context.new_page()
    page.goto(base+'/moodle/calendar/view.php?view=month')
    page.get_by_role('button', name='Continue as '+account['username']).click()
    page.wait_for_url(lambda url: urlsplit(url).path == '/moodle/calendar/view.php' and parse_qs(urlsplit(url).query).get('view') == ['month'], timeout=30000)
    page.goto(base+'/')
    page.locator('.app-menu-button').click()
    for name in ('Education','Classes'):
        page.locator('button.menu-row:visible').filter(has=page.get_by_text(name, exact=True)).click()
    expect(page.frame_locator('iframe[title=Classes]').locator('body')).to_contain_text('My courses', timeout=25000)
    print('PASS direct WebOS login, invalid credentials, remembered account, course calendar, desktop launch and local login form.')
    browser.close()
