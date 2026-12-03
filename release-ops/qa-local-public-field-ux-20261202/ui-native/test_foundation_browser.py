"""Real browser only; use actual page controls and observe, never mock mutation endpoints."""
import hashlib, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
assert os.environ.get('GITHUB_ACTIONS') == 'true' and os.environ.get('SOKNA_UI_NATIVE_QA') == 'YES'
mode, archive = sys.argv[1:]
assert mode in ('foundation','successor','emergency')
archive=Path(archive)
receipt=json.loads((archive.parent/'receipt.json').read_text())
foundation=mode=='foundation'
expected_hash=receipt['bridge_sha256' if foundation else 'successor_sha256']
expected_version=receipt['public_bridge_version' if foundation else 'public_successor_version']
assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected_hash
local='http://127.0.0.1:18080'
public='https://native.sokna.test:18443'
def check(label,ok):
    assert ok,label
    print('PASS BROWSER '+label,flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    # This isolated synthetic CA is separately authenticated by the PHP HTTP
    # fixture. Do not treat Chromium's fixture-only TLS exception as TLS proof.
    ctx=browser.new_context(viewport={'width':1366,'height':768},ignore_https_errors=(mode=='emergency'))
    page=ctx.new_page()
    page.set_default_timeout(30000)
    expect.set_options(timeout=30000)
    page.on('pageerror',lambda error:print('BROWSER PAGE ERROR',error,flush=True))
    if mode=='emergency':
        page.goto(public+'/emergency.php',wait_until='domcontentloaded')
        login=page.locator('form[action="?action=login"]')
        login.locator('input[name=emergency_password]').fill('disposable-emergency-native-ci')
        login.locator('button[type=submit]').click()
        stage=page.locator('form[action="?action=stage"]')
        expect(stage).to_be_visible()
        expect(stage.locator('input[name=package]')).to_be_enabled()
        stage.locator('input[name=package]').set_input_files(str(archive))
        with page.expect_response(lambda r:r.request.method=='POST' and 'action=stage' in r.url) as reply:
            stage.locator('button[type=submit]').click()
        check('Emergency stage form HTTP',reply.value.status==200)
        # The independent owner places activation and fresh commit in a
        # collapsed disclosure. Open the real visible summary on each response.
        disclosure=page.locator('details').filter(has=page.locator('form[action="?action=activate"]')).first
        if disclosure.get_attribute('open') is None: disclosure.locator('summary').first.click()
        activate=page.locator('form[action="?action=activate"]')
        expect(activate.locator('button[type=submit]')).to_be_enabled()
        activate.locator('input[name=confirmation]').check()
        with page.expect_response(lambda r:r.request.method=='POST' and 'action=activate' in r.url) as reply:
            activate.locator('button[type=submit]').click()
        check('Emergency activate form HTTP',reply.value.status==200)
        disclosure=page.locator('details').filter(has=page.locator('form[action="?action=commit"]')).first
        if disclosure.get_attribute('open') is None: disclosure.locator('summary').first.click()
        commit=page.locator('form[action="?action=commit"]')
        expect(commit).to_be_visible()
        commit.locator('input[name=confirmation]').check()
        with page.expect_response(lambda r:r.request.method=='POST' and 'action=commit' in r.url) as reply:
            commit.locator('button[type=submit]').click()
        check('Emergency commit form HTTP',reply.value.status==200)
    else:
        page.goto(local+'/login.php',wait_until='domcontentloaded')
        form=page.locator('[data-login-form]')
        account=form.locator('[data-login-account][data-username="qa-admin"]')
        if account.count():
            # The single-account UI deliberately hides its chooser; its native
            # checked radio still carries the already-selected identity.
            expect(account.locator('input[type=radio]')).to_be_checked()
        else: form.locator('input[name=username]').fill('qa-admin')
        form.locator('input[name=password]').fill('disposable-admin-native-ci')
        form.locator('button[type=submit]').click()
        page.goto(local+'/system/?tab=updates',wait_until='domcontentloaded')
        badge=page.locator('[data-public-current-version]')
        expect(badge).to_have_attribute('data-version-source','observed' if foundation else 'live')
        form=page.locator('[data-public-update-upload]')
        expect(form).to_be_visible()
        install=form.locator('[data-public-activate]')
        expect(install).to_be_disabled()
        form.locator('input[name=package]').set_input_files(str(archive))
        with page.expect_response(lambda r:r.request.method=='POST' and '/system/public-update-upload.php' in r.url) as reply:
            form.locator('button[type=submit]').click()
        r=reply.value
        check('Local multipart browser response',r.status==200 and r.json()['success'] is True)
        u=r.json()['public_update']
        if foundation: check('exact selected Foundation hash',u.get('legacy_bridge_input_sha256')==expected_hash)
        else: check('exact selected successor hash',u.get('routine_update',{}).get('staged',{}).get('package_sha256')==expected_hash)
        expect(install).to_be_enabled()
        install.click()
        dialog=page.locator('dialog[data-app-dialog][open]')
        expect(dialog).to_be_visible()
        # Verify cancellation does not trigger mutation; then use confirmation.
        dialog.get_by_role('button',name='انصراف',exact=True).click()
        expect(dialog).not_to_be_visible()
        expect(install).to_be_enabled()
        install.click()
        expect(dialog).to_be_visible()
        def activation(r):
            if r.request.method!='POST' or '/system/api.php' not in r.url: return False
            try: return r.request.post_data_json.get('action')=='public_update_activate'
            except Exception: return False
        with page.expect_response(activation) as reply:
            dialog.get_by_role('button',name='تأیید',exact=True).click()
        r=reply.value
        check('Local confirmation real activation',r.status==200 and r.json()['success'] is True)
        expect(badge).to_have_attribute('title',expected_version)
        expect(badge).to_have_attribute('data-version-source','live')
        expect(install).to_be_disabled()
        page.reload(wait_until='domcontentloaded')
        expect(badge).to_have_attribute('title',expected_version)
        expect(badge).to_have_attribute('data-version-source','live')
        check('live version verified after reload',True)
    h=ctx.request.get(public+'/health') if mode=='emergency' else None
    if h is not None: check('Emergency target version readback',h.ok and h.json()['version']==expected_version)
    browser.close()
print('PASS EXACT_BROWSER '+mode+' '+expected_hash,flush=True)
