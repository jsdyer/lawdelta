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

def check_chart_destinations(browser, base, javascript):
    context = browser.new_context(java_script_enabled=javascript, viewport={'width':390,'height':844})
    page = context.new_page()
    examples = [
        ('8', '2019-06-21', '2022-10-01', 'the government of a foreign state'),
        ('8', '2022-10-01', '2023-09-01', 'the Whitecap Dakota Government'),
        ('27', '2019-06-17', '2019-06-21', 'litigation privilege'),
        ('72', '2019-06-17', '2019-06-21', None),
    ]
    for number, earlier, later, wording in examples:
        page.goto(base)
        page.get_by_role('link', name='Explore the edition chart').click()
        chart = page.locator('#edition-chart')
        link = chart.locator(f'a[href*="section-{number}/?from={earlier}&to={later}"]')
        row = link.locator('xpath=ancestor::details')
        if row.get_attribute('open') is None:
            row.locator('summary').click()
        link.click()
        if javascript:
            page.wait_for_selector('body.edition-interactive')
        panel = page.locator('.edition-alternative:visible, .edition-default:visible')
        assert panel.count() == 1, (number, earlier, later)
        assert page.get_by_role('heading', name='Section wording changed').count() == 1
        additions = panel.locator('p.f-add').all_text_contents()
        assert additions
        if wording:
            assert any(wording in paragraph for paragraph in additions), (number, earlier, later)
        source_links = panel.locator('.edition-sources section > p a')
        assert source_links.count() == 2
        for index, day in enumerate((earlier, later)):
            assert source_links.nth(index).get_attribute('href').endswith(day.replace('-', '') + f'/P1TT3xt3.html#s-{number}')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator('link[rel="canonical"]').get_attribute('href').endswith(f'/section-{number}/')
    context.close()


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
                assert page.locator('#watch-search-results article').count()>1
                page.locator('#jump-sections').click()
                hit=page.locator('#watch-search-results article button')
                assert hit.first.evaluate('b=>b===document.activeElement')
                hit.first.click()
                assert page.locator('#units details[open]').count()==1
                assert page.locator('#prev-match').is_disabled()
                page.locator('#next-match').click()
                assert 'match 2 of' in page.locator('#match-place').inner_text()
                assert page.locator('#units details').count()==1
                page.locator('#to-results').click()
                assert hit.nth(1).evaluate('b=>b===document.activeElement')
                assert page.locator('#search').input_value()==''
                assert page.locator('.reader').is_hidden()
                page.locator('#reset-query').click()
                assert page.locator('#library-query').input_value()==''
                page.locator('[data-example-query="residential tenancy"]').click()
                page.locator('#catalogue-results a').first.wait_for()
                assert page.locator('#catalogue-results a').count()>0
                assert page.locator('#catalogue-results a').first.inner_text()=='Residential Tenancy Act'
                assert page.locator('#search-matches > div:first-child #catalogue-results').count()==1
                page.locator('#library-query').fill('act')
                page.locator('#catalogue-results button').click()
                assert page.locator('#catalogue-results article').count()==50
                assert page.locator('#catalogue-results article a').nth(25).evaluate('a=>a===document.activeElement')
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
                assert page.locator('main img').count()==0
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
                base = f'http://127.0.0.1:{server.server_port}/{ROOT.name}/'
                for javascript in [False, True]:
                    check_chart_destinations(browser, base, javascript)
                page.goto(base+'provinces/')
                page.locator('#count').filter(has_text='matching links').wait_for()
                page.locator('#province').select_option('mb')
                page.locator('#query').fill('privacy')
                assert 'Freedom of Information' in page.locator('#matches').inner_text()
                page.goto(base+'provinces/mb/#watch')
                page.locator('#versions').wait_for()
                assert page.locator('#sides del').first.inner_text()=='30'
                page.locator('#versions select').last.select_option(index=1)
                assert '45' in page.locator('#sides ins').inner_text()
                page.reload()
                page.locator('#versions').wait_for()
                assert page.locator('#versions select').last.evaluate('s=>s.selectedIndex')==1
                page.locator('.load-example').first.click()
                assert '45' in page.locator('#difference ins').inner_text()
                page.locator('#after').fill('<img src=x onerror=alert(1)>')
                page.locator('#compare').click()
                assert not page.locator('#difference img').count()
                page.locator('#clear').click()
                assert not page.locator('#before').input_value()
                for code in ['mb','nb','ns','nl','on','ab','sk','qc','pe','bc']:
                    page.goto(base+'provinces/'+code+'/')
                    page.locator('#count').filter(has_text='matching links').wait_for()
                    assert page.locator('#matches li').count()>0
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),code
                assert not errors,errors
                browser.close()
        finally: server.shutdown()
    print('Browser checks passed: subpath, real data, filters, export, safe text, desktop and mobile')
if __name__=='__main__':main()
