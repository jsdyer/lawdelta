"""CI-only Chromium checks at a GitHub Pages project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    shots=ROOT/'browser-checks';shots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(ROOT/'dist',Path(temp)/ROOT.name)
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=temp))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE"))
                page=browser.new_page(viewport={'width':1280,'height':1000})
                errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/')
                page.locator('#edition').filter(has_text='Captured').wait_for()
                page.locator('#documents button').first.wait_for()
                assert page.locator('#documents button').count()==4
                page.locator('#library-status').filter(has_text='catalogue records').wait_for()
                page.locator('[data-example-query=consent]').click()
                page.locator('#watch-search-results article').first.wait_for()
                assert page.locator('#watch-search-results article').count()>0
                page.locator('[data-example-query="residential tenancy"]').click()
                page.locator('#catalogue-results a').first.wait_for()
                assert page.locator('#catalogue-results a').count()>0
                page.locator('#library-query').fill('')
                page.locator('#before').select_option('')
                page.locator('#baseline').filter(has_text='baseline').wait_for()
                assert page.locator('#units details').count()>20
                page.locator('#units summary').first.click()
                assert 'Definitions' in page.locator('#units details').first.inner_text()
                page.locator('#search').fill('access')
                assert page.locator('#units details').count()>0
                page.locator('#search').fill('<img src=x onerror=alert(1)>')
                assert page.locator('#units details').count()==0
                assert page.locator('img').count()==0
                page.locator('#search').fill('')
                page.locator('#change-filter').select_option('changed')
                assert 'No units match' in page.locator('#units').inner_text()
                page.locator('#change-filter').select_option('all')
                page.locator('#documents button').filter(has_text='Personal Information Protection Act Regulations').click()
                page.locator('#evidence summary').click()
                assert 'Document amendment metadata' in page.locator('#evidence').inner_text()
                assert '2027-08-01' in page.locator('#evidence').inner_text()
                with page.expect_download() as event: page.locator('#export').click()
                assert event.value.suggested_filename=='lawdelta-sections.csv'
                page.locator('#documents button').first.click()
                page.locator('#units summary').first.click()

                page.screenshot(path=str(shots/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal mobile overflow'
                page.screenshot(path=str(shots/'mobile.png'),full_page=True)
                pending = []
                page.route('**/data/federal/privacy-act.json', lambda route: pending.append(route))
                page.get_by_role('link', name='Federal Privacy Act section history').click()
                page.locator('#section-query').fill('litigation privilege')
                page.wait_for_function("document.readyState === 'complete'")
                assert pending
                pending.pop().continue_()
                page.unroute('**/data/federal/privacy-act.json')
                page.locator('#hits-status').filter(has_text='matching sections').wait_for()
                chart = page.locator('#edition-chart')
                assert chart.locator('details').first.locator('summary').is_visible()
                chart.locator('summary').first.focus()
                page.keyboard.press('Enter')
                assert chart.locator('details').first.get_attribute('open') is None
                page.keyboard.press('Enter')
                assert chart.locator('details').first.get_attribute('open') is not None
                page.locator('#section-links').get_by_role('link',name='Section 27 · Protected information',exact=False).click()
                page.locator('#sources details').first.wait_for()
                page.locator('#download').wait_for()
                page.locator('#verdict').filter(has_text='Section wording changed').wait_for()
                assert 'litigation privilege' in page.locator('#diff').inner_text()
                before = page.locator('#earlier').input_value()
                after = page.locator('#later').input_value()
                assert before == '2019-06-17' and after == '2019-06-21'
                page.locator('#copy').click()
                page.locator('#action-message').filter(has_text='link').wait_for()
                with page.expect_download() as download: page.locator('#download').click()
                exported = json.loads(download.value.path().read_text())
                assert exported['section'] == '27'
                assert exported['earlier']['section_source'].endswith('20190617/P1TT3xt3.html#s-27')
                assert exported['later']['through'] == '2019-07-10'
                page.locator('#earlier').select_option(after)
                assert 'Same section wording' in page.locator('#verdict').inner_text()
                assert 'from=2019-06-21' in page.url
                page.reload()
                page.locator('#verdict').filter(has_text='Same section wording').wait_for()
                page.locator('#later').select_option(before)
                assert page.locator('#download').is_disabled()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert not errors,errors
                browser.close()
        finally: server.shutdown()
    print('Browser checks passed: subpath, real data, filters, export, safe text, desktop and mobile')
if __name__=='__main__':main()
