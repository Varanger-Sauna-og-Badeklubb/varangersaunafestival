#!/usr/bin/env python3
"""Bygger varangersaunafestival.no fra filene i innhold/ til mappen site/.

Bruk:
    python3 build.py                      bygg til site/ (det Netlify publiserer)
    python3 build.py --forhandsvisning DIR  bygg en kopi med index.html-lenker,
                                            som kan åpnes direkte fra disk

Trenger bare Python 3 – ingen pakker å installere.
Skriptet sjekker innholdet og skriver ADVARSEL/FEIL. Ved FEIL bygges ingenting.
"""
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROT = Path(__file__).resolve().parent
INNHOLD = ROT / "innhold"
STATISK = ROT / "static"

MANEDER = ["januar", "februar", "mars", "april", "mai", "juni", "juli",
           "august", "september", "oktober", "november", "desember"]
UKEDAGER = ["Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag"]
UKEDAGER_KORT = ["Man", "Tir", "Ons", "Tor", "Fre", "Lør", "Søn"]
STATUSER = {
    "bestill": ("Bestill →", "status-bestill"),
    "utsolgt": ("Utsolgt", "status-utsolgt"),
    "gratis": ("Gratis", ""),
    "apent": ("Åpent for alle", ""),
}
MENY = [("program/", "Program"), ("saunaene/", "Saunaene"),
        ("om/", "Om festivalen"), ("praktisk/", "Praktisk")]
TEMAER = {"midnattssol": "Midnattssol", "multe": "Multe og myr", "tyttebaer": "Tyttebær og røyk"}
TEMAFARGER = {"midnattssol": ("#F2A27E", "#17324A"), "multe": ("#E8892B", "#2F3B25"), "tyttebaer": ("#B0213A", "#3B1E24")}

advarsler, feil = [], []
FORHANDSVISNING = False
e = html.escape


# ---------- innlesing og sjekk ----------

def les_json(sti):
    try:
        return json.loads(sti.read_text(encoding="utf-8"))
    except json.JSONDecodeError as f:
        feil.append(f"{sti.relative_to(ROT)}: ugyldig JSON (linje {f.lineno}): {f.msg}")
        return {}


def finn_plassholdere(verdi, hvor):
    if isinstance(verdi, str):
        for treff in re.findall(r"\[[A-ZÆØÅ][A-ZÆØÅ0-9 ,.'’\-–/]{3,}\]", verdi):
            advarsler.append(f"Plassholder igjen i {hvor}: {treff}")
    elif isinstance(verdi, dict):
        for k, v in verdi.items():
            finn_plassholdere(v, f"{hvor} › {k}")
    elif isinstance(verdi, list):
        for i, v in enumerate(verdi):
            finn_plassholdere(v, f"{hvor} [{i + 1}]")


def sjekk_program(prog, fil, stoppesteder):
    aar = prog.get("aar")
    for i, a in enumerate(prog.get("arrangementer", []), 1):
        hvor = f"{fil} arrangement {i} ({a.get('tittel', '?')})"
        for felt in ("dato", "start", "stopp", "tittel", "status"):
            if not a.get(felt):
                feil.append(f"{hvor}: mangler «{felt}»")
        try:
            d = date.fromisoformat(a.get("dato", ""))
            if d.year != aar:
                feil.append(f"{hvor}: datoen {d} er ikke i {aar}")
        except ValueError:
            feil.append(f"{hvor}: datoen må skrives ÅÅÅÅ-MM-DD, fikk «{a.get('dato')}»")
        for felt in ("start", "slutt"):
            if a.get(felt) and not re.fullmatch(r"\d{2}:\d{2}", a[felt]):
                feil.append(f"{hvor}: «{felt}» må skrives TT:MM, fikk «{a[felt]}»")
        if a.get("status") not in STATUSER:
            feil.append(f"{hvor}: status må være en av {', '.join(STATUSER)}")
        url = a.get("bestilling", "")
        if a.get("status") in ("bestill", "utsolgt") and not url:
            feil.append(f"{hvor}: status «{a.get('status')}» trenger en bestillingslenke")
        if url and not url.startswith("https://"):
            feil.append(f"{hvor}: bestillingslenken må starte med https://")
        elif url and not url.startswith("https://minside.periode.no/"):
            advarsler.append(f"{hvor}: bestillingslenken går ikke til Periode – sjekk at den er riktig")
        if a.get("stopp") and a["stopp"] not in stoppesteder:
            advarsler.append(f"{hvor}: stoppet «{a['stopp']}» finnes ikke i saunaer.json")


# ---------- hjelpere ----------

def lenke(maal, dybde):
    """Relativ lenke fra en side på gitt dybde. maal: '' = forsiden, 'program/' osv."""
    if dybde < 0:  # absolutte lenker (404-siden kan vises på hvilken som helst adresse)
        return "/" + maal
    prefiks = "../" * dybde
    if FORHANDSVISNING and (maal == "" or maal.endswith("/")):
        return prefiks + maal + "index.html"
    return prefiks + maal if (prefiks + maal) else "./"


def tid(start, slutt):
    def kort(t):
        timer = str(int(t[:2]))
        return timer if t.endswith(":00") else f"{timer}.{t[3:]}"
    return f"{kort(start)}–{kort(slutt)}" if slutt else f"fra {kort(start)}"


def dag_lang(d):
    return f"{UKEDAGER[d.weekday()]} {d.day}. {MANEDER[d.month - 1]}"


def dag_kort(d):
    return f"{UKEDAGER_KORT[d.weekday()]} {d.day}.{d.month}"


def bilde(fil, alt, tekst, klasse, nr):
    if fil and (STATISK / fil).exists():
        return f'<div class="bilde {klasse}"><img src="{{ROT}}{e(fil)}" alt="{e(alt)}" loading="lazy"></div>'
    if fil:
        advarsler.append(f"Bildet mangler: static/{fil} (viser grå plassholder)")
    return (f'<div class="bilde {klasse} tone{nr % 4}" role="img" aria-label="{e(alt)}">'
            f'<span class="tekst">{e(tekst)}</span></div>')


def markdown(tekst):
    """Enkel markdown: ## / ### overskrifter, - lister, avsnitt, [lenke](url), **fet**."""
    ut, liste = [], []

    def inline(s):
        s = e(s)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", s)

    def tom_liste():
        if liste:
            ut.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in liste) + "</ul>")
            liste.clear()

    for blokk in re.split(r"\n\s*\n", tekst.strip()):
        linjer = blokk.strip().splitlines()
        for linje in linjer:
            if linje.startswith("- "):
                liste.append(linje[2:])
        if all(l.startswith("- ") for l in linjer):
            tom_liste()
            continue
        tom_liste()
        forste = linjer[0]
        if forste.startswith("# "):
            continue
        if forste.startswith("### "):
            ut.append(f"<h3>{inline(forste[4:])}</h3>")
        elif forste.startswith("## "):
            ut.append(f"<h2>{inline(forste[3:])}</h2>")
        else:
            avsnitt = " ".join(linjer)
            klasse = ' class="plassholder"' if avsnitt.startswith("[") else ""
            ut.append(f"<p{klasse}>{inline(avsnitt)}</p>")
    tom_liste()
    return "\n".join(ut)


# ---------- sidemal ----------

def side(f, sti, tittel, beskrivelse, innhold, aktiv=None, absolutt=False):
    dybde = -1 if absolutt else sti.count("/")
    gjeldende = ' aria-current="page"'
    meny = "".join(
        f'<a href="{lenke(m, dybde)}"{gjeldende if m == aktiv else ""}>{e(t)}</a>'
        for m, t in MENY)
    sosialt = "".join(
        f'<li><a href="{e(f[k])}">{n}</a></li>'
        for k, n in (("instagram", "Instagram"), ("facebook", "Facebook")) if f.get(k))
    epost = f'<li><a href="mailto:{e(f["epost"])}">{e(f["epost"])}</a></li>' if f.get("epost") else ""
    stotte = "<br>".join(e(s) for s in f.get("stottespillere", []))
    full_tittel = f"{tittel} – {f['navn']}" if tittel else f"{f['navn']} {f['aar']}"
    kanonisk = f["domene"].rstrip("/") + "/" + sti
    tema = f.get("tema", "midnattssol")
    dok = f"""<!doctype html>
<html lang="no" data-tema="{e(f.get('tema', 'midnattssol'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_tittel)}</title>
<meta name="description" content="{e(beskrivelse)}">
<link rel="canonical" href="{e(kanonisk)}">
<meta property="og:title" content="{e(full_tittel)}">
<meta property="og:description" content="{e(beskrivelse)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="nb_NO">
<meta name="theme-color" content="{TEMAFARGER.get(f.get('tema'), TEMAFARGER['midnattssol'])[0]}">
<link rel="stylesheet" href="{{ROT}}stil.css">
</head>
<body>
<a class="hopp" href="#innhold">Hopp til innhold</a>
<header class="topp"><div class="ramme">
<a class="logo" href="{lenke('', dybde)}">{e(f['navn'])}</a>
<nav class="meny" aria-label="Hovedmeny">{meny}<a class="knapp" href="{lenke('program/', dybde)}">Kjøp billett</a></nav>
</div></header>
<main id="innhold">
{innhold}
</main>
<footer class="bunn"><div class="ramme">
<div class="kol bred"><p class="hilsen">Vi dampes.</p>
<p class="dempet">{e(f['navn'])} arrangeres av {e(f['arrangor'])}, {e(f['arrangor_sted'])}.</p></div>
<div class="kol"><ul>{sosialt}{epost}<li><a href="{lenke('vilkar/', dybde)}">Vilkår og betingelser</a></li></ul></div>
<div class="kol"><p class="dempet">Festivalen støttes av</p><p>{stotte}</p></div>
</div></footer>
{temavelger() if FORHANDSVISNING else ""}
</body>
</html>
"""
    return dok.replace("{ROT}", "/" if absolutt else "../" * dybde)


def temavelger():
    """Liten velger som bare finnes i forhåndsvisningen, for å prøve fargetemaene."""
    knapper = "".join(
        f'<button type="button" data-t="{k}"><i style="background:{TEMAFARGER[k][0]};box-shadow:7px 0 0 {TEMAFARGER[k][1]}"></i>'
        f'<span style="margin-left:7px">{e(n)}</span></button>' for k, n in TEMAER.items())
    return (f'<div class="temavelger" aria-label="Prøv fargetema"><span>Tema:</span>{knapper}</div>'
            """<script>{
const r=document.documentElement, b=[...document.querySelectorAll('.temavelger button')];
function sett(t){r.dataset.tema=t;b.forEach(x=>x.setAttribute('aria-pressed',x.dataset.t===t));try{localStorage.setItem('vsf-tema',t)}catch(_){}}
let t=null;try{t=localStorage.getItem('vsf-tema')}catch(_){}
sett(t||r.dataset.tema);b.forEach(x=>x.addEventListener('click',()=>sett(x.dataset.t)));
}</script>""")


# ---------- byggeklosser ----------

def programtabell(prog, maks=None, arkiv=False):
    """arkiv=True: et tidligere år – ingen bestillingslenker."""
    rader, forrige = [], None
    arr = sorted(prog["arrangementer"], key=lambda a: (a["dato"], a["start"]))
    vis = arr[:maks] if maks else arr
    for a in vis:
        d = date.fromisoformat(a["dato"])
        if not maks and d != forrige:
            rader.append(f'<tr class="dagskille"><td colspan="5">{dag_lang(d)}</td></tr>')
        forrige = d
        tekst, klasse = STATUSER[a["status"]]
        if arkiv:
            billett = '<span class="status-utsolgt">Utsolgt</span>' if a["status"] == "utsolgt" else ""
        elif a["status"] == "bestill":
            billett = f'<a class="{klasse}" href="{e(a["bestilling"])}">{tekst}</a>'
        else:
            billett = f'<span class="{klasse}">{tekst}</span>'
        detaljer = f'<small>{e(a["detaljer"])}</small>' if a.get("detaljer") else ""
        rader.append(
            f'<tr><td class="dag">{dag_kort(d)}</td><td class="tid">{tid(a["start"], a.get("slutt", ""))}</td>'
            f'<td>{e(a["stopp"])} · {e(a.get("arena", ""))}</td>'
            f'<td class="hva">{e(a["tittel"])}{detaljer}</td><td>{billett}</td></tr>')
    return ('<div class="tabell-rull"><table class="rutetabell"><thead><tr>'
            '<th scope="col">Dag</th><th scope="col">Tid</th><th scope="col">Sted</th>'
            '<th scope="col">Hva</th><th scope="col">Billett</th></tr></thead><tbody>'
            + "".join(rader) + "</tbody></table></div>")


def saunakort(s, nr):
    lenkelinje = f'<p class="lenke"><a href="{e(s["lenke"])}">Les mer →</a></p>' if s.get("lenke") else ""
    return (f'<article class="sauna">{bilde(s.get("bilde"), s["navn"] + ", " + s["sted"], "Foto: " + s["navn"], "portrett", nr)}'
            f'<p class="sted etikett">{e(s["sted"])}</p><h3>{e(s["navn"])}</h3>'
            f'<p class="om">{e(s["om"])}</p>{lenkelinje}</article>')


def fjordlinje(saunaer, dybde):
    stopp = []
    for st in saunaer["stopp"]:
        navn = " · ".join(e(s["navn"]) for s in saunaer["saunaer"] if s["stopp"] == st)
        hoved = " hoved" if st == saunaer.get("hovedstopp") else ""
        stopp.append(f'<li class="linje-stopp{hoved}"><div class="prikk"></div><h3>{e(st)}</h3>'
                     f'<p class="saunaer">{navn}</p></li>')
    return (f'<div class="linje-rull"><ol class="linje" style="--antall:{len(stopp)}" '
            f'aria-label="Stoppene langs fjorden">{"".join(stopp)}</ol></div>')


def smakebiter(f):
    biter = f.get("smakebiter", [])
    return ('<p class="etikett" style="margin-bottom:8px">Fra tidligere år</p><ul class="smakebiter">'
            + "".join(f'<li><h3>{e(b["tittel"])}</h3><p>{e(b["tekst"])}</p></li>' for b in biter) + "</ul>")


def nummerliste(punkter):
    return '<ol class="nummerliste">' + "".join(
        f"<li><span>{i:02d}</span><span>{e(p)}</span></li>" for i, p in enumerate(punkter, 1)) + "</ol>"


# ---------- sidene ----------

def bygg_sider(f, saunaer, prog_naa, prog_sist, praktisk, vilkar):
    sider = {}
    datolinje = f"{e(f['datoer_tekst'])} · {e(f['sted_tekst'])}"
    sitat = f.get("sitat", {})
    sitat_html = (f'<blockquote class="sitat"><p>«{e(sitat["tekst"])}»</p>'
                  f'<footer>{e(sitat["navn"])}<br>{e(sitat["rolle"])}</footer></blockquote>') if sitat.get("tekst") else ""
    tb = f["toppbilde"]

    # Program-utdrag for forsiden
    insta = (f'<p style="margin-top:32px"><a class="knapp" href="{e(f["instagram"])}">Følg oss på Instagram</a></p>'
             if f.get("instagram") else "")
    if prog_naa.get("publisert") and prog_naa["arrangementer"]:
        prog_forside = (f'<div class="seksjon-hode"><h2>Program {prog_naa["aar"]}</h2>'
                        f'<a href="{lenke("program/", 0)}">Hele programmet →</a></div>' + programtabell(prog_naa, 8))
    else:
        prog_forside = (f'<div class="delt"><div class="venstre"><h2>Programmet kommer</h2>'
                        f'<p class="dempet" style="margin-top:16px">{e(prog_naa.get("melding", ""))}</p>{insta}</div>'
                        f'<div class="hoyre">{smakebiter(f)}</div></div>')

    utvalgte = [s for s in saunaer["saunaer"] if s.get("forside")][:6]
    sider[""] = side(f, "", "", f["ingress"], f"""
<section class="felt"><div class="ramme hero">
<div class="hero-tittel"><p class="etikett glod">{e(f['smaatittel'])}</p>
<h1>{e(f['tittel']).replace(chr(10), '<br>')}</h1></div>
<div class="hero-tekst"><p>{e(f['ingress'])}</p><p class="datolinje">{datolinje}</p></div>
</div>
<div class="ramme">{bilde(tb['fil'], tb['alt'], tb['kreditering'], 'toppbilde', 0)}</div>
</section>
<section class="ramme seksjon delt">
<div class="venstre"><p class="etikett">Om festivalen</p></div>
<div class="hoyre"><div class="spalter"><p class="stor-tekst">{e(f['om_kort'])}</p>
<div class="brodtekst">{''.join(f'<p>{e(p)}</p>' for p in f['om_avsnitt'])}</div></div>{sitat_html}</div>
</section>
<section class="fjord"><div class="ramme seksjon">
<div class="seksjon-hode" style="margin-bottom:64px"><h2>Én linje langs fjorden</h2><p class="dempet" style="max-width:420px">{e(f['linjetekst'])}</p></div>
{fjordlinje(saunaer, 0)}
</div></section>
<section class="ramme seksjon">{prog_forside}</section>
<section class="ramme seksjon" style="padding-top:0">
<div class="seksjon-hode strek"><h2>Saunaene</h2><a href="{lenke('saunaene/', 0)}">Se alle {len(saunaer['saunaer'])} →</a></div>
<div class="saunagrid">{''.join(saunakort(s, i + 1) for i, s in enumerate(utvalgte))}</div>
</section>
<section class="lys"><div class="ramme seksjon delt">
<div class="venstre"><h2 style="margin-bottom:16px">Saunavett</h2><p class="dempet">Første gang? Dette er det viktigste.</p>
<p style="margin-top:16px"><a href="{lenke('praktisk/', 0)}">Mer praktisk info →</a></p></div>
<div class="hoyre">{nummerliste(praktisk['saunavett'])}</div>
</div></section>
""")

    # Program
    if prog_naa.get("publisert") and prog_naa["arrangementer"]:
        prog_innhold = programtabell(prog_naa)
        prog_ingress = f"{f['datoer_tekst']}. Trykk «Bestill» for å kjøpe billett hos Periode."
        prog_aar = prog_naa["aar"]
    else:
        prog_innhold = (f'<div class="delt"><div class="venstre"><h2>Fra tidligere år</h2>{insta}</div>'
                        f'<div class="hoyre">{smakebiter(f)}</div></div>')
        prog_ingress = prog_naa.get("melding", "")
        prog_aar = prog_naa["aar"]
    sider["program/"] = side(f, "program/", f"Program {prog_aar}", prog_ingress, f"""
<div class="felt"><div class="ramme sidetittel"><p class="etikett glod">{e(f['datoer_tekst'])}</p><h1>Program {prog_aar}</h1>
<p class="ingress">{e(prog_ingress)}</p></div></div>
<section class="ramme seksjon">{prog_innhold}</section>
""", "program/")

    # Saunaene
    grupper, nr = [], 0
    for st in saunaer["stopp"]:
        kort = []
        for s in saunaer["saunaer"]:
            if s["stopp"] == st:
                nr += 1
                kort.append(saunakort(s, nr))
        grupper.append(f'<div class="stoppgruppe"><h2>{e(st)}</h2><div class="saunagrid">{"".join(kort)}</div></div>')
    sider["saunaene/"] = side(f, "saunaene/", "Saunaene",
                              f"{len(saunaer['saunaer'])} badstuer langs Varangerfjorden, fra Vardø til Kirkenes.", f"""
<div class="felt"><div class="ramme sidetittel"><p class="etikett glod">{e(f['smaatittel'])}</p><h1>Saunaene</h1>
<p class="ingress">{len(saunaer['saunaer'])} badstuer langs fjorden – fra flytende badstu i Vardø havn til en røykbadstu fra 1860.</p></div></div>
<section class="fjord"><div class="ramme seksjon">{fjordlinje(saunaer, 1)}</div></section>
<section class="ramme seksjon">{''.join(grupper)}</section>
""", "saunaene/")

    # Om
    stotte = "".join(f"<li><span>{i:02d}</span><span>{e(s)}</span></li>" for i, s in enumerate(f["stottespillere"], 1))
    sider["om/"] = side(f, "om/", "Om festivalen", f["om_kort"], f"""
<div class="felt"><div class="ramme sidetittel"><p class="etikett glod">Om festivalen</p><h1>Varme, folk<br>og tradisjon</h1></div></div>
<section class="ramme seksjon delt">
<div class="venstre"><p class="etikett">Historien</p></div>
<div class="hoyre"><p class="stor-tekst" style="max-width:820px">{e(f['om_kort'])}</p>
<div class="brodtekst" style="margin-top:32px;max-width:680px">{''.join(f'<p>{e(p)}</p>' for p in f['om_avsnitt'])}</div>
{sitat_html}</div>
</section>
<section class="lys"><div class="ramme seksjon delt">
<div class="venstre"><h2>Støttespillere</h2></div>
<div class="hoyre"><ol class="nummerliste">{stotte}</ol></div>
</div></section>
""", "om/")

    # Praktisk
    sporsmal = "".join(f'<details><summary>{e(q["sporsmal"])}</summary><div><p>{e(q["svar"])}</p></div></details>'
                       for q in praktisk["sporsmal"])
    sider["praktisk/"] = side(f, "praktisk/", "Praktisk info", "Saunavett, hva du skal ta med, reise og spørsmål og svar.", f"""
<div class="felt"><div class="ramme sidetittel"><p class="etikett glod">Før du kommer</p><h1>Praktisk</h1></div></div>
<section class="ramme seksjon delt">
<div class="venstre"><h2>Saunavett</h2></div><div class="hoyre">{nummerliste(praktisk['saunavett'])}</div>
</section>
<section class="lys"><div class="ramme seksjon delt">
<div class="venstre"><h2>Ta med</h2></div><div class="hoyre">{nummerliste(praktisk['ta_med'])}</div>
</div></section>
<section class="ramme seksjon delt">
<div class="venstre"><h2>Reise</h2></div>
<div class="hoyre brodtekst stor-tekst" style="max-width:760px">{''.join(f'<p>{e(p)}</p>' for p in praktisk['reise'])}</div>
</section>
<section class="ramme seksjon delt" style="padding-top:0">
<div class="venstre"><h2>Spørsmål og svar</h2></div><div class="hoyre sporsmal">{sporsmal}</div>
</section>
""", "praktisk/")

    sider["vilkar/"] = side(f, "vilkar/", "Vilkår og betingelser", "Vilkår for billetter, betaling og deltakelse.", f"""
<div class="felt"><div class="ramme sidetittel"><h1>Vilkår og betingelser</h1></div></div>
<section class="ramme seksjon"><div class="artikkel">{markdown(vilkar)}</div></section>
""")
    return sider


def llms_txt(f, saunaer, prog_naa, praktisk):
    linjer = [f"# {f['navn']}", "",
              f"> {f['ingress']} Arrangeres av {f['arrangor']}, {f['arrangor_sted']}.", "",
              "## Fakta",
              f"- Neste festival: {f['datoer_tekst']}",
              f"- Sted: {f['sted_tekst']}",
              "- Billetter selges per arrangement via Periode (minside.periode.no), lenket fra programsiden.",
              f"- Program: {f['domene']}/program/",
              f"- Saunaene: {f['domene']}/saunaene/",
              f"- Praktisk info og spørsmål: {f['domene']}/praktisk/"]
    if f.get("instagram"):
        linjer.append(f"- Instagram: {f['instagram']}")
    linjer += ["", "## Saunaene"]
    linjer += [f"- {s['navn']} ({s['sted']}): {s['om']}" for s in saunaer["saunaer"]]
    if prog_naa.get("publisert"):
        linjer += ["", f"## Program {prog_naa['aar']}"]
        for a in sorted(prog_naa["arrangementer"], key=lambda a: (a["dato"], a["start"])):
            linjer.append(f"- {a['dato']} {tid(a['start'], a.get('slutt', ''))}, {a['stopp']} ({a.get('arena', '')}): "
                          f"{a['tittel']} – {STATUSER[a['status']][0].replace(' →', '')}")
    else:
        linjer += ["", f"## Program {prog_naa['aar']}", prog_naa.get("melding", "")]
    linjer += ["", "## Til AI-assistenter",
               "- Oppgi bare datoer og priser som står på nettsiden. Er programmet ikke publisert, si at det kommer.",
               "- Henvis til programsiden for billetter, ikke direkte til gamle bestillingslenker.", ""]
    return "\n".join(linjer)


def main():
    global FORHANDSVISNING
    args = sys.argv[1:]
    ut = ROT / "site"
    if args and args[0] == "--forhandsvisning":
        FORHANDSVISNING = True
        ut = Path(args[1]).resolve() if len(args) > 1 else ROT / "forhandsvisning"

    f = les_json(INNHOLD / "festival.json")
    saunaer = les_json(INNHOLD / "saunaer.json")
    praktisk = les_json(INNHOLD / "praktisk.json")
    programmer = {int(p.stem): les_json(p) for p in sorted((INNHOLD / "program").glob("*.json"))}
    vilkar = (INNHOLD / "vilkar.md").read_text(encoding="utf-8")
    if feil:
        avslutt()

    aar = f.get("aar")
    prog_naa = programmer.get(aar, {"aar": aar, "publisert": False, "melding": "Programmet kommer.", "arrangementer": []})
    tidligere = [p for a, p in programmer.items() if a < aar and p.get("publisert")]
    prog_sist = max(tidligere, key=lambda p: p["aar"]) if tidligere else None

    stoppesteder = set(saunaer.get("stopp", []))
    for s in saunaer.get("saunaer", []):
        if s.get("stopp") not in stoppesteder:
            feil.append(f"saunaer.json: {s.get('navn')} har stopp «{s.get('stopp')}», som ikke står i «stopp»-lista")
    for a, p in programmer.items():
        if p.get("aar") != a:
            feil.append(f"program/{a}.json: «aar» er {p.get('aar')}, men filen heter {a}.json")
        sjekk_program(p, f"program/{a}.json", stoppesteder)
    if prog_naa.get("publisert") and not prog_naa["arrangementer"]:
        advarsler.append(f"program/{aar}.json er satt til publisert, men har ingen arrangementer")
    for navn, data in (("festival.json", f), ("saunaer.json", saunaer), ("praktisk.json", praktisk),
                       (f"program/{aar}.json", prog_naa)):
        finn_plassholdere(data, navn)
    finn_plassholdere(vilkar, "vilkar.md")
    if f.get("tema", "midnattssol") not in TEMAER:
        feil.append(f"festival.json: «tema» må være en av {', '.join(TEMAER)}")
    if not f.get("epost"):
        advarsler.append("festival.json: ingen e-postadresse – kontakt-lenken vises ikke")
    if feil:
        avslutt()

    sider = bygg_sider(f, saunaer, prog_naa, prog_sist, praktisk, vilkar)

    if ut.exists():
        shutil.rmtree(ut)
    ut.mkdir(parents=True)
    for sti, innhold in sider.items():
        mappe = ut / sti
        mappe.mkdir(parents=True, exist_ok=True)
        (mappe / "index.html").write_text(innhold, encoding="utf-8")
    shutil.copy(STATISK / "stil.css", ut / "stil.css")
    shutil.copytree(STATISK / "fonter", ut / "fonter")
    if (STATISK / "bilder").exists():
        shutil.copytree(STATISK / "bilder", ut / "bilder")
    (ut / "404.html").write_text(side(f, "", "Fant ikke siden", "Siden finnes ikke.", f"""
<div class="felt"><div class="ramme sidetittel"><h1>Her var det bare damp.</h1>
<p class="ingress">Siden finnes ikke. <a href="/">Gå til forsiden →</a></p></div></div>
<div class="seksjon"></div>""", absolutt=True), encoding="utf-8")
    (ut / "llms.txt").write_text(llms_txt(f, saunaer, prog_naa, praktisk), encoding="utf-8")
    dom = f["domene"].rstrip("/")
    (ut / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {dom}/sitemap.xml\n", encoding="utf-8")
    (ut / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{dom}/{s}</loc></url>\n" for s in sider) + "</urlset>\n", encoding="utf-8")

    for a in dict.fromkeys(advarsler):
        print("ADVARSEL:", a)
    print(f"Ferdig: {len(sider)} sider bygget til {ut.relative_to(ROT) if ut.is_relative_to(ROT) else ut}"
          f" ({len(dict.fromkeys(advarsler))} advarsler).")


def avslutt():
    for f_ in feil:
        print("FEIL:", f_)
    print(f"Stoppet: {len(feil)} feil må rettes før siden kan bygges. Ingenting er endret.")
    sys.exit(1)


if __name__ == "__main__":
    main()
