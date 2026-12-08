# geodataitalia

Dati geografici aperti italiani, organizzati per area geografica e divisi in due radici con lo stesso percorso:

- `boundaries/italia/...`: confini amministrativi (regioni, province, comuni, municipi, quartieri, zone urbanistiche).
- `layers/italia/...`: layer tematici (punti, linee, aree) al livello geografico più piccolo che coprono per intero.

Ogni cartella ha il proprio `README.md` e `LICENSE.md`: le licenze cambiano da un dato all'altro. Ogni file è GeoJSON WGS84 con il membro `meta`.
`manifest.json` elenca tutti i file con peso, hash, licenza e metadati; si rigenera da solo a ogni push.

URL grezzo: `https://raw.githubusercontent.com/socialforger/geodataitalia/main/<percorso>`
