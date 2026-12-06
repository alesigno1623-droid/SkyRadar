"""Conservative price quality gate. Pending candidates never enter price history."""
import math
from copy import deepcopy

LOW_PRICE=20.0
HIGH_PRICE=5000.0
CHANGE_PCT=0.40
CHANGE_EUR=40.0
LIST_CHANGE_PCT=0.50
LIST_CHANGE_EUR=100.0
MAX_DISCOUNT=0.80

def positive(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>0

def hard_errors(h):
    p,l=h.get('price'),h.get('list_price')
    errors=[]
    if not positive(p): errors.append('Prezzo non valido o non positivo')
    if l is not None and (not positive(l) or (positive(p) and l<p)):
        errors.append('Listino non valido o inferiore al prezzo attuale')
    return errors

def reasons(h, previous=None):
    errors=hard_errors(h)
    if errors: return errors
    p,l=h['price'],h.get('list_price')
    if p<LOW_PRICE or p>HIGH_PRICE: errors.append('Prezzo fuori dalla fascia di controllo 20–5.000 €')
    if l is not None and (l-p)/l>=MAX_DISCOUNT: errors.append('Sconto almeno dell’80%')
    if previous and not hard_errors(previous):
        q=previous['price']; oldlist=previous.get('list_price')
        if abs(p-q)>=CHANGE_EUR and abs(p-q)/q>=CHANGE_PCT:
            errors.append('Variazione prezzo almeno 40% e 40 € rispetto all’ultima rilevazione accettata')
        if l is not None and oldlist is not None and abs(l-oldlist)>=LIST_CHANGE_EUR and abs(l-oldlist)/oldlist>=LIST_CHANGE_PCT:
            errors.append('Variazione listino almeno 50% e 100 €')
    return errors

def guarded_merge(merge, db, found, reports, day):
    old={p['id']:p for p in db.get('products',[])}
    alerts=deepcopy(db.get('price_alerts',{}))
    accepted={}; blocked=set()
    for key,p in found.items():
        h=p['history'][0]
        prior=old.get(key)
        candidates=[x for x in (prior or {}).get('history',[]) if x.get('date','')<=h.get('date',day) and not hard_errors(x)]
        previous=max(candidates,key=lambda x:x.get('date',''),default=None)
        # Never let an older saved HTML observation clear a newer pending observation.
        if key in alerts and h.get('date',day)<alerts[key]['candidate']['history'][0]['date']:
            continue
        # A same-day repeat of an explicitly reviewed price is already approved.
        reviewed=previous and previous.get('price_review')=='manuale' and previous.get('price')==h.get('price') and previous.get('list_price')==h.get('list_price')
        why=hard_errors(h) if reviewed else reasons(h,previous)
        if why:
            candidate=deepcopy(p)
            # JSON must remain valid even if an upstream parser yields NaN/Infinity.
            for field in ('price','list_price'):
                value=candidate['history'][0].get(field)
                if isinstance(value,float) and not math.isfinite(value):candidate['history'][0][field]=None
            alerts[key]={'candidate':candidate,'reasons':why,'previous':deepcopy(previous),'hard_errors':hard_errors(h)}
            blocked.add(key)
        else:
            if reviewed:h['price_review']='manuale'
            accepted[key]=p;alerts.pop(key,None)
    result=merge(db,accepted,reports,day)
    result['price_alerts']=alerts
    for p in result.get('products',[]):
        if p['id'] in blocked:p['status']='not_seen'
    print(f'Controllo prezzi: {len(blocked)} nuove osservazioni sospese; {len(alerts)} anomalie aperte.',flush=True)
    return result

def approve(db,key):
    entry=db.get('price_alerts',{}).get(key)
    if not entry:raise ValueError('Segnalazione inesistente')
    p=deepcopy(entry['candidate']);h=p['history'][0]
    if entry.get('hard_errors') or hard_errors(h):raise ValueError('Prezzo o listino incoerente: correggere la fonte e importare nuovamente.')
    h['price_review']='manuale'
    existing=next((x for x in db.get('products',[]) if x['id']==key),None)
    if existing:
        hist=[x for x in existing['history'] if x['date']!=h['date']]+[h]
        if not p.get('image') and existing.get('image'):p['image']=existing['image']
        p['history']=sorted(hist,key=lambda x:x['date'])
        if p['history'][-1] is not h:
            p=deepcopy(existing);p['history']=sorted(hist,key=lambda x:x['date'])
        db['products']=[p if x['id']==key else x for x in db['products']]
    else:db.setdefault('products',[]).append(p)
    del db['price_alerts'][key]
    return db
