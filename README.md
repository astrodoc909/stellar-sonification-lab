# Stellar Sonification Lab 0.6.2

Applicazione desktop Python (Tkinter + Matplotlib), compatibile con Python 3.11.

## Avvio

```bash
python3 -m pip install --only-binary=:all: "matplotlib==3.7.5"
python3 app.py
```

## Funzioni

- Importazione cataloghi CSV e associazione delle colonne RA, Dec, magnitudine e B−V.
- Filtri numerici, selezione interattiva e esportazione CSV.
- RA crescente **predefinita** (0° a sinistra, 360° a destra) o decrescente.
- Colori astronomici approssimativi da B−V, uniformi con selettore, scala blu–rosso e grigi.
- Sfondo bianco/nero, dimensione stellare proporzionale alla luminosità o uniforme.
- Esportazione MIDI senza dipendenze aggiuntive: RA→istante della nota, B−V→altezza, magnitudine→intensità.

Per aggiornare la mappa dopo aver cambiato le opzioni, premere **Applica filtri e disegna**.
Il file MIDI non contiene suono registrato: aprirlo in una DAW o lettore MIDI.
La durata di ciascuna nota è limitata a 0,25 secondi; le note possono sovrapporsi per RA identiche.

## Test

```bash
python3 -m unittest discover -s tests -v
```

## Limiti

La colorazione B−V è indicativa e non calibrata. I cataloghi devono essere CSV con RA/Dec in gradi e magnitudine numerica. La sonificazione MIDI è un primo prototipo, non include ancora anteprima audio o mappature configurabili.

## Nuovo nella versione 0.5: filtro cromatico

Nel pannello **FILTRO PER COLORE STELLARE** scegli una categoria indicativa (blu, azzurro-bianco, bianco-giallastro, giallo, arancione, rosso) oppure **Intervallo personalizzato**, inserendo B−V minimo e massimo. La colonna B−V deve essere selezionata. Il filtro si combina con RA, Dec e magnitudine; agisce sulla mappa, sull'esportazione CSV e sul MIDI. Le categorie sono convenzioni orientative, non classificazioni spettrali rigorose. Le stelle senza B−V valido sono escluse dai filtri cromatici, ma incluse in «Tutti i colori».


## Versione 0.6: player audio sincronizzato (macOS)
- Seleziona Campanelli o Pad atmosferico, durata 1–600 secondi, premi Play.
- Pausa conserva la posizione; Play riprende da quella posizione; Stop azzera.
- Una linea RA segue il tempo e un anello evidenzia l'ultima stella suonata.
- Generazione audio WAV mono PCM con la sola libreria standard Python; ascolto tramite `afplay` integrato in macOS.
- Non richiede soundfont o librerie audio esterne. Per una riproduzione accurata su altri sistemi operativi occorre adattare il backend.
- L'indicatore visivo usa il tempo monotono del computer e può differire leggermente dall'uscita audio per la latenza del dispositivo.
- La barra è un indicatore di avanzamento; per spostare il punto di ascolto usare Pausa, trascinare e Play.
- Il timbro è una sintesi originale semplice, non un campionamento di strumenti reali.


## 0.6.1
Generazione audio su thread separato, indicatore di preparazione, avvio afplay corretto e ripresa da pausa tramite WAV ritagliato.

## 0.6.2 — Campane di vetro
- Nuovo timbro «Campane di vetro»: quattro parziali inarmoniche con decadimenti distinti e attacco rapido, coda fino a 1,8 s.
- Rimane selezionabile «Pad atmosferico».
- Le code delle note possono sovrapporsi; la mappatura B−V → altezza non cambia.
- Il vecchio nome «Campanelli» resta accettato dall’API per compatibilità.
- Testare l’ascolto sul Mac: i test automatici non verificano la resa acustica.


## Versione 0.6.3 — correzione Stop
Il pulsante Stop interrompe immediatamente la riproduzione senza attendere il processo audio sulla UI. I timer grafici pendenti vengono annullati, mentre la terminazione di afplay è gestita in background.

### Versione 0.6.4
Sintesi WAV vettorizzata con NumPy (già richiesto da Matplotlib), per ridurre l'attesa al primo Play. Stop conserva in cache la traccia audio: il successivo Play con stessi parametri riutilizza il WAV. Il cambio di catalogo o filtri invalida la cache.

## Versione 0.7 — Mappature configurabili
Tre selettori indipendenti: B−V / magnitudine / Do4 per altezza; magnitudine / B−V / fisso per intensità; RA crescente / RA decrescente / equidistante per tempo. Le stesse impostazioni si applicano a WAV e MIDI. Il cambio delle mappature invalida la cache audio. I valori mancanti di B−V usano il valore di fallback predefinito.


## Novità 0.8
- Modalità Semplice (predefinita): carica CSV, seleziona timbro e riproduci; mappature predefinite.
- Modalità Avanzata: tutte le impostazioni precedenti rimangono accessibili.
- Zoom +/−, rotella mouse, trascinamento mappa quando ingrandita, ripristino vista.
- Dimensione grafica stelle regolabile nella modalità avanzata (non modifica i dati né il suono).
- Font Avenir Next se installato, altrimenti Avenir/Helvetica Neue/Helvetica.
- Player ottimizzato e cache della 0.7 mantenuti.


## Novità 0.8.1
- Pulsante Esporta MIDI anche nella modalità Semplice (in Avanzata resta nella sezione MIDI).
- Testi e controlli del pannello sinistro leggermente ingranditi.
- Tipografia della griglia distinta dall'interfaccia: DejaVu Sans Mono per coordinate ed etichette degli assi, DejaVu Sans per il titolo.
- Motore audio invariato rispetto alla 0.8.
