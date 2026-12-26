#!/usr/bin/env python3
"""Contrôle des règles de veille.py sur de vrais titres. Usage : python3 essais.py"""
import importlib.util as iu, os, re, sys, time
sys.dont_write_bytecode = True; sys.argv = ['x']; sp = iu.spec_from_file_location('v', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'veille.py')); v = iu.module_from_spec(sp); sp.loader.exec_module(v)
R = lambda titre, lang='fr', **k: v.ligne(titre=titre, lang=lang, site='x', pays={'fr': 'France', 'de': 'Allemagne', 'es': 'Espagne', 'en': 'Royaume-Uni'}[lang], id=titre, page='', **k)
faux = []
def egal(quoi, vu, voulu):
    if vu != voulu: faux.append(quoi); print('FAUX', quoi, '| obtenu', repr(vu), '| voulu', repr(voulu))
for t, l, n in [("[Nouveaux clients] 3 mois d'abonnement Individuel ou Familial Apple Music gratuits (via iOS / MacOS, Dématérialisé)", 'fr', 'Apple Music'), ('3 Meses GRATIS de Apple TV (Propietarios Dispositivos)', 'es', 'Apple TV'), ('[Lidl+] 3 mois d’abonnement Uber One offerts', 'fr', 'Uber One'),
    ('App para el cuidado de plantas en macetas GrowSpot Plus GRATIS de por vida AppStore y Android', 'es', 'GrowSpot Plus'), ('[iOS, iPadOS, macOS] Mindful Body Pro Lifetime kostenlos statt 29,99 € – Fitness-Tracker', 'de', 'Mindful Body Pro'), ('Google Gemini: Plus-Abo für Studierende und Auszubildende 1 Jahr lang kostenlos', 'de', 'Google Gemini'),
    ('Google: hasta 12 meses de Google AI Pro GRATIS + GeForce NOW, YouTube Premium y más beneficios con tu Chromebook', 'es', 'Google AI Pro'), ('3 Months Free Apple Music (Individual or Family, New Subscribers Only)', 'en', 'Apple Music')]: egal('nom ' + t[:40], v.nom(R(t, l)), n)
for t, x in [('Blitzer.de PLUS App kostenlos', True), ('[Clients Starlink] Support mural', True), ('Uber One: 12 meses sin costo al cancelar suscripción', True), ('Crunchyroll Lifetime Account für 3€', True), ('32 cursos de Udemy en español gratis', True), ('Apple TV : 3 mois offerts', False), ('Gratis Bildungsreise nach Berlin, Besuch Bundestag', True), ('Gewinnspiel: iPhone gewinnen', True)]: egal('écarté ' + t[:40], bool(v.NON.search(t)), x)
for t, x in [('Livraison gratuite dès 25 €', False), ('App kostenlos', True), ('Free shipping on orders', False), ('2 achetés, 1 offert', False), ('Memoria gratuit sur PC', True)]: egal('gratuit ' + t, v.gratuit(R(t)), x)
for t, x in [('Mini-Kreuzfahrt für 3,55€ statt 60€', 60.0), ('Appli offerte au lieu de 34,99 €', 34.99), ('Écran 27 pouces', None)]: egal('valeur ' + t, v.valeur(R(t)), x)
for t, x in [('3 mois offerts', 3), ('1 Jahr lang kostenlos', 12), ('Lifetime gratis', 999), ('GRATIS de por vida', 999), ('Écran', 0)]: egal('durée ' + t, v.duree(t), x)
# le sens des phrases : « sans carte » n'est pas « carte demandée »
for t, x in [('Kein kostenpflichtiges Abo, keine Kreditkarte und keine automatische Verlängerung.', 'non'), ('Bezahlung nur mit Kreditkarte.', 'oui'), ('Essai gratuit, sans carte bancaire.', 'non'), ('Une carte bancaire est demandée.', 'oui'), ('Rien de spécial.', None)]: egal('carte ' + t[:30], v.lu(v.CARTE, t), x)
for a, b, x in [('3 meses gratis de Apple TV', '3 mois sans Apple TV', False), ('3 meses gratis de Apple TV', '3 mois gratuits d’Apple TV', True), ('Kabine für 2', 'Taxi pour 2', False), ('Das sind 3,55 €', 'Cela fait 3,55 degrés', False), ('No credit card needed', 'Carte de crédit nécessaire', False), ('Gemini con acceso prioritario', 'Gémeaux avec accès prioritaire', False)]: egal('fidèle ' + b[:30], bool(v.fidele(a, b)), x)
an = time.gmtime(v.NOW).tm_year + 1
for t, x in [('buchbar bis 27.12.%d' % (an + 3), ''), ('Reisezeitraum bis 31.03.', '')]: egal('fin ' + t, v.jour(v.fin_lue(t)), x)
demain = time.gmtime(v.NOW + 20 * v.JOUR); mois = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()[demain.tm_mon - 1]
for t in ('gratis hasta el %d de %s con cupón' % (demain.tm_mday, mois), 'gültig bis zum %02d.%02d.%d' % (demain.tm_mday, demain.tm_mon, demain.tm_year), "valable jusqu'au %d/%02d" % (demain.tm_mday, demain.tm_mon)): egal('fin ' + t, v.jour(v.fin_lue(t)), time.strftime('%Y-%m-%d', demain))
# la même offre dans trois pays ne fait qu'une ligne ; 3 mois et 12 mois restent deux offres
autres = [R('Écran Samsung Odyssey %d' % i) for i in range(30)]
p = v.regrouper([R('3 mois Apple Music gratuits'), R('GRATIS 3 Meses de Apple Music', 'es'), R('3 Monate Apple Music kostenlos', 'de'), R('12 Monate Apple Music kostenlos', 'de')] + autres); egal('doublons', sorted(len(x) for x in p if 'Music' in x[0]['titre']), [1, 3])
# le même vol sur deux sites se confirme ; une erreur de prix ne se mêle pas à un autre vol vers la même ville
vols = ['Full service flights from Vienna to BANGKOK, Thailand from €478', 'Cheap full-service flights from Vienna to Bangkok, Thailand from €478', 'ERROR FARE Jeju, South Korea to Barcelona, Spain for only $317 USD roundtrip', 'Barcelona, Spain to New York, USA for only €335 roundtrip', 'Non stop flights from UK cities to BARBADOS from £410', 'Cheap flights from Spanish cities to SAN FRANCISCO from €332']
p = v.regrouper([R(t, 'en') for t in vols] + autres); egal('vols', sorted(len(x) for x in p if x[0]['trajet']), [1, 1, 1, 1, 2])
egal('trajets', [v.titre_vol(t, lambda l, x: '') for t in vols[2:]], ['Vol Jeju – Barcelona', 'Vol Barcelona – New York', 'Vol direct Royaume-Uni – Barbados', 'Vol Spain – San Francisco'])
egal('périodes', [v.periode(t) for t in ('Wide availability in March – September 2027', 'Limited availability from May to June 2027', 'February – May 2027 / September – November 2027', 'Posted December 23, 2026, 14:14')], ['mars – septembre 2027', 'mai – juin 2027', 'février – mai 2027, septembre – novembre 2027', ''])
egal('pages étrangères', [bool(re.search(v.AILLEURS, u)) for u in ('https://www.apple.com/au/apple-music/', 'https://www.apple.com/fr/apple-music/', 'https://www.amazon.de/x', 'https://www.dealabs.com/visit/threadmain/1', 'https://www.lidl.fr/c/uber-one')], [True, False, True, False, False])
print('%d faux' % len(faux) if faux else 'Tout est juste'); sys.exit(bool(faux))
