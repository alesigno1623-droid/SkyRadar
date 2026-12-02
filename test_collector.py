import unittest
from collector import parse_price, item, merge, is_nordic, SOURCES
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
if __name__=='__main__':unittest.main()
