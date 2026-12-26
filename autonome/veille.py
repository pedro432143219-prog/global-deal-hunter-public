#!/usr/bin/env python3
"""Global Deal Hunter, version autonome : aucune IA, aucun compte, aucune clé.
Lit les communautés de bons plans de 6 pays, recoupe, vérifie, traduit et réécrit offres.json.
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

# ---------- lire les pages : une à la fois par site, avec une pause
def get(u, essais=1):
    for n in range(essais if u not in PAGES else 0):
        if n: time.sleep(3)
        r = sp.run(['curl', '-sSL', '--compressed', '-m', '20', '--proto', '=https', '--proto-redir', '=https', '-A', 'Mozilla/5.0 (compatible; DealReader/1.0)', '-w', '\n%{http_code}', u], capture_output=True)
        t, _, code = r.stdout.decode('utf8', 'replace').rpartition('\n'); PAGES[u] = [code, t]
        if code == '200': break
    return PAGES[u]
def chaque(urls, job):
    sites = {}
    for u in dict.fromkeys(urls): sites.setdefault(u.split('/')[2], []).append(u)
    def work(us):
        out = []
        for i, u in enumerate(us):
            if i and u not in PAGES: time.sleep(1.2)
            try: out.append((u, job(u)))
            except Exception as e: print('ERREUR', u, repr(e)[:120])
        return out
    with ThreadPoolExecutor(12) as p: return dict(x for part in p.map(work, sites.values()) for x in part)
def net(x):  # le texte visible, une phrase par ligne
    x = re.sub(r'(?s)<(script|style|svg)\b.*?</\1>|<!--.*?-->|\[shortcode[^\]]*\]+', ' ', x or '')
    x = re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)<br\s*/?>|</(p|li|div|h\d|ul|td)>', '\n', x)); x = html.unescape(html.unescape(x))
    x = ''.join(c for c in x if c in '°\n' or unicodedata.category(c)[0] != 'C' and unicodedata.category(c) not in ('So', 'Sk', 'Mn'))
    return re.sub(r'\s*\n\s*', '\n', re.sub(r'[^\S\n]+', ' ', x)).strip()
def jour(t): return time.strftime('%Y-%m-%d', time.gmtime(t)) if t else ''
def nu(x): return ''.join(c for c in unicodedata.normalize('NFKD', x.lower()) if not unicodedata.combining(c))

# ---------- les sources : nom, pays, langue, monnaie, adresse des offres, adresse et noms des rubriques
SITES = {'www.dealabs.com': ('Dealabs', 'France', 'fr', 'EUR', 'bons-plans', 'groupe', 'erreur-de-prix gratuit voyages high-tech streaming services-divers vols hotels'),
    'www.mydealz.de': ('Mydealz', 'Allemagne', 'de', 'EUR', 'deals', 'gruppe', 'preisfehler freebies reisen elektronik apps'),
    'www.hotukdeals.com': ('HotUKDeals', 'Royaume-Uni', 'en', 'GBP', 'deals', 'tag', 'misprice price-glitch freebies software flights'),
    'www.chollometro.com': ('Chollometro', 'Espagne', 'es', 'EUR', 'ofertas', 'categorias', 'gratis pruebas-gratuitas-de-suscripciones vuelos electronica software'),
    'www.promodescuentos.com': ('Promodescuentos', 'Mexique', 'es', 'MXN', 'ofertas', 'grupo', 'gratis pruebas-gratuitas-de-suscripciones apps-y-software')}
OZB = ['https://www.ozbargain.com.au/%s/feed' % x for x in ('freebies', 'deals')]
BLOGS = {'https://www.fly4free.com/feed/': 'Fly4free', 'https://travel-dealz.com/feed/': 'Travel-Dealz', 'https://travelfree.info/feed/': 'TravelFree', 'https://techno360.in/feed/': 'Techno360',
    **{'https://www.secretflying.com/%s/' % x: 'Secret Flying' for x in ('error-fares', 'euro-deals')}}
TAUX = dict(EUR=1, USD=1.16, GBP=.87, AUD=1.77, MXN=21.0)  # secours, si la Banque centrale européenne ne répond pas
def euros(x, cur): return None if x is None else round(x / TAUX[cur], 2)

BUG = r'(?i)error.?fare|preisfehler|erreurs? de prix|erreur tarif|mispric|glitch|price error|error de precio'
GRATUIT = r"(?i)\b(gratuit\w*|offerte?s?|gratis|kostenlos\w*|free|geschenkt|regalo)\b"
PAS_GRATUIT = r"(?i)livraison|shipping|delivery|versand|env[ií]o|achet[ée]|achat|purchase|beim kauf|on orders|compra|spend|dès \d|free of|sugar.free|réinitialisation"
IA = r'\b(Gemini|ChatGPT|GPT|Claude|Perplexity|Copilot|Midjourney|OpenAI|Mistral|LLM|Suno|ElevenLabs|Google AI \w+)\b|\b(AI|IA|KI)\b(?=.*(?i:abo|mois|mes|month|pro|plus|app|tool|outil))'
DUREE = r'(?i)\b(\d+)\s*[- ]?(mois|monate?|months?|mes(?:es)?|ans?|jahre?|years?|años?)\b'
A_VIE = r'(?i)\b(lifetime|life.time|lebenslang\w*|(?:de por|para toda la) vida|[àa] vie)\b'
# écarté : interdit en France, réservé à certains, lot de plusieurs offres, objet de jeu, marché gris, argent, tirage au sort
NON = re.compile(r"""(?ix) blitzer|\bradar|avertisseur | abonn[ée]s\s|\[abonn|\[clients?\s|bestandskund|suscriptores|existing\s(customers|members|subscribers)|personal(isiert|izad)|cancelar\ssus|ticketinhaber|bildungsreise|bundestag
  | recopilaci|sammel(deal|thread)|megathread|calendario\sde\sadviento|adventskalender | \b(emote|skins?|v-bucks|clash|robux|monedas|wallpaper|ringtones?|th[eè]me\swaze|brawl)\b
  | lifetime\saccount|bitcodes|\bg2a\b|kinguin|eneba|gamivo|cd.?keys?\b|cuenta\scompartida|compte\spartag | wett|casino|paris?\ssportif|apuesta|\bbet\b|crypto|bitcoin|trading|binance
  | devolviendo|umfrage|sondage|\bsurvey|parrainage|referral|\bkwk\b|cashback|shopback | kreditkarte|girokonto|\bbank\b|\bbanca\b|compte\sbancaire|cuenta\s(corriente|n[oó]mina)|tarjeta\sde\scr|assurance|versicherung|seguro\sde
  | \d+[\s-]*bis[\s-]*\d+[\s-]*j[äa]hr|\d+\sans\s(et|ou)\s|infantil|habitants|\bjugend|senior | [ée]chantillon|\bproben?\b|\bsamples?\b|muestra | gewinnspiel|concours|sorteo|competition|raffle|sweepstake
  | burger|pizza|coffee|kaffee|caf[ée]\b|bier\b|cerveza|drive.thru|in.store|\bvertrag|sim.only|allnet|\btarif\b | \bVST\b|plug-?in | \bcursos?\b|\bkurse?\b|\bcourses\b""")
ETUDIANT = r'(?i)[ée]tudiant|student|studierende|estudiante'
AVANCE = r'(?i)carte de fid[ée]lit[ée]|cagnott|rembours|\bODR\b|bon d.achat|r[ée]cup[ée]r'
APPAREIL = r'(?i)chromebook|propietarios|possesseurs|propriétaires|besitzer|\bowners\b'

VENDEURS = """apple google microsoft amazon samsung sony openai perplexity anthropic adobe canva notion spotify deezer youtube netflix disney hbomax max paramountplus crunchyroll audible kobo duolingo babbel headspace calm strava nordvpn protonvpn proton
  surfshark expressvpn dropbox github jetbrains figma grammarly evernote 1password bitwarden epicgames gog steampowered ubisoft ea xbox playstation nintendo uber lidl aldi carrefour auchan leclerc fnac darty boulanger cdiscount ldlc mediamarkt saturn currys argos
  decathlon ikea hp dell lenovo asus acer lg philips bose logitech garmin fitbit xiaomi oneplus booking airbnb hotels expedia accor airfrance klm lufthansa ryanair easyjet vueling iberia qatarairways emirates turkishairlines csair singaporeair sncf-connect eurostar
  flixbus vikingline msccruises costacroisieres coursera udemy ibm linkedin skillshare revolut waze tomtom garmin aomeitech ashampoo""".split()
MONDIAL = r'(?i)\b(apple|google|gemini|microsoft|office|amazon|prime video|kindle|audible|openai|chatgpt|perplexity|adobe|canva|notion|spotify|deezer|youtube|netflix|disney|crunchyroll|duolingo|babbel|headspace|calm|strava|nordvpn|proton|surfshark|dropbox|github|figma|grammarly|evernote|uber|coursera|udemy|ibm|linkedin|claude|copilot|kobo|tidal|xbox|playstation)\b'

def fin_locale(t, pays):  # l'heure de fin est celle du pays de l'annonce
    f = (t.get('endDate') or {}).get('timestamp'); return f - 6 * 3600 if f and pays == 'Mexique' else f or None
def ligne(**k): return dict(dict(prix=None, normal=None, votes=0, avis=0, le=None, fin=None, vendeur='', hote='', desc='', rubriques=[], direct='', code=''), **k)
def pepper(u):
    host, rub = u.split('/')[2], u.split('/')[4]; nom, pays, lang, cur, base = SITES[host][:5]
    for x in re.findall(r"data-vue\d?='([^']+)'", get(u)[1]):
        t = (json.loads(html.unescape(x)).get('props') or {}).get('thread')
        if not isinstance(t, dict) or not t.get('titleSlug') or t.get('isExpired') or t.get('isGone') or t.get('nsfw') or t.get('isLocal') or t.get('status') != 'Activated': continue
        yield ligne(id='%s:%s' % (nom, t['threadId']), site=nom, pays=pays, lang=lang, titre=t['title'], page='https://%s/%s/%s-%s' % (host, base, t['titleSlug'], t['threadId']), prix=euros(t.get('price'), cur), normal=euros(t.get('nextBestPrice') or None, cur),
            votes=round(t.get('temperature') or 0), avis=t.get('commentCount') or 0, le=t.get('publishedAt'), fin=fin_locale(t, pays), vendeur=(t.get('merchant') or {}).get('merchantName') or '', hote=t.get('linkHost') or '',
            desc=net(t.get('listCardDescription')), rubriques=[rub, (t.get('mainGroup') or {}).get('threadGroupName') or ''], direct='https://%s/visit/threadmain/%s' % (host, t['threadId']), code=t.get('voucherCode') or '')
def flux(u):
    s, oz = get(u)[1], 'ozbargain' in u; nom = 'OzBargain' if oz else BLOGS[u]; k = dict(site=nom, pays='Australie' if oz else 'Monde', lang='en')
    for x in re.findall(r'(?s)<item\b.*?</item>', s):
        tag = lambda n: re.sub(r'<!\[CDATA\[|\]\]>', '', (re.search(r'(?s)<%s\b[^>]*>(.*?)</%s>' % (n, n), x) or ['', ''])[1]); meta = dict(re.findall(r'([\w-]+)="([^"]*)"', (re.search(r'<ozb:meta[^>]*>', x) or [''])[0]))
        titre, page = net(tag('title')), html.unescape(tag('link')).split('?')[0]
        if meta.get('type') == 'expired' or 'type="expired"' in x: continue
        m = re.search(r'(?i)(A\$|US\$|\$|€|£)\s?(\d[\d,]*(?:\.\d+)?)', titre); cur = {'€': 'EUR', '£': 'GBP', 'US$': 'USD'}.get(m[1].upper(), 'AUD' if oz else 'USD') if m else ''
        fin = re.match(r'(\d{4})-(\d\d)-(\d\d)', meta.get('expiry', ''))
        yield ligne(id='%s:%s' % (nom, page.strip('/').split('/')[-1]), titre=titre, page=page, prix=None if oz and re.search(GRATUIT, titre) else euros(float(m[2].replace(',', '')), cur) if m else None, votes=int(meta.get('votes-pos') or 0), avis=int(meta.get('comment-count') or 0),
            le=parsedate_to_datetime(tag('pubDate')).timestamp(), fin=time.mktime((int(fin[1]), int(fin[2]), int(fin[3]), 12, 0, 0, 0, 0, 0)) if fin else None, hote=(meta.get('url') or '//').split('/')[2], direct=html.unescape(meta.get('url') or ''), desc=net(tag('description')), rubriques=re.findall(r'<category[^>]*>([^<]+)<', x)[:3], **k)
    for x in re.findall(r'(?s)<article\b.*?</article>', s)[:15]:  # Secret Flying
        m, p = re.search(r'title="([^"]+)"[^>]*>', x), re.search(r'href="(https://www\.secretflying\.com/posts/[^"]+)"', x)
        if m and p and 'expiredStamp' not in x:
            titre = net(m[1]); e = re.search(r'(€|£|\$)\s?(\d[\d,]*)', titre); yield ligne(id=nom + ':' + p[1].strip('/').split('/')[-1], titre=titre, page=p[1], prix=euros(float(e[2].replace(',', '')), {'€': 'EUR', '£': 'GBP'}.get(e[1], 'USD')) if e else None, **k)

# ---------- trier : quel genre d'offre, est-elle utilisable, est-elle assez forte
def genre(r):
    g, t = nu(' '.join(r['rubriques'])), r['titre']
    if re.search(BUG, t) or re.search('erreur-de-prix|preisfehler|misprice|price-glitch', g): return 'erreur'
    if r['site'] in ('Fly4free', 'Travel-Dealz', 'TravelFree', 'Secret Flying') or re.search(r'voyage|vols|hotel|reisen|fluge|flights|vuelos|viajes|travel|holiday', g): return 'voyage'
    if re.search(IA, t): return 'ia'
    if re.search(r'gaming|jeux video|videojuegos|consoles', g): return 'jeu'
    if re.search(r'apps?\.apple|play\.google|apps\.microsoft', r['hote']) or re.search(r'(?i)app store|google play|play store', r['vendeur']) or r['site'] == 'Techno360': return 'appli'
    if re.search(DUREE, t) or re.search(r'streaming|pruebas-gratuitas', g): return 'abo'
    if re.search(r'software|\bapps\b', g): return 'appli'
    return 'tech' if re.search(r'high-tech|elektronik|electronica|tecnologia|electrical|computing', g) else 'loisir'
def gratuit(r): return r['prix'] == 0 or not r['prix'] and bool(re.search(GRATUIT, r['titre'])) and not re.search(PAS_GRATUIT, r['titre'])
def valeur(r):  # « au lieu de 34,99 € », dans le titre ou l'annonce
    m = re.search(r"(?i)(?:statt|au lieu de|instead of|en vez de|en lugar de|valeur(?: de)?|worth|\bwas|normalerweise|normalmente|rrp|uvp)\s*:?\s*(?:~|ca\.?\s*|env\.?\s*)?(€|£|A\$|US\$|\$)?\s*(\d{1,4}(?:[.,]\d{1,2})?)\s*(€|euros?|£|usd|\$)?", r['titre'] + '\n' + r['desc'])
    if not m or not (m[1] or m[3]): return None
    c = (m[1] or m[3]).lower(); return euros(float(m[2].replace(',', '.')), 'EUR' if c[0] in '€e' else 'GBP' if c == '£' else 'MXN' if r['pays'] == 'Mexique' else 'AUD' if r['pays'] == 'Australie' else 'USD')

# ---------- recouper : la même offre vue dans plusieurs communautés
VIDE = set("""a an and the for with from to of on in at by or your you all new get only now until up off per via app apps ios android ipados macos mac pc windows iphone ipad web digital download online le la les l un une de des du d et ou en au aux avec pour sur dans par sans plus chez son sa
 der die das den dem ein eine einen und oder mit fur bei auf aus im am zum zur statt bis ab el los las una y o con por para del al su tu free gratis gratuit gratuits gratuite gratuites gratuitement offert offerte offerts offertes kostenlos geschenkt regalo mois monat monate month months mes meses ans an jahr jahre year years ano anos vida lebenslang lifetime vie
 jour jours tage tag day days dia dias semaine week pro premium plan abo abonnement abonnements abonnes suscripcion subscription version licence license lizenz licencia nouveaux clients client neukunden new customers nuevos usuarios individuel individual familial familiar family possesseurs propietarios besitzer dispositivos app store google play shop code gutschein cupon voucher deal offre angebot oferta promo sale rabais instead lieu
 only just euro euros eur usd dematerialise best top noel navidad weihnachten christmas game games jeu jeux epic steam gog playstation keep reader editor player simulator flights flight service adventure from""".split())
def duree(t):  # en mois ; 999 = à vie
    if re.search(A_VIE, t): return 999
    m = re.search(DUREE, t); return int(m[1]) * (12 if m[2][0] in 'ajyAJY' else 1) if m else 0
def mots(t): return {w for w in re.findall(r'[a-z0-9]+', nu(re.sub(r'\[[^\]]*\]', ' ', t))) if len(w) > 1 and w not in VIDE and not w.isdigit()}
def meme_vol(a, b): return bool(set(a[1]) & set(b[1]) and (set(a[0]) & set(b[0]) or {PAYS.get(x) for x in a[0]} & {PAYS.get(x) for x in b[0]} - {None}))
def regrouper(rows):
    for r in rows: r['trajet'] = trajet(r['titre'])
    for r in rows: r['mots'] = mots(r['titre'])
    df = Counter(w for r in rows for w in r['mots']); poids = lambda ws: sum(math.log(1 + len(rows) / df[w]) for w in ws)
    paquets = []
    for r in sorted(rows, key=lambda r: -len(r['mots'])):
        for p in paquets:
            if any(meme_vol(r['trajet'], x['trajet']) if r['trajet'] and x['trajet'] else (c := r['mots'] & x['mots']) and (len(c) > 1 or len(r['mots']) == 1 == len(x['mots'])) and poids(c) >= .55 * min(poids(r['mots']), poids(x['mots'])) and gratuit(r) == gratuit(x) and (gratuit(r) or r['pays'] == x['pays'] or 'Monde' in (r['pays'], x['pays'])) and (not (a := duree(r['titre'])) or not (b := duree(x['titre'])) or a == b) for x in p): p.append(r); break
        else: paquets.append([r])
    return paquets


# ---------- noter : garder les offres fortes et utilisables
VOL = r"(?i)(?:\bflights?\s+from\s+|^(?!.*\bflights?\s+from\b)(?:\W*error fare\W*)?(?:non[- ]?stop\s+)?(?:from\s+)?)((?-i:[A-Z])[\w .,&'’-]*?)\s+to\s+(?:the |exotic |beautiful |sunny |tropical )*((?-i:[A-Z])[\w .,&'’/()-]*?),?\s+(?:for|from)\b[^€$£]*[€$£]\s?\d"
PAYS = {k: v for x in 'Spain Madrid Barcelona Malaga:Espagne|Italy Rome Milan Venice:Italie|Germany Frankfurt Munich Berlin Hamburg Dusseldorf:Allemagne|France Paris Lyon Nice Marseille:France|Switzerland Zurich Geneva Basel:Suisse|Belgium Brussels:Belgique|Netherlands Amsterdam:Pays-Bas|Austria Vienna:Autriche|Portugal Lisbon Porto:Portugal|UK London Manchester Edinburgh:Royaume-Uni|Ireland Dublin:Irlande|Sweden Stockholm:Suède|Norway Oslo:Norvège|Denmark Copenhagen:Danemark|Finland Helsinki:Finlande|Poland Warsaw Krakow:Pologne|Czechia Prague:Tchéquie|Hungary Budapest:Hongrie|Greece Athens:Grèce|Romania Bucharest:Roumanie|Latvia Riga:Lettonie|Lithuania Vilnius:Lituanie|Estonia Tallinn:Estonie|Serbia Belgrade:Serbie|Bulgaria Sofia:Bulgarie|Croatia Zagreb:Croatie|Slovakia Bratislava:Slovaquie|Iceland Reykjavik:Islande|Turkey Istanbul:Turquie|Morocco Casablanca Marrakech:Maroc|Luxembourg:Luxembourg|India Delhi Mumbai:Inde|Singapore:Singapour|Taiwan Taipei:Taïwan|Vietnam Hanoi:Viêt Nam|Indonesia Jakarta Bali:Indonésie|Philippines Manila:Philippines|Malaysia:Malaisie|UAE Dubai:Émirats arabes unis|Egypt Cairo:Égypte|Argentina:Argentine|Chile:Chili|Peru:Pérou|Colombia:Colombie|Israel:Israël|Malta:Malte|Scandinavia:Scandinavie|USA:États-Unis|Canada:Canada|Japan:Japon|Korea:Corée du Sud|China:Chine|Thailand:Thaïlande|Mexico:Mexique|Brazil:Brésil|Australia:Australie|Europe European:Europe'.split('|') for v in [x.split(':')[1]] for k in x.split(':')[0].split()}
COMPAGNIES = r"\b(Etihad|Emirates|Qatar Airways|Turkish Airlines|Lufthansa|SWISS|Austrian Airlines|KLM|Air France|British Airways|Iberia|TAP(?: Portugal| Air Portugal)?|Finnair|SAS|LOT|Aer Lingus|ITA Airways|Air China|China (?:Eastern|Southern)|Hainan Airlines|Cathay Pacific|Singapore Airlines|Thai Airways|Vietnam Airlines|Korean Air|Asiana|Japan Airlines|Delta|United|American Airlines|Air Canada|WestJet|Condor|Discover Airlines|Norwegian|Norse|Ryanair|easyJet|Wizz ?Air|Vueling|Transavia|French bee|Corsair|Air Caraïbes|Royal Air Maroc|Ethiopian|EgyptAir|Saudia|Gulf Air|Oman Air|Aegean|LATAM|Aeromexico|Air Europa|Air Serbia|(?:Shenzhen|Sichuan) Airlines|XiamenAir)\b"
POIDS = dict(erreur=30, ia=25, voyage=15, abo=15, appli=5, tech=5, loisir=0)
def evaluer(p, seuil):
    p.sort(key=lambda r: (r['lang'] != 'fr', not re.search(VOL, r['titre']), -r['votes'] / seuil[r['site']])); chef, noms = p[0], {genre(r) for r in p}
    k = next(x for x in ('jeu', 'ia', 'erreur', 'voyage', 'abo', 'appli', 'tech', 'loisir') if x in noms); pays = list(dict.fromkeys(r['pays'] for r in p if r['pays'] != 'Monde')); fr = chef['lang'] == 'fr'
    offert, prix, mois = gratuit(chef), chef['prix'], max(duree(r['titre']) for r in p); chaud = max(r['votes'] / seuil[r['site']] for r in p)
    normaux = [x for r in (p if offert else p[:1]) for x in (r['normal'], valeur(r)) if x and x > max(1, prix or 0)]; normal = round(statistics.median_low(normaux), 2) if normaux else None; gain = normal - (prix or 0) if normal else None
    titres = ' '.join(r['titre'] for r in p)
    if k == 'jeu' or not offert and (prix is None or k not in ('erreur', 'voyage') and not gain): return
    if offert:
        if gain is not None and gain < 25 or gain is None and (mois < 2 or chaud < .6 and len(pays) < 2): return
    elif k == 'erreur' and not gain:
        if not re.search(BUG, titres) or chef['le'] and NOW - chef['le'] > 3 * JOUR: return
    elif k == 'voyage' and not gain:  # pas de prix normal connu : il faut le même tarif sur deux sites
        if len({r['site'] for r in p if r['prix'] and abs(r['prix'] - prix) <= .04 * prix}) < 2 or re.search(r'(?i)cruise|croisi|kreuzfahrt|hotel|stay|night', titres) or NOW - min(r['le'] or NOW for r in p) > 12 * JOUR: return
    elif not gain or gain < 50 or gain / normal < (.6 if k in ('tech', 'voyage', 'erreur') else .7): return
    if re.search(r'(?i)\bvpn\b|surfshark', titres) and not offert: return  # rabais permanent
    if not fr:  # vue seulement à l'étranger : il faut pouvoir en profiter d'ici
        if k in ('tech', 'loisir') or k in ('abo', 'ia') and len(pays) < 2 and not re.search(MONDIAL, chef['vendeur'] + ' ' + chef['hote'].replace('.', ' ')): return
        if (m := re.match(r'\s*\[?([\w +&]+?)\]?\s*:', chef['titre'])) and k in ('abo', 'ia') and len(pays) < 2 and not re.search(MONDIAL + '|store', m[1]): return  # offre d'un partenaire local
        if k == 'voyage' and re.search('skyscanner|google', chef['hote'] + nu(chef['vendeur'])): return
    age = (NOW - min(r['le'] or NOW for r in p)) / JOUR
    return dict(paquet=p, chef=chef, genre=k, pays=pays, prix=0 if offert else prix, normal=normal, gain=gain, mois=mois, chaud=chaud,
        force=30 * min(chaud, 3) + 25 * (max(len(pays), len({r['site'] for r in p})) - 1) + POIDS[k] + (20 if k == 'voyage' and re.search(r'(?i)\bparis\b|france|\beurope', titres) else 0) + (min(40, 8 * math.log2(1 + gain / 25)) if gain else 0) + (12 if offert else 0) + (15 if fr else 0) + max(0, 10 - age / 3)
        - (40 if re.search(ETUDIANT, titres) else 0) - (20 if re.search(AVANCE, titres) and not offert else 0) - (15 if re.search(APPAREIL, titres) else 0))

# ---------- vérifier : rouvrir la page, lire l'annonce, la fin, les vrais avis, le lien officiel
def find(o, k):
    if isinstance(o, dict) and k in o: yield o
    for v in o.values() if isinstance(o, dict) else o if isinstance(o, list) else []: yield from find(v, k)
def page(u):
    code, s = get(u); i, d, x = s.find('__INITIAL_STATE__ = '), dict(ouverte=code == '200', fini=code in ('404', '410'), douteux=False, texte='', liens=[], fin=None, avis=[]), ''
    if i > 0:
        t = max(find(json.JSONDecoder().raw_decode(s[i + 20:])[0], 'threadDetails'), key=len); x = (t['threadDetails'] or {}).get('preparedHtmlDescription') or ''
        d.update(fini=bool(t.get('isExpired')) or t.get('status') != 'Activated', douteux=bool(t.get('isMaybeExpired')), texte=net(x), fin=fin_locale(t, SITES[u.split('/')[2]][1]), votes=round(t.get('temperature') or 0), commentaires=t.get('commentCount') or 0)
    elif 'ozbargain' in u:
        b = re.search(r'(?s)node-ozbdeal.*?<div class="content">(.*?)</div>', s); x = b[1] if b else ''; d.update(fini='tagger expired' in s, texte=net(x))
        for c in re.split(r'<div class="comment', s)[1:]:
            b, q, v = re.search(r'(?s)<div class="content">(.*?)</div>', c), re.search(r'data-ts="?(\d+)', c), re.search(r'class="cvc[^>]*>\s*([+-]?\d+)', c); t = net(re.sub(r'(?s)<blockquote.*?</blockquote>', '', b[1])).replace('\n', ' ') if b else ''
            if 30 <= len(t) <= 240 and not re.search(r'(?i)https?:|www\.|@|\bOP\b|\bmods?\b|referral|\bRSVP|\bTA\b|\?\s*$', t): d['avis'].append(dict(texte=t, qui='OzBargain', date=jour(int(q[1])) if q else '', lang='en', points=int(v[1]) if v else 0))
        utile = lambda a: a['points'] + 3 * bool(re.search(r"(?i)\b(work|got|cancel|expire|target|refund|great|activated|approved|error|eligible|account|free for me|doesn't|didn't)", a['texte'])) + 2 * (45 <= len(a['texte']) <= 170); d['avis'].sort(key=lambda a: -utile(a))
    elif d['ouverte']: x = (re.search(r'(?s)<article\b.*?</article>', s) or [s])[0]; m = re.search(r'article:published_time" content="(\d{4})-(\d\d)-(\d\d)', s); d.update(texte=net(x)[:3000], fini='expiredStamp' in x, le=time.mktime((int(m[1]), int(m[2]), int(m[3]), 12, 0, 0, 0, 0, 0)) if m else None)
    d['liens'] = [html.unescape(h) for h in re.findall(r'href="(https://[^"]+)"', x) if not re.search(r'dealabs|mydealz|hotukdeals|chollometro|promodescuentos|pepper|ozbargain|\.(jpg|png|webp)|youtu|facebook|instagram|twitter|/visit/', h)]
    return d
AILLEURS = r'(?i)^https://[^/]*\.(?:com\.au|co\.uk|de|es|it|com\.mx|in)/|^https://[^/]+/(?:au|us|uk|gb|de|es|mx|ca|nz|ie|it|in|sg)(?:[-/_]|$)|^https://(?:au|us|uk|de|es|mx)\.'
def appstore(u):  # la fiche officielle de l'app : note moyenne et vrais avis en français
    code, s = get(u, 2); cle = mots(html.unescape(re.search(r'term=([^&]+)', u)[1]).replace('+', ' ')); out = []
    r = next((r for r in (json.loads(s)['results'] if code == '200' else []) if cle and cle <= mots(r['trackName'] + ' ' + r['sellerName'])), None)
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
BRUIT = r"(?i)^posted \w+ \d|min read|^(plongez|découvrez|vivez|entrez|laissez|imaginez|dites adieu|descubre|entdecke|discover|enjoy|edit|maj|update|upd|merci|bonjour|salut|hello|hallo|moin|hola|buenas|hi|hey|servus|guten|en savoir|más info|more info|mehr|ps|nota|liebe|hinweis|quelle|fuente|source)\b|https?:|www\.|\.(com|fr|de|es|mx)/|@|\bmerci\b|cliquez|haz clic|klick|click|gracias|danke|thanks|promodescuentos|mydealz|dealabs|chollometro"
def phrases(t):
    out = []
    for l in t.split('\n'):
        for x in re.split(r'(?<=[.!?…])\s+(?=[A-ZÀ-Ý0-9«¿¡])', l):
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
    t = sans_prix(propre(r['titre'])); t = re.sub(DUREE, ' ', re.sub(A_VIE, ' ', re.sub(GRATUIT, ' ', t)))
    t = re.sub(r"(?i)\b(?:d['’])?(?:abonnements?|abos?|suscripci[oó]n|subscriptions?|individuel|familial|individual|familiar|family|licen[cs]es?|licencias?|lizenz(?:en)?|acc[eè]s|consigue|obt[eé]n|giveaway|evento|anual|navidad|event|christmas|nouveau|app ?store|google play|play store|epic games|ios|ipados|macos|android|windows)\b", ' ', t)
    if r['lang'] == 'de': bouts = [b for b in re.split(r'\s*(?:\||//|:\s|\s[–—-]\s|\(|,|\bfür\b|\bmit\b|\bals\b)\s*', t) if mots(b)]; x = bouts[0] if bouts else ''; x = '' if len(x.split()) > 5 else x
    else: suites = [x for x in re.findall(r"%s(?:\s+%s)*" % (MAJ, MAJ), t) if mots(x)]; x = next((x for x in suites if len(x.split()) > 1), suites[0] if suites else '')
    x = re.sub(r"(?i)^(?:\s|[,:&+]|(?:de|d['’]|of|für|pour|the|la|le|les|el|los|una?|une|eine?)\b)+|(?:\s|[,.:&+-]|\b(?:el|la|le|de|du|et|y|und))+$", '', re.sub(r'\s+', ' ', x)); return x if 3 <= len(x) <= 38 else ''
def choix_nom(p):  # le nom que les annonces ont en commun
    noms = [n for n in map(nom, p) if n]; dans = lambda n: sum(mots(n) <= mots(r['titre']) for r in p); return max(noms, key=lambda n: (dans(n), -noms.index(n)), default='')
MOIS = 'janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.'.split()
def date(d): return '%d %s' % (int(d[8:]), MOIS[int(d[5:7]) - 1]) if d else ''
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
GENRES = dict(ia='Intelligence artificielle', abo='Abonnement', appli='Application', voyage='Voyage', erreur='Erreur de prix', tech='High-tech', loisir='Bon plan')

VERS = 'Flight from London to '  # un lieu seul se traduit mal : il est traduit dans cette phrase
def lieux(x):  # « many European cities » -> Europe ; « SAN FRANCISCO, USA » -> San Francisco ; « Madrid & Zurich » -> Madrid, Zurich
    x = re.sub(r'(?i)\s*\(.*?\)|\s*& more|,? and other \w+ (?:cities|airports)', '', x); x = re.sub(r'(?i)\b(?:many |several |various |major |multiple )*(European|Spanish|German|Italian|French|UK|US|Polish|Scandinavian|Nordic) (?:cities|destinations|airports)\b', lambda m: dict(european='Europe', spanish='Spain', german='Germany', italian='Italy', french='France', polish='Poland', scandinavian='Scandinavia', nordic='Scandinavia').get(m[1].lower(), m[1]), x)
    x = re.sub(r'\b(?!USA\b|UK\b|US\b|UAE\b)[A-Z]{2,}\b', lambda y: y[0].title(), x.strip(' ,')); x = re.sub(r'^([^,]+), (?:the )?[A-Z][\w ]+$', r'\1', x) if x.count(',') == 1 else x
    return [y for y in (re.sub(r'(?i)^the ', '', y.strip()) for y in re.split(r',| & | / | and | or ', x)) if y][:4]
def trajet(t): return (m := re.search(VOL, net(t))) and (lieux(m[1]), lieux(m[2]), bool(re.search('(?i)non[- ]?stop|direct fl', net(t))))  # « Madrid, Spain to the Seychelles for only €487 » -> ([Madrid], [Seychelles], sans escale ?)
def titre_vol(t, T):  # -> « Vol Madrid – Seychelles »
    if not (v := trajet(t)): return ''
    ici = lambda x: {'UK': 'Royaume-Uni', 'US': 'États-Unis', 'USA': 'États-Unis', 'Colombia': 'Colombie', 'Saint Lucia': 'Sainte-Lucie'}.get(x) or (re.sub(r"^Vol de Londres (?:(?:à|vers|en|pour|dans)(?: la | le | les | l['’]| )|aux? )", '', y) if (y := T('en', VERS + x)).startswith('Vol de Londres ') else x)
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
    chef, k, p, app, n = c['chef'], c['genre'], c['paquet'], c['app'], len(c['pays']); ns = len({r['site'] for r in p}); vol = compagnie(p, [vues.get(r['page'], {}).get('texte', '')[:1500] for r in p]) if k in ('voyage', 'erreur') else ''; c['pays'] = c['pays'] or depart(p); T = lambda l, t: t if l == 'fr' else fr.get((l, t), ''); v = [vues[r['page']] for r in p if r['page'] in vues]; offert, nomm = c['prix'] == 0, c['nom']; brut = '\n'.join([r['titre'] for r in p] + [x['texte'] for x in v])
    duree_ = 'à vie' if c['mois'] == 999 else '%d an%s' % (c['mois'] // 12, 's' if c['mois'] > 12 else '') if c['mois'] and c['mois'] % 12 == 0 else '%d mois' % c['mois'] if c['mois'] > 1 else ''
    entier = sans_prix(propre(chef['titre'])); tv = titre_vol(chef['titre'], T); bouts = [tv] if tv else morceaux(T(chef['lang'], entier) or T(chef['lang'], morceaux(entier)[0]) or entier); court = bouts[0]
    while len(bouts) > 1 and len(court + ', ' + bouts[1]) <= 46: court += ', ' + bouts.pop(1)
    titre = '%s, %s' % (nomm, 'offert à vie' if c['mois'] == 999 else duree_ + (' offerts' if duree_ != '1 an' else ' offert') if duree_ else 'offert') if offert and nomm else coupe(court, 64); titre = titre[0].upper() + titre[1:]
    sur = [x for x, m in (('iPhone', r'\biOS\b|iPhone|iPadOS|App ?Store'), ('Android', r'Android|Google Play|Play ?Store'), ('Mac', r'macOS|\bMac\b'), ('Windows', r'Windows|\bPC\b')) if re.search(m, brut)]
    sous = GENRES[k] + (' · avec ' + vol if vol else '') + (' ' + ', '.join(sur[:2]) if k == 'appli' and sur else '') + (' · ' + chef['vendeur'] if chef['vendeur'] and not re.search(r'(?i)store', chef['vendeur']) and nu(chef['vendeur']) not in nu(titre) else '') + (' · ' + coupe(bouts[1], 60) if len(bouts) > 1 and not (offert and nomm) else '')
    maj = lambda x: x[0].upper() + x[1:]; phr = [maj(x) for x in (T(chef['lang'], y) for y in c['phrases']) if x and nu(x)[:30] != nu(titre)[:30]]; savoir = [coupe(maj(x), 200) for x in (T(chef['lang'], y) for y in c['savoir']) if x and maj(x) not in phr[:2]][:2]; resume = coupe(' '.join(phr[:2]), 230) or (('%s %s sans rien payer.' % (duree_, de(nomm)) if duree_ and c['mois'] < 999 else '%s gratuit pour le moment.' % nomm) if offert and nomm else coupe(court, 200))
    if tv:  # un blog de voyages enjolive : on ne garde que les faits
        quand = next(filter(None, (periode(x['texte']) for x in v)), ''); resume = '%s à partir de %s €%s.%s' % ('Aller simple' if re.search(r'(?i)one[- ]way', chef['titre']) else 'Billet aller-retour' if re.search(r'(?i)round[- ]?trip|\breturn\b|both ways', brut) else 'Billet', ('%.2f' % c['prix']).rstrip('0').rstrip('.').replace('.', ','), ', avec ' + vol if vol else '', ' Dates : %s.' % quand if quand else ''); savoir = []
    fins = [f for f in [r['fin'] for r in p] + [x['fin'] for x in v] if f and f > NOW - JOUR] or [f for x in v if (f := fin_lue(x['texte']))]; fin = jour(min(fins)) if fins else ''; connu = bool({re.sub(r'[^a-z]', '', nu(r['vendeur'])) for r in p} & set(VENDEURS)) or any(re.search(r'(^|\.)(%s)\.' % '|'.join(VENDEURS), r['hote']) for r in p) or bool(vol)
    actives = [x for x in v if x['ouverte'] and not x['fini'] and not x['douteux']]; ok = dict(active=bool(actives), pays=n > 1 or ns > 1, votes=c['chaud'] >= 1 and not mal_notee(app), vendeur=connu, prix=bool(c['normal']), lien=c['lien_ok'])
    score = min(95, sum(dict(active=25, pays=20, votes=20, vendeur=15, prix=10, lien=10)[x] for x, y in ok.items() if y)); sure = ok['active'] and score >= 60 and (ok['pays'] or ok['votes'] and connu); risque = 3 if k == 'erreur' and not sure or not sure and not connu else 1 if sure and connu and k != 'erreur' else 2
    vie = c['mois'] == 999; dit = {t: lu(m, brut) for m, t in CONDITIONS}; titres = ' '.join(r['titre'] for r in p); cond = [t for t, x in dit.items() if x == 'oui' and not (t.startswith('Argent') and offert) and not (t.startswith('Se renouvelle') and (vie or k not in ('abo', 'ia')))]
    if re.search('(?i)' + NOUVEAU, brut): cond.insert(0, 'Réservé aux nouveaux clients' if re.search('(?i)' + NOUVEAU, titres) else 'Peut-être réservé aux nouveaux clients')
    if re.search(ETUDIANT, titres): cond.insert(0, 'Réservé aux étudiants')
    codes = [x for x in [chef['code']] + re.findall(r'(?:[Cc]ode|[Cc][oó]digo|[Cc]up[oó]n|[Gg]utschein(?:code)?|[Cc]oupon)\W{0,3}(?:promo\W+|de |:\s*)?["«“]?([A-Z0-9]{4,20})\b', titres if k in ('voyage', 'erreur') and not chef['votes'] else brut) if x and re.search('[A-Z]', x)]
    if codes: cond.insert(0, 'Code : ' + codes[0])
    avis = [dict(texte=coupe(maj(T(a['lang'], a['texte'])), 170), qui=a['qui'], date=a['date'], vo=coupe(a['texte'], 200) if a['lang'] != 'fr' else '') for a in c['avis'] if T(a['lang'], a['texte'])]; tete = max(p, key=lambda r: r['votes']); note = app.get('note'); virgule = lambda x: str(x).replace('.', ',')
    plus = [x for x in ['Vue dans %d pays' % n if n > 1 and not vol else 'Même tarif sur %d sites' % ns if vol and ns > 1 else 'Vue sur %d sites' % ns if ns > 1 else '', "%s/5 sur l'App Store" % virgule(note) if note and note >= 4 else '', 'Très bien notée sur ' + tete['site'] if ok['votes'] else '', 'Sans carte bancaire' if dit['Carte bancaire à prévoir'] == 'non' else '', ("Passe par l'App Store" if re.search(r'(?i)app ?store', chef['vendeur']) else 'Passe par ' + chef['vendeur'] if re.search('(?i)store|play', chef['vendeur']) else 'Compagnie connue' if vol else 'Vendeur connu') if connu else '', 'Rien à payer' if offert else '', 'Fin connue : ' + date(fin) if fin else ''] if x][:3]
    moins = [x for x in ['Le vendeur peut annuler la commande' if k == 'erreur' else '', 'Peut-être finie, selon des membres' if not actives else '', "%s/5 sur l'App Store" % virgule(note) if note and note < 3.5 else '', 'Vue seulement : ' + c['pays'][0] if n == 1 and ns == 1 and chef['lang'] != 'fr' and not vol else '', ('Compagnie non précisée' if tv else 'Vendeur peu connu') if not connu else '', 'Prix normal non indiqué' if not c['normal'] else '', 'Fin non annoncée' if not fin else ''] if x]
    moins = (moins or [x for x in cond if not x.startswith('Code')][-1:] or ['Aucun point négatif trouvé'])[:3]
    avis = [a for a in avis if not a['vo']][:2] + [a for a in avis if a['vo']][:2]
    return dict(id=min(r['id'] for r in p), ids=sorted(r['id'] for r in p), genre=k, titre=titre, sous=sous, resume=resume, prix=c['prix'], normal=c['normal'], environ=any(r['pays'] in ('Mexique', 'Royaume-Uni', 'Australie') for r in ([chef] if not offert else p)) and bool(c['normal'] or c['prix']), pays=c['pays'] or ['Monde'],
        lien=c['lien'], direct=chef['direct'], page=chef['page'], pages=[r['page'] for r in p][:4], vendeur=vol if vol else chef['vendeur'] or '.'.join(chef['hote'].split('.')[-2:]), trouve=c.get('trouve') or jour(NOW), vu=jour(NOW), fin=fin, fini=False, avis=avis[:3], app=app or None,
        votes=[dict(site=r['site'], points=r['votes'], avis=r['avis'], lien=r['page']) for r in sorted(p, key=lambda r: -r['avis'])[:3] if r['votes'] or r['avis']], plus=plus, moins=moins, score=score, controles=ok, statut='confirmee' if sure else 'non_verifiee', risque=risque, conditions=cond[:4], savoir=savoir, traduit=chef['lang'] != 'fr', force=round(c['force']))

def bourse():  # l'action de Paris à 1 € ou moins qui bouge le plus : un fait, pas un conseil
    out = []
    for n in '12':
        u = 'https://www.boursorama.com/bourse/actions/palmares/france/?france_filter%5Bmarket%5D=TOUS&france_filter%5Bvariation%5D=5000' + n
        for x in re.findall(r'(?s)<tr\b.*?</tr>', get(u)[1]):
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
    neuves = [o for o in bonnes if ancien.get('offres') and not set(o['ids']) & set(connues) and set(o['ids']) & frais and (o['genre'] == 'erreur' or o['statut'] == 'confirmee' and ((o['normal'] or 0) - (o['prix'] or 0) >= 50 or o['score'] >= 90))]
    neuve = min(neuves, key=lambda o: o['genre'] != 'erreur', default=None)  # une erreur de prix ne dure pas : elle passe d'abord
    encore = next((o for o in bonnes if ancien.get('pepite') in o['ids']), None) if (ancien.get('pepite_le') or '') > instant(NOW - JOUR) else None
    return dict(pepite=(neuve or encore or {}).get('id'), pepite_le=instant(NOW) if neuve else ancien['pepite_le'] if encore else None, connues=connues)
def en_panne(ancien): return ancien.get('at', '') < instant(NOW - 2 * JOUR)  # un passage manqué n'est pas une panne

def main():
    fichier = OPT.get('--sortie', ICI + 'offres.json'); ancien = json.load(open(fichier, encoding='utf8')) if os.path.exists(fichier) else {}; avant = ancien.get('offres', [])
    for m in re.findall(r"currency='(\w+)' rate='([\d.]+)'", get('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml')[1]): TAUX[m[0]] = float(m[1])
    urls = ['https://%s/%s/%s%s' % (h, x[5], g, '?page=%d' % n if n > 1 else '') for h, x in SITES.items() for g in x[6].split() for n in range(1, int(OPT.get('--profond', 1)) + 1)] + OZB + list(BLOGS)
    lues = chaque(urls, lambda u: list((pepper if u.split('/')[2] in SITES else flux)(u))); rows, vifs = {}, sorted({r['site'] for x in lues.values() for r in x})
    for x in lues.values():
        for r in x:
            if r['id'] in rows: rows[r['id']]['rubriques'] += r['rubriques']
            elif (not r['le'] or NOW - r['le'] < 30 * JOUR) and (not r['fin'] or r['fin'] > NOW): rows[r['id']] = r
    for u in urls:
        if PAGES.get(u, ['000'])[0] not in ('200', '410'): print('REFUS', PAGES.get(u, ['000'])[0], u)
    print('%d offres lues sur %d sites : %s' % (len(rows), len(vifs), ', '.join(vifs)))
    if len(vifs) < 4: sys.exit('Trop peu de sites lisibles : rien n\'est changé')
    seuil = {s: max(20, statistics.quantiles([r['votes'] for r in rows.values() if r['site'] == s] + [0, 0], n=4)[2]) for s in {r['site'] for r in rows.values()}}
    cands = sorted(filter(None, (evaluer(p, seuil) for p in regrouper([r for r in rows.values() if not NON.search(r['titre'])]))), key=lambda c: -c['force']); connus = {i: o for o in avant for i in o['ids']}
    for c in cands: c['trouve'] = next((connus[r['id']]['trouve'] for r in c['paquet'] if r['id'] in connus), None)
    par = Counter()
    for c in cands: c['rang'] = par[c['genre']]; par[c['genre']] += 1
    pris = sorted((c for c in cands if c['rang'] < 4), key=lambda c: (c['rang'] > 2 or c['genre'] == 'loisir', -c['force']))[:18]  # pages à rouvrir : trois par domaine, puis les plus fortes
    ici = {r['id'] for c in cands for r in c['paquet']}; loin = [o for o in avant if not o['fini'] and not ici & set(o['ids'])]  # affichées hier, absentes des rubriques : on rouvre leur page
    vues = chaque([r['page'] for c in pris for r in c['paquet'][:3]] + [u for o in loin for u in o['pages'][:2]], page)
    pris = [c for c in pris if not (c['genre'] == 'erreur' and not c['chef']['le'] and NOW - (vues.get(c['chef']['page'], {}).get('le') or NOW) > 3 * JOUR) and any(vues.get(r['page'], {}).get('ouverte') and not vues[r['page']]['fini'] for r in c['paquet'])]
    for c in pris: c['nom'] = choix_nom(c['paquet']); c['ozb'] = []
    # la même offre sur OzBargain : une confirmation de plus, et de vrais commentaires
    adresse = lambda c: 'https://www.ozbargain.com.au/product/%s/feed' % re.sub(r'[^a-z0-9]+', '-', nu(c['nom'])).strip('-'); cherche = lambda c: 'https://itunes.apple.com/search?term=%s&country=fr&entity=software&limit=5' % re.sub(r'[^a-z0-9]+', '+', nu(c['nom']))
    num = [c for c in pris if c['nom'] and c['genre'] in ('ia', 'abo', 'appli')]; vieux = {i: o['app'] for o in avant for i in o['ids'] if (o.get('app') or {}).get('le', '') > jour(NOW - 30 * JOUR)}
    oz = chaque([adresse(c) for c in num] + [cherche(c) for c in num], lambda u: appstore(u) if 'itunes' in u else list(flux(u))); apps = oz
    for c in num:
        bons = [r for r in oz.get(adresse(c), []) if mots(c['nom']) <= mots(r['titre']) and gratuit(r) and r['le'] and NOW - r['le'] < 90 * JOUR and not re.search(NON, r['titre']) and (duree(r['titre']) or c['mois']) == c['mois']]
        c['ozb'] = sorted(bons, key=lambda r: -r['avis'])[:1]; c['paquet'] += [r for r in c['ozb'] if NOW - r['le'] < 30 * JOUR and r['id'] not in {x['id'] for x in c['paquet']}]
        c['pays'] = list(dict.fromkeys(r['pays'] for r in c['paquet'] if r['pays'] != 'Monde'))
    vues.update(chaque([r['page'] for c in pris for r in c['ozb']], page))
    for c in pris:
        c['app'] = (apps.get(cherche(c)) or next((vieux[r['id']] for r in c['paquet'] if r['id'] in vieux), None) if c in num else None) or {}  # App Store muet : la fiche gardée
        v = [(r, vues[r['page']]) for r in c['paquet'] if r['page'] in vues]; liens = [l for r, x in v for l in ([r['direct']] if r['site'] == 'OzBargain' and r['direct'].startswith('https:') else []) + x['liens']]; hotes = {'.'.join(r['hote'].split('.')[-2:]) for r in c['paquet'] if r['hote']}
        c['officiels'] = [l for l in liens if any(l.split('/')[2].endswith(h) for h in hotes) and not (c['chef']['lang'] == 'fr' and re.search(AILLEURS, l))][:1]; c['phrases'] = [x for x in phrases(vues.get(c['chef']['page'], {}).get('texte') or c['chef']['desc']) if nu(x)[:40] != nu(propre(c['chef']['titre']))[:40]]
        c['savoir'] = [x for x in c['phrases'] if re.search(FAUT, x) and 45 <= len(x) <= 260][:4]; c['phrases'] = c['phrases'][:5]
        c['avis'] = [a for a in c['app'].get('avis', []) if a['date'] > jour(NOW - 540 * JOUR)] + [a for r, x in v for a in x['avis'][:5]]
    ouverts = chaque([l for c in pris for l in c['officiels']], lambda u: get(u)[0] == '200' and not re.search(r'(?i)captcha|access denied|are you a robot|just a moment', get(u)[1][:3000]))
    for c in pris:
        bon = next((l for l in c['officiels'] if ouverts.get(l)), '') or (c['app'].get('lien', '') if c['genre'] == 'appli' else ''); c['lien'] = bon or c['chef']['page']; c['lien_ok'] = bool(bon) or vues.get(c['chef']['page'], {}).get('ouverte', False)
    fr = traduire({(c['chef']['lang'], x) for c in pris for x in [sans_prix(propre(c['chef']['titre'])), morceaux(sans_prix(propre(c['chef']['titre'])))[0], *c['phrases'], *c['savoir']]} | {(a['lang'], a['texte']) for c in pris for a in c['avis']} | {('en', VERS + x) for c in pris if (t := trajet(c['chef']['titre'])) for x in t[0] + t[1]})
    offres = []
    for c in pris:
        try: offres.append(rediger(c, vues, fr))
        except Exception as e: print('ERREUR', c['chef']['titre'][:60], repr(e)[:160])
    for o in loin:  # une offre d'hier reste, ou devient « finie »
        v = [vues[u] for u in o['pages'] if u in vues and vues[u]['ouverte'] or vues.get(u, {}).get('fini')]
        if v and all(x['fini'] for x in v) or o['fin'] and o['fin'] < jour(NOW): o.update(fini=True, statut='finie', fin=o['fin'] if o['fin'] and o['fin'] < jour(NOW) else jour(NOW))
        elif v: o['vu'] = jour(NOW)
        if NOW - time.mktime(time.strptime(o['vu'], '%Y-%m-%d')) < 4 * JOUR and NOW - time.mktime(time.strptime(o['trouve'], '%Y-%m-%d')) < 30 * JOUR: offres.append(o)
    finies = [o for o in avant if o['fini'] and NOW - time.mktime(time.strptime(o['fin'], '%Y-%m-%d')) < 3 * JOUR] + [o for o in offres if o['fini']]; finies = list({o['id']: o for o in finies}.values()); bonnes, par = [], Counter()
    rang = sorted((o for o in offres if not o['fini']), key=lambda o: (o['statut'] != 'confirmee', -o['force']))
    for o in list({o['genre']: o for o in rang[::-1] if o['genre'] != 'loisir'}.values()) + rang:  # la meilleure de chaque domaine, puis les plus fortes
        if o not in bonnes and par[o['genre']] < 3 and len(bonnes) < 9: bonnes.append(o); par[o['genre']] += 1
    bonnes.sort(key=rang.index)
    frais = {r['id'] for c in pris for r in c['paquet'] if (r['le'] or NOW) > NOW - 4 * JOUR}
    out = dict(at=instant(NOW), sites=vifs, prevus=len({x[0] for x in SITES.values()} | set(BLOGS.values())) + 1, lues=len(rows), **annoncer(bonnes, frais, ancien), offres=bonnes + finies[:3], bourse=bourse() or ancien.get('bourse'))
    if not bonnes: sys.exit('Aucune offre assez forte : rien n\'est changé')
    json.dump(out, open(fichier, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    for o in out['offres']: print(o['score'], o['statut'], o['genre'], '|', o['titre'], '|', o['prix'], '/', o['normal'], '|', ', '.join(o['pays']), '| fin', o['fin'])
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
