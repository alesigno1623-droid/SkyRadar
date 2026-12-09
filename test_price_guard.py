import unittest
from copy import deepcopy
import collector as c
from price_guard import reasons,hard_errors,guarded_merge,approve
from aggiorna_bottero import merge_bottero
from importa_nencini import combine,prices
from bs4 import BeautifulSoup

class PriceTests(unittest.TestCase):
    def p(self,price,lp=600,day='2026-12-06',store='Bottero Ski',suffix='163-sci/387-Race-carve-sl-gs/1-sci.html'):
        base=c.BOT if store=='Bottero Ski' else c.NEN
        return c.item(store,'Sci','Alpino',base+'/it/'+suffix,'Sci Nordica Multigara',price,lp,day)
    def test_bad_values(self):
        for p in (0,-1,None,float('nan'),float('inf'),True,'100'):
            self.assertTrue(hard_errors({'price':p,'list_price':None}))
        self.assertTrue(hard_errors({'price':400,'list_price':300}))
    def test_missing_reference_is_ok(self):self.assertFalse(reasons({'price':300,'list_price':None}))
    def test_discount_limit(self):self.assertTrue(reasons({'price':100,'list_price':500}))
    def test_change_limits(self):
        old={'price':400,'list_price':600}
        self.assertFalse(reasons({'price':390,'list_price':600},old))
        self.assertTrue(reasons({'price':200,'list_price':600},old))
        self.assertTrue(reasons({'price':590,'list_price':650},old))
        self.assertTrue(reasons({'price':400,'list_price':1000},old))
    def test_preserve_old_and_quarantine(self):
        old=self.p(400,day='2026-12-05');new=self.p(200);key=new['id']
        db=guarded_merge(c.merge,{'products':[deepcopy(old)]},{key:new},[],'2026-12-06')
        self.assertEqual(db['products'][0]['history'],old['history']);self.assertIn(key,db['price_alerts']);self.assertEqual(db['price_alerts'][key]['candidate']['history'][0]['price'],200)
        approve(db,key);self.assertEqual(db['products'][0]['history'][-1]['price'],200);self.assertFalse(db['price_alerts'])
    def test_new_and_invalid(self):
        p=self.p(400,300);key=p['id'];db=guarded_merge(c.merge,{'products':[]},{key:p},[],'2026-12-06')
        self.assertFalse(db['products']);self.assertIn(key,db['price_alerts']);self.assertRaises(ValueError,approve,db,key)
    def test_recovery(self):
        old=self.p(400,day='2026-12-05');p=self.p(100);k=p['id'];db=guarded_merge(c.merge,{'products':[old]},{k:p},[],'2026-12-06');good=self.p(390,day='2026-12-07');db=guarded_merge(c.merge,db,{k:good},[],'2026-12-07');self.assertFalse(db['price_alerts']);self.assertEqual(db['products'][0]['history'][-1]['price'],390)
    def test_stores(self):
        b=self.p(400,day='2026-12-05');n=self.p(400,day='2026-12-05',store='Nencini Sport');n2=self.p(180,store='Nencini Sport');b2=self.p(180)
        db=combine({'products':[b,n]},{n2['id']:n2},[],'2026-12-06',[('Sci','Alpino')]);self.assertEqual(db['products'][0],b);self.assertIn(n2['id'],db['price_alerts'])
        db=merge_bottero(db,{b2['id']:b2},[],'2026-12-06');self.assertEqual(len(db['price_alerts']),2);self.assertEqual(len(db['products']),2)
    def test_inconsistent_manual_reference_preserved(self):
        soup=BeautifulSoup('<article>€ 400,00 <del>€ 300,00</del></article>','html.parser');self.assertEqual(prices(soup.article),(400,300))
    def test_same_day_manual_approval_persists(self):
        p=self.p(10);k=p['id'];db=guarded_merge(c.merge,{'products':[]},{k:p},[],'2026-12-06');approve(db,k)
        db=guarded_merge(c.merge,db,{k:self.p(10)},[],'2026-12-06');self.assertFalse(db['price_alerts']);self.assertEqual(db['products'][0]['history'][0]['price_review'],'manuale')
if __name__=='__main__':unittest.main()
