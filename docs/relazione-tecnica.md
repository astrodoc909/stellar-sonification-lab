# Relazione tecnica — Stellar Sonification Lab 0.4 (bozza)

## Scopo
Analizzare cataloghi stellari CSV con interfaccia grafica, filtraggio, visualizzazione RA–Dec e conversione dei parametri in eventi MIDI.

## Architettura
`app.py` contiene la GUI Tkinter e integra un grafico Matplotlib. `stellar_lab/catalog.py` gestisce lettura, validazione, filtri ed esportazione. `stellar_lab/visualization.py` definisce funzioni pure per dimensione, colore e identificazione delle stelle. `stellar_lab/sonification.py` genera un file Standard MIDI formato 0 senza librerie MIDI esterne.

## Scelte scientifiche
La coordinata RA è espressa in gradi, da 0° a 360°, e la declinazione tra −90° e +90°. Per impostazione predefinita l'asse RA cresce da sinistra a destra. Il diametro apparente dei marcatori non rappresenta il diametro fisico della stella: l'area del punto è legata al flusso relativo tramite la relazione fotometrica F ∝ 10^(−0,4m), con limiti di leggibilità. I colori derivati dall'indice B−V sono classi cromatiche indicative, non una ricostruzione fotometrica calibrata.

## Sonificazione MIDI, prototipo
Per una durata T in secondi, l'istante di attacco è t = RA/360 × T. Il pitch è derivato dall'indice B−V, con valori più bassi associati a note più acute; in assenza del dato si usa MIDI 60. La velocity dipende dalla magnitudine, con stelle più luminose associate a velocity maggiore. I valori vengono limitati all'intervallo MIDI ammesso. Il file MIDI è formato da eventi note-on/note-off, non da un file audio.

## Test
Test unitari con `unittest` per cataloghi, visualizzazione, mapping e serializzazione MIDI. Comando: `python3 -m unittest discover -s tests -v`.

## Sviluppi futuri
Anteprima audio, mappature selezionabili, formati FITS/VOTable e prestazioni su grandi cataloghi.


## Versione 0.5: selezione per indice di colore

È stato introdotto il modulo `stellar_lab/color_filter.py`, che definisce intervalli orientativi di B−V e una funzione pura `filter_by_color`. Il filtraggio cromatico viene eseguito dopo i filtri geometrici e fotometrici. Le stelle prive di un indice B−V numerico sono escluse quando il filtro cromatico è attivo. La stessa lista selezionata alimenta mappa, esportazione CSV e generazione MIDI, garantendo coerenza tra rappresentazione visiva e sonora. I limiti di intervallo sono inferiori inclusivi e superiori esclusivi per le categorie predefinite, mentre entrambi inclusivi per l'intervallo personalizzato. I valori cromatici sono approssimazioni didattiche.
