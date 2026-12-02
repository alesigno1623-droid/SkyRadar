"""Weekly catalogue collector. Public listing pages only; no access bypass."""
import json, re, time, argparse, hashlib, sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urljoin, unquote
from urllib.robotparser import RobotFileParser
from urllib.request import Request, urlopen
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data.json'
BOT='https://www.botteroski.com'; NEN='https://www.nencinisport.it'
SOURCES=[('Bottero Ski','Sci','Alpino',BOT+'/it/s/243/sci'),('Bottero Ski','Scarponi','Alpino',BOT+'/it/163-sci/196-scarponi-sci'),('Bottero Ski','Sci','Alpinismo',BOT+'/it/444-alpinismo/465-sci-alpinismo'),('Bottero Ski','Scarponi','Alpinismo',BOT+'/it/444-alpinismo/377-scarponi-sci-alpinismo'),('Bottero Ski','Sci','Usato',BOT+'/it/620-usato/624-sci'),('Bottero Ski','Sci','Luxury',BOT+'/it/815-luxury/816-sci-di-lusso'),('Nencini Sport','Sci','Alpino',NEN+'/it/sport/sci/sci/'),('Nencini Sport','Scarponi','Alpino',NEN+'/it/sport/sci/scarponi/'),('Nencini Sport','Sci','Alpinismo',NEN+'/it/sport/sci-alpinismo-e-freeride/sci/'),('Nencini Sport','Scarponi','Alpinismo',NEN+'/it/sport/sci-alpinismo-e-freeride/scarponi/'),('Nencini Sport','Sci','Kit alpinismo',NEN+'/it/sport/sci-alpinismo-e-freeride/kit-sci-e-attacchi/')]
# Public subcategories listed in Bottero's own navigation. Only scan these when
# a readable parent listing has incomplete coverage; never as an access-block workaround.
BOTTERO_SUBCATEGORIES={
 'Sci': ['/it/163-sci/387-Race-carve-sl-gs','/it/163-sci/543-All-mountain','/it/163-sci/155-Allround','/it/163-sci/158-Freeride-freestyle','/it/163-sci/391-Coppa-del-mondo','/it/163-sci/153-easy-carving','/it/163-sci/693-telemark','/it/163-sci/160-donna','/it/163-sci/435-Sci-junior'],
 'Scarponi': ['/it/163-sci/196-scarponi-sci/'+part for part in ['225-allround','227-Top-racing','226-allround-top-level','228-scarponi-donna','471-Freestyle-freeride','229-scarponi-junior','224-In-evoluzione']]
}

def needs_subcategories(rep):
    return (rep.get('store')=='Bottero Ski' and rep.get('segment')=='Alpino'
            and rep.get('status')=='partial' and rep.get('expected') is not None
            and (rep.get('seen',0)<rep['expected'] or rep.get('unpriced',0)>0)
            and not any(re.search(r'HTTP (?:401|403|429)|robots\.txt|captcha|access denied',w,re.I) for w in rep.get('warnings',[])))

AGENT='SkiRadar/5.0 (personal weekly price monitor)'
MONEY=r'(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}'
BRANDS='VAN DEER|BLACK CROWS|ROSSIGNOL|DALBELLO|ATOMIC|BLIZZARD|DYNASTAR|FISCHER|SALOMON|NORDICA|TECNICA|VÖLKL|VOLKL|ARMADA|HEAD|LANGE|ELAN|SCARPA|DYNAFIT|MOVEMENT|K2|STÖCKLI|STOCKLI|BOTTERO SKI|LA SPORTIVA|KÄSTLE|KASTLE|MCKINLEY|MAJESTY|FACTION|SCOTT|LINE|KNEISSL|OGASAKA|FELISAZ|VOLANT|BLACK DIAMOND|DPS|ZAG|KOMPERDELL|ICELANTIC|AMPLID|VIST|HAGAN|ELAN|K2'
# Title-only accessory terms; ski bundles with bindings are legitimate products.
EXCLUDE=re.compile(r'\b(?:bastoncini|bastoni|sacca|sacche|casco|caschi|guanti|calze|calzini|sciolina|pelli di foca|doposci|ricambi?|solette|scarpette|scarpetta|zain[oi]|mascher[ae]|bors[ae]|protezioni?|tut[ae]|giacc[ae]|pantalon[ei]|piumin[oi]|felp[ae]|magli[ae]|gilet|sottotuta|abbigliamento|paraschiena|snowboard|racchette da neve|ramponi|ski bag|boot bag|race suit|jacket|pants|socks|gloves)\b',re.I)
NORDIC=re.compile(r'\b(?:sci[- _]+(?:di[- _]+|da[- _]+)?fondo|scarpon[ei][- _]+(?:da[- _]+|di[- _]+)?(?:sci[- _]+(?:di[- _]+)?)?fondo|cross[- _]?country|nordic[- _]+ski(?:ing)?|sci[- _]+nordic[io]|sci[- _]+skating|skating|skate|skiroll|roller[- _]?ski|nnn|prolink|turnamic|sns|(?:sci|scarponi|scarpe)[- _]+classico|speedmax|twin skin|r[- ]?skin|positrack|x[- ]?ium|aeroguide|redline classic|skintrack|s/lab carbon classic)\b',re.I)
def slug_text(url):
    return re.sub(r'[-_/]+',' ',unquote(urlsplit(url).path))
def is_nordic(name, url='', segment=''):
    return segment.lower() in ('fondo','sci di fondo','nordico') or bool(NORDIC.search(name+' '+slug_text(url)))
def excluded(name, url='', segment=''):
    text = ' '.join(name.split())
    path = unquote(urlsplit(url).path).lower()
    category = path.rsplit('/', 1)[0]

    if is_nordic(name, url, segment):
        return True

    if EXCLUDE.search(text):
        return True

    if re.match(r'^(?:attacchi?|bindings?)\b', text, re.I):
        return True

    if re.search(
        r'\b(?:bastoncini|bastoni|portasci|'
        r'protector|ramponi|pantalon|'
        r'ski poles|crampons)\b',
        text, re.I
    ):
        return True

    if 'botteroski.com' in urlsplit(url).netloc:
        if re.search(
            r'accessori|abbigliamento|protezioni|'
            r'guanti|snowboard|caschi|fondo|/644-sci',
            category
        ):
            return True

        allowed = (
            '/387-race-carve-sl-gs',
            '/543-all-mountain',
            '/155-allround',
            '/158-freeride-freestyle',
            '/391-coppa-del-mondo',
            '/153-easy-carving',
            '/693-telemark',
            '/160-donna',
            '/435-sci-junior',
            '/196-scarponi-sci',
            '/465-sci-alpinismo',
            '/377-scarponi-sci-alpinismo',
            '/624-sci',
            '/816-sci-di-lusso'
        )

        if not any(x in category for x in allowed):
            return True

    return False
BRAND_RE=re.compile(r'(?<![\w])('+BRANDS+r')(?![\w])',re.I)
ALIASES={'VOLKL':'VÖLKL','STOCKLI':'STÖCKLI','KASTLE':'KÄSTLE'}
FAMILIES=[(r'\b(?:speedmachine|promachine|pro machine|sportmachine|dobermann|hf elite|unlimited lt|enforcer|santa ana|spitfire|multigara)\b','NORDICA'),(r'\b(?:hero (?:fis|elite|master|athlete|world cup|jr|gs|sl)|alltrack|experience (?:7[0-9]|8[0-9])|forza [0-9]|sender soul)\b','ROSSIGNOL'),(r'\b(?:drs|ds ax|cabrio lv|panterra|il moro|lupo ax|quantum free)\b','DALBELLO'),(r'\b(?:mach1|mach boa|cochise|zero g tour)\b','TECNICA'),(r'\b(?:redster|hawx|backland)\b','ATOMIC'),(r'\b(?:racetiger|deacon|peregrine|mantra)\b','VÖLKL'),(r'\b(?:supershape|raptor wcr|wcr e-|kore|formula rs)\b','HEAD'),(r'\b(?:firebird|rustler|black pearl|anomaly)\b','BLIZZARD'),(r'\b(?:the curv|rc4|transalp)\b','FISCHER'),(r'\b(?:s/pro|s/max|addikt|stance|qst)\b','SALOMON')]
def recognize_brand(name,url='',card_brand='',card_text=''):
    # Accept a dedicated manufacturer field even if the brand is not in our known list.
    explicit=' '.join((card_brand or '').split())
    if explicit and len(explicit)<=60 and re.fullmatch(r"[\w &.\-’']+",explicit) and explicit.lower() not in ('brand','marca','marchio','manufacturer','produttore'):
        b=explicit.upper(); return ALIASES.get(b,b),'scheda'
    # Prefer an exact manufacturer field, then explicit title / product slug.
    for value,source in [(card_brand,'scheda')]:
        m=BRAND_RE.search(value or '')
        if m:
            b=m.group(0).upper();return ALIASES.get(b,b),source
    for line in (card_text or '').splitlines():
        m=BRAND_RE.fullmatch(line.strip())
        if m:
            b=m.group(0).upper();return ALIASES.get(b,b),'scheda'
    for value,source in [(name,'titolo'),(slug_text(urlsplit(url).path.rsplit('/',1)[-1]),'url')]:
        m=BRAND_RE.search(value or '')
        if m:
            b=m.group(0).upper();return ALIASES.get(b,b),source
    for pattern,b in FAMILIES:
        if re.search(pattern,name+' '+slug_text(url),re.I):return b,'famiglia modello'
    return 'Non classificato','non identificato'

IMAGE_TYPES={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp','image/avif':'.avif','image/gif':'.gif'}
MAX_IMAGE=5*1024*1024

def download_image(url, product_id, policies):
    """Save one public product image. Do not retry denied URLs or follow redirects unchecked."""
    from urllib.request import build_opener, HTTPRedirectHandler
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    opener=build_opener(NoRedirect())
    try:
        u=urlsplit(url)
        if u.scheme!='https' or not u.hostname or u.username or u.password: return None
        base=f'https://{u.netloc}'
        if base not in policies: policies[base]=robots(base)
        if not policies[base].can_fetch(AGENT,url): return None
        with opener.open(Request(url,headers={'User-Agent':AGENT,'Accept':'image/*'}),timeout=15) as response:
            ext=IMAGE_TYPES.get(response.headers.get_content_type())
            if not ext: return None
            raw=response.read(MAX_IMAGE+1)
            if not raw or len(raw)>MAX_IMAGE: return None
        folder=ROOT/'images';folder.mkdir(exist_ok=True)
        target=folder/(product_id+ext);temp=target.with_suffix('.tmp');temp.write_bytes(raw);temp.replace(target)
        return target.relative_to(ROOT).as_posix()
    except Exception:
        return None

def eur(s): return float(s.replace('.','').replace(',','.'))
def parse_price(text,store):
    if store=='Bottero Ski':
        a=re.search(r'Prezzo base\s*('+MONEY+r')\s*€',text,re.I)
        b=re.search(r'Prezzo\s*('+MONEY+r')\s*€',text,re.I)
        if b:
            price=eur(b.group(1)); reference=eur(a.group(1)) if a else None
            return price,reference if reference is not None and reference>=price and reference>0 else None
    vals=[eur(x) for x in re.findall(r'€\s*('+MONEY+r')',text)] if store=='Nencini Sport' else [eur(x) for x in re.findall(r'('+MONEY+r')\s*€',text)]
    if not vals: return None,None
    return vals[0],vals[1] if len(vals)>1 and vals[1]>=vals[0] else None

def canonical(u):
    p=urlsplit(u); return urlunsplit((p.scheme,p.netloc,p.path,'',''))
def key(store,u): return hashlib.sha256((store+'|'+canonical(u)).encode()).hexdigest()[:20]
def item(store,kind,segment,url,name,price,list_price,day,card_brand='',card_text=''):
    brand,source=recognize_brand(name,url,card_brand,card_text)
    return dict(id=key(store,url),store=store,kind=kind,segment=segment,url=canonical(url),name=name,brand=brand,brand_source=source,history=[dict(date=day,price=price,list_price=list_price)],last_seen=day,status='observed')

def robots(base):
    rp=RobotFileParser(); rp.set_url(base+'/robots.txt')
    try:
        with urlopen(Request(rp.url,headers={'User-Agent':AGENT}),timeout=25) as r: rp.parse(r.read().decode('utf-8','replace').splitlines())
    except Exception as e: raise RuntimeError('robots.txt non verificabile: '+str(e))
    return rp

# Select title anchors with actual product URLs and the smallest card ancestor with a price.
# Product URL shape differs by shop: Nencini uses /it/model-name.html (digits optional).
# Only accept same-origin links with a card-level price; avoid combining neighbouring cards.
EXTRACT=r'''({store,base}) => {
 const out=[]; const nen=store==='Nencini Sport';
 const origin=new URL(base).origin;
 const productURL=(raw)=>{try {const u=new URL(raw,base);if(u.origin!==origin)return null;
 const ok=nen?/^\/it\/[^/]+\.html$/i.test(u.pathname):/\d[^/]*\.html$/i.test(u.pathname);
 if(!ok)return null;u.search='';u.hash='';return u.href}catch{return null}};
 const links=e=>new Set([...e.querySelectorAll('a[href]')].map(a=>productURL(a.href)).filter(Boolean));
 const hasPrice=t=>/(?:€\s*[\d.]+,\d{2}|[\d.]+,\d{2}\s*€)/.test(t);
 const clean=t=>(t||'').trim();
 for(const a of document.querySelectorAll('a[href]')) {
  const url=productURL(a.href);if(!url)continue;
  const name=clean(a.innerText)||clean(a.getAttribute('title'))||clean(a.querySelector('img')?.alt);
  if(name.length<4||name.length>220||hasPrice(name))continue;
  let p=a;
  for(let i=0;i<9&&p;i++,p=p.parentElement){
   const t=p.innerText||'';if(t.length>1800||links(p).size>1)break;
   if(!hasPrice(t))continue;
   let image='',brand='',cardText=t,card=p;
   for(let j=0;j<4&&card;j++,card=card.parentElement){
    const ct=card.innerText||'';if(ct.length>1800||links(card).size>1)break;
    cardText=ct||cardText;
    const bn=card.querySelector('[itemprop=brand], .product-manufacturer, .product-brand, .manufacturer-name, .brand-name');
    if(bn&&!brand)brand=clean(bn.getAttribute('content')||bn.querySelector('[itemprop=name]')?.getAttribute('content')||bn.innerText);
    if(!image){const imgs=[...card.querySelectorAll('img')];
     const im=imgs.find(x=>productURL(x.closest('a')?.href)===url)||imgs.find(x=>x.alt&&name.toLowerCase().includes(x.alt.toLowerCase())&&x.alt.length>4)||imgs.find(x=>!/(logo|icon|flag|placeholder|spinner)/i.test((x.alt||'')+' '+(x.getAttribute('src')||'')));
     if(im){for(const raw of [im.getAttribute('data-src'),im.getAttribute('data-original'),im.getAttribute('data-lazy-src'),im.currentSrc,im.getAttribute('src')]){try{if(!raw)continue;const v=new URL(raw,base);if(v.protocol==='https:'&&!/placeholder|spinner|no-image/i.test(v.href)){image=v.href;break}}catch{}}}
    }
   }
   out.push({url,name,text:t,image,brand,cardText});break;
  }
 }
 return out;
}'''

def declared_total(text):
    m=re.search(r'Ci sono\s+([\d.]+)\s+prodotti',text,re.I) or re.search(r'Mostra i risultati\s*\(([\d.]+)\)',text,re.I)
    return int(m.group(1).replace('.','')) if m else None

def first_visible(locator):
    for i in range(locator.count()):
        candidate=locator.nth(i)
        if candidate.is_visible(): return candidate
    return None


def scan(page,source,rp,day):
    store,kind,segment,url=source; rows={}; expected=None; warnings=[]; finished=False
    if not rp.can_fetch(AGENT,url): raise RuntimeError('Percorso non consentito da robots.txt')
    def goto(u):
        if not rp.can_fetch(AGENT,u): raise RuntimeError('Pagina non consentita da robots.txt')
        response=page.goto(u,wait_until='domcontentloaded',timeout=65000)
        if not response or response.status>=400: raise RuntimeError('HTTP '+str(response.status if response else '?'))
        page.wait_for_timeout(2400)
    goto(url)
    # Do not use access challenges or authentication. Dismiss optional consent only when a reject button exists.
    for label in ['Rifiuta tutti','Rifiuta','Solo necessari','Continua senza accettare']:
        loc=page.get_by_role('button',name=label,exact=True)
        if loc.count() and loc.first.is_visible():
            try: loc.first.click(timeout=1200); break
            except Exception: pass
    if store=='Nencini Sport':
        # Check displayed destination. Do not silently mix other-country VAT with Italy.
        body=page.locator('body').inner_text()
        if not re.search(r'Spedisci a:\s*Italia\b',body,re.I): warnings.append('Destinazione Italia non confermata; verificare prezzi/IVA.')
    visited={page.url}; raw_seen=set(); excluded_ids=set(); no_price=set(); pages=0; stagnant=0
    for step in range(150):
        body=page.locator('body').inner_text()
        total=declared_total(body)
        if total is None:
            # On Nencini the count can be in a collapsed filter panel.
            total=declared_total(page.locator('body').text_content() or '')
        if total is not None: expected=max(expected or 0,total)
        pages+=1; before=len(raw_seen)
        for r in page.evaluate(EXTRACT,{'store':store,'base':page.url}):
            u=canonical(r['url']); k=key(store,u); raw_seen.add(k)
            if excluded(r['name'],u,segment):
                excluded_ids.add(k); continue
            # Avoid marketing links and duplicate product variants from card links.
            price,lp=parse_price(r['text'],store)
            if price is None or price<=0:
                no_price.add(k); continue
            no_price.discard(k); name=' '.join(r['name'].split())
            if k not in rows or len(name)>len(rows[k]['name']):
                prev_image=rows.get(k,{}).get('image_url')
                rows[k]=item(store,kind,segment.split(' / ',1)[0],u,name,price,lp,day,r.get('brand',''),r.get('cardText',''))
                if r.get('image') or prev_image: rows[k]['image_url']=r.get('image') or prev_image
            elif r.get('image') and not rows[k].get('image_url'): rows[k]['image_url']=r['image']
        # Always follow the actual next-page control; declared totals may count variants or exclusions.
        if store=='Bottero Ski':
            nxt=page.get_by_role('link',name=re.compile(r'^Prossimo$',re.I))
            if not nxt.count(): nxt=page.locator('a[rel=next], .pagination a.next, a.next.js-search-link')
            nxt=first_visible(nxt)
            if nxt is None: finished=True; break
            href=nxt.get_attribute('href')
            if not href: warnings.append('Link pagina successiva assente');break
            from urllib.parse import urljoin
            u=urljoin(page.url,href)
            if u in visited or u==page.url: warnings.append('Paginazione ripetuta');break
            visited.add(u);time.sleep(2)
            try: goto(u)
            except Exception as e: warnings.append('Pagina successiva: '+str(e)[:160]);break
        else:
            nxt=page.get_by_role('button',name=re.compile('Mostra (?:più|altri) (?:risultati|prodotti)|Carica altri',re.I))
            if not nxt.count(): nxt=page.get_by_role('link',name=re.compile('Mostra (?:più|altri) (?:risultati|prodotti)|Carica altri',re.I))
            nxt=first_visible(nxt)
            if nxt is None: finished=True;break
            if step and len(raw_seen)==before: warnings.append('Caricamento senza nuove schede');break
            try:
                previous={r['url'] for r in page.evaluate(EXTRACT,{'store':store,'base':page.url})}
                denied=[]
                def on_response(response):
                    if urlsplit(response.url).hostname==urlsplit(url).hostname and response.status in (401,403,429) and response.request.resource_type in ('xhr','fetch','document'):
                        denied.append(response.status)
                page.on('response',on_response)
                try:
                    nxt.click(timeout=12000)
                    # Wait for genuinely new product URLs, not a fixed 4-second delay.
                    for _ in range(24):
                        page.wait_for_timeout(1000)
                        if denied: break
                        if {r['url'] for r in page.evaluate(EXTRACT,{'store':store,'base':page.url})}-previous: break
                    else:
                        warnings.append('Nessuna nuova scheda dopo il caricamento');break
                    if denied:
                        warnings.append('Caricamento rifiutato: HTTP '+str(denied[0]));break
                finally:
                    page.remove_listener('response',on_response)
            except Exception as e: warnings.append('Paginazione: '+str(e)[:120]);break
    if not finished: warnings.append('Scansione interrotta prima della fine')
    if expected is None: warnings.append('Totale dichiarato non rilevato')
    elif len(raw_seen)<expected: warnings.append(f'Schede con prezzo candidato {len(raw_seen)}/{expected}; possibili schede non estratte')
    if no_price-excluded_ids: warnings.append(f'{len(no_price-excluded_ids)} schede con prezzo non leggibile')
    if not rows and expected!=0: warnings.append('Nessun articolo idoneo estratto')
    if store=='Nencini Sport' and any('Destinazione' in w for w in warnings):
        # Keep observed rows separate from comparable Italy prices.
        for row in rows.values(): row['history'][0]['market']='non confermato'
    return rows,dict(store=store,kind=kind,segment=segment,url=url,found=len(rows),expected=expected,seen=len(raw_seen),excluded=len(excluded_ids-set(rows)),pages=pages,unpriced=len(no_price-excluded_ids),status='partial' if warnings else 'ok',warnings=warnings)

def merge(db,found,reports,day):
    # Keep excluded legacy entries in a separate archive rather than destroying their history.
    archive={x['id']:x for x in db.get('excluded_archive',[])};old={}
    for p in db.get('products',[]):
        if p.get('status')=='sample': continue
        if excluded(p['name'],p.get('url',''),p.get('segment','')):
            archive[p['id']]=p;continue
        b,source=recognize_brand(p['name'],p.get('url',''))
        if p.get('brand','Non classificato')=='Non classificato' and b!='Non classificato':
            p['brand']=b;p['brand_source']=source
        old[p['id']]=p
    for k,p in found.items():
        if excluded(p['name'],p.get('url',''),p.get('segment','')): continue
        prior=old.get(k) or archive.pop(k,None)
        if prior:
            hist=prior['history'];obs=p['history'][0]
            p['history']=[h for h in hist if h['date']!=day]+[obs]
            p['history'].sort(key=lambda h:h['date'])
            if (p.get('brand')=='Non classificato' or (p.get('brand_source')=='famiglia modello' and prior.get('brand_source') in ('scheda','titolo','url'))) and prior.get('brand') not in (None,'Non classificato'):
                p['brand']=prior['brand'];p['brand_source']=prior.get('brand_source','storico')
            for field in ('image','image_url'):
                if not p.get(field) and prior.get(field):p[field]=prior[field]
        old[k]=p
    for k,p in old.items():
        if k not in found:p['status']='not_seen'
    db.update(products=list(old.values()),excluded_archive=list(archive.values()),last_run=day,reports=reports,initial_sample=False)
    return db

def save(db):
    raw=json.dumps(db,ensure_ascii=False,indent=2); tmp=DATA.with_suffix('.tmp');tmp.write_text(raw,encoding='utf-8');tmp.replace(DATA)
    # Inline data for file:// viewing; JSON script is separate, no fetching needed.
    (ROOT/'data.js').write_text('window.SKI_DATA = '+raw+';\n',encoding='utf-8')

def collect_images(found, db, policies):
    old={x['id']:x for x in db.get('products',[])}
    count=0
    for p in found.values():
        prior=old.get(p['id'],{})
        cached=prior.get('image')
        if cached and (ROOT/cached).is_file() and (not p.get('image_url') or p.get('image_url')==prior.get('image_url')):
            p['image']=cached;p.setdefault('image_url',prior.get('image_url'));count+=1;continue
        if p.get('image_url'):
            image=download_image(p['image_url'],p['id'],policies)
            if image: p['image']=image;count+=1
            elif cached and (ROOT/cached).is_file(): p['image']=cached;count+=1
            time.sleep(.35)
    print(f'Foto locali disponibili: {count}/{len(found)}',flush=True)


def main():
    from playwright.sync_api import sync_playwright
    parser=argparse.ArgumentParser();parser.add_argument('--store',choices=['bottero','nencini']);parser.add_argument('--headful',action='store_true');args=parser.parse_args()
    day=datetime.now(ZoneInfo('Europe/Rome')).date().isoformat(); db=json.loads(DATA.read_text(encoding='utf-8')) if DATA.exists() else {'products':[]}; reports=[];found={}; policies={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=not args.headful)
        ctx=browser.new_context(locale='it-IT',timezone_id='Europe/Rome',user_agent=AGENT)
        page=ctx.new_page()
        queue=list(SOURCES)
        for src in queue:
            store,kind,segment,url=src
            if args.store and not store.lower().startswith(args.store): continue
            base=BOT if store=='Bottero Ski' else NEN
            try:
                if base not in policies: policies[base]=robots(base)
                rows,rep=scan(page,src,policies[base],day)
                for k,p in rows.items():
                    if k in found:
                        prior=found[k]
                        if p['brand']=='Non classificato' and prior['brand']!='Non classificato':
                            p['brand']=prior['brand'];p['brand_source']=prior['brand_source']
                        if not p.get('image_url') and prior.get('image_url'):p['image_url']=prior['image_url']
                        # Keep first category, more specific overlapping listings do not overwrite it.
                        p['segment']=prior['segment'];p['kind']=prior['kind']
                    found[k]=p
                reports.append(rep)
                if needs_subcategories(rep):
                    queue.extend((store,kind,'Alpino / '+path.rsplit('/',1)[-1].split('-',1)[-1],BOT+path) for path in BOTTERO_SUBCATEGORIES[kind])
                    print('Copertura incompleta: aggiunte sottocategorie pubbliche per '+kind,flush=True)
            except Exception as e: reports.append(dict(store=store,kind=kind,segment=segment,url=url,found=0,expected=None,status='error',warnings=[str(e)[:300]]))
            print(reports[-1],flush=True);time.sleep(3)
        browser.close()
    if args.store:
        for x in db.get('products',[]):
            if not x['store'].lower().startswith(args.store): found[x['id']]=x # preserve other store; avoid fake observation below
        # Store-specific test mode does not write the persistent catalogue.
        print('Test parziale: nessun salvataggio.');return
    collect_images(found,db,policies)
    save(merge(db,found,reports,day)); print(f'{len(found)} prodotti osservati; risultati salvati.')
    if any(r['status']!='ok' for r in reports): print('Copertura non completa: consultare il report.')
if __name__=='__main__': main()
