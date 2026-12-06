# Mockup reale · Nook Casa 0.11.0

![Layout live e-ink 800 × 600](images/mockup-v011.png)

Questa PNG **è generata dal renderer Pillow realmente installabile**, con dati completamente dimostrativi. L'add-on trasmette all'APK il consueto bitmap 600 × 800 ruotato; l'orientamento scelto nell'installazione locale rimane preservato.

## Gerarchia

- **Intestazione:** data ampia, santo sulla seconda riga, ultimo aggiornamento LDP in alto a destra. Nessun titolo «Nook Casa» e nessuna riga orizzontale sotto il santo.
- **Agenda (sinistra):** fino a sei appuntamenti del calendario personale, raggruppati per giorno.
- **Destra:** meteo (oggi e tre previsioni), AQI, allergeni, produzione FV, prelievo dalla rete, consumo energetico, SOC batteria domestica e kWh caricati/scaricati oggi, XPENG con % e autonomia reale, rifiuti.
- **Notizie (fascia inferiore):** titolo e icona piccoli, testo principale leggibile e fino a tre aggiornamenti realmente pubblicati dal canale pubblico Ultimora. Un eventuale sciopero locale pertinente può occupare uno degli aggiornamenti.
- **Non mostrati:** batteria Nook, modo di funzionamento PDC, dettagli ACS, allarmi Protezione Civile e pulsanti touch.

L'immagine originale approvata era un concept ad alta risoluzione e conteneva una foto e più articoli di esempio. La resa funzionante a **800 × 600 pixel reali** mantiene l'impostazione e la gerarchia, ma non attribuisce fotografie inventate a notizie autentiche. Se non ci sono dati validi, si visualizzano trattini o messaggi di indisponibilità invece di contenuto inventato.

Per rigenerare il mockup: `python3 tests/generate_mockup_v011.py`.
