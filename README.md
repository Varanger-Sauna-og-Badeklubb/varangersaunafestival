# varangersaunafestival.no

Nettsiden til Varanger saunafestival. Enkel statisk side: ingen database, ingen innlogging, ingenting som må oppdateres.

## Slik henger det sammen

| Mappe / fil | Hva det er |
|---|---|
| `innhold/` | **Alt innholdet.** Det er her du (eller Claude) endrer ting. |
| `innhold/festival.json` | Navn, år, datoer, ingress, sitat, sosiale medier, støttespillere |
| `innhold/program/ÅÅÅÅ.json` | Programmet for hvert år. `"publisert": false` viser «programmet kommer» |
| `innhold/saunaer.json` | Saunaene og stoppene langs fjorden |
| `innhold/praktisk.json` | Saunavett, hva man tar med, reise, spørsmål og svar |
| `innhold/vilkar.md` | Vilkår og betingelser |
| `static/bilder/` | Bildene. Filnavnet må stemme med det som står i innholdsfilene |
| `static/stil.css` | Farger og skrift – endres øverst i filen |
| `build.py` | Lager ferdige sider av innholdet |
| `site/` | Ferdig bygget nettside. Netlify publiserer denne. **Ikke rediger direkte.** |

## Endre noe

Enklest: åpne repoet i Claude og si hva som skal endres. Claude følger oppskriften i `.claude/skills/festivalnettside/SKILL.md`.

For hånd:
1. Endre filen i `innhold/` (eller legg et bilde i `static/bilder/`)
2. Kjør `python3 build.py` – den sier fra om feil og glemte plassholdere
3. Send endringene til GitHub. Netlify publiserer automatisk etter et minutt.

## Nytt festivalår

1. Lag `innhold/program/2028.json` (kopier fjorårets, tøm `arrangementer`, sett `"publisert": false`)
2. Sett `"aar": 2028` og nye datoer i `festival.json`
3. Når programmet er klart: fyll inn arrangementene og sett `"publisert": true`

Fjorårets program vises automatisk som «Slik så det ut» til det nye er publisert.

## Eiere

Repoet ligger i GitHub-organisasjonen `Varanger-Sauna-og-Badeklubb`. Sørg for at minst to personer er eiere.
