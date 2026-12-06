"""Weekly Bottero only: retain manual Nencini observations and reports unchanged."""
import collector as c
original_merge=c.merge

def merge_bottero(db,found,reports,day):
    other=[p for p in db.get('products',[]) if p.get('store')!='Bottero Ski']
    bottero=[p for p in db.get('products',[]) if p.get('store')=='Bottero Ski']
    manual_reports=[r for r in db.get('reports',[]) if r.get('store')!='Bottero Ski']
    result=original_merge(dict(db,products=bottero),found,reports+manual_reports,day)
    result['products']+=other
    return result

if __name__=='__main__':
    c.SOURCES=[s for s in c.SOURCES if s[0]=='Bottero Ski']
    c.merge=merge_bottero
    c.main()
