"""Optional local UI test. Requires Playwright and Chromium, not app dependencies."""
from playwright.sync_api import sync_playwright
from server import Handler, ThreadingHTTPServer
import threading, json
http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
http.sprite=False
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--disable-background-networking'])
    page=browser.new_page(viewport={'width':1280,'height':930})
    page.goto('http://127.0.0.1:'+str(http.server_port))
    page.get_by_text('CLARIFY',exact=True).wait_for(timeout=4000)
    page.screenshot(path='demo.png')
    page.select_option('#sample',label='Fixed contract')
    page.get_by_text('PROCEED LOCALLY',exact=True).wait_for(timeout=4000)
    page.click('#more > summary')
    with page.expect_download() as dl:
        page.click('#save')
    assert json.loads(dl.value.path().read_text())['conditional_gross']=='180 USD'
    page.set_viewport_size({'width':390,'height':844})
    page.select_option('#sample',label='Private proof')
    page.get_by_text('DECLINE',exact=True).wait_for(timeout=4000)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    browser.close()
http.shutdown()
print('UI passed · desktop, mobile width, JSON download')
