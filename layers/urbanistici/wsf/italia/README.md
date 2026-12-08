# WSF Italia — superficie edificata per regione e comune
 
## Cos'è
 
Il **World Settlement Footprint (WSF)** è una famiglia di mappe globali degli insediamenti umani prodotte dal Centro Aerospaziale Tedesco (**DLR**) con ESA, a partire da immagini satellitari (Sentinel-1 radar, Sentinel-2 ottico, Landsat). Per ogni punto della Terra dicono se il suolo è costruito (edifici, strade, aree urbanizzate) oppure no.
 
Prodotti principali:
 
| prodotto | risoluzione | periodo | note |
|---|---|---|---|
| **WSF Tracker** | 10 m | da luglio 2016, ogni 6 mesi | sviluppato da DLR e MindEarth con ESA; formato GeoZarr |
| WSF 2019 | 10 m | 2019 | maschera binaria costruito / non costruito |
| WSF Evolution | 30 m | 1985–2015, annuale | storico da Landsat |
 
Questo layer deriva dal **WSF Tracker**.
 
## Cosa contiene questa cartella
 
Il raster originale (miliardi di pixel) **non** è nel repo. Qui ci sono solo i **dati aggregati** per i confini amministrativi ISTAT del repo:
 
- `regioni/` — superficie edificata per regione
- `comuni/` — superficie edificata per comune
 
Ogni riga si collega ai confini tramite `com_catasto_code`.
 
| campo | descrizione |
|---|---|
| `com_catasto_code` | chiave di unione con i confini ISTAT |
| `name` | denominazione |
| `area_km2` | superficie amministrativa |
| `built_km2_YYYYMMDD` | superficie edificata alla data del semestre |
| `built_pct_YYYYMMDD` | percentuale di territorio edificato |
 
## A cosa serve
 
- misurare il **consumo di suolo** e la crescita urbana nel tempo, comune per comune;
- confrontare comuni e regioni (densità edificata, espansione dal 2016);
- individuare la **dispersione urbana** e le aree in rapida espansione;
- dare contesto a mappe tematiche (servizi sociali, vertenze, reti di prossimità) in OpenMapper e nei siti WordPress;
- supportare analisi di pianificazione, rigenerazione urbana e uso dei beni comuni.
 
## Come si usa
 
Dai raw URL di GitHub, come gli altri layer del repo. Unire il CSV ai confini ISTAT con `com_catasto_code`, oppure usare direttamente il GeoJSON con `meta` incorporato.
 
## Aggiornamento
 
Il WSF Tracker esce ogni sei mesi; il repo si aggiorna **una volta l'anno** con `scripts/wsf_italia.py` (da scrivere): ritaglio dell'Italia dal raster, maschera sui confini ISTAT, aggregazione per territorio, aggiornamento di `metadata.json` e del manifest.
 
## Fonti e link
 
- Dataset WSF Tracker (MindEarth / DLR): https://source.coop/mindearth/wsf
- Progetto WSF, DLR: https://www.dlr.de/en/eoc/research-transfer/projects-missions/world-settlement-footprint-wsf-r
- Download WSF 2019: https://download.geoservice.dlr.de/WSF2019/
- Download WSF Evolution: https://download.geoservice.dlr.de/WSF_EVO/
- Catalogo STAC DLR: https://geoservice.dlr.de/eoc/ogc/stac/v1
- Articolo scientifico (WSF 2015): https://doi.org/10.1038/s41597-020-00580-5
- Presentazione ESA Italia: https://www.esa.int/Space_in_Member_States/Italy/Mappare_l_impronta_umana_dallo_spazio
- Post Zornade sulla partnership WSF / MindEarth: https://zornade.com/blog/world-settlement-footprint-mindearth-partnership/
- Confini ISTAT via Openpolis: https://github.com/guglielmo/geojson-italy
 
## Licenza
 
Da verificare per il WSF Tracker prima di pubblicare i dati (vedi `LICENSE.md`). Attribuzione prevista: *Contiene dati WSF © DLR / MindEarth; confini © ISTAT*.
