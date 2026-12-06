"""Daily Bottero only: retain manual Nencini observations and reports unchanged."""
import collector as c
from price_guard import guarded_merge
original_merge=c.merge

def merge_bottero(db,found,reports,day):
    other=[p for p in db.get('products',[]) if p.get('store')!='Bottero Ski']
    bottero=[p for p in db.get('products',[]) if p.get('store')=='Bottero Ski']
    manual_reports=[r for r in db.get('reports',[]) if r.get('store')!='Bottero Ski']
    result=guarded_merge(original_merge,dict(db,products=bottero),found,reports+manual_reports,day)
    result['products']+=other
    return result

if __name__=='__main__':
    original_parse=c.parse_price
    def parse_with_reference(text,store):
        price,reference=original_parse(text,store)
        if store=='Bottero Ski' and price is not None:
            a=c.re.search(r'Prezzo base\s*('+c.MONEY+r')\s*€',text,c.re.I)
            if a: reference=c.eur(a.group(1))
        return price,reference
    c.parse_price=parse_with_reference
    c.AGENT='SkiRadar/6.0 (personal daily price monitor)'
    c.SOURCES=[s for s in c.SOURCES if s[0]=='Bottero Ski']
    c.merge=merge_bottero
    c.main()
