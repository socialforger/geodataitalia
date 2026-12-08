# Geodata Italia
Dati geografici aperti dell'Italia

I dataset sono divisi in due sezioni: 

- `boundaries`: confini amministrativi (regioni, province, comuni, municipi, quartieri, zone urbanistiche).
- `layers`: layer tematici (punti, linee, aree) al livello geografico più piccolo che coprono per intero.

Ogni dataset ha propri `README.md` e `LICENSE.md`

Ogni file è GeoJSON WGS84 con il membro `meta`. 

`manifest.json` elenca tutti i file con peso, hash, licenza e metadati; si rigenera da solo a ogni push.

URL grezzo: `https://raw.githubusercontent.com/socialforger/geodataitalia/main/<percorso>`
