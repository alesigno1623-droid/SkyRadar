import unittest
import os
from urllib.robotparser import RobotFileParser
from collector import EXTRACT, declared_total, needs_subcategories
from collector import parse_price, item, merge, is_nordic, SOURCES, excluded, recognize_brand, scan
class Tests(unittest.TestCase):
 def test_bottero(self): self.assertEqual(parse_price('Prezzo base 1.200,00 € Prezzo 840,00 € -30%', 'Bottero Ski'), (840,1200))
 def test_nencini(self): self.assertEqual(parse_price('€ 249,00 € 359,00 -31%', 'Nencini Sport'),(249,359))
 def test_inconsistent(self): self.assertEqual(parse_price('Prezzo base 100,00 € Prezzo 120,00 €', 'Bottero Ski'),(120,None))
 def test_regular(self): self.assertEqual(parse_price('€ 1.499,00','Nencini Sport'),(1499,None))
 def test_history(self):
  p=item('Bottero Ski','Sci','Alpino','https://a.it/1-test.html','Head Test',100,150,'2026-11-25'); q=item('Bottero Ski','Sci','Alpino','https://a.it/1-test.html','Head Test',90,150,'2026-12-02'); db=merge({'products':[p]},{q['id']:q},[],'2026-12-02');self.assertEqual([h['price'] for h in db['products'][0]['history']],[100,90]);db=merge(db,{},[],'2026-12-09');self.assertEqual(db['products'][0]['status'],'not_seen')
 def test_nordic_excluded(self):
  self.assertTrue(is_nordic('Fischer sci di fondo Speedmax'))
  self.assertTrue(is_nordic('Salomon S/Race Skate Prolink'))
  self.assertTrue(is_nordic('Modello X','https://shop.it/sci-di-fondo/modello.html'))
  self.assertTrue(is_nordic('Modello X',segment='Fondo'))
  self.assertFalse(is_nordic('Nordica Dobermann SLR DC'))
  self.assertFalse(is_nordic('Scarponi Rossignol Hero World Cup'))
  self.assertFalse(any(s[2]=='Fondo' for s in SOURCES))
 def test_old_nordic_removed(self):
  p=item('Bottero Ski','Sci','Fondo','https://a.it/1.html','Fischer',100,150,'2026-11-25')
  self.assertEqual(merge({'products':[p]}, {}, [], '2026-12-02')['products'],[])
 def test_brand_explicit(self):
  self.assertEqual(recognize_brand('HERO FIS GS 193 R22',card_text='ROSSIGNOL\nHERO FIS GS 193 R22')[0],'ROSSIGNOL')
  self.assertEqual(recognize_brand('Modello','https://shop.it/123-nordica-test.html')[0],'NORDICA')
  self.assertEqual(recognize_brand('Speedmachine 3 110 GW')[0],'NORDICA')
  self.assertEqual(recognize_brand('Hero FIS SL FAC 165 R22')[0],'ROSSIGNOL')
  self.assertEqual(recognize_brand('Modello generico')[0],'Non classificato')
 def test_filters(self):
  for n in ['BC 80 POSITRACK - BC AUTO','DELTA SPORT R-SKIN STIFF','Tuta gara Rossignol','Guanti sci','Attacchi sci Look']:
   self.assertTrue(excluded(n),n)
  for n in ['Sci Nordica Dobermann con attacchi sci','Sci HERO MASTER LT + SPX 15','Scarponi Dalbello DRS 130']:
   self.assertFalse(excluded(n),n)
 def test_archive_and_stale(self):
  p=item('Bottero Ski','Sci','Alpino','https://a.it/1.html','Tuta gara',100,150,'2026-11-25')
  q=item('Nencini Sport','Scarponi','Alpino','https://a.it/2.html','Speedmachine 3 110 GW',200,300,'2026-11-25')
  db=merge({'products':[p,q]}, {}, [], '2026-12-02')
  self.assertEqual(len(db['products']),1);self.assertEqual(db['products'][0]['status'],'not_seen')
  self.assertEqual(db['excluded_archive'][0]['history'],p['history'])
 def test_keep_previous_brand_and_photo(self):
  args=('Bottero Ski','Sci','Alpino','https://a.it/3.html','Modello generico',100,150)
  old=item(*args,'2026-11-25',card_brand='ROSSIGNOL');old['image']='images/test.jpg'
  new=item(*args,'2026-12-02');db=merge({'products':[old]},{new['id']:new},[],'2026-12-02');p=db['products'][0]
  self.assertEqual(p['brand'],'ROSSIGNOL');self.assertEqual(p['image'],'images/test.jpg');self.assertEqual(len(p['history']),2)
 def test_unknown_explicit_brand(self):
  self.assertEqual(recognize_brand('Modello generico',card_brand='New Ski Co.')[0],'NEW SKI CO.')
 def test_counts(self):
  self.assertEqual(declared_total('Mostra i risultati (362)'),362)
  self.assertEqual(declared_total('Ci sono 1.234 prodotti'),1234)
 def test_recovery_only_for_readable_catalogue(self):
  r=dict(store='Bottero Ski',segment='Alpino',status='partial',expected=307,seen=287,warnings=[])
  self.assertTrue(needs_subcategories(r));self.assertFalse(needs_subcategories(dict(r,warnings=['Pagina successiva: HTTP 403'])))
  self.assertFalse(needs_subcategories(dict(r,seen=307)))

class BrowserTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from playwright.sync_api import sync_playwright
  cls.pw=sync_playwright().start()
  try:
   opts={'headless':True}
   if os.environ.get('SKIRADAR_CHROMIUM'):opts['executable_path']=os.environ['SKIRADAR_CHROMIUM']
   cls.browser=cls.pw.chromium.launch(**opts)
  except Exception:
   cls.pw.stop();raise
 @classmethod
 def tearDownClass(cls):
  cls.browser.close();cls.pw.stop()
 def test_extract_and_load_more(self):
  page=self.browser.new_page()
  page.route('**/*',lambda route:route.abort())
  # Synthetic product cards, not scraped prices or a live-site test.
  html="""<body><div style='display:none'>Mostra i risultati (3)</div><p>Spedisci a: Italia</p>
  <div id='products'><article><a href='/it/rossignol-hero-pro-multi-event-open.html'><img alt='ROSSIGNOL HERO PRO MULTI-EVENT OPEN' src='https://example.com/hero.jpg'></a><a href='/it/rossignol-hero-pro-multi-event-open.html'>ROSSIGNOL HERO PRO MULTI-EVENT OPEN</a><p>€ 100,00 € 150,00</p></article><article><a href='/it/atomic-hawx-100.html'>ATOMIC HAWX 100</a><p>€ 200,00 € 300,00</p></article></div>
  <button onclick="document.querySelector('#products').insertAdjacentHTML('beforeend', '&lt;article&gt;&lt;a href=/it/volant-ski.html&gt;VOLANT SKI&lt;/a&gt;&lt;p&gt;€ 400,00&lt;/p&gt;&lt;/article&gt;');this.remove()">Mostra più risultati</button></body>"""
  try:
   page.set_content('<base href="https://www.nencinisport.it/it/sport/sci/sci/">'+html,wait_until='domcontentloaded')
   args={'store':'Nencini Sport','base':'https://www.nencinisport.it/it/sport/sci/sci/'}
   before=page.evaluate(EXTRACT,args)
   self.assertEqual(len({r['url'] for r in before}),2)
   ross=next(r for r in before if 'rossignol' in r['url']);self.assertEqual(parse_price(ross['text'],'Nencini Sport'),(100,150));self.assertEqual(ross['image'],'https://example.com/hero.jpg')
   page.get_by_role('button',name='Mostra più risultati').click()
   after=page.evaluate(EXTRACT,args)
   self.assertEqual(len({r['url'] for r in after}),3)
   self.assertEqual(declared_total(page.locator('body').text_content()),3)
  finally:page.close()
 def test_http403(self):
  from unittest.mock import MagicMock
  page=MagicMock();page.goto.return_value.status=403
  rp=RobotFileParser();rp.parse(['User-agent: *','Allow: /'])
  with self.assertRaisesRegex(RuntimeError,'HTTP 403'):scan(page,('Nencini Sport','Sci','Alpino','https://www.nencinisport.it/it/sport/sci/sci/'),rp,'2026-12-03')
  page.goto.assert_called_once()
if __name__=='__main__':unittest.main()
