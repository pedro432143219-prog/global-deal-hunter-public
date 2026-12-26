#!/usr/bin/env python3
"""Global Deal Hunter, version autonome : aucune IA, aucun compte, aucune clé.
Lit les communautés de bons plans de 12 pays et des sites spécialisés, recoupe, vérifie, traduit et réécrit offres.json.
Usage : python3 -I veille.py [--profond 3] [--cache pages.json] [--sortie offres.json]   (pages par rubrique ; pages gardées pour les essais)
        python3 -I veille.py --depart schedule   (dit si une recherche est due, sans rien lire)"""
import html, json, math, os, re, statistics, subprocess as sp, sys, time, traceback, unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
ICI, NOW, JOUR = os.path.dirname(os.path.abspath(__file__)) + '/', time.time(), 86400
OPT = dict(zip(sys.argv[1::2], sys.argv[2::2])); CACHE = OPT.get('--cache'); PAGES = json.load(open(CACHE, encoding='utf8')) if CACHE and os.path.exists(CACHE) else {}

# ---------- lire les pages : une à la fois par site, avec une pause, et seulement celles que le site ouvre aux robots
DERNIERE, SERVICES = {}, ('itunes.apple.com', 'www.ecb.europa.eu')  # deux services faits pour les programmes
def get(u, essais=1):
    h = u.split('/')[2]
    if u not in PAGES and h not in SERVICES and not u.endswith('/robots.txt') and not permis(u): PAGES[u] = ['interdit', '']
    for n in range(essais if u not in PAGES else 0):
        time.sleep(max(0, DERNIERE.get(h, 0) + (3 if n else 1.2) - time.time()))
        r = sp.run(['curl', '-sSL', '--compressed', '-m', '20', '--proto', '=https', '--proto-redir', '=https', '-A', 'Mozilla/5.0 (compatible; DealReader/1.0)', '-w', '\n%{http_code}', u], capture_output=True)
        t, _, code = r.stdout.decode('utf8', 'replace').rpartition('\n'); PAGES[u] = [code, t]; DERNIERE[h] = time.time()
        if code == '200': break
    return PAGES[u]
def chaque(urls, job):
    sites = {}
    for u in dict.fromkeys(urls): sites.setdefault(u.split('/')[2], []).append(u)
    def work(us):
        out = []
        for u in us:
            try: out.append((u, job(u)))
            except Exception as e: print('ERREUR', u, repr(e)[:120])
        return out
    with ThreadPoolExecutor(32) as p: return dict(x for part in p.map(work, sites.values()) for x in part)
def permis(u):  # robots.txt, relu à chaque recherche : si un site change d'avis, il n'est plus lu
    h, chemin = u.split('/')[2], '/' + u.split('/', 3)[3]; code, t = get('https://%s/robots.txt' % h, 2); regles, noms, suite = {}, [], False
    if code[:1] not in ('2', '4'): return False
    for l in t.splitlines() if code == '200' else []:
        k, _, v = (x.strip() for x in l.split('#')[0].partition(':')); k = k.lower()
        if k == 'user-agent': noms = (noms if suite else []) + [v.lower()]
        elif k in ('allow', 'disallow') and v:
            for n in noms: regles.setdefault(n, []).append((len(v), k == 'allow', re.escape(v).replace(r'\*', '.*').replace(r'\$', '$')))
        if k: suite = k == 'user-agent'
    return max(((n, oui) for n, oui, motif in regles.get('dealreader') or regles.get('*', []) if re.match(motif, chemin)), default=(0, True))[1]  # la règle la plus précise l'emporte
def net(x):  # le texte visible, une phrase par ligne
    x = re.sub(r'(?s)<(script|style|svg)\b.*?</\1>|<!--.*?-->|\[shortcode[^\]]*\]+', ' ', re.sub(r'<+[-=]+>+', '↔', x or ''))
    x = re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)<br\s*/?>|</(p|li|div|h\d|ul|td)>', '\n', x)); x = html.unescape(html.unescape(x))
    x = ''.join(c for c in x if c in '°\n' or unicodedata.category(c)[0] != 'C' and unicodedata.category(c) not in ('So', 'Sk', 'Mn'))
    return re.sub(r'\s*\n\s*', '\n', re.sub(r'[^\S\n]+', ' ', x)).strip()
def jour(t): return time.strftime('%Y-%m-%d', time.gmtime(t)) if t else ''
def nu(x): return ''.join(c for c in unicodedata.normalize('NFKD', x.lower()) if not unicodedata.combining(c))

# ---------- les sources : nom, pays, langue, monnaie, adresse des offres, adresse et noms des rubriques
SITES = {'www.dealabs.com': ('Dealabs', 'France', 'fr', 'EUR', 'bons-plans', 'groupe', 'erreur-de-prix gratuit outils-ia applis-logiciels applications-gratuites vpn voyages vols hotels high-tech streaming services-divers'),
    'www.mydealz.de': ('Mydealz', 'Allemagne', 'de', 'EUR', 'deals', 'gruppe', 'preisfehler freebies ki-tools kostenlose-apps apps reisen fluege hotel filme-serien elektronik'),
    'www.hotukdeals.com': ('HotUKDeals', 'Royaume-Uni', 'en', 'GBP', 'deals', 'tag', 'misprice price-glitch freebies ai-tools software software-apps free-apps flights travel holidays-and-trips hotel streaming'),
    'www.chollometro.com': ('Chollometro', 'Espagne', 'es', 'EUR', 'ofertas', 'categorias', 'gratis pruebas-gratuitas-de-suscripciones suscripciones aplicaciones-y-software software softwares vuelos hoteles viajes-y-ocio electronica'),
    'www.promodescuentos.com': ('Promodescuentos', 'Mexique', 'es', 'MXN', 'ofertas', 'grupo', 'gratis pruebas-gratuitas-de-suscripciones suscripciones herramientas-de-ia apps-y-software boletos-de-avion viajes'),
    'www.preisjaeger.at': ('Preisjäger', 'Autriche', 'de', 'EUR', 'deals', 'gruppe', 'preisfehler freebies-kostenlos ki-tools apps reisen dienstleistungen-vertraege'),
    'www.pepper.pl': ('Pepper.pl', 'Pologne', 'pl', 'PLN', 'promocje', 'grupa', 'blad-cenowy za-darmo narzedzia-ai oprogramowanie-i-aplikacje aplikacje-za-darmo podroze uslugi-i-subskrypcje'),
    'nl.pepper.com': ('Pepper.com', 'Pays-Bas', 'nl', 'EUR', 'aanbiedingen', 'groep', 'prijsfouten gratis ai-tools software-apps apps gratis-apps services reizen')}
APPUI = ('pl', 'nl')  # le traducteur ne connaît pas ces langues : ces annonces confirment les autres, mais ne sont pas montrées seules
OZ = {'www.ozbargain.com.au': ('OzBargain', 'Australie', 'AUD'), 'www.cheapies.nz': ('Cheapies', 'Nouvelle-Zélande', 'NZD')}  # le même logiciel
OZB = ['https://%s/%s/feed' % (h, x) for h in OZ for x in ('freebies', 'deals', 'tag/ai', 'cat/computing', 'cat/mobile', 'cat/travel')]
SLICK = ['https://slickdeals.net/deals/%s/' % x for x in ('software', 'apps', 'online-services', 'streaming-services', 'vpn-service', 'antivirus')]
PIRATES = {'www.voyagespirates.fr': ('Voyages Pirates', 'France', 'fr', ('', 'vols', 'hotels', 'sejours', 'croisieres'))}
BLOGS = {'https://www.fly4free.com/feed/': 'Fly4free', 'https://travel-dealz.com/feed/': 'Travel-Dealz', 'https://travelfree.info/feed/': 'TravelFree', 'https://techno360.in/feed/': 'Techno360',
    **{'https://www.secretflying.com/%s/' % x: 'Secret Flying' for x in ('error-fares', 'euro-deals')}}
TAUX = dict(EUR=1, USD=1.16, GBP=.87, AUD=1.77, MXN=21.0, NZD=2.0, CAD=1.6, PLN=4.25)  # secours, si la Banque centrale européenne ne répond pas
def euros(x, cur): return None if x is None else round(x / TAUX[cur], 2)

BUG = r'(?i)error.?fare|preisfehler|erreurs? de prix|erreur tarif|mispric|glitch|price error|error de precio'
GRATUIT = r"(?i)\b(gratuit\w*|offerte?s?|gratis|kostenlos\w*|free|geschenkt|regalo|za darmo|darmow\w+)\b"
PAS_GRATUIT = r"(?i)livraison|shipping|delivery|versand|env[ií]o|achet[ée]|achat|purchase|beim kauf|on orders|compra|spend|dès \d|free of|sugar.free|réinitialisation|verzending|bezorging|dostaw|wysy[łl]k"
IA = r'\b(Gemini|ChatGPT|GPT|Claude|Perplexity|Copilot|Midjourney|OpenAI|Mistral|LLM|Suno|ElevenLabs|Google AI \w+)\b|\b(AI|IA|KI)\b(?=.*(?i:abo|mois|mes|month|pro|plus|app|tool|outil))'
VOYAGE = r"(?i)\b(vols? (?!en avion|dans un)|billets? d.avion|s[ée]jours?|escapade|h[ôo]tel|hostel|nuits?\b|chambres?\b|croisi[èe]re|train|TER|TGV|ouigo|eurostar|flights?|fly|nights?|cruise|holidays?|break|fl[üu]g|flüge|reise|n[äa]chte?|[üu]bernacht|kreuzfahrt|urlaub|vuelos?|noches?|viajes?|crucero|vacaciones|\d ?j(ours)? ?/ ?\d ?n)"
DUREE = r'(?i)\b(\d+)\s*[- ]?(mois|monate?|months?|mes(?:es)?|miesi[ąęae]c\w*|maand(?:en)?|ans?|jahre?|jaar|years?|años?|roku?|lat)\b'
A_VIE = r'(?i)\b(lifetime|life.time|lebenslang\w*|levenslang\w*|do[żz]ywotni\w*|(?:de por|para toda la) vida|[àa] vie)\b'
# écarté : interdit en France, réservé à certains, lot de plusieurs offres, objet de jeu, marché gris, argent, tirage au sort
NON = re.compile(r"""(?ix) blitzer|\bradar|avertisseur | abonn[ée]s\s|\[abonn|\[clients?\s|bestandskund|suscriptores|existing\s(customers|members|subscribers)|personal(isiert|izad)|cancelar\ssus|ticketinhaber|bildungsreise|bundestag
  | recopilaci|sammel(deal|thread)|megathread|calendario\sde\sadviento|adventskalender | \b(emote|skins?|v-bucks|clash|robux|monedas|wallpaper|ringtones?|th[eè]me\swaze|brawl)\b
  | lifetime\saccount|bitcodes|\bg2a\b|kinguin|eneba|gamivo|cd.?keys?\b|cuenta\scompartida|compte\spartag | wett|casino|paris?\ssportif|apuesta|\bbet\b|crypto|bitcoin|trading|binance
  | devolviendo|umfrage|sondage|\bsurvey|parrainage|referral|\bkwk\b|cashback|shopback | kreditkarte|girokonto|\bbank\b|\bbanca\b|compte\sbancaire|cuenta\s(corriente|n[oó]mina)|tarjeta\sde\scr|assurance|versicherung|seguro\sde
  | \d+[\s-]*bis[\s-]*\d+[\s-]*j[äa]hr|\d+\sans\s(et|ou)\s|infantil|habitants|\bjugend|senior | [ée]chantillon|\bproben?\b|\bsamples?\b|muestra | gewinnspiel|concours|sorteo|competition|raffle|sweepstake
  | burger|pizza|coffee|kaffee|caf[ée]\b|bier\b|cerveza|drive.thru|in.store|\bvertrag|sim.only|allnet|\btarif\b | \bVST\b|plug-?in | digital.?keys?|\bkeysbox|\bYMMV\b | \bmember\sperk|\bmembers:|\b(select|selected|eligible)\s[\w\s]{0,20}(accounts|members|customers|users)|(usuarios|cuentas)\sseleccionad|ausgew[äa]hlte\s(kunden|nutzer)|(comptes|clients)\ss[ée]lectionn | dauerhaft\s(kostenlos|gratis) | \bcursos?\b|\bkurse?\b|\bcourses\b""")
ETUDIANT = r'(?i)[ée]tudiant|student|studierende|estudiante'
AVANCE = r'(?i)carte de fid[ée]lit[ée]|cagnott|rembours|\bODR\b|bon d.achat|r[ée]cup[ée]r'
APPAREIL = r'(?i)chromebook|propietarios|possesseurs|propriétaires|besitzer|\bowners\b'

VENDEURS = """apple google microsoft amazon samsung sony openai perplexity anthropic adobe canva notion spotify deezer youtube netflix disney hbomax max paramountplus crunchyroll audible kobo duolingo babbel headspace calm strava nordvpn protonvpn proton
  surfshark expressvpn dropbox github jetbrains figma grammarly evernote 1password bitwarden epicgames gog steampowered ubisoft ea xbox playstation nintendo uber lidl aldi carrefour auchan leclerc fnac darty boulanger cdiscount ldlc mediamarkt saturn currys argos
  decathlon ikea hp dell lenovo asus acer lg philips bose logitech garmin fitbit xiaomi oneplus booking airbnb hotels expedia accor airfrance klm lufthansa ryanair easyjet vueling iberia qatarairways emirates turkishairlines csair singaporeair sncf-connect eurostar
  flixbus vikingline msccruises costacroisieres coursera udemy ibm linkedin skillshare revolut waze tomtom garmin aomeitech ashampoo wisecleaner
  lastminute voyageprive veepee showroomprive travelcircus ouigo sncf sncfconnect trainline transavia volotea corsair frenchbee airtransat aircaraibes aircorsica cdiscountvoyages carrefourvoyages bbhotels edreams opodo gotogate belkin""".split()
MONDIAL = r'(?i)\b(apple|google|gemini|microsoft|office|amazon|prime video|kindle|audible|openai|chatgpt|perplexity|adobe|canva|notion|spotify|deezer|youtube|netflix|disney|crunchyroll|duolingo|babbel|headspace|calm|strava|nordvpn|proton|surfshark|dropbox|github|figma|grammarly|evernote|uber|coursera|udemy|ibm|linkedin|claude|copilot|kobo|tidal|xbox|playstation)\b'

def fin_locale(t, pays):  # l'heure de fin est celle du pays de l'annonce
    f = (t.get('endDate') or {}).get('timestamp'); return f - 6 * 3600 if f and pays == 'Mexique' else f or None
def ligne(**k): return dict(dict(prix=None, normal=None, votes=0, avis=0, le=None, fin=None, vendeur='', hote='', desc='', rubriques=[], direct='', code='', nom='', cur='EUR', appui=False), **k)  # appui : confirme une autre annonce, n'est jamais montrée seule
def pepper(u):
    host, rub = u.split('/')[2], u.split('/')[4]; nom, pays, lang, cur, base = SITES[host][:5]
    for x in re.findall(r"data-vue\d?='([^']+)'", get(u)[1]):
        t = (json.loads(html.unescape(x)).get('props') or {}).get('thread')
        if not isinstance(t, dict) or not t.get('titleSlug') or t.get('isExpired') or t.get('isGone') or t.get('nsfw') or t.get('isLocal') or t.get('status') != 'Activated': continue
        yield ligne(id='%s:%s' % (nom, t['threadId']), site=nom, pays=pays, lang=lang, titre=t['title'], page='https://%s/%s/%s-%s' % (host, base, t['titleSlug'], t['threadId']), prix=euros(t.get('price'), cur), normal=euros(t.get('nextBestPrice') or None, cur),
            cur=cur, appui=lang in APPUI, votes=round(t.get('temperature') or 0), avis=t.get('commentCount') or 0, le=t.get('publishedAt'), fin=fin_locale(t, pays), vendeur=(t.get('merchant') or {}).get('merchantName') or '', hote=t.get('linkHost') or '',
            desc=net(t.get('listCardDescription')), rubriques=[rub, (t.get('mainGroup') or {}).get('threadGroupName') or ''], direct='https://%s/visit/threadmain/%s' % (host, t['threadId']), code=t.get('voucherCode') or '')
def slick(u):  # États-Unis : des cartes, avec les pouces des membres
    for x in re.split(r'(?=<li id="bp\d+-DealCard")', get(u)[1])[1:]:
        m, lire = re.search(r'(?s)<a href="(/f/(\d+)([^"]*))"[^>]*class="bp-c-card_title[^>]*>(.*?)</a>', x), lambda motif: net((re.search(motif, x) or ['', ''])[1])
        if not m or 'data-label-expired="0"' not in x: continue
        somme = lambda t: euros(float(n[1].replace(',', '')), 'USD') if (n := re.search(r'\$\s?(\d[\d,]*(?:\.\d+)?)', t)) else None; titre = net(m[4]); prix, normal = (somme(lire(r'(?s)bp-p-dealCard_%s">(.*?)</span>' % c)) for c in ('price', 'originalPrice'))
        boutique = 'App Store' if re.search(r'apple-app-store|ios-(digital-)?app', m[3]) else 'Google Play' if re.search(r'google-play|android-(digital-)?app', m[3]) else lire(r'(?s)bp-c-card_subtitle[^>]*>(.*?)</')
        yield ligne(id='Slickdeals:' + m[2], site='Slickdeals', pays='États-Unis', lang='en', cur='USD', titre=titre, page='https://slickdeals.net' + m[1], prix=prix or somme(titre) or (0 if re.search(r'-free-(?!shipping|ship)', m[3]) else None), normal=normal, votes=int(lire(r'voteCount="(-?\d+)"') or 0),
            avis=int(lire(r'(?s)bp-i-comment"></span>\s*([\d,]+)').replace(',', '') or 0), le=float(lire(r'posted-at="(\d+)"') or 0) or None, vendeur=boutique, rubriques=[u.split('/')[4]])
def fiches(s):  # la famille Pirates : des fiches rangées dans la page
    out = {}
    def cherche(o):
        if isinstance(o, dict) and o.get('__typename') == 'Post' and o.get('entryId'): out[o['entryId']] = {**out.get(o['entryId'], {}), **o}
        for v in o.values() if isinstance(o, dict) else o if isinstance(o, list) else []: cherche(v)
    for m in re.finditer(r'\.push\((?=\{)', s): cherche(json.JSONDecoder().raw_decode(re.sub(r'(?<=[:\[,])undefined(?=[,}\]])', 'null', s[m.end():s.find('</script>', m.end())]))[0])
    if m := re.search(r'(?s)__staticRouterHydrationData = JSON\.parse\(("(?:[^"\\]|\\.)*")\)', s): cherche(json.loads(json.loads(m[1])))
    return out
def pirates(u):  # leurs titres enjolivent : le titre vient des données (départ, arrivée, prix, par personne)
    nom, pays, lang, _ = PIRATES[u.split('/')[2]]
    for o in fiches(get(u)[1]).values():
        src, g = (o.get('pricing') or {}).get('source') or {}, (o.get('category') or {}).get('key'); de_, vers = ([re.sub(r"^(?:Aéroport (?:International )?(?:de |d')?)", '', x['title']) for x in (o.get(c) or {}).get('items') or [] if x and x.get('type') != 'place'] for c in ('originsRefCollection', 'destinationsRefCollection'))
        if o.get('expired') or g not in ('FLIGHT', 'HOTEL', 'PACKAGE', 'CRUISE') or src.get('type') != 'FROM' or src.get('currency') != 'EUR' or not vers or g == 'FLIGHT' and not de_: continue
        titre = 'Vol%s %s <-> %s' % (' direct' if re.search(r'(?i)direct', o['title'] + (o.get('subtitle') or '')) else '', ', '.join(de_[:3]), ', '.join(vers[:3])) if g == 'FLIGHT' else dict(HOTEL='Hôtel', PACKAGE='Séjour', CRUISE='Croisière')[g] + ' : ' + ', '.join(vers[:3])
        yield ligne(id='%s:%s' % (nom, o['entryId']), site=nom, pays=pays, lang=lang, titre=titre, page=o['url'], prix=float(src['value']), le=None if g == 'FLIGHT' else datetime.fromisoformat(o['createdAt'].replace('Z', '+00:00')).timestamp(), appui=g == 'FLIGHT', fin=datetime.fromisoformat(o['expirationDate'].replace('Z', '+00:00')).timestamp() if o.get('expirationDate') else None,
            direct=(o.get('mainCta') or {}).get('url') or '', desc=net(o.get('subtitle')), rubriques=['voyage'])
PARTIROU = 'https://www.partirou.com/bons-plans/vols/'
def partirou(u):  # vols au départ de France, avec le prix moyen et le prix le plus bas que le site a relevés pour ce mois
    for x in re.split(r'(?=<li class="bp-carte" id="bp-offre-)', get(u)[1])[1:]:
        tous = lambda c: [net(y) for y in re.findall(r'(?s)"%s">(.*?)</(?:span|strong|p)>' % c, x)]; somme = lambda y: int(re.sub(r'\D', '', y) or 0)
        i, villes, prix, histo, jours, an, vu, but = re.search(r'bp-offre-(\d+)', x)[1], tous('bp-route-ville'), tous('bp-prix-montant'), [*map(somme, tous('bp-histo-ligne-prix'))], [re.search(r'(\d+)\s+(\w+)', y) for y in tous('bp-dates-valeur')[:2]], re.search(r'(?s)bp-carte-depart-date">.*?(20\d\d)', x), ' '.join(tous('bp-prix-observe-texte')), re.search(r'href="/vols/destination/([\w-]+)/"', x)
        if len(villes) != 2 or not prix or len(histo) != 2 or len(jours) != 2 or not all(jours) or not an or not but or 'Aller-retour' not in x: continue
        a, b = (NOMS_MOIS[(m := nu(y[2]))[:4 if m[:3] == 'jui' else 3]] for y in jours); m = re.search(r'il y a (\d+) (min|heure|jour)', vu); le = NOW - (int(m[1]) * dict(min=60, heure=3600, jour=JOUR)[m[2]] if m else JOUR if 'hier' in vu else 0); p, moyen, mini = somme(prix[0]), *histo
        du = 'du %s%s au %s %s %d' % (jours[0][1], '' if a == b else ' ' + FR[a - 1], jours[1][1], FR[b - 1], int(an[1]) + (b < a))
        yield ligne(id='PartirOù:' + i, site='PartirOù', pays='France', lang='fr', titre='Vol aller-retour %s <-> %s %s' % (*villes, du), page='%sdestination/%s/#bp-offre-%s' % (PARTIROU, but[1], i), prix=float(p), normal=float(moyen), le=le, hote='www.partirou.com', rubriques=['voyage'], desc=FR[a - 1],
            appui=not (0 < p <= min(1.15 * mini, .5 * moyen, moyen - 40) and NOW - le < 2.5 * JOUR))  # les autres vols ne servent qu'à confirmer
def cadeau(u):  # un logiciel payant offert chaque jour, de 9 h à 9 h
    s = get(u)[1]; s = s[max(0, s.find('col1 giveaway_day')):]; m, d, p = re.search(r'(?s)giveaway_title">\s*<a href="(https://[^"]+)">(.*?)</a>', s), re.search(r'giveaway_date">\s*(\d+)\s+(\S+)\s+(20\d\d)', s), re.search(r'old_price">\s*\$\s?([\d.]+)(?:\s*/\s*(\w+))?', s)
    if not m or not d or not p or 'GRATUIT' not in s[:s.find('giveaway_counter')]: return
    n = re.sub(r'\s+v?\d+(\.\d+)+\s*$', '', net(m[2])); licence = net((re.search(r'(?s)Licen[cs]e details:</h3>\s*<p>(.*?)</p>', get(m[1])[1]) or ['', ''])[1]); mois = duree(licence); fois = 1 if not p[2] else mois if p[2] == 'month' and mois < 999 else mois / 12 if p[2] == 'year' and mois < 999 else 0
    yield ligne(id='Giveaway:' + m[1].strip('/').split('/')[-1], site='Giveaway of the Day', pays='Monde', lang='fr', nom=n[:38], cur='USD', titre='Logiciel Windows %s gratuit%s' % (n, ' à vie' if mois == 999 else ' %d mois' % mois if mois > 1 else ''), page=m[1], prix=0, normal=euros(float(p[1]) * fois, 'USD') or None,
        le=time.mktime((int(d[3]), NOMS_MOIS[nu(d[2])], int(d[1]), 9, 0, 0, 0, 0, 0)), fin=time.mktime((int(d[3]), NOMS_MOIS[nu(d[2])], int(d[1]), 21, 0, 0, 0, 0, 0)))
def offerts(u):  # deux listes de logiciels et d'applis payants, gratuits en ce moment : elles confirment
    sos = 'sharewareonsale' in u; s = get(u)[1].split('Top 10 Popular Sales')[0]; site = 'SharewareOnSale' if sos else 'AppSales'
    for x in re.split(r'(?=<div class="page-title col-md-12)' if sos else r'(?=<div class="card-panel sale-list-item)', s)[1:]:
        t = re.sub(r'\s+', ' ', net(x)); m = re.search(r'href="(https://sharewareonsale\.com/s/[^"]+)"' if sos else r'href="(https://play\.google\.com/store/apps/details\?id=[\w.]+)"', x); n = re.match(r'(.+?)(?: \[for ([^\]]+)\])? \$ ?([\d.,]+) Original price was.{0,30} Free!', t) if sos else re.search(r'(?s)app-name">(.*?)</p>.*?price-new">\s*FREE.*?price-old">\s*\$([\d.]+)', x)
        if m and n: yield ligne(id=site + ':' + re.split('[/=]', m[1])[-1], site=site, pays='Monde', lang='en', nom=net(n[1])[:38], cur='USD', titre=net(n[1]) + (' (%s)' % n[2] if sos and n[2] else ''), page=m[1], prix=0, normal=euros(float(n[3 if sos else 2].replace(',', '')), 'USD'), hote=m[1].split('/')[2], appui=True)
def canada(u):  # RedFlagDeals n'ouvre aux robots que ses quinze derniers sujets : ils confirment
    for x in re.findall(r'(?s)<entry>.*?</entry>', get(u)[1]):
        t, l, d = (re.search(m, x) for m in (r'(?s)<title[^>]*><!\[CDATA\[(.*?)\]\]></title>', r'<link href="([^"]+)"', r'<published>([^<]+)<'))
        if t and l and d: m = re.search(r'\$\s?(\d[\d,]*(?:\.\d+)?)', t[1]); yield ligne(id='RedFlagDeals:' + (re.search(r't=(\d+)', l[1]) or [l[1]] * 2)[1], site='RedFlagDeals', pays='Canada', lang='en', cur='CAD', titre=net(re.sub(r'^\[[^\]]*\]\s*', '', t[1])), page=html.unescape(l[1]), prix=euros(float(m[1].replace(',', '')), 'CAD') if m else None, le=datetime.fromisoformat(d[1].strip()).timestamp(), appui=True)
AUTRES = {**{PARTIROU + x: partirou for x in ['', *('continent/%s/' % c for c in ('europe', 'afrique', 'asie', 'amerique-du-nord', 'amerique-du-sud', 'oceanie'))]}, 'https://fr.giveawayoftheday.com/': cadeau, 'https://sharewareonsale.com/': offerts, 'https://www.app-sales.net/nowfree/': offerts, 'https://forums.redflagdeals.com/feed/forum/9': canada}
def adresses(profond):
    return ['https://%s/%s/%s%s' % (h, x[5], g, '?page=%d' % n if n > 1 else '') for h, x in SITES.items() for g in x[6].split() for n in range(1, profond + 1)] + OZB + SLICK + ['https://%s/%s' % (h, r) for h, x in PIRATES.items() for r in x[3]] + list(BLOGS) + list(AUTRES)
def pays_des_sites(): return {**{x[0]: x[1] for x in [*SITES.values(), *PIRATES.values(), *OZ.values()]}, 'PartirOù': 'France', 'Slickdeals': 'États-Unis', 'RedFlagDeals': 'Canada', **{n: 'Monde' for n in [*BLOGS.values(), 'Giveaway of the Day', 'SharewareOnSale', 'AppSales']}}
def lire(u): h = u.split('/')[2]; return list((AUTRES[u] if u in AUTRES else pepper if h in SITES else slick if h == 'slickdeals.net' else pirates if h in PIRATES else flux)(u))
def flux(u):
    s, oz = get(u)[1], OZ.get(u.split('/')[2]); nom, pays, ici = oz or (BLOGS[u], 'Monde', 'USD'); k = dict(site=nom, pays=pays, lang='en')
    for x in re.findall(r'(?s)<item\b.*?</item>', s):
        tag = lambda n: re.sub(r'<!\[CDATA\[|\]\]>', '', (re.search(r'(?s)<%s\b[^>]*>(.*?)</%s>' % (n, n), x) or ['', ''])[1]); meta = dict(re.findall(r'([\w-]+)="([^"]*)"', (re.search(r'<ozb:meta[^>]*>', x) or [''])[0]))
        titre, page = net(tag('title')), html.unescape(tag('link')).split('?')[0]
        if meta.get('type') == 'expired' or 'type="expired"' in x: continue
        m = re.search(r'(?i)(A\$|US\$|\$|€|£)\s?(\d[\d,]*(?:\.\d+)?)', titre); cur = {'€': 'EUR', '£': 'GBP', 'US$': 'USD', 'A$': 'AUD'}.get(m[1].upper(), ici) if m else ici
        fin = re.match(r'(\d{4})-(\d\d)-(\d\d)', meta.get('expiry', ''))
        yield ligne(id='%s:%s' % (nom, page.strip('/').split('/')[-1]), titre=titre, page=page, cur=cur, prix=None if oz and re.search(GRATUIT, titre) else euros(float(m[2].replace(',', '')), cur) if m else None, votes=int(meta.get('votes-pos') or 0), avis=int(meta.get('comment-count') or 0),
            le=parsedate_to_datetime(tag('pubDate')).timestamp(), fin=time.mktime((int(fin[1]), int(fin[2]), int(fin[3]), 12, 0, 0, 0, 0, 0)) if fin else None, hote=(meta.get('url') or '//').split('/')[2], direct=html.unescape(meta.get('url') or ''), desc=net(tag('description')), rubriques=re.findall(r'<category[^>]*>([^<]+)<', x)[:3], **k)
    for x in re.findall(r'(?s)<article\b.*?</article>', s)[:15]:  # Secret Flying
        m, p = re.search(r'title="([^"]+)"[^>]*>', x), re.search(r'href="(https://www\.secretflying\.com/posts/[^"]+)"', x)
        if m and p and 'expiredStamp' not in x:
            titre = net(m[1]); e = re.search(r'(€|£|\$)\s?(\d[\d,]*)', titre); yield ligne(id=nom + ':' + p[1].strip('/').split('/')[-1], titre=titre, page=p[1], cur={'€': 'EUR', '£': 'GBP'}.get(e[1], 'USD') if e else 'EUR', prix=euros(float(e[2].replace(',', '')), {'€': 'EUR', '£': 'GBP'}.get(e[1], 'USD')) if e else None, **k)

# ---------- trier : quel genre d'offre, est-elle utilisable, est-elle assez forte
def genre(r):
    g, t = nu(' '.join(r['rubriques'])), r['titre']
    if re.search(BUG, t) or re.search('erreur-de-prix|preisfehler|misprice|price-glitch', g): return 'erreur'
    if r['site'] in ('Fly4free', 'Travel-Dealz', 'TravelFree', 'Secret Flying', 'Voyages Pirates', 'PartirOù'): return 'voyage'
    if re.search(r'voyage|vols|hotel|reisen|fl(u|ue)ge|flights|vuelos|boletos|viajes|travel|holiday', g): return 'voyage' if re.search(VOYAGE, t) else 'loisir'  # une valise n'est pas un voyage
    if re.search(IA, t) or re.search(r'outils-ia|ki-tools|ai-tools|herramientas-de-ia', g): return 'ia'
    if re.search(r'gaming|jeux video|videojuegos|consoles', g) or re.search(r'(?i)\bsimulator\b', t): return 'jeu'
    if re.search(r'apps?\.apple|play\.google|apps\.microsoft', r['hote']) or re.search(r'(?i)app store|google play|play store', r['vendeur']) or r['site'] in ('Techno360', 'Giveaway of the Day', 'SharewareOnSale', 'AppSales'): return 'appli'
    if re.search(r'software|logiciel', g) and re.search(r'(?i)licen[cs]|lizenz|logiciels?|programas?\b|giveaway', t): return 'appli'
    if re.search(DUREE, t) or re.search(r'streaming|pruebas-gratuitas', g) and not re.search(r'high-tech|elektronik|electronica|electrical', g): return 'abo'
    if re.search(r'software|\bapps\b|applis|applications|aplicaciones|antivirus|vpn', g): return 'appli'
    return 'tech' if re.search(r'high-tech|elektronik|electronica|tecnologia|electrical|computing', g) else 'loisir'
def gratuit(r): return r['prix'] == 0 or not r['prix'] and bool(re.search(GRATUIT, r['titre'])) and not re.search(PAS_GRATUIT, r['titre'])
def valeur(r):  # « au lieu de 34,99 € », dans le titre ou l'annonce
    m = re.search(r"(?i)(?:statt|au lieu de|instead of|en vez de|en lugar de|valeur(?: de)?|worth|\bwas|t\.w\.v\.|normaal(?: kost[^€£$\n]{0,40})?|normalerweise|normalmente|normalement|normally[^€£$\n]{0,45}costs?|rrp|uvp)\s*:?\s*(?:~|ca\.?\s*|env\.?\s*)?(€|£|A\$|US\$|\$)?\s*(\d{1,4}(?:[.,]\d{1,2})?)\s*(€|euros?|£|usd|\$)?", r['titre'] + '\n' + r['desc'])
    if not m or not (m[1] or m[3]): return None
    c = (m[1] or m[3]).lower(); return euros(float(m[2].replace(',', '.')), 'EUR' if c[0] in '€e' else 'GBP' if c == '£' else 'MXN' if r['pays'] == 'Mexique' else 'AUD' if r['pays'] == 'Australie' else 'USD')

# ---------- recouper : la même offre vue dans plusieurs communautés
VIDE = set("""a an and the for with from to of on in at by or your you all new get only now until up off per via app apps ios android ipados macos mac pc windows iphone ipad web digital download online le la les l un une de des du d et ou en au aux avec pour sur dans par sans plus chez son sa
 der die das den dem ein eine einen und oder mit fur bei auf aus im am zum zur statt bis ab el los las una y o con por para del al su tu free gratis gratuit gratuits gratuite gratuites gratuitement offert offerte offerts offertes kostenlos geschenkt regalo mois monat monate month months mes meses ans an jahr jahre year years ano anos vida lebenslang lifetime vie
 jour jours tage tag day days dia dias semaine week pro premium plan abo abonnement abonnements abonnes suscripcion subscription version licence license lizenz licencia nouveaux clients client neukunden new customers nuevos usuarios individuel individual familial familiar family possesseurs propietarios besitzer dispositivos app store google play shop code gutschein cupon voucher deal offre angebot oferta promo sale rabais instead lieu
 only just euro euros eur usd dematerialise best top za darmo na do dla od przy bez miesiecy miesiace miesiac rok roku lat nowych uzytkownikow aplikacja aplikacje subskrypcja oferta een het van voor met bij te naar maanden maand jaar nieuwe klanten proefabonnement korting tot noel navidad weihnachten christmas game games jeu jeux epic steam gog playstation keep reader editor player simulator flights flight service adventure from""".split())
def duree(t):  # en mois ; 999 = à vie
    if re.search(A_VIE, t): return 999
    m = re.search(DUREE, t); return int(m[1]) * (12 if m[2][0].lower() in 'ajyrl' else 1) if m else 0
def mots(t): return {w for w in re.findall(r'[a-z0-9]+', nu(re.sub(r'\[[^\]]*\]', ' ', t))) if len(w) > 1 and w not in VIDE and not w.isdigit()}
VILLES = dict(x.split(':') for x in 'londres:london|lisbonne:lisbon|venise:venice|florence:firenze|athenes:athens|santorin:santorini|le caire:cairo|pekin:beijing|seoul:seoul|singapour:singapore|barcelone:barcelona|seville:sevilla|valence:valencia|bruxelles:brussels|geneve:geneva|vienne:vienna|varsovie:warsaw|cracovie:krakow|copenhague:copenhagen|edimbourg:edinburgh|le cap:cape town|ile maurice:mauritius|maurice:mauritius|la reunion:reunion|marrakesh:marrakech|la havane:havana|bucarest:bucharest|malte:malta|thailande:thailand|japon:japan|maroc:morocco|cap vert:cape verde|ile de sal:sal|new york city:new york|tenerife:tenerife|palma de majorque:palma|kuala lumpur:kuala lumpur'.split('|'))
def ville(x): return VILLES.get(n := re.sub(r'[^a-z]+', ' ', nu(x)).strip(), n)  # le même nom dans toutes les langues
def meme_vol(r, x):  # la même arrivée et le même départ ; en anglais, un départ est parfois un pays entier
    a, b = r['trajet'], x['trajet']; return bool({*map(ville, a[1])} & {*map(ville, b[1])} and ({*map(ville, a[0])} & {*map(ville, b[0])} or not r['lang'] == x['lang'] == 'fr' and {PAYS.get(y) for y in a[0]} & {PAYS.get(y) for y in b[0]} - {None}))
def meme_periode(r, x): a, b = ({NOMS_MOIS[w] for w in re.findall(r'[a-z]+', nu(y['titre'])) if w in NOMS_MOIS} for y in (r, x)); return not a or not b or bool(a & b)  # deux vols en mai et en juillet ne se confirment pas
def pays_de(p): x = list(dict.fromkeys(r['pays'] for r in p if r['pays'] != 'Monde')); return [y for y in x if y != 'Nouvelle-Zélande' or 'Australie' not in x]
def maisons(p): return {'OzBargain' if r['site'] == 'Cheapies' else r['site'] for r in p}  # deux sites de la même maison ne font qu'un avis
def palier(t): return {*re.findall(r'\b(?:plus|pro|ultra|max)\b', nu(t))}
def autre_formule(r, x): return bool(palier(' '.join(r['marque'])) and palier(' '.join(x['marque'])) and palier(' '.join(r['marque'])) != palier(' '.join(x['marque'])))  # Google AI Pro n'est pas Google AI Plus
def chez(r): return '.'.join(r['hote'].split('.')[-2:])
def meme_code(r, x): return len(r['code']) > 5 and r['code'] == x['code'] and bool(chez(r)) and chez(r) == chez(x) and bool(r['mots'] & x['mots']) and (gratuit(r) or gratuit(x))
def regrouper(rows):
    for r in rows: r['trajet'], r['mots'], r['marque'] = trajet(r['titre']), mots(r['titre']), mots(nom(r)) and mots(nom(r)) | palier(nom(r)) if gratuit(r) else set()
    df = Counter(w for r in rows for w in r['mots']); poids = lambda ws: sum(math.log(1 + len(rows) / df[w]) for w in ws); place, index = {}, {}
    autre_duree = lambda r, x: bool((a := duree(r['titre'])) and (b := duree(x['titre'])) and a != b)
    def meme(r, x):
        if r['trajet'] and x['trajet']: pareil = meme_vol(r, x)
        else: c = r['mots'] & x['mots']; pareil = (not r['trajet'] and not x['trajet'] or r['lang'] == x['lang'] == 'en') and c and not autre_formule(r, x) and (r['marque'] and r['marque'] == x['marque'] or sum(len(w) > 3 for w in r['marque'] & x['marque']) > 1 and not palier(' '.join(r['marque'] ^ x['marque'])) ^ (r['marque'] ^ x['marque']) or (len(c) > 1 or len(r['mots']) == 1 == len(x['mots'])) and poids(c) >= .55 * min(poids(r['mots']), poids(x['mots'])))
        return (meme_code(r, x) or pareil and gratuit(r) == gratuit(x) and (gratuit(r) or r['pays'] == x['pays'] or 'Monde' in (r['pays'], x['pays']))) and not autre_duree(r, x)
    for r in sorted(rows, key=lambda r: -len(r['mots'])):
        cles, dans = r['mots'] | {'> ' + ville(y) for y in (r['trajet'] or ((), ()))[1]} | ({'code ' + r['code']} if r['code'] else set()), []
        for x in {x['id']: x for c in cles for x in index.get(c, [])}.values():
            if not any(place[x['id']] is p for p in dans) and meme(r, x): dans.append(place[x['id']])
        dans.sort(key=lambda p: -len(p)); p = dans[0] if dans else []; p.append(r); place[r['id']] = p
        for q in dans[1:]:  # cette annonce relie deux groupes : c'est la même offre gratuite, sauf durée ou formule différente
            if gratuit(r) and not any(autre_duree(a, b) or autre_formule(a, b) for a in p for b in q): p += q; place.update({x['id']: p for x in q})
        for c in cles: index.setdefault(c, []).append(r)
    return list({id(p): p for p in place.values()}.values())


# ---------- noter : garder les offres fortes et utilisables
VOL = r"(?i)(?:\bflights?\s+from\s+|^(?!.*\bflights?\s+from\b)(?:\W*error fare\W*)?(?:non[- ]?stop\s+)?(?:from\s+)?)((?-i:[A-Z])[\w .,&'’-]*?)\s+to\s+(?:the |exotic |beautiful |sunny |tropical )*((?-i:[A-Z])[\w .,&'’/()-]*?),?\s+(?:for|from)\b[^€$£]*[€$£]\s?\d"
VOL_FR = r"(?i)^\W*(?:\[[^\]]*\]\s*)?vols?\b[^↔→]*?\b((?-i:[A-ZÀ-Ý])[^()↔→]*?)\s*(?:\([^)]*\))?\s*(?:↔|→|⇄|->)\s*(?:\([^)]*\)\s*)?((?-i:[A-ZÀ-Ý])[\w’' -]*?(?:, (?-i:[A-ZÀ-Ý])[\w’' -]*?)*)\s*(?:\(|\bdu\b|\ble\b|\bd[èe]s\b|\bà partir|\d|,|\s[-–|]\s|$)"
PAYS = {k: v for x in 'Spain Madrid Barcelona Malaga:Espagne|Italy Rome Milan Venice:Italie|Germany Frankfurt Munich Berlin Hamburg Dusseldorf:Allemagne|France Paris Lyon Nice Marseille Toulouse Bordeaux Nantes Strasbourg Lille Montpellier Beauvais Mulhouse:France|Switzerland Zurich Geneva Basel:Suisse|Belgium Brussels:Belgique|Netherlands Amsterdam:Pays-Bas|Austria Vienna:Autriche|Portugal Lisbon Porto:Portugal|UK London Manchester Edinburgh:Royaume-Uni|Ireland Dublin:Irlande|Sweden Stockholm:Suède|Norway Oslo:Norvège|Denmark Copenhagen:Danemark|Finland Helsinki:Finlande|Poland Warsaw Krakow:Pologne|Czechia Prague:Tchéquie|Hungary Budapest:Hongrie|Greece Athens:Grèce|Romania Bucharest:Roumanie|Latvia Riga:Lettonie|Lithuania Vilnius:Lituanie|Estonia Tallinn:Estonie|Serbia Belgrade:Serbie|Bulgaria Sofia:Bulgarie|Croatia Zagreb:Croatie|Slovakia Bratislava:Slovaquie|Iceland Reykjavik:Islande|Turkey Istanbul:Turquie|Morocco Casablanca Marrakech:Maroc|Luxembourg:Luxembourg|India Delhi Mumbai:Inde|Singapore:Singapour|Taiwan Taipei:Taïwan|Vietnam Hanoi:Viêt Nam|Indonesia Jakarta Bali:Indonésie|Philippines Manila:Philippines|Malaysia:Malaisie|UAE Dubai:Émirats arabes unis|Egypt Cairo:Égypte|Argentina:Argentine|Chile:Chili|Peru:Pérou|Colombia:Colombie|Israel:Israël|Malta:Malte|Scandinavia:Scandinavie|USA:États-Unis|Canada:Canada|Japan:Japon|Korea:Corée du Sud|China:Chine|Thailand:Thaïlande|Mexico:Mexique|Brazil:Brésil|Australia:Australie|Europe European:Europe'.split('|') for v in [x.split(':')[1]] for k in x.split(':')[0].split()}
COMPAGNIES = r"\b(Etihad|Emirates|Qatar Airways|Turkish Airlines|Lufthansa|SWISS|Austrian Airlines|KLM|Air France|British Airways|Iberia|TAP(?: Portugal| Air Portugal)?|Finnair|SAS|LOT|Aer Lingus|ITA Airways|Air China|China (?:Eastern|Southern)|Hainan Airlines|Cathay Pacific|Singapore Airlines|Thai Airways|Vietnam Airlines|Korean Air|Asiana|Japan Airlines|Delta|United|American Airlines|Air Canada|WestJet|Condor|Discover Airlines|Norwegian|Norse|Ryanair|easyJet|Wizz ?Air|Vueling|Transavia|French bee|Corsair|Air Caraïbes|Royal Air Maroc|Ethiopian|EgyptAir|Saudia|Gulf Air|Oman Air|Aegean|LATAM|Aeromexico|Air Europa|Air Serbia|(?:Shenzhen|Sichuan) Airlines|XiamenAir)\b"
LOIN = ('Mexique', 'États-Unis', 'Canada', 'Australie', 'Nouvelle-Zélande')  # à offre égale, l'annonce d'un pays d'Europe passe devant : ses prix et ses boutiques sont plus proches des nôtres
POIDS = dict(erreur=30, ia=25, voyage=15, abo=15, appli=5, tech=5, loisir=0)
AMERIQUE = MONDIAL[:-3] + r'|app store|google play)\b'  # aux États-Unis, une boutique du pays ne vend qu'aux Américains
def passe(t, le):  # « du 4 au 11 décembre », « Réveillon de Noël » : trop tard pour partir
    n, le, out = nu(t), le or NOW, []
    if re.search(r'plusieurs dates|selection|\bex\b|jusqu', n): return False
    for j, mo, an in [(a, b, c) for a, b, c in re.findall(r'\b(\d{1,2})(?:er)?(?: |/)([a-z]{3,9}|\d{1,2})\b(?:(?: |/)(20\d\d))?', n)] + [('25', 'decembre', '')] * bool(re.search(r'\bnoel\b|christmas|weihnacht', n)):
        mo = int(mo) if mo.isdigit() else NOMS_MOIS.get(mo) or 0
        if 1 <= mo <= 12 and 1 <= int(j) <= 31:
            for a in [int(an)] if an else range(time.gmtime(le).tm_year, time.gmtime(le).tm_year + 2):
                if (d := time.mktime((a, mo, int(j), 23, 0, 0, 0, 0, 0))) > le - 5 * JOUR: out.append(d); break
    return bool(out) and max(out) < NOW
def evaluer(p, seuil):
    dons = any(map(gratuit, p)); p.sort(key=lambda r: (r['appui'], dons and not gratuit(r), r['lang'] != 'fr', r['pays'] in LOIN, not re.search(VOL, r['titre']), -r['votes'] / seuil[r['site']])); chef, noms = p[0], {genre(r) for r in p if not r['appui']}
    if chef['appui']: return
    if not gratuit(chef) and chef['prix']:  # payante : seules les annonces au même prix parlent de la même offre
        proches = lambda r: [x for x in p if x['prix'] and abs(x['prix'] - r['prix']) <= .04 * r['prix'] and (not r['trajet'] or not x['trajet'] or meme_vol(r, x) and meme_periode(r, x))]
        if chef['trajet']:
            chef = max((r for r in p if r['prix'] and r['trajet'] and r['lang'] == chef['lang'] and not r['appui']), key=lambda r: (len({x['site'] for x in proches(r)}), r['votes'], -r['prix']))
            if moins := [x for x in p if x['trajet'] and x['prix'] and x['prix'] < .9 * chef['prix'] and ville(chef['trajet'][0][0]) in map(ville, x['trajet'][0]) and meme_periode(chef, x)]:  # le même départ est annoncé bien moins cher ailleurs
                chef = min((x for x in moins if x['lang'] == chef['lang'] and not x['appui']), key=lambda r: r['prix'], default=None)
                if not chef or any(x['prix'] < .9 * chef['prix'] for x in moins): return
        p = [chef] + [x for x in proches(chef) if x is not chef]
    k = next(x for x in ('jeu', 'ia', 'erreur', 'voyage', 'abo', 'appli', 'tech', 'loisir') if x in noms); pays = pays_de(p); fr = chef['lang'] == 'fr'
    if k == 'abo' and 'appli' in noms and re.search(r'(?i)logiciels?\b|software|windows|\bPDF\b', ' '.join(r['titre'] for r in p)): k = 'appli'
    offert, prix, mois = gratuit(chef), chef['prix'], max(duree(r['titre']) for r in p); chaud = max(r['votes'] / seuil[r['site']] for r in p)
    normaux = [(r['cur'] != 'EUR', x) for r in (p if offert else p[:1]) for x in (r['normal'], valeur(r)) if x and x > max(1, prix or 0)]; normal = statistics.median_low([x for _, x in normaux]) if normaux else None
    euro = [x for a, x in normaux if not a and abs(x - normal) <= .2 * normal]; converti = not euro if normaux else chef['cur'] != 'EUR'; normal = round(statistics.median_low(euro or [normal]), 2) if normaux else None; gain = normal - (prix or 0) if normal else None  # un prix proche, relevé en euros, passe avant un prix converti
    if k in ('ia', 'abo', 'appli') and offert and (normal or 0) > 300 and len(normaux) < 2: normal = gain = None  # la valeur d'un lot, estimée par un seul membre
    titres = ' '.join(r['titre'] for r in p); vedette = fr and chaud >= 3
    if k == 'jeu' or not offert and (prix is None or k not in ('erreur', 'voyage') and not gain): return
    if offert:
        if gain is not None and gain < 25 or gain is None and (mois < 2 and not (len(pays) > 1 and re.search(r'(?i)licen[cs]|lizenz|logiciels?|software', titres)) or chaud < .6 and len(pays) < 2): return
    elif k == 'erreur' and not gain:
        if not re.search(BUG, titres) or chef['le'] and NOW - chef['le'] > 3 * JOUR: return
    elif chef['site'] == 'PartirOù': pass  # déjà comparé au prix moyen et au prix le plus bas du mois
    elif k == 'voyage' and fr and chaud >= (.8 if chef['trajet'] else 1) and re.search(VOYAGE, chef['titre']):  # un départ de France plébiscité par les membres
        if passe(chef['titre'], chef['le']): return
    elif k == 'voyage' and not gain:  # pas de prix normal connu : il faut le même tarif sur deux sites
        if len(maisons(p)) < 2 or re.search(r'(?i)cruise|croisi|kreuzfahrt|hotel|stay|night', titres) or NOW - min(r['le'] or NOW for r in p) > 12 * JOUR: return
    elif not gain or gain < (25 if vedette else 50) or gain / normal < (.4 if vedette else .6 if k in ('tech', 'voyage', 'erreur') else .7): return  # moins de remise suffit si les membres français la plébiscitent
    if re.search(r'(?i)\bvpn\b|surfshark', titres) and not offert: return  # rabais permanent
    if not fr:  # vue seulement à l'étranger : il faut pouvoir en profiter d'ici
        if pays and set(pays) <= {'États-Unis', 'Canada'} and not re.search(AMERIQUE, chef['vendeur']): return
        if k in ('tech', 'loisir') or k in ('abo', 'ia') and len(pays) < 2 and not re.search(MONDIAL, chef['vendeur'] + ' ' + chef['hote'].replace('.', ' ')): return
        if (m := re.match(r'\s*\[?([\w +&]+?)\]?\s*:', chef['titre'])) and k in ('abo', 'ia') and len(pays) < 2 and not re.search(MONDIAL + '|store', m[1]): return  # offre d'un partenaire local
        if k == 'voyage' and re.search('skyscanner|google', chef['hote'] + nu(chef['vendeur'])): return
    age = (NOW - min(r['le'] or NOW for r in p if not r['appui'])) / JOUR
    return dict(paquet=p, chef=chef, genre=k, sorte=k if k != 'voyage' else 'depart' if chef['site'] == 'PartirOù' else 'vol' if chef['trajet'] or re.search(r'(?i)^\W*(s[ée]lection de )?vols?\b', chef['titre']) else 'sejour' if re.search(r'(?i)s[ée]jour|h[ôo]tel|nuits?\b|n[äa]chte?|nights?|noches?', chef['titre']) else 'trajet', lieu=lieu(chef), pays=pays, prix=0 if offert else prix, normal=normal, converti=converti, gain=gain, mois=mois, chaud=chaud,
        force=30 * min(chaud, 3) + 25 * (min(5, max(len(pays), len(maisons(p)))) - 1) + POIDS[k] + (20 if k == 'voyage' and re.search(r'(?i)\bparis\b|france|\beurope', titres) else 0) + (min(40, 8 * math.log2(1 + gain / 25)) if gain else 0) + (12 if offert else 0) + (15 if fr else 0) + max(0, 10 - age / 3)
        - (40 if re.search(ETUDIANT, titres) else 0) - (20 if re.search(AVANCE, titres) and not offert else 0) - (15 if re.search(APPAREIL, titres) else 0))

# ---------- vérifier : rouvrir la page, lire l'annonce, la fin, les vrais avis, le lien officiel
def find(o, k):
    if isinstance(o, dict) and k in o: yield o
    for v in o.values() if isinstance(o, dict) else o if isinstance(o, list) else []: yield from find(v, k)
PAS_AVIS = r'(?i)https?:|www\.|@|\bOP\b|\bmods?\b|referral|\bRSVP|\bTA\b|\?\s*$'  # un lien, une question ou un message au modérateur n'est pas un avis
def page(u):
    base, _, fiche = u.partition('#'); code, s = get(base); i, d, x = s.find('__INITIAL_STATE__ = '), dict(ouverte=code == '200', fini=code in ('404', '410'), douteux=False, texte='', liens=[], fin=None, avis=[]), ''
    if fiche: return dict(d, fini=d['fini'] or d['ouverte'] and 'id="%s"' % fiche not in s)  # une fiche dans une liste : retirée de la liste, elle est finie
    if i > 0:
        t = max(find(json.JSONDecoder().raw_decode(s[i + 20:])[0], 'threadDetails'), key=len); x = (t['threadDetails'] or {}).get('preparedHtmlDescription') or ''
        d.update(fini=bool(t.get('isExpired')) or t.get('status') != 'Activated', douteux=bool(t.get('isMaybeExpired')), texte=net(x), fin=fin_locale(t, SITES[u.split('/')[2]][1]), votes=round(t.get('temperature') or 0), commentaires=t.get('commentCount') or 0)
    elif u.split('/')[2] in OZ:
        b = re.search(r'(?s)node-ozbdeal.*?<div class="content">(.*?)</div>', s); x = b[1] if b else ''; d.update(fini='tagger expired' in s, texte=net(x))
        for c in re.split(r'<div class="comment', s)[1:]:
            b, q, v = re.search(r'(?s)<div class="content">(.*?)</div>', c), re.search(r'data-ts="?(\d+)', c), re.search(r'class="cvc[^>]*>\s*([+-]?\d+)', c); t = net(re.sub(r'(?s)<blockquote.*?</blockquote>', '', b[1])).replace('\n', ' ') if b else ''
            if 30 <= len(t) <= 240 and not re.search(PAS_AVIS, t): d['avis'].append(dict(texte=t, qui=OZ[u.split('/')[2]][0], date=jour(int(q[1])) if q else '', lang='en', points=int(v[1]) if v else 0))
        utile = lambda a: a['points'] + 3 * bool(re.search(r"(?i)\b(work|got|cancel|expire|target|refund|great|activated|approved|error|eligible|account|free for me|doesn't|didn't)", a['texte'])) + 2 * (45 <= len(a['texte']) <= 170); d['avis'].sort(key=lambda a: -utile(a))
    elif 'giveawayoftheday' in u:
        a = get('https://fr.giveawayoftheday.com/')[1]; j = s.find('<small>The current text'); x = s[s.rfind('</div>', 0, j):j] if j > 0 else (re.search(r'(?s)giveaway_descr">(.*?)</div>', s) or ['', ''])[1]
        d.update(fini=d['fini'] or d['ouverte'] and u not in a[a.find('col1 giveaway_day'):][:4000], texte=net(x)); x = ''
    elif 'slickdeals' in u and (m := re.search(r'(?s)<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', s)):  # une liste où chaque nombre renvoie à une autre case
        L = json.loads(m[1]); v = lambda i: L[i] if type(i) is int and 0 <= i < len(L) else None; tete = next((o for o in L if isinstance(o, dict) and 'mainDesktopBlock' in o and 'isExpired' in o), {}); x = v(next((o['originalPostHtml'] for o in L if isinstance(o, dict) and 'originalPostHtml' in o), None)) or ''
        d.update(fini=bool(v(tete.get('isExpired'))), douteux=bool(v(tete.get('hasReportedExpired'))), texte=net(x))
        for o in L:
            if isinstance(o, dict) and 'commentContent' in o and (c := v(o['commentContent']) or {}):
                t = net(re.sub(r'(?s)<blockquote.*?</blockquote>', '', v(c.get('htmlContent')) or '')).replace('\n', ' ')
                if 30 <= len(t) <= 240 and not re.search(PAS_AVIS, t): d['avis'].append(dict(texte=t, qui='Slickdeals', date=(v(c.get('isoDatetime')) or '')[:10], lang='en', points=0))
    elif u.split('/')[2] in PIRATES and (o := next((o for o in fiches(s).values() if o.get('url') == u), None)):
        d.update(fini=bool(o.get('expired')), texte='\n'.join(filter(None, [net(o.get('subtitle'))] + [net(' '.join(t['value'] for t in find(b, 'value') if isinstance(t['value'], str))) for c in ('introText', 'details', 'additionalInfo') for b in (((o.get('textContent') or {}).get(c) or {}).get('content') or [])])))
    elif d['ouverte']: x = (re.search(r'(?s)<article\b.*?</article>', s) or [s])[0]; m = re.search(r'article:published_time" content="(\d{4})-(\d\d)-(\d\d)', s); d.update(texte=net(x)[:3000], fini='expiredStamp' in x, le=time.mktime((int(m[1]), int(m[2]), int(m[3]), 12, 0, 0, 0, 0, 0)) if m else None)
    d['liens'] = [html.unescape(h) for h in re.findall(r'href="(https://[^"]+)"', x) if not re.search(r'dealabs|mydealz|hotukdeals|chollometro|promodescuentos|pepper|preisjaeger|ozbargain|cheapies|slickdeals|voyagespirates|giveawayoftheday|\.(jpg|png|webp)|youtu|facebook|instagram|twitter|/visit/', h)]
    return d
AILLEURS = r'(?i)^https://[^/]*\.(?:com\.au|co\.uk|co\.nz|de|at|es|it|pl|nl|com\.mx|in)/|^https://[^/]+/(?:au|us|uk|gb|de|at|es|mx|ca|nz|ie|it|in|pl|nl|sg)(?:[-/_]|$)|^https://(?:au|us|uk|de|at|es|mx|ca|nz|pl|nl)\.'
def appstore(u):  # la fiche officielle de l'app : note moyenne et vrais avis en français
    code, s = get(u, 2); cle = mots(html.unescape(re.search(r'term=([^&]+)', u)[1]).replace('+', ' ')); out = []
    r = next((r for r in (json.loads(s)['results'] if code == '200' else []) if cle & mots(r['trackName']) and cle <= mots(r['trackName'] + ' ' + r['sellerName'])), None)
    if not r: return {}
    code, s = get('https://itunes.apple.com/fr/rss/customerreviews/page=1/id=%s/sortby=mostrecent/json' % r['trackId'], 2); es = json.loads(s)['feed'].get('entry') or [] if code == '200' else []
    for e in es if isinstance(es, list) else [es]:
        t = net((e.get('content') or {}).get('label')).replace('\n', ' ')
        if 'im:rating' in e and 40 <= len(t) <= 420 and (e.get('updated') or {}).get('label', '')[:10] > jour(NOW - 540 * JOUR): out.append(dict(texte=t, qui='App Store, %s/5' % e['im:rating']['label'], date=(e.get('updated') or {}).get('label', '')[:10], lang='fr', points=int(e['im:rating']['label'])))
    long = lambda l: sorted(l[:12], key=lambda a: -min(len(a['texte']), 170)); bons, mauvais = long([a for a in out if a['points'] >= 4]), long([a for a in out if a['points'] <= 2])  # parmi les plus récents, le plus parlant
    return dict(note=round(r['averageUserRating'], 1) if r.get('userRatingCount', 0) >= 5 else None, notes=r.get('userRatingCount', 0), avis=bons[:1] + mauvais[:1], lien=r['trackViewUrl'].split('?')[0], le=jour(NOW))

# ---------- écrire en français : les textes des autres langues passent par le traducteur libre du dossier traducteur
NEGATION = r"(?i)\b(kein\w*|nicht|ohne|sans|aucune?|pas|ni|jamais|no|not|never|without|sin|nunca|cannot)\b|n[’']t\b"
def lu(motif, texte):  # 'oui', 'non' (« keine Kreditkarte ») ou None si l'annonce n'en parle pas
    vus = {bool(re.search(NEGATION, re.split(r'[.!?\n:;]', texte[max(0, m.start() - 45):m.start()])[-1])) for m in re.finditer('(?i)' + motif, texte)}; return None if not vus else 'non' if vus == {True} else 'oui'
LEXIQUE = [(r'kabine|\bcabins?\b|camarote', 'cabine'), (r'\bfl(?:ug|üge)|\bflights?\b|\bvuelos?\b', r'\bvols?\b|avion'), (r'n[äa]chte?\b|\bnights?\b|\bnoches?\b', 'nuit'), (r'frühstück|breakfast|desayuno', 'petit.d'), (r'round.?trip|ida y vuelta|hin.{1,6}rück', 'aller|retour'),
    (r'monate?n?\b|\bmonths?\b|\bmes(?:es)?\b', r'\bmois\b|mensuel'), (r'\bjahre?\b|\byears?\b|\baños?\b', r'\ban'), (r'kreditkarte|credit card|tarjeta de cr', 'carte'), (r'neukund|new customers?|nuevos clientes', 'nouveau'), (r'\badults?\b|erwachsene|\badultos?\b', 'adulte')]
def fidele(t, f):  # une traduction qui perd un chiffre, une monnaie, une marque, une négation ou le mot « gratuit » est refusée
    marques = {x.lower() for x in re.findall(MONDIAL, t) if x.lower() not in ('office', 'calm', 'claude')}; n = nu(f)
    return bool(f) and all(re.search(b, f, re.I) for a, b in LEXIQUE if re.search(a, t, re.I)) and sorted(re.findall(r'\d+', t)) == sorted(re.findall(r'\d+', f)) and all(nu(m) in n for m in marques) and ('€' not in t or re.search('€|euro', f)) and ('$' not in t or re.search(r'\$|dollar|peso', f)) and not (
        re.search(GRATUIT, t) and not re.search(PAS_GRATUIT, t) and not re.search(r'(?i)gratuit|offert|cadeau|sans (frais|payer|co[uû]t)', f)) and not (re.search(NEGATION, t) and not re.search(r"(?i)\b(pas|aucune?|sans|ni|jamais|non|plus|rien)\b|\bn['’e]", f))
def traduire(textes):  # {(langue, texte)} -> {(langue, texte): français}
    par = {}
    for l, t in textes:
        if l != 'fr' and t: par.setdefault(l, []).append(t)
    if not par: return {}
    fix = lambda t: re.sub(r'(?i)\bworked for me', 'It worked for me', re.sub(r'(?i)\b(error|mistake) fares?', 'pricing mistake', re.sub(r'(?i)\b(?:haut|ballert|hauen|ballern)\b([^.!?]{0,110}?)\braus\b', r'bietet\1an', t)))
    try: out = json.loads(sp.run(['node', ICI + 'traducteur/traduire.mjs'], input=json.dumps({l: [fix(t) for t in ts] for l, ts in par.items()}), capture_output=True, text=True, timeout=240, check=True).stdout)
    except Exception as e: print('ERREUR traducteur', repr(e)[:200], (getattr(e, 'stderr', '') or '')[:200]); return {}
    bien = lambda f: re.sub(r'(?<=[\w»)\]])([:!?;])(?=\s|$)', r' \1', re.sub(r'\s+([.,])', r'\1', re.sub(r'(?i)\b(les )?g[ée]meaux\b', 'Gemini', f.strip()))); return {(l, t): bien(f) for l, ts in par.items() for t, (f, note) in zip(ts, out[l]) if fidele(t, bien(f)) and note > (-.4 if len(t) < 90 else -.25)}
def coupe(t, n):  # à la fin d'une phrase, sinon d'un mot
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n: return t
    m = [x.end() for x in re.finditer(r'[.!?](?=\s)', t[:n + 1]) if x.end() > n * .4]; return t[:m[-1]] if m else t[:n].rsplit(' ', 1)[0].rstrip(' ,;:-–(') + '…'
MARQUES = r"(?i)\b(amazon|apple|google|microsoft|samsung|sony|lg|philips|bose|jbl|xiaomi|redmi|anker|logitech|asus|acer|lenovo|hp|dell|msi|garmin|honor|huawei|tp-link|sandisk|crucial|seagate|nintendo|xbox|playstation|dyson|hisense|tcl|oneplus|motorola|corsair)\b"
def bref(t, n=36):  # pour une ligne de l'écran d'accueil : « Billets de train depuis Paris pour Lyon, Nantes, Lille… » -> « Billets de train depuis Paris »
    if len(t) > n and t.startswith('Vol '): t = re.sub(r'(,| ou ) ?[^–]+ –', ' –', t, count=1); t = t if len(t) <= n else re.sub(r'( – [^,]+),.*', r'\1', t)
    if len(t) > n and (m := re.search(MARQUES, t)) and len(t[m.end():].split()) > 1: t = t[m.start():]  # « Boitier Streaming Amazon Fire TV Stick 4K » -> « Amazon Fire TV Stick 4K »
    if len(t) <= n: return t
    petit = r"(?i)(?:\s+(?:pour|vers|de|du|des|d['’]|à|au|aux|avec|et|ou|en|sur|dans|le|la|les|un|une|depuis|par|chez|sans)|[\s,;:–(+&-]+)+$"
    a = t[:n + 1].rsplit(' ', 1)[0]; b = re.sub(petit, '', a); m = re.match(r'(.{%d,}?)(?:, | : | – | \()' % (n * .4), a)
    return m[1] if m else b if b != a or re.match(r'(?i)\s*(?:[,;:–(+-]|(?:pour|vers|avec|depuis|dans|offerte?s?|gratuite?s?)\b|nouvel(?:le)? g[ée]n)', t[len(a):]) else b + '…'
BRUIT = r"(?i)^posted \w+ \d|min read|^(plongez|découvrez|vivez|entrez|laissez|imaginez|dites adieu|descubre|entdecke|discover|enjoy|edit|maj|update|upd|merci|bonjour|salut|hello|hallo|moin|hola|buenas|hi|hey|servus|guten|en savoir|más info|more info|mehr|ps|nota|liebe|hinweis|quelle|fuente|source)\b|https?:|www\.|\.(com|fr|de|es|mx)/|@|\bmerci\b|cliquez|haz clic|klick|click|gracias|danke|thanks|promodescuentos|mydealz|dealabs|chollometro"
def phrases(t):
    out = []
    for l in t.split('\n'):
        for x in re.split(r'(?<=[.!?…])\s+(?=[A-ZÀ-Ý0-9«¿¡])', re.sub(r'(?i)^\W*(moin(sen)?|hallo|hi|hey|hola|servus|bonjour|salut|hello|ahoi|coucou)\b( (zusammen|leute|community|a todos|à tous( et à toutes)?|all|everyone))?\s*[,!.:]+\s*', '', l)):
            x = x[:1].upper() + x[1:]
            x = re.sub(r'\s+([.,!)])', r'\1', re.sub(r'\*+|\(\s*\)', '', x)).strip(' -•·>–:,')
            x = re.sub(r'(?i)\bopen[- ]jaws?\b', 'multi-city', x)
            if 25 <= len(x) <= 400 and not re.search(BRUIT, x) and x.count('·') < 3 and x.count(' / ') < 4: out.append(x if x[-1] in '.!?…' else x + '.')
    return out
def propre(t):
    t = re.sub(r'\[[^\]]*\]|\((?:Dématérialisé|via |Frontaliers)[^)]*\)', ' ', net(t)); t = re.sub(r'\s+@\s.*$|\s+-\s+\S+\)$|\s*\((?:19|20)\d\d\)', '', t); t = re.sub(r'\b(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z0-9-]{9,}\b', '', t); return re.sub(r'\s+', ' ', t).strip(' -–|:,/')
SOMME = r"(?:~\s*|ca\.?\s*|env\.?\s*)?(?:[€£$]\s*\d[\d.,]*|\d[\d.,]*\s*(?:€|£|\$|euros?|EUR))"
def sans_prix(t):  # le prix a sa place à part
    t = re.sub(r"(?i)\s*\((?:[^()]*?%s[^()]*)\)" % SOMME, ' ', t); t = re.sub(r"(?i)(?:\b(?:für|pour|for|por|à|ab|from|dès|desde|nur|only|statt|au lieu de|au prix de|instead of|en vez de|en lugar de)\s*)*%s" % SOMME, ' ', t)
    return re.sub(r'\s+([:,.|])', r'\1', re.sub(r'\s+', ' ', t)).strip(' -–|:,/')
MAJ = r"(?:[A-ZÀ-Ý0-9][\w.+&'’/-]*|[a-z]{1,2}[A-Z]\w+)"
def nom(r):  # « 3 Meses GRATIS de Apple TV (Propietarios) » -> « Apple TV »
    if r['nom']: return r['nom']
    t = sans_prix(propre(r['titre'])); t = re.sub(DUREE, ' ', re.sub(A_VIE, ' ', re.sub(GRATUIT, ' ', t)))
    t = re.sub(r"(?i)\b(?:d['’])?(?:abonnements?|abos?|suscripci[oó]n|subscriptions?|individuel|familial|individual|familiar|family|licen[cs]es?|licencias?|lizenz(?:en)?|acc[eè]s|consigue|obt[eé]n|giveaway|evento|anual|navidad|event|christmas|nouveau|s[ée]lection|logiciels?|programas?|20\d\d|app ?store|google play|play store|epic games|ios|ipados|macos|android|windows)\b", ' ', t)
    if r['lang'] == 'de': bouts = [b for b in re.split(r'\s*(?:\||//|:\s|\s[–—-]\s|\(|,|\bfür\b|\bmit\b|\bals\b)\s*', t) if mots(b)]; x = bouts[0] if bouts else ''; x = '' if len(x.split()) > 5 else x
    else: suites = [x for x in re.findall(r"%s(?:\s+%s)*" % (MAJ, MAJ), t) if mots(x)]; x = next((x for x in suites if len(x.split()) > 1), suites[0] if suites else '')
    x = re.sub(r"(?i)^(?:\s|[,:&+]|(?:de|d['’]|of|für|pour|the|la|le|les|el|los|una?|une|eine?)\b)+|(?:\s|[,.:&+-]|\b(?:el|la|le|de|du|et|y|und))+$", '', re.sub(r'\s+', ' ', x)); return x if 3 <= len(x) <= 38 else ''
def sur_pc(t): return bool(re.search(r'\bPC\b|Windows', t)) and not re.search(r'(?i)\biOS\b|iPhone|iPad|App ?Store|macOS', t)
def choix_nom(p):  # le nom que les annonces ont en commun
    noms = [n for r in p if not r['appui'] and (n := nom(r))]; dans = lambda n: sum(mots(n) <= mots(r['titre']) for r in p); return max(noms, key=lambda n: (dans(n), -noms.index(n)), default='')
MOIS = 'janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.'.split()
def date(d): return '%d %s' % (int(d[8:]), MOIS[int(d[5:7]) - 1]) if d else ''
MENSUEL = r"(?i)\b(?:normal\w*|usual\w*|regular\w*|instead of|statt|habitual\w*|au lieu de|sonst|üblich\w*|puis|then|after\w*|danach|anschlie\w+|despu[eé]s|luego|ensuite)\b[^.!?\n]{0,45}?(?:([£€])\s?(\d{1,3}(?:[.,]\d\d)?)|(\d{1,3}(?:[.,]\d\d)?)\s?([£€]))\s*(?:/|per|a|pro|par|al|im)\s*(?:month|monat|mois|mes)\b"
def mensuel(t, mois):  # « normally costing £4.49 per month » pour 12 mois offerts -> 53,88 £, en euros ; deux prix différents : on ne choisit pas
    x = {(m[1] or m[4], float((m[2] or m[3]).replace(',', '.'))) for m in re.finditer(MENSUEL, t)}
    return euros(round([*x][0][1] * mois, 2), {'£': 'GBP', '€': 'EUR'}[[*x][0][0]]) if len(x) == 1 and 0 < mois < 999 else None
FAUT = r"(?i)\b(il faut|n[ée]cessite|obligatoire|conditions? |réservée?s?|uniquement|valable|voraussetzung|nur (?:für|mit|über)|anmelden|ben[öo]tigt|m[uü]sst?|gilt|gültig|requires?|must|need to|only (?:for|with|via)|valid|requiere|necesit\w*|debes|hay que|s[oó]lo (?:para|desde|con|nuevos)|aplica|renouvellera|vor ablauf|annuler)\b"
NOMS_MOIS = {m[:n]: i + 1 for l in ('janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre', 'januar februar marz april mai juni juli august september oktober november dezember', 'january february march april may june july august september october november december', 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre') for i, m in enumerate(l.split()) for n in {len(m), 4 if m[:3] in ('jui', 'jul') else 3}}
def fin_lue(t):  # « buchbar bis 27.12.2026 », « hasta el 3 de enero » : la première date à venir
    out = []
    for m in re.finditer(r"\b(?:bis(?: zum)?|jusqu.au|until|till|hasta(?: el)?|ends(?: on)?)\s+(?:\w{4,9}\s+)?(?:(\d{1,2})[./](\d{1,2})\.?(?:[./]?(20\d\d|\d\d)\b)?|(\d{1,2})(?:er|st|nd|rd|th|\.)?\s+(?:de\s+)?([a-z]{3,10})\.?(?:\s+(?:de\s+|del\s+)?(20\d\d))?|([a-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?)", nu(t)):
        if re.search(r'reis|voyage|sejour|travel|viaj|\bfly|\bvols?\b|depart', nu(t)[max(0, m.start() - 30):m.start()]): continue
        j, mo, an = (m[1], m[2], m[3]) if m[1] else (m[4], NOMS_MOIS.get(m[5]), m[6]) if m[4] else (m[8], NOMS_MOIS.get(m[7]), m[9])
        if not mo or not 1 <= int(mo) <= 12 or not 1 <= int(j) <= 31: continue
        for a in [int(an) % 100 + 2000] if an else [time.gmtime(NOW).tm_year, time.gmtime(NOW).tm_year + 1]:
            f = time.mktime((a, int(mo), int(j), 12, 0, 0, 0, 0, 0))
            if NOW - JOUR / 2 < f < NOW + 150 * JOUR: out.append(f); break
    return min(out, default=None)
def de(n): return "d'" + n if nu(n)[0] in 'aeiouy' else 'de ' + n
NOUVEAU = r"nouveaux? (?:clients?|abonn[ée]s?|utilisateurs?|membres?|comptes?)|neukund|new (?:customers?|users?|subscribers?|members?)|nuevos (?:clientes|usuarios|suscriptores|miembros)"
CARTE, SUITE = r"carte (?:de cr[ée]dit|bancaire|bleue)|moyen de paiement|kreditkarte|payment method|credit card|m[ée]todo de pago|tarjeta de", r"r[ée]sili|renouvel|reconduc|k[üu]ndig|verl[äa]ng|\bcancel|\brenew|renueva|renovaci"
CONDITIONS = [  # (motif lu dans l'annonce d'origine, ce qu'il faut savoir)
    (r"(?:tener|avec|avoir|poss[ée]d\w+|propietarios|propri[ée]taires?|besitzer|owners?|own|besitz\w*|dispositivos)\b.{0,40}fire ?tv|fire ?tv.{0,60}(?:compatible|dispositivos|vinculado)", 'Il faut un appareil Fire TV'), (r"(?:tu|cualquier|avec un|ton|votre|with a|mit) chromebook", 'Il faut un Chromebook'),
    (r"\[prime\]|membres? prime|prime.mitglied", 'Il faut Amazon Prime'), (r"lidl ?\+|lidl plus", "Avec l'appli gratuite Lidl Plus"), (CARTE, 'Carte bancaire à prévoir'), (SUITE, 'Se renouvelle seul : pense à résilier'), (AVANCE, 'Argent à avancer, rendu ensuite'), (r"limite des stocks|solange der vorrat|while stocks|hasta agotar|limit[ée]e? à \d", 'Quantité limitée')]
def codes_dits(code, texte): return [x for x in [code] + re.findall(r'(?:[Cc]ode|[Cc][oó]digo|[Cc]up[oó]n|[Gg]utschein(?:code)?|[Cc]oupon)\W{0,3}(?:promo\W+|de |:\s*)?["«“]?([A-Z0-9]{4,20})\b', texte) if x and re.search('[A-Z]', x)]
AGENCES = r'edreams|opodo|gotogate|mytrip|kiwi|trip\.com|flightnetwork|flight network|travelgenio|budgetair'
GENRES = dict(ia='Intelligence artificielle', abo='Abonnement', appli='Application', voyage='Voyage', erreur='Erreur de prix', tech='High-tech', loisir='Bon plan')

VERS = 'Flight from London to '  # un lieu seul se traduit mal : il est traduit dans cette phrase
def lieux(x):  # « many European cities » -> Europe ; « SAN FRANCISCO, USA » -> San Francisco ; « Madrid & Zurich » -> Madrid, Zurich
    x = re.sub(r'(?i)\s*\(.*?\)|\s*& more|,? and other \w+ (?:cities|airports)', '', x); x = re.sub(r'(?i)\b(?:many |several |various |major |multiple )*(European|Spanish|German|Italian|French|UK|US|Polish|Scandinavian|Nordic) (?:cities|destinations|airports)\b', lambda m: dict(european='Europe', spanish='Spain', german='Germany', italian='Italy', french='France', polish='Poland', scandinavian='Scandinavia', nordic='Scandinavia').get(m[1].lower(), m[1]), x)
    x = re.sub(r'\b(?!USA\b|UK\b|US\b|UAE\b)[A-Z]{2,}\b', lambda y: y[0].title(), x.strip(' ,')); x = re.sub(r'^([^,]+), (?:the )?[A-Z][\w ]+$', r'\1', x) if x.count(',') == 1 else x
    return [y for y in (re.sub(r'(?i)^the ', '', y.strip()) for y in re.split(r',| & | / | and | or ', x)) if y][:4]
def trajet(t):
    t = net(t)
    if m := re.search(VOL_FR, re.sub(r"(?i)\b(aller[ /-]*(?:et |-)?retour|aller[ -]simple|a/?r|(?:en )?directs?|avec escale|pas chers?|orly|roissy|cdg|beauvais|charles[ -]de[ -]gaulle)\b", ' ', t)): return lieux(re.sub(r'\bet\b|\bou\b', ',', m[1])), lieux(m[2]), bool(re.search(r'(?i)\bdirects?\b', t))
    return (m := re.search(VOL, t)) and (lieux(m[1]), lieux(m[2]), bool(re.search('(?i)non[- ]?stop|direct fl', t)))  # « Madrid, Spain to the Seychelles for only €487 » -> ([Madrid], [Seychelles], sans escale ?)
LIEU = r"\b([ÀàEe]n?|[Aa]ux?|[Dd]ans les?) ((?:[Ll]['’]|[Ll][ae]s? )?[A-ZÀ-Ý][\w’'-]+(?: [A-ZÀ-Ý][\w’'-]+)*)"
def ou(t): return next(((m[1].lower(), m[2]) for m in re.finditer(LIEU, net(t)) if nu(m[2]).split()[0] not in NOMS_MOIS and not re.match(r'(?i)all\b|h[ôo]tel|vols?\b|pension|demi|promo|france\b', m[2])), None)  # « Séjour à Malte » -> (à, Malte)
def lieu(r): return ville(r['trajet'][1][0]) if r['trajet'] else ville(x[1]) if (x := ou(r['titre'])) else ''
def titre_sejour(t):  # « Séjour 4J/3N pour 2 pers. à Istanbul (Turquie) - Hôtel 4* ... » -> « Séjour à Istanbul, 4 jours pour 2 »
    if not re.search(r'(?i)s[ée]jour|h[ôo]tel|nuits?\b|location', t) or not (x := ou(t)): return ''
    j, n, q = re.search(r'(?i)\b(\d+) ?j(?:ours?)?\b', t), re.search(r'(?i)\b(\d+) ?n(?:uits?)?\b', t), re.search(r'(?i)\bpour (\d+)\b|\b(\d+) (?:pers|voyageurs|adultes)', t)
    long = '%s jour%s' % (j[1], 's' * (j[1] != '1')) if j else '%s nuit%s' % (n[1], 's' * (n[1] != '1')) if n else ''; suite = ' '.join(filter(None, [long, 'pour ' + (q[1] or q[2]) if q else ''])); return re.sub(r'\bà Les? ', lambda m: 'au ' if len(m[0]) == 5 else 'aux ', 'Séjour %s %s' % x) + (', ' + suite if suite else '')
def compris(t):  # ce que le prix comprend, selon le titre
    e = re.search(r'(\d) ?(?:\*|★|[ée]toiles)', t); return ', '.join(filter(None, ['vol compris' if re.search(r'(?i)\bvols?\b', t) and not re.search(r'(?i)(sans|hors) vols?|transport non', t) else '', 'hôtel %s étoiles' % e[1] if e and re.search(r'(?i)h[ôo]tel', t) and not re.search(r'(?i)camping', t) else '', 'tout compris' if re.search(r'(?i)all[ -]inclusive|tout[ -](compris|inclus)', t) else 'petit-déjeuner compris' if re.search(r'(?i)petit.{0,3}d[ée]j|\bpdj\b', t) else '']))
def dates(t): return re.sub(r'\s+', ' ', m[0]).lower() if (m := re.search(r'(?i)\bdu \d{1,2}(?:er)?(?: [a-zéû]{3,9})? au \d{1,2}(?:er)? [a-zéû]{3,9}(?: 20\d\d)?', net(t))) else ''
def titre_vol(t, T):  # -> « Vol Madrid – Seychelles »
    if not (v := trajet(t)): return ''
    ici = (lambda x: x) if re.search(r'(?i)^\W*(\[[^\]]*\]\s*)?vols?\b', net(t)) else lambda x: {'UK': 'Royaume-Uni', 'US': 'États-Unis', 'USA': 'États-Unis', 'Colombia': 'Colombie', 'Saint Lucia': 'Sainte-Lucie'}.get(x) or (re.sub(r"^Vol de Londres (?:(?:à|vers|en|pour|dans)(?: la | le | les | l['’]| )|aux? )", '', y) if (y := T('en', VERS + x)).startswith('Vol de Londres ') else x)
    return 'Vol %s%s – %s' % ('direct ' if v[2] else '', ' ou '.join(filter(None, [', '.join(map(ici, v[0][:-1])), ici(v[0][-1])])), ', '.join(map(ici, v[1])))
EN = 'january february march april may june july august september october november december'.split(); FR = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
def periode(t):  # « Wide availability in March – September 2027 » -> « mars – septembre 2027 »
    for l in t.split('\n'):
        if len(l) < 90 and (m := re.search(r'(?i)\b(?:%s)\b(?:(?:\s*(?:[-–/,&]|to|and|until|20\d\d))+\s*(?:%s)\b)*\s+20\d\d' % ('|'.join(EN), '|'.join(EN)), l)):
            x = re.sub(r'(?i)\b(%s)\b' % '|'.join(EN), lambda y: FR[EN.index(y[1].lower())], m[0]); return re.sub(r'\s*\bto\b\s*|\s*[-–]\s*', ' – ', re.sub(r'\s*(?:/|&|\band\b)\s*', ', ', x))
    return ''
def compagnie(p, textes):  # la compagnie que les annonces citent le plus
    n = Counter(x for t in [r['titre'] for r in p] * 3 + textes for x in re.findall(COMPAGNIES, t)); return n.most_common(1)[0][0] if n else ''
def depart(p):  # les pays de départ d'un vol
    return list(dict.fromkeys(PAYS[w] for r in p if (m := re.search(VOL, net(r['titre']))) for w in re.findall(r'\w+', m[1] + ' ' + ' '.join(lieux(m[1]))) if w in PAYS))[:3]
def morceaux(t): return [b.strip(' ,:.') for b in re.split(r'\s*\|\s*|\s+[–—-]\s+', t) if len(b) > 2] or [t]  # le titre entier est traduit, puis découpé : un mot seul se traduit mal
def mal_notee(app): return bool(app.get('note')) and app['note'] < 3.5 and app.get('notes', 0) >= 20  # les notes de l'App Store l'emportent sur les votes des membres
def rediger(c, vues, fr):
    chef, k, p, app, n = c['chef'], c['genre'], c['paquet'], c['app'], len(c['pays']); chef = dict(chef, vendeur='') if re.search(r'(?i)google play|app ?store|itunes|^android$', chef['vendeur']) and chez(chef) not in ('', 'apple.com', 'google.com') else dict(chef, vendeur='App Store') if re.search('(?i)itunes', chef['vendeur']) else chef; releve = chef['site'] == 'PartirOù'; plusieurs = bool(re.search(r'(?i)^\W*(s[ée]lection|lot|pack|\d+ (logiciels|applis?|applications))\b', chef['titre'])) and chef['lang'] == 'fr'; editeur = chef['vendeur'] if nu(chef['vendeur']) == nu(c['nom']) else c['nom']; c['nom'] = '' if plusieurs else c['nom']; ns = len(maisons(p)); vol = compagnie(p, [vues.get(r['page'], {}).get('texte', '')[:1500] for r in p]) if k in ('voyage', 'erreur') else ''; c['pays'] = c['pays'] or depart(p); T = lambda l, t: t if l == 'fr' else fr.get((l, t), ''); v = [vues[r['page']] for r in p if r['page'] in vues]; offert, nomm = c['prix'] == 0, c['nom']; brut = '\n'.join([r['titre'] for r in p] + [x['texte'] for x in v])
    duree_ = 'à vie' if c['mois'] == 999 else '%d an%s' % (c['mois'] // 12, 's' if c['mois'] > 12 else '') if c['mois'] and c['mois'] % 12 == 0 else '%d mois' % c['mois'] if c['mois'] > 1 else ''
    entier = sans_prix(propre(chef['titre'])); entier = re.sub(r'(?<=[a-zà-ÿ]) / (?=[A-ZÀ-Ý])', ', ', entier) if chef['lang'] == 'fr' else entier; tv = titre_vol(chef['titre'], T); ts = titre_sejour(chef['titre']) if k == 'voyage' and chef['lang'] == 'fr' and not tv else ''; bouts = [tv or ts] if tv or ts else morceaux(T(chef['lang'], entier) or T(chef['lang'], morceaux(entier)[0]) or entier); court = bouts[0]
    while len(bouts) > 1 and len(court + ', ' + bouts[1]) <= 46: court += ', ' + bouts.pop(1)
    titre = '%s, %s' % (nomm, 'offert à vie' if c['mois'] == 999 else duree_ + (' offerts' if duree_ != '1 an' else ' offert') if duree_ else 'offert') if offert and nomm else 'Logiciels %s offerts' % editeur if offert and plusieurs and editeur and k == 'appli' and re.search('(?i)logiciels', chef['titre']) else coupe(court, 64); titre = titre[0].upper() + titre[1:]
    sur = next(filter(None, ([x for x, m in (('iPhone', r'\biOS\b|iPhone|iPadOS|App ?Store'), ('Android', r'Android|Google Play|Play ?Store'), ('Mac', r'macOS|\bMac\b'), ('Windows', r'Windows|\bPC\b')) if re.search(m, t)] for t in (' '.join(r['titre'] for r in p), brut))), [])
    sous = ('Logiciel' if k == 'appli' and sur and not {'iPhone', 'Android'} & set(sur) else GENRES[k]) + (' · avec ' + vol if vol else '') + (' ' + ', '.join(sur[:2]) if k == 'appli' and sur else '') + (' · ' + chef['vendeur'] if chef['vendeur'] and not re.search(r'(?i)store|google play', chef['vendeur']) and nu(chef['vendeur']) not in nu(titre) else '') + (' · ' + coupe(bouts[1], 60) if len(bouts) > 1 and not (offert and nomm) else ' · ' + x if ts and (x := compris(chef['titre'])) else ' · ' + dates(chef['titre']) if releve else '')
    maj = lambda x: x[0].upper() + x[1:]; phr = [maj(x) for x in (T(chef['lang'], y) for y in c['phrases']) if x and nu(x)[:30] != nu(titre)[:30]]; savoir = [coupe(maj(x), 200) for x in (T(chef['lang'], y) for y in c['savoir']) if x and maj(x) not in phr[:2]][:2]; resume = coupe(' '.join(phr[:2]), 230) or (('%s %s sans rien payer.' % (duree_, de(nomm)) if duree_ and c['mois'] < 999 else '%s gratuit pour le moment.' % nomm) if offert and nomm else coupe(court, 200))
    if tv:  # un blog de voyages enjolive : on ne garde que les faits
        quand = dates(chef['titre']) if chef['lang'] == 'fr' else next(filter(None, (periode(x['texte']) for x in v)), ''); moyenne = ' En %s, le prix moyen est de %d €, selon PartirOù.' % (chef['desc'], c['normal']) if releve else ''; resume = '%s à partir de %s €%s.%s' % ('Aller simple' if re.search(r'(?i)one[- ]way', chef['titre']) else 'Billet aller-retour' if re.search(r'(?i)round[- ]?trip|\breturn\b|both ways|aller[ /-]*(et )?retour|\bA/R\b', brut) else 'Billet', ('%.2f' % c['prix']).rstrip('0').rstrip('.').replace('.', ','), ', avec ' + vol if vol else '', ' Dates : %s.' % quand if quand else '') + moyenne; savoir = []
    fins = [f for f in [r['fin'] for r in p] + [x['fin'] for x in v] if f and f > NOW - JOUR] or [f for x in v if (f := fin_lue(x['texte']))]; fin = jour(min(fins)) if fins else ''; connu = bool({re.sub(r'[^a-z]', '', nu(r['vendeur'])) for r in p} & set(VENDEURS)) or any(re.search(r'(^|\.)(%s)\.' % '|'.join(VENDEURS), r['hote']) for r in p) or bool(vol)
    actives = [x for x in v if x['ouverte'] and not x['fini'] and not x['douteux']]; ok = dict(active=bool(actives), pays=n > 1 or ns > 1, votes=c['chaud'] >= 1 and not mal_notee(app), vendeur=connu, prix=bool(c['normal']), lien=c['lien_ok'])
    score = min(95, sum(dict(active=25, pays=20, votes=20, vendeur=15, prix=10, lien=10)[x] for x, y in ok.items() if y)); sure = ok['active'] and score >= 60 and (ok['pays'] or ok['votes'] and connu); risque = 3 if k == 'erreur' and not sure or not sure and not connu and not releve else 1 if sure and connu and k != 'erreur' else 2
    vie = c['mois'] == 999; dit = {t: lu(m, brut) for m, t in CONDITIONS}; titres = ' '.join(r['titre'] for r in p); cond = [t for t, x in dit.items() if x == 'oui' and not (t.startswith('Argent') and offert) and not (t.startswith('Se renouvelle') and (vie or k not in ('abo', 'ia'))) and not (t.startswith('Il faut un') and k == 'tech')]
    if re.search('(?i)' + NOUVEAU, brut): cond.insert(0, 'Réservé aux nouveaux clients' if re.search('(?i)' + NOUVEAU, titres) else 'Peut-être réservé aux nouveaux clients')
    if re.search(ETUDIANT, titres): cond.insert(0, 'Réservé aux étudiants')
    codes = [x for x, _ in Counter(x for r in [chef] + [r for r in p if r is not c['chef']] for x in dict.fromkeys(codes_dits(r['code'], r['titre'] + '\n' + r['desc']) + codes_dits('', vues.get(r['page'], {}).get('texte', '')))).most_common()] if k not in ('voyage', 'erreur') or chef['votes'] else codes_dits(chef['code'], titres)
    if re.search(AGENCES, nu(chef['vendeur'] + ' ' + chef['hote'])): cond.insert(0, 'Agence en ligne : compare avec le prix de la compagnie')
    if codes: cond.insert(0, 'Code : ' + codes[0])
    if releve: cond.insert(0, 'Le prix peut changer vite')
    if chef['site'] == 'Giveaway of the Day': cond.insert(0, 'À installer le jour même')
    avis = [dict(texte=coupe(maj(T(a['lang'], a['texte'])), 170), qui=a['qui'], date=a['date'], vo=coupe(a['texte'], 200) if a['lang'] != 'fr' else '') for a in c['avis'] if T(a['lang'], a['texte'])]; tete = max(p, key=lambda r: r['votes']); note = app.get('note'); virgule = lambda x: str(x).replace('.', ',')
    plus = [x for x in ['Vue dans %d pays' % n if n > 1 and not vol else 'Même tarif sur %d sites' % ns if vol and ns > 1 else 'Vue sur %d sites' % ns if ns > 1 else '', '%d %% de moins que le prix moyen' % round(100 - 100 * c['prix'] / c['normal']) if releve else '', "%s/5 sur l'App Store" % virgule(note) if note and note >= 4 else '', 'Très bien notée sur ' + tete['site'] if ok['votes'] else '', 'Sans carte bancaire' if dit['Carte bancaire à prévoir'] == 'non' else '', ("Passe par l'App Store" if re.search(r'(?i)app ?store', chef['vendeur']) else 'Passe par ' + chef['vendeur'] if re.search('(?i)store|play', chef['vendeur']) else 'Compagnie connue' if vol else 'Vendeur connu') if connu else '', 'Rien à payer' if offert else '', 'Fin connue : ' + date(fin) if fin else ''] if x][:3]
    moins = [x for x in ['Le vendeur peut annuler la commande' if k == 'erreur' else '', 'Peut-être finie, selon des membres' if not actives else '', "%s/5 sur l'App Store" % virgule(note) if note and note < 3.5 else '', 'Vue seulement : ' + c['pays'][0] if n == 1 and ns == 1 and chef['lang'] != 'fr' and not vol else '', ('Compagnie non précisée' if tv else 'Vendeur peu connu') if not connu else '', 'Prix normal non indiqué' if not c['normal'] else '', 'Fin non annoncée' if not fin else ''] if x]
    moins = (moins or [x for x in cond if not x.startswith('Code')][-1:] or ['Aucun point négatif trouvé'])[:3]
    avis = [a for a in avis if not a['vo']][:2] + [a for a in avis if a['vo']][:2]
    return dict(id=min(r['id'] for r in p), ids=sorted(r['id'] for r in p), genre=k, titre=titre, court=bref(titre, 30 if c['normal'] else 36), sous=sous, resume=resume, prix=c['prix'], normal=c['normal'], environ=c['converti'] and bool(c['normal'] or c['prix']), pays=c['pays'] or ['Monde'],
        lien=c['lien'], direct=chef['direct'], page=chef['page'], pages=[r['page'] for r in p][:4], vendeur=vol if vol else chef['vendeur'] or '.'.join(chef['hote'].split('.')[-2:]), trouve=c.get('trouve') or jour(NOW), vu=jour(NOW), fin=fin, fini=False, avis=avis[:3], app=app or None,
        votes=[dict(site=r['site'], points=r['votes'], unite='votes' if r['site'] in ('OzBargain', 'Cheapies', 'Slickdeals') else 'degres', avis=r['avis'], lien=r['page']) for r in sorted(p, key=lambda r: -r['avis'])[:3] if r['votes'] or r['avis']], plus=plus, moins=moins, score=score, controles=ok, statut='confirmee' if sure else 'non_verifiee', risque=risque, conditions=cond[:4], savoir=savoir, traduit=chef['lang'] != 'fr', force=round(c['force']))

BOURSE = 'https://www.boursorama.com/bourse/actions/palmares/france/%s?france_filter%%5Bmarket%%5D=TOUS'
def bourse():  # l'action de Paris à 1 € ou moins qui bouge le plus : un fait, pas un conseil. Le site ferme son classement aux robots : on lit sa liste complète
    out = []; n = max(map(int, re.findall(r'palmares/france/page-(\d+)', get(BOURSE % '')[1])), default=1)
    for p in ['', *('page-%d' % i for i in range(2, min(n, 40) + 1))]:
        for x in re.findall(r'(?s)<tr\b.*?</tr>', get(BOURSE % p)[1]):
            m, c, d = re.search(r'href="(/cours/[^"]+)"[^>]*>(.*?)<', x), re.search(r'data-ist-last[^>]*>\s*([\d\s,]+)', x), re.search(r'([+-]\d+[,.]\d+)\s*%', net(x))
            if m and c and d and .01 < (cours := float(re.sub(r'\s', '', c[1]).replace(',', '.'))) <= 1: out.append(dict(nom=net(m[2]), cours=cours, variation=float(d[1].replace(',', '.')), lien='https://www.boursorama.com' + m[1], le=jour(NOW)))
    return max(out, key=lambda x: abs(x['variation']), default=None)

# ---------- l'heure des recherches : quatre par jour, dues à partir de 6 h, 12 h, 17 h et 21 h de Paris
def creneau(t):  # la nuit compte avec la veille
    d = datetime.fromtimestamp(t, ZoneInfo('Europe/Paris')); n = sum(d.hour >= h for h in (6, 12, 17, 21))
    return d.date() - timedelta(days=not n), n or 4
def due(ancien, t):  # GitHub part souvent en retard : le premier départ qui passe fait la recherche due, les suivants ne font rien
    return not ancien.get('at') or creneau(datetime.fromisoformat(ancien['at'].replace('Z', '+00:00')).timestamp()) < creneau(t)

# ---------- la pépite et les pannes
def instant(t): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))
def annoncer(bonnes, frais, ancien):  # une nouvelle offre exceptionnelle passe en premier pendant un jour ; une offre déjà montrée depuis 30 jours n'est jamais nouvelle
    connues = {i: d for i, d in (ancien.get('connues') or {}).items() if d > jour(NOW - 30 * JOUR)}; connues.update({i: jour(NOW) for o in ancien.get('offres', []) for i in o['ids']})
    neuves = [o for o in bonnes if ancien.get('offres') and not set(o['ids']) & set(connues) and set(o['ids']) & frais and (o['genre'] == 'erreur' or o['statut'] == 'confirmee' and ((o['normal'] or 0) - (o['prix'] or 0) >= max(50, (o['prix'] or 0)) or o['score'] >= 90))]
    neuve = min(neuves, key=lambda o: o['genre'] != 'erreur', default=None)  # une erreur de prix ne dure pas : elle passe d'abord
    encore = next((o for o in bonnes if ancien.get('pepite') in o['ids']), None) if (ancien.get('pepite_le') or '') > instant(NOW - JOUR) else None
    return dict(pepite=(neuve or encore or {}).get('id'), pepite_le=instant(NOW) if neuve else ancien['pepite_le'] if encore else None, connues=connues)
def en_panne(ancien): return ancien.get('at', '') < instant(NOW - 2 * JOUR)  # un passage manqué n'est pas une panne

def main():
    fichier = OPT.get('--sortie', ICI + 'offres.json'); ancien = json.load(open(fichier, encoding='utf8')) if os.path.exists(fichier) else {}; avant = ancien.get('offres', [])
    for m in re.findall(r"currency='(\w+)' rate='([\d.]+)'", get('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml')[1]): TAUX[m[0]] = float(m[1])
    urls = adresses(int(OPT.get('--profond', 1)))
    lues = chaque([*urls, BOURSE % ''], lambda u: bourse() if 'boursorama' in u else lire(u)); action = lues.pop(BOURSE % '', None); rows, vifs = {}, sorted({r['site'] for x in lues.values() for r in x})
    for x in lues.values():
        for r in x:
            if r['id'] in rows: rows[r['id']]['rubriques'] += r['rubriques']
            elif (not r['le'] or NOW - r['le'] < 30 * JOUR) and (not r['fin'] or r['fin'] > NOW): rows[r['id']] = r
    for u in urls:
        if PAGES.get(u, ['000'])[0] not in ('200', '410'): print('REFUS', PAGES.get(u, ['000'])[0], u)
    print('%d offres lues sur %d sites : %s' % (len(rows), len(vifs), ', '.join(vifs)))
    if len(vifs) < 6: sys.exit('Trop peu de sites lisibles : rien n\'est changé')
    seuil = {s: max(20, statistics.quantiles([r['votes'] for r in rows.values() if r['site'] == s] + [0, 0], n=4)[2]) for s in {r['site'] for r in rows.values()}}
    cands = sorted(filter(None, (evaluer(p, seuil) for p in regrouper([r for r in rows.values() if not NON.search(r['titre'])]))), key=lambda c: -c['force']); connus = {i: o for o in avant for i in o['ids']}
    for c in cands: c['trouve'] = next((connus[r['id']]['trouve'] for r in c['paquet'] if r['id'] in connus), None)
    par = Counter()
    for c in cands: c['rang'] = par[c['sorte']]; par[c['sorte']] += 1
    pris = sorted((c for c in cands if c['rang'] < 7), key=lambda c: (c['rang'] > 2 or c['genre'] == 'loisir', -c['force']))[:36]; lus = [*pris]  # pages à rouvrir : trois par domaine, puis les plus fortes
    ici = {r['id'] for c in cands for r in c['paquet']}; loin = [o for o in avant if not o['fini'] and not ici & set(o['ids'])]  # affichées hier, absentes des rubriques : on rouvre leur page
    vues = chaque([r['page'] for c in pris for r in c['paquet'][:3]] + [u for o in loin for u in o['pages'][:2]], page)
    pris = [c for c in pris if not (c['genre'] == 'erreur' and not c['chef']['le'] and NOW - (vues.get(c['chef']['page'], {}).get('le') or NOW) > 3 * JOUR) and any(vues.get(r['page'], {}).get('ouverte') and not vues[r['page']]['fini'] and (not vues[r['page']]['douteux'] or r['id'] in connus) for r in c['paquet'])]  # jamais montrée et déjà signalée finie par des membres : écartée
    print('Écartées après lecture : ' + ' ; '.join(coupe(c['chef']['titre'], 60) for c in lus if c not in pris))
    for c in pris: c['nom'] = choix_nom(c['paquet']); c['ozb'] = []
    # la même offre sur OzBargain : une confirmation de plus, et de vrais commentaires
    adresse = lambda c: 'https://www.ozbargain.com.au/product/%s/feed' % re.sub(r'[^a-z0-9]+', '-', nu(c['nom'])).strip('-'); cherche = lambda c: 'https://itunes.apple.com/search?term=%s&country=fr&entity=software&limit=5' % re.sub(r'[^a-z0-9]+', '+', nu(c['nom']))
    num = [c for c in pris if c['nom'] and c['genre'] in ('ia', 'abo', 'appli')]; vieux = {i: o['app'] for o in avant for i in o['ids'] if (o.get('app') or {}).get('le', '') > jour(NOW - 30 * JOUR)}
    oz = chaque([adresse(c) for c in num] + [cherche(c) for c in num], lambda u: appstore(u) if 'itunes' in u else list(flux(u))); apps = oz
    for c in num:
        bons = [r for r in oz.get(adresse(c), []) if mots(c['nom']) <= mots(r['titre']) and gratuit(r) and r['le'] and NOW - r['le'] < 90 * JOUR and not re.search(NON, r['titre']) and (duree(r['titre']) or c['mois']) == c['mois']]
        c['ozb'] = sorted(bons, key=lambda r: -r['avis'])[:1]; c['paquet'] += [r for r in c['ozb'] if NOW - r['le'] < 30 * JOUR and r['id'] not in {x['id'] for x in c['paquet']}]
        c['pays'] = pays_de(c['paquet'])
    vues.update(chaque([r['page'] for c in pris for r in c['ozb']], page))
    for c in pris:
        c['app'] = (apps.get(cherche(c)) or next((vieux[r['id']] for r in c['paquet'] if r['id'] in vieux), None) if c in num else None) or {}  # App Store muet : la fiche gardée
        v = [(r, vues[r['page']]) for r in c['paquet'] if r['page'] in vues]; liens = [l for r, x in v for l in ([r['direct']] if r['site'] in ('OzBargain', 'Cheapies') and r['direct'].startswith('https:') else []) + x['liens']]; hotes = {'.'.join(r['hote'].split('.')[-2:]) for r in c['paquet'] if r['hote']}
        c['officiels'] = [l for l in liens if any(l.split('/')[2].endswith(h) for h in hotes) and not (c['chef']['lang'] == 'fr' and re.search(AILLEURS, l))][:1]; c['phrases'] = [x for x in phrases(vues.get(c['chef']['page'], {}).get('texte') or c['chef']['desc']) if nu(x)[:40] != nu(propre(c['chef']['titre']))[:40]]
        if c['genre'] == 'voyage': c['phrases'].sort(key=lambda x: not re.search(r'(?i)\d|nuits?\b|h[ôo]tel|\bvols?\b|inclus|compris', x))  # les faits d'abord
        if c['normal'] is None and c['prix'] == 0 and c['genre'] in ('ia', 'abo'): c['normal'] = mensuel(vues.get(c['chef']['page'], {}).get('texte') or '', c['mois'] or 0)
        c['savoir'] = [x for x in c['phrases'] if re.search(FAUT, x) and 45 <= len(x) <= 260][:4]; c['phrases'] = c['phrases'][:5]
        c['avis'] = [a for a in c['app'].get('avis', []) if a['date'] > jour(NOW - 540 * JOUR)] + [a for r, x in v for a in x['avis'][:5]]
    ouverts = chaque([l for c in pris for l in c['officiels']], lambda u: get(u)[0] == '200' and not re.search(r'(?i)captcha|access denied|are you a robot|just a moment', get(u)[1][:3000]))
    for c in pris:
        avec_code = c['chef']['direct'] and codes_dits(c['chef']['code'], '\n'.join([r['titre'] for r in c['paquet']] + [vues[r['page']]['texte'] for r in c['paquet'] if r['page'] in vues]))  # un code se saisit sur la page du vendeur, pas sur celle de l'App Store
        bon = next((l for l in c['officiels'] if ouverts.get(l)), '') or (c['app'].get('lien', '') if c['genre'] == 'appli' and not avec_code and not sur_pc(' '.join(r['titre'] for r in c['paquet'])) else ''); c['lien'] = bon or c['chef']['page']; c['lien_ok'] = bool(bon) or vues.get(c['chef']['page'], {}).get('ouverte', False)
    fr = traduire({(c['chef']['lang'], x) for c in pris for x in [sans_prix(propre(c['chef']['titre'])), morceaux(sans_prix(propre(c['chef']['titre'])))[0], *c['phrases'], *c['savoir']]} | {(a['lang'], a['texte']) for c in pris for a in c['avis']} | {('en', VERS + x) for c in pris if (t := trajet(c['chef']['titre'])) for x in t[0] + t[1]})
    offres = []
    for c in pris:
        try: offres.append(dict(rediger(c, vues, fr), sorte=c['sorte'], lieu=c['lieu']))
        except Exception as e: print('ERREUR', c['chef']['titre'][:60], repr(e)[:160])
    for o in loin:  # une offre d'hier reste, ou devient « finie »
        v = [vues[u] for u in o['pages'] if u in vues and vues[u]['ouverte'] or vues.get(u, {}).get('fini')]
        if '#' in o['page'] and (not v or v[0]['fini']): continue  # un vol retiré de la liste du site : son prix n'est plus connu
        if v and all(x['fini'] for x in v) or o['fin'] and o['fin'] < jour(NOW): o.update(fini=True, statut='finie', fin=o['fin'] if o['fin'] and o['fin'] < jour(NOW) else jour(NOW))
        elif v: o['vu'] = jour(NOW)
        if NOW - time.mktime(time.strptime(o['vu'], '%Y-%m-%d')) < 4 * JOUR and NOW - time.mktime(time.strptime(o['trouve'], '%Y-%m-%d')) < 30 * JOUR: offres.append(o)
    finies = [o for o in avant if o['fini'] and NOW - time.mktime(time.strptime(o['fin'], '%Y-%m-%d')) < 3 * JOUR] + [o for o in offres if o['fini']]; finies = list({o['id']: o for o in finies}.values()); bonnes, par = [], Counter()
    rang = sorted((o for o in offres if not o['fini']), key=lambda o: (o['statut'] != 'confirmee', -o['force']))
    france = [o for o in rang if o.get('sorte') == 'depart'][:1]  # le meilleur vol au départ de France a toujours sa place
    for o in list({o['genre']: o for o in rang[::-1] if o['genre'] != 'loisir'}.values()) + france + rang:  # la meilleure de chaque domaine, puis les plus fortes
        sorte, ou_, tete = o.get('sorte', o['genre']), o.get('lieu'), nu(o['titre'].split(',')[0])
        if o not in bonnes and not (o['prix'] == 0 and par['nom ' + tete]) and par[o['genre']] < (6 if o['genre'] == 'voyage' else 4) and par['sorte ' + sorte] < dict(vol=2, depart=1, sejour=1, trajet=2).get(sorte, 4) and not (ou_ and par['lieu ' + ou_]) and len(bonnes) < 16: bonnes.append(o); par.update([o['genre'], 'sorte ' + sorte, 'lieu ' + (ou_ or '-'), 'nom ' + tete])
    bonnes.sort(key=rang.index)
    frais = {r['id'] for c in pris for r in c['paquet'] if (r['le'] or NOW) > NOW - 4 * JOUR}
    lus = Counter(r['site'] for r in rows.values()); out = dict(at=instant(NOW), sites=vifs, prevus=len(pays_des_sites()), sources=[dict(nom=n, pays=x, lues=lus[n]) for n, x in pays_des_sites().items()], lues=len(rows), **annoncer(bonnes, frais, ancien), offres=bonnes + finies[:3], bourse=action or ancien.get('bourse'))
    if not bonnes: sys.exit('Aucune offre assez forte : rien n\'est changé')
    json.dump(out, open(fichier, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    for o in out['offres']: print(o['score'], o['statut'], o['genre'], '|', o['titre'], '|', o['prix'], '/', o['normal'], '|', ', '.join(o['pays']), '| fin', o['fin'])
    print('En réserve : ' + ' ; '.join('%s (%d)' % (o['titre'], o['score']) for o in rang if o not in bonnes))
    print('Pépite annoncée le %s : %s' % (out['pepite_le'], next(o['titre'] for o in bonnes if o['id'] == out['pepite'])) if out['pepite'] else 'Rien de nouveau')
if __name__ == '__main__' and '--depart' in OPT:  # demandé à la main ou par un changement du programme : toujours due
    print('due=' + ('non' if OPT['--depart'] == 'schedule' and not due(json.load(open(OPT.get('--sortie', ICI + 'offres.json'), encoding='utf8')), NOW) else 'oui'))
elif __name__ == '__main__':
    try: main()
    except (Exception, SystemExit) as e:  # GitHub ne signale un échec que si les offres datent de plus de deux jours
        if not isinstance(e, SystemExit): traceback.print_exc()
        try: grave = en_panne(json.load(open(OPT.get('--sortie', ICI + 'offres.json'), encoding='utf8')))
        except (OSError, ValueError): grave = True
        print('::%s::%s' % ('error' if grave else 'warning', e or 'Passage manqué')); sys.exit(int(grave))
    finally:
        if CACHE: json.dump(PAGES, open(CACHE, 'w', encoding='utf8'))
