import json, tempfile, os, unittest
from pathlib import Path
from playwright.sync_api import sync_playwright
import collector as c
from price_guard import guarded_merge

class LayoutTest(unittest.TestCase):
    def test_quality_and_catalog(self):
        def product(store,url,p,lp,day):return c.item(store,'Sci','Alpino',url,'Sci Nordica Multigara',p,lp,day)
        bot=product('Bottero Ski',c.BOT+'/it/163-sci/387-Race-carve-sl-gs/1-sci.html',400,800,'2026-12-05')
        nen=product('Nencini Sport',c.NEN+'/it/sci-test.html',500,750,'2026-12-05')
        bad=product('Bottero Ski',bot['url'],150,800,'2026-12-06')
        db=guarded_merge(c.merge,{'products':[bot,nen]},{bot['id']:bad},[],'2026-12-06')
        with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
            folder=Path(d);(folder/'index.html').write_bytes((c.ROOT/'index.html').read_bytes());(folder/'data.js').write_text('window.SKI_DATA='+json.dumps(db)+';')
            opts={'headless':True}
            if os.environ.get('SKIRADAR_CHROMIUM'):opts['executable_path']=os.environ['SKIRADAR_CHROMIUM']
            browser=pw.chromium.launch(**opts)
            try:
                for width in (1280,390):
                    page=browser.new_page(viewport={'width':width,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((folder/'index.html').read_text().replace('<script src="data.js"></script>','<script>'+ (folder/'data.js').read_text() +'</script>'));page.locator('.product').first.wait_for()
                    self.assertEqual(page.locator('.product').count(),2)
                    self.assertIn('Bottero Ski',page.locator('.merchant').all_text_contents());self.assertIn('Nencini Sport',page.locator('.merchant').all_text_contents())
                    self.assertIn('150',page.locator('.quality-alert').inner_text());self.assertIn('400',page.locator('.product').filter(has_text='Bottero Ski').locator('.now').inner_text());self.assertIn('50',page.locator('.product').filter(has_text='Bottero Ski').locator('.discount-tag').inner_text())
                    page.locator('#alertCount').click();self.assertTrue(page.locator('#quality').is_visible());self.assertFalse(page.locator('#catalog').is_visible());self.assertIn('150',page.locator('#qualityRows').inner_text());self.assertFalse(errors)
                    page.get_by_role('button',name='Catalogo',exact=True).click();self.assertTrue(page.locator('#catalog').is_visible());page.locator('#store').select_option('Nencini Sport');self.assertEqual(page.locator('.product').count(),1);self.assertFalse(errors)
                    page.close()
            finally:browser.close()
if __name__=='__main__':unittest.main()
