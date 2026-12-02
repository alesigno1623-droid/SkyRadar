# Ski Radar 3.0 — Black & White
Dashboard locale, archivio prezzi settimanale e immagini prodotto. Il progetto non è ancora pubblicato online.

## Windows (consigliato Python 3.12)
1. Estrai TUTTO lo ZIP in una cartella stabile (es. C:\SkiRadar3), non aprire direttamente lo ZIP.
2. Installa Python 3.12 con Add Python to PATH, se non presente. Il file di avvio prova prima il launcher py -3.12 e in alternativa python. Con versioni più recenti la compatibilità va verificata.
3. Doppio clic su AVVIA_SKI_RADAR.bat. Si posiziona automaticamente nella cartella corretta, crea l'ambiente .venv, installa le librerie e Chromium e tenta la scansione. Apre index.html al termine. Se appare un errore, copia il messaggio. Non avviare più scansioni contemporaneamente.
4. Apri index.html quando vuoi per vedere l'ultimo archivio; non serve Internet per consultare i dati e le foto locali. Dopo una nuova scansione ricarica la pagina.
5. Dopo una prima scansione riuscita, doppio clic su ATTIVA_AGGIORNAMENTO.bat per registrare il task ogni venerdì alle 08:00. Il PC deve essere acceso; Windows può recuperare un'esecuzione persa. Non è un servizio cloud. Se Windows nega i permessi, consulta l'Utilità di pianificazione.

## Funzioni
- Schede prodotto responsive, tema bianco/nero, ordinamento predefinito per prezzo attuale decrescente; prezzo crescente, sconto %, risparmio €, nome, ribassi.
- Prezzo di listino pubblicato dal negozio, prezzo attuale, sconto calcolato e risparmio; riferimento assente o incoerente = nessun calcolo. Prezzo a livello articolo, non necessariamente ogni taglia.
- Filtri, preferiti, storico, CSV, link al negozio, stato fonti. Le foto sono estratte dai riquadri prodotto quando identificabili, scaricate in images/ e riutilizzate se disponibili; il pulsante Scarica foto appare per le immagini locali. Foto mancanti indicate esplicitamente; niente immagini inventate.
- Nessuna categoria sci di fondo; filtro aggiuntivo su nome, URL e segmento. Restano sci alpini, touring, freeride, usato e luxury dove configurati. Il filtro è euristico e richiede controllo sui casi ambigui.

## GitHub (opzionale)
Carica tutti i file, incluse .github e images, in un repository preferibilmente privato. Verifica prima i termini e i diritti di uso dei negozi e delle foto. Attiva Actions e avvia manualmente Aggiornamento settimanale prezzi. La pianificazione è venerdì 07:17 UTC (08:17 in inverno, 09:17 in estate). Il workflow salva dati e immagini nel repository. La pubblicazione web via Pages è separata e non è stata attivata. Verifica limiti di spazio e durata del workflow prima di usare il catalogo completo.

## Limiti e verifica
Raccoglitore su pagine pubbliche, verifica robots.txt; se non verificabile si ferma per la fonte. Nessun aggiramento di protezioni. I download immagini sono limitati a HTTPS, MIME immagine, 5 MiB e policy robots; redirect non verificati non seguiti. Verifica le condizioni d'uso e i diritti sulle immagini prima della raccolta e della pubblicazione. Le foto possono mancare per blocchi, markup non riconosciuto o limiti del sito. La copertura non è garantita: consulta Stato raccolta, che indica errori, conteggi e anomalie. Nencini: mercato Italia non confermato = esclusione da minimi e ribassi comparabili. I prodotti non rilevati restano nello storico senza dedurre esaurimento. I 4 prezzi campione della versione precedente, del 25/11/2026, non sono una scansione completa e non rappresentano prezzi correnti; nessuna foto campione reale disponibile in questa consegna. L'ambiente di sviluppo non consente richieste live ai siti; necessario verificare la prima scansione su Windows. Test isolati: python -m unittest -v. Modalità di prova singolo negozio: python collector.py --store bottero (non salva).
