# Confini amministrativi d'Italia

GeoJSON WGS84 (EPSG:4326), situazione al 1 gennaio 2026. Ogni file ha il membro `meta`.

```
regioni/regioni.geojson
regioni/<regione>/<regione>.geojson
regioni/<regione>/province/province.geojson          province della regione
regioni/<regione>/province/<sigla>/<sigla>.geojson
regioni/<regione>/province/<sigla>/comuni/comuni.geojson   comuni della provincia
.../comuni/roma/{roma.geojson, municipi/, quartieri/, zone-urbanistiche/}
```

Comuni sardi: usare `com_catasto_code` come chiave, non il codice ISTAT (cambiato con la riforma 2026).
Fonte e licenza: ISTAT via Openpolis, CC BY 4.0 (vedi `LICENSE.md`). Municipi, quartieri e zone urbanistiche di Roma hanno fonti diverse: vedi `LICENSE.md` nella cartella `comuni/roma/`.
