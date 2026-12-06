"""Review pending prices locally; never query stores automatically."""
import json,shutil
from datetime import datetime
from pathlib import Path
import collector as c
from price_guard import approve,hard_errors

def main():
    db=json.loads(c.DATA.read_text(encoding='utf-8')); alerts=db.get('price_alerts',{})
    keys=list(alerts)
    if not keys: print('Nessuna anomalia da revisionare.');return
    for i,k in enumerate(keys,1):
        a=alerts[k];p=a['candidate'];h=p['history'][0];old=a.get('previous') or {}
        print(f"\n{i}. {p['store']} | {p['name']} | {h['date']}\n   Prezzo rilevato {h['price']} EUR, listino {h.get('list_price')}, precedente {old.get('price')}\n   {'; '.join(a['reasons'])}\n   {p['url']}")
    print('\nVerifica il prezzo sulla pagina del negozio (stesso modello, mercato, taglia).')
    backup=False
    while True:
        choice=input('Numero da approvare, oppure INVIO per uscire: ').strip()
        if not choice:break
        if not choice.isdigit() or not 1<=int(choice)<=len(keys): print('Numero non valido');continue
        k=keys[int(choice)-1]
        if k not in alerts:print('Già approvato.');continue
        if alerts[k].get('hard_errors') or hard_errors(alerts[k]['candidate']['history'][0]):print('Prezzo incoerente: correggi la fonte, non approvabile.');continue
        if input('Confermi di aver verificato il prezzo e il listino? [s/N] ').strip().lower()!='s':continue
        if not backup:
            folder=c.ROOT.parent/'SkyRadar_backup';folder.mkdir(exist_ok=True)
            shutil.copy2(c.DATA,folder/('data_pre_revisione_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json'));backup=True
        approve(db,k);c.save(db);print('Approvato e salvato. Esegui Commit, Push e solo_pubblicazione.')
if __name__=='__main__':main()
