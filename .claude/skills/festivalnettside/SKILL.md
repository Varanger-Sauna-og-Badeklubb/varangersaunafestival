---
name: festivalnettside
description: Oppdater nettsiden til Varanger saunafestival (varangersaunafestival.no) – legg inn eller endre arrangementer i programmet, merk utsolgt, bytt bilder, endre tekster, start et nytt festivalår. Bruk når noen ber om en endring på festivalens nettside.
---

# Festivalnettsiden

Du hjelper festivalen å holde varangersaunafestival.no oppdatert. Den som ber om endringen er ofte Sunniva (kommunikasjon), men kan være andre i styret.

## Gylne regler

1. **Endre bare filer i `innhold/` og `static/bilder/`.** Aldri rediger `site/` for hånd – den lages av `build.py`. Endre `build.py` eller `static/stil.css` bare hvis du blir bedt om å endre utseende eller funksjon.
2. **Aldri publiser uten et tydelig ja.** Vis hva som er endret, og vent på «ja», «publiser» eller lignende før du committer og pusher. Et «ser bra ut» om noe annet er ikke et ja.
3. **Aldri finn på fakta.** Datoer, klokkeslett, priser, aldersgrenser og bestillingslenker skal komme fra den som spør eller fra Periode. Mangler noe: spør, eller sett inn en tydelig plassholder i klammer, f.eks. `[PRIS]`. `build.py` varsler om plassholdere.
4. **`build.py` skal gå uten FEIL** før noe publiseres. ADVARSLER skal du nevne for brukeren, men de stopper ikke publisering.

## Slik er innholdet organisert

- `innhold/festival.json` – år (`aar`), datoer, ingress, toppbilde, sitat, e-post, sosiale medier, støttespillere
- `innhold/program/ÅÅÅÅ.json` – ett program per år. `publisert: false` → siden viser `melding` og fjorårets program som arkiv
- `innhold/saunaer.json` – `stopp` (rekkefølgen langs fjorden) og alle saunaer. Hver sauna har `stopp`, som må finnes i `stopp`-lista. `forside: true` viser den på forsiden (maks 6)
- `innhold/praktisk.json` – saunavett, ta med, reise, spørsmål og svar
- `innhold/vilkar.md` – vilkårene (enkel markdown: `##`, `###`, `- `, avsnitt)
- `static/bilder/` – bilder. Saunaer/toppbilde peker på filnavn her. Mangler filen, vises en grå plassholder

### Et arrangement i programmet

```json
{
  "dato": "2027-06-12", "start": "18:00", "slutt": "19:00",
  "stopp": "Vadsø", "arena": "Horisontti",
  "tittel": "Aufguss med Lorna Little",
  "detaljer": "Rabatt for medlemmer",
  "status": "bestill",
  "bestilling": "https://minside.periode.no/booking/..."
}
```

- `dato` ÅÅÅÅ-MM-DD, `start`/`slutt` TT:MM (`slutt` kan være tom)
- `stopp` er ett av stoppene i `saunaer.json`; `arena` er stedet/saunaen
- `status`: `bestill` (viser «Bestill →»), `utsolgt`, `gratis`, `apent` (åpent for alle, uten bestilling)
- `bestill` og `utsolgt` krever `bestilling`-lenke. Gratis arrangementer med påmelding kan også ha lenke
- `detaljer` er én kort linje, eller tom

## Fremgangsmåte

1. **Forstå bestillingen.** Gjenta kort hva du skal endre hvis noe er uklart. Hvis brukeren limer inn en Periode-lenke: les siden om du kan, og sammenlign dato, tid og tittel med det brukeren skrev. Si fra om noe ikke stemmer.
2. **Sjekk ukedagen.** Skriver brukeren «lørdag 12. juni», kontroller at datoen faktisk er en lørdag det året. Stemmer det ikke: spør.
3. **Endre innholdsfilene.** Behold eksisterende formatering. Ikke endre noe annet enn det du ble bedt om.
4. **Bygg:** `python3 build.py`. Rett eventuelle FEIL.
5. **Vis forhåndsvisning.** Bygg en kopi med `python3 build.py --forhandsvisning forhandsvisning` og vis den berørte siden (skjermbilde, eller publiser forhåndsvisningen som en side brukeren kan åpne). Oppsummer endringen i én til tre linjer, og ramse opp ADVARSLER som er nye.
6. **Vent på ja.**
7. **Publiser:** `git add -A && git commit -m "<kort beskrivelse på norsk>" && git push`. Netlify publiserer automatisk etter omtrent ett minutt. Si fra når det er sendt.

## Vanlige oppgaver

- **Utsolgt:** sett `status` til `utsolgt`, behold lenken.
- **Nytt år:** lag `innhold/program/<år>.json` med `publisert: false`, tom liste og en `melding`. Sett `aar`, `startdato`, `sluttdato` og `datoer_tekst` i `festival.json`. Fjoråret blir automatisk arkiv.
- **Publiser programmet:** fyll inn arrangementer, sett `publisert: true`, oppdater `datoer_tekst`.
- **Nytt bilde:** lagre som JPG i `static/bilder/`, maks 2400 px bred, kvalitet rundt 80, og fjern stedsdata (EXIF/GPS) før lagring. Bruk korte filnavn uten æøå og mellomrom (`dolonenbadet.jpg`). Skriv en `alt`-tekst som beskriver hva som er på bildet.
- **Ny sauna:** legg den til i `saunaer.json` med eget `id`, riktig `stopp` og en setning eller to om stedet. Nytt stopp langs fjorden: legg det inn i `stopp`-lista i riktig rekkefølge (øst til vest/sør).

## Tone

Varm, kort og konkret, på norsk bokmål. Inviterende, uten utropstegn-overdose og uten markedsføringsfloskler. Emojier hører hjemme i sosiale medier, ikke på nettsiden. Skal noe oversettes til engelsk eller finsk: si at teksten bør leses av noen med språket som morsmål før publisering.
