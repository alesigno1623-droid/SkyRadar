import unittest,tempfile
from pathlib import Path
from bs4 import BeautifulSoup
import collector as c
import importa_nencini as m
from aggiorna_bottero import merge_bottero

class ManualTests(unittest.TestCase):
 def parse(self,html,category='sci'):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'pagina.html';p.write_text(html,encoding='utf-8');return m.parse_file(p,category,'2026-12-03',True)
 def card(self,name,slug,price='€ 300,00 <del>€ 500,00</del>',extra=''):
  return f'<article><a href="/it/{slug}.html">{name}</a>{extra}<p>{price}</p></article>'
 def test_valid(self):
  rows,*_=self.parse('<p>Spedisci a: Italia</p>'+self.card('Sci marchio sconosciuto','sci-xyz',extra='<span itemprop="brand">XYZ</span>'))
  p=next(iter(rows.values()));self.assertEqual(p['brand'],'XYZ');self.assertEqual(p['history'][0]['list_price'],500);self.assertEqual(p['history'][0]['market'],'Italia')
 def test_accessories(self):
  rows,review,excluded,*_=self.parse(self.card('Leki Rider','leki-rider')+self.card('Guanti sci','guanti-sci')+self.card('Sci fondo Speedmax','sci-fondo-speedmax')+self.card('Modello misterioso','modello-misterioso'))
  self.assertFalse(rows);self.assertEqual(len(excluded),3);self.assertEqual(len(review),1)
 def test_two_prices_unlabelled(self):
  rows,review,*_=self.parse(self.card('Sci Rossignol','sci-rossignol','€ 300,00 € 500,00'))
  self.assertFalse(rows);self.assertEqual(len(review),1)
 def test_single_price(self):
  rows,*_=self.parse(self.card('Atomic Hawx 100','atomic-hawx-100','€ 250,00'),'scarponi')
  h=next(iter(rows.values()))['history'][0];self.assertEqual(h['price'],250);self.assertIsNone(h['list_price']);self.assertEqual(h['market'],'non confermato')
 def test_two_cards(self):
  rows,*_=self.parse(self.card('Sci Nordica Multigara','nordica-multigara')+self.card('Sci Atomic Redster','atomic-redster','€ 450,00'))
  self.assertEqual(len(rows),2)
 def test_store_preserve(self):
  p=c.item('Bottero Ski','Sci','Alpino','https://a.it/1.html','Sci X',100,200,'2026-11-25');q=c.item(m.STORE,'Sci','Alpino',c.NEN+'/it/sci-xyz.html','Sci XYZ',300,500,'2026-11-25');new=c.item(m.STORE,'Sci','Alpino',q['url'],'Sci XYZ',250,500,'2026-12-03')
  db=m.combine({'products':[p,q]},{new['id']:new},[],'2026-12-03',[('Sci','Alpino')]);self.assertEqual(db['products'][0],p);self.assertEqual(len(db['products'][1]['history']),2)
  db2=merge_bottero(db,{},[],'2026-12-10');self.assertEqual(db2['products'][-1],db['products'][1]);self.assertEqual(db2['products'][-1]['status'],'observed')
 def test_approval(self):
  import csv
  u=c.NEN+'/it/model-x.html'; rev={u:('sci','Model X',u,None,None,'Tipo da verificare')}
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'revision.csv'
   with p.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['Cartella','URL','Prezzo','Listino','Data','Marca','Conferma']);w.writerow(['sci',u,'300,00','500,00','2026-12-03','XYZ','SI']);w.writerow(['sci',c.NEN+'/it/not-in-source.html','100','200','2026-12-03','XYZ','SI'])
   rows,done=m.approved_rows(p,rev,'2026-12-03');self.assertEqual(done,{u});self.assertEqual(next(iter(rows.values()))['history'][0]['price'],300)
   self.assertFalse(m.approved_rows(p,rev,'2026-12-04')[0])
 def test_no_remote_photo(self):
  with tempfile.TemporaryDirectory() as d:
   card=BeautifulSoup('<a href="/it/sci-xyz.html"><img src="https://example.com/p.jpg"></a>','html.parser');self.assertIsNone(m.local_image(card,c.NEN+'/it/sci-xyz.html',Path(d)/'test.html'))
 def test_local_photo(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'page_files').mkdir();(p/'page_files'/'a.jpg').write_bytes(b'\xff\xd8\xff'+b'abc')
   card=BeautifulSoup('<a href="/it/sci-xyz.html"><img src="page_files/a.jpg"></a>','html.parser');self.assertEqual(m.local_image(card,c.NEN+'/it/sci-xyz.html',p/'test.html')[1],'.jpg')
if __name__=='__main__':unittest.main()
