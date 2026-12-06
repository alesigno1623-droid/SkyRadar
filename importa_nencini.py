"""Import user-saved catalogue HTML only. No HTTP, no browser automation."""
import argparse, csv, json, re, shutil, math
from pathlib import Path
from datetime import date
from urllib.parse import urljoin, urlsplit, unquote
from bs4 import BeautifulSoup
import collector as c
from price_guard import guarded_merge

STORE='Nencini Sport'
CATEGORIES={
 'sci':('Sci','Alpino','/it/sport/sci/sci/'),
 'scarponi':('Scarponi','Alpino','/it/sport/sci/scarponi/'),
 'sci_alpinismo':('Sci','Alpinismo','/it/sport/sci-alpinismo-e-freeride/sci/'),
 'scarponi_alpinismo':('Scarponi','Alpinismo','/it/sport/sci-alpinismo-e-freeride/scarponi/'),
 'kit':('Sci','Kit alpinismo','/it/sport/sci-alpinismo-e-freeride/kit-sci-e-attacchi/')}
NEG=re.compile(r'\b(?:bastoncini?|bastoni?|poles?|protector|back protector|paraschiena|guant[oi]|gloves?|mitten|pantalon[ei]?|pants|jacket|casch[io]|helmet|goggles|mascher[ae]|sacche?|bags?|boot bag|zaini?|socks?|calz[ei]|calzini|boot liner|liners?|scarpett[ae]|solette|ricambi?|accessor[yi]|crampons?|ramponi|pelli|skins|snowboard|doposc[iì]|apres ski|snow boots?|skiwear|abbigliamento|tut[ae]|gilet|leki)\b',re.I)
BOOT=re.compile(r'\b(?:scarpon[ei]|ski boots?|hawx|speedmachine|sportmachine|promachine|pro machine|dobermann (?:gp|wc|5)|drs|mach1|mach boa|cochise|zero g tour|raptor|alltrack|panterra|cabrio|s[ /-]pro|shift pro|backland (?:carbon|expert|ultimate|pro)|xt3|rx [0-9]|rs [0-9]|hf elite|hf [0-9]|vanguard|maestrale|gea|tlt|radical pro|hoji|f1(?: lt| gt)?|the curv (?:gt|one) [0-9])\b',re.I)
SKI=re.compile(r'\b(?:sci|skis?|racetiger|redster|hero (?:fis|elite|master|athlete|pro|jr)|dobermann|multigara|spitfire|enforcer|santa ana|supershape|mantra|peregrine|deacon|firebird|rustler|black pearl|rc4|the curv|addikt|qst|stance|forza|sender|experience|speed zone|speed course|m[ -]pro|primetime|wingman|amphibio|disruption|mindbender|bent|unleashed|anomaly|stormrider|laser)\b',re.I)
MONEY=re.compile(r'(?:€\s*('+c.MONEY+r')|('+c.MONEY+r')\s*€)')
REF=re.compile(r'listino|prezzo (?:base|originale|precedente|consigliato|di riferimento)|old.price|original.price|regular.price|list.price|price.old|price.regular|price.original|prezzo barrato|strikethrough',re.I)

def text(el): return ' '.join(el.stripped_strings) if el else ''
def product_url(raw):
    if not raw: return None
    u=urlsplit(urljoin(c.NEN+'/',raw))
    if u.scheme!='https' or u.netloc.lower() not in ('www.nencinisport.it','nencinisport.it') or not re.fullmatch(r'/it/[^/]+\.html',u.path,re.I): return None
    return c.NEN+u.path

def values(s): return [c.eur(a or b) for a,b in MONEY.findall(s)]
def classes(el): return ' '.join(el.get('class',[]))+' '+str(el.get('id',''))+' '+str(el.get('itemprop',''))
def prices(card):
    # Only use a reference price with explicit label, old-price class or strike-through.
    refs=set(); actual=set()
    for node in card.find_all(True):
        vv=values(text(node))
        if len(vv)==1 and (node.name in ('s','del','strike') or REF.search(classes(node)) or REF.search(text(node))): refs.add(vv[0])
        if node.get('itemprop')=='price':
            v=node.get('content') or node.get('value')
            try:
                if v: actual.add(float(v.replace(',','.')))
            except (ValueError,TypeError): pass
    if actual:
        if len(actual)!=1: return None,None
        p=actual.pop()
    else:
        vv=set(values(text(card)))-refs
        if len(vv)!=1: return None,None
        p=vv.pop()
    if not math.isfinite(p) or p<=0: return None,None
    rr={x for x in refs}
    return p,next(iter(rr)) if len(rr)==1 else None

def classify(name,url,kind,card):
    title=name+' '+c.slug_text(url)
    if c.excluded(name,url) or NEG.search(title):return 'excluded'
    # Explicit product type in a dedicated field is stronger than family guesses.
    meta=' '.join((n.get('content') or n.get('data-category') or text(n)) for n in card.select('[itemprop=category], [data-category], .product-category') if len(n.get('content') or n.get('data-category') or text(n))<180)
    if NEG.search(meta) or c.is_nordic(meta): return 'excluded'
    if kind=='Scarponi':
        if BOOT.search(title+' '+meta): return 'accepted'
    else:
        if BOOT.search(title+' '+meta): return 'review'
        if SKI.search(title+' '+meta): return 'accepted'
    return 'review'

def brand(card):
    n=card.select_one('[itemprop=brand], .product-brand, .manufacturer-name, .brand-name, .product-manufacturer')
    if not n:return ''
    child=n.select_one('[itemprop=name]')
    return n.get('content') or (child.get('content') if child else '') or text(n)

def local_image(card,url,source):
    for im in card.find_all('img'):
        a=im.find_parent('a',href=True)
        if not a or product_url(a['href'])!=url:
            if len(card.find_all('img'))!=1 or re.search(r'logo|icon|flag|placeholder|spinner',str(im.get('alt',''))+' '+str(im.get('src','')),re.I):continue
        for attr in ('src','data-src','data-original','data-lazy-src'):
            raw=im.get(attr,''); p=urlsplit(raw)
            if p.scheme or p.netloc or not p.path:continue
            f=(source.parent/unquote(p.path)).resolve()
            if not f.is_relative_to(source.parent.resolve()) or not f.is_file() or f.stat().st_size>c.MAX_IMAGE:continue
            ext=f.suffix.lower().replace('.jpeg','.jpg')
            if ext not in c.IMAGE_TYPES.values():continue
            b=f.read_bytes()[:16]
            if not ((ext=='.jpg' and b.startswith(b'\xff\xd8\xff')) or (ext=='.png' and b.startswith(b'\x89PNG\r\n\x1a\n')) or (ext=='.webp' and b.startswith(b'RIFF') and b[8:12]==b'WEBP') or (ext=='.gif' and b.startswith((b'GIF87a',b'GIF89a'))) or (ext=='.avif' and b[4:8]==b'ftyp' and b[8:12] in (b'avif',b'avis'))):continue
            return f,ext
    return None

def parse_file(source,cat,day,italy=False):
    kind,segment,path=CATEGORIES[cat]; raw=source.read_bytes()
    try: raw=raw.decode('utf-8-sig')
    except UnicodeDecodeError: pass
    soup=BeautifulSoup(raw,'html.parser')
    for el in soup(['script','style','template','noscript']):el.decompose()
    rows={}; review={}; excluded=set(); seen=set(); photos={}; body=text(soup)
    market=italy and bool(re.search(r'Spedisci a:\s*Italia\b',body,re.I))
    for a in soup.select('a[href]'):
        url=product_url(a['href'])
        if not url:continue
        im=a.find('img'); name=text(a) or a.get('title','') or (im.get('alt','') if im else '')
        if len(name)<4 or len(name)>220 or values(name):continue
        card=None; candidate=a
        for _ in range(9):
            if candidate is None or candidate.name in ('body','html','[document]'):break
            links={product_url(x['href']) for x in candidate.select('a[href]')};links.discard(None)
            if len(links)>1 or len(text(candidate))>1800:break
            if values(text(candidate)) or candidate.select_one('[itemprop=price]'):
                card=candidate
                # Expand within same product card to capture reference, brand and photo.
                for _ in range(3):
                    up=card.parent
                    if up is None or up.name in ('body','html','[document]'):break
                    urls={product_url(x['href']) for x in up.select('a[href]')};urls.discard(None)
                    if urls!={url} or len(text(up))>1800:break
                    card=up
                break
            candidate=candidate.parent
        if card is None:continue
        seen.add(url); decision=classify(name,url,kind,card)
        if decision=='excluded':excluded.add(url);continue
        p,lp=prices(card)
        photo=local_image(card,url,source)
        if photo:photos[url]=photo
        if decision!='accepted' or p is None:
            review[url]=(cat,name,url,p,lp,'Tipo da verificare' if decision!='accepted' else 'Prezzo ambiguo')
            continue
        row=c.item(STORE,kind,segment,url,name,p,lp,day,brand(card),text(card));row['history'][0]['source']='HTML manuale';row['history'][0]['market']='Italia' if market else 'non confermato'
        if url not in rows or len(name)>len(rows[url]['name']):rows[url]=row
    for url in rows:review.pop(url,None)
    return rows,review,excluded,seen,photos,c.declared_total(body)

def combine(db,found,reports,day,selected):
    # Merge only manual categories; don't fake observations or touch Bottero.
    selected=set(selected)
    keep=[]; current=[]; archive={p['id']:p for p in db.get('excluded_archive',[])}
    for p in db.get('products',[]):
        if p.get('store')==STORE and (c.excluded(p['name'],p.get('url',''),p.get('segment','')) or NEG.search(p['name']+' '+c.slug_text(p.get('url','')))):
            archive[p['id']]=p;continue
        if p.get('store')==STORE and (p.get('kind'),p.get('segment')) in selected:current.append(p)
        else:keep.append(p)
    # Existing rows may have a different segment; reconcile by canonical product ID.
    keys=set(found); current+= [p for p in keep if p['id'] in keys];keep=[p for p in keep if p['id'] not in keys]
    result=guarded_merge(c.merge,dict(db,products=current,excluded_archive=list(archive.values())),found,reports,day)
    result['products']=keep+result['products']
    return result

def approved_rows(path, review, day):
    if not path.is_file():return {},set()
    accepted={}; done=set()
    def number(v):
        v=str(v or '').strip().replace('€','').strip()
        if not v:return None
        if ',' in v:v=v.replace('.','').replace(',','.')
        if not re.fullmatch(r'\d+(?:\.\d{1,2})?',v):raise ValueError(v)
        n=float(v)
        if not 0<n<100000:raise ValueError(v)
        return n
    with path.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f,delimiter=';'):
            if (r.get('Conferma') or '').strip().upper()!='SI' or r.get('Data')!=day:continue
            u=r.get('URL'); original=review.get(u)
            if not original or r.get('Cartella')!=original[0]:continue
            try:
                cat,name,_,_,_,_=original; price=number(r.get('Prezzo')); lp=number(r.get('Listino'))
                if price is None or (lp is not None and lp<price):raise ValueError('prezzo')
                kind,seg,_=CATEGORIES[cat]; p=c.item(STORE,kind,seg,u,name,price,lp,day,r.get('Marca',''))
                p['history'][0].update(source='HTML manuale',market='non confermato')
                accepted[p['id']]=p;done.add(u)
            except (ValueError,TypeError):print('Riga approvata con prezzo non valido:',u)
    return accepted,done

def main():
    ap=argparse.ArgumentParser();ap.add_argument('folder',nargs='?');ap.add_argument('--date',default=date.today().isoformat());ap.add_argument('--italy',action='store_true',help='conferma manualmente Italia; deve comparire anche nel file');ap.add_argument('--yes',action='store_true');args=ap.parse_args()
    date.fromisoformat(args.date)
    if not args.folder:
        from tkinter import Tk, filedialog
        root=Tk();root.withdraw();args.folder=filedialog.askdirectory(title='Seleziona cartella Nencini con sottocartelle');root.destroy()
    if not args.folder:return
    folder=Path(args.folder).resolve(); found={};reports=[];review={};photos={};selected=[]; db=json.loads(c.DATA.read_text(encoding='utf-8'))
    for cat,(kind,seg,path) in CATEGORIES.items():
        files=sorted(p for p in (folder/cat).glob('*') if p.suffix.lower() in ('.html','.htm') and p.is_file());
        if not files:continue
        oldfiles=[f for f in files if date.fromtimestamp(f.stat().st_mtime).isoformat()!=args.date]
        if oldfiles: print(cat,': ignorate',len(oldfiles),'pagine con data di salvataggio diversa da',args.date)
        files=[f for f in files if f not in oldfiles]
        if not files:continue
        rows={};rev={};excluded=set();seen=set();expected=[];local={}
        for f in files:
            r,v,e,s,im,total=parse_file(f,cat,args.date,args.italy); rows.update(r);rev.update(v);excluded|=e;seen|=s;local.update(im)
            if total is not None:expected.append(total)
        for u in rows:rev.pop(u,None)
        review.update(rev); n=max(expected) if expected else None
        warnings=['Importazione manuale: completezza non verificata automaticamente.']
        if rev:warnings.append(f'{len(rev)} schede da verificare nel CSV di revisione')
        if n is not None and len(seen)<n:warnings.append(f'Schede individuate {len(seen)}/{n}')
        if not rows:warnings.append('Nessuna scheda valida: dati precedenti conservati.')
        else:selected.append((kind,seg))
        reports.append(dict(store=STORE,kind=kind,segment=seg,url=c.NEN+path,found=len(rows),seen=len(seen),expected=n,excluded=len(excluded-set(rows)),pages=len(files),unpriced=len(rev),status='partial',warnings=warnings,source='HTML manuale',date=args.date))
        for u,row in rows.items():found[row['id']]=row
        photos.update(local)
        print(cat,':',len(rows),'validi /',len(seen),'schede individuate; totale dichiarato:',n)
    review_file=folder/'REVISIONE_NENCINI.csv'
    accepted,done=approved_rows(review_file,review,args.date)
    for p in accepted.values():
        found[p['id']]=p; pair=(p['kind'],p['segment'])
        if pair not in selected:selected.append(pair)
        for r in reports:
            if (r['kind'],r['segment'])==pair:
                r['found']+=1;r['unpriced']=max(0,r['unpriced']-1)
    for u in done:review.pop(u,None)
    with review_file.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Cartella','Nome','URL','Prezzo','Listino','Motivo','Data','Marca','Conferma']);w.writerows([[("'"+v) if isinstance(v,str) and v.startswith(('=','+','-','@')) else v for v in (*row,args.date,'','')] for row in review.values()]);
        for p in accepted.values():
            cat=next(k for k,v in CATEGORIES.items() if v[:2]==(p['kind'],p['segment']));h=p['history'][0];w.writerow([cat,p['name'],p['url'],h['price'],h['list_price'],'Confermato manualmente',args.date,p['brand'],'SI'])
    print('Schede da verificare:',review_file)
    if not found:print('Nessun prodotto valido, database invariato.');return
    print('Totale articoli validi:',len(found),'Foto locali:',len(photos))
    if not args.yes and input('Confermi importazione nel database locale? [s/N] ').strip().lower()!='s':return
    # Backup outside repo, only local saved files used for photos.
    from datetime import datetime
    shutil.copy2(c.DATA,folder/('data_pre_importazione_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json'))
    for p in found.values():
        if p['url'] in photos:
            src,ext=photos[p['url']];target=c.ROOT/'images'/(p['id']+ext);target.parent.mkdir(exist_ok=True);shutil.copy2(src,target);p['image']=target.relative_to(c.ROOT).as_posix()
    pairs={(r['kind'],r['segment']) for r in reports}
    reports=[r for r in db.get('reports',[]) if r.get('store')!=STORE or (r.get('kind'),r.get('segment')) not in pairs]+reports
    c.save(combine(db,found,reports,args.date,selected));print('Importazione salvata. Controlla index.html prima di Commit e Push.')

if __name__=='__main__':main()
