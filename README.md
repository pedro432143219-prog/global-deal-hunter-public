# Global Deal Hunter

Une veille mondiale des bons plans, en français, qui tourne seule. Elle ne demande ni clé, ni compte, ni abonnement.

- **La recherche** : quatre fois par jour, à partir de 6 h, 12 h, 17 h et 21 h (heure de Paris), GitHub lance `autonome/veille.py`. GitHub démarre parfois avec des heures de retard : un contrôle passe donc toutes les heures, et le premier qui trouve une recherche due la lance. Le programme lit les communautés de bons plans de douze pays et des sites de voyages et de logiciels (la liste est au pied de la fiche), garde les offres fortes des 30 derniers jours, rouvre leurs pages, traduit et réécrit `autonome/offres.json`.
- **Le widget** : l'app gratuite [Scriptable](https://apps.apple.com/fr/app/scriptable/id1405459188) l'affiche sur l'iPhone. Un appui ouvre la fiche complète d'une offre. Une notification signale chaque nouvelle offre exceptionnelle.

## Installer le widget

1. Installer [Scriptable](https://apps.apple.com/fr/app/scriptable/id1405459188), puis l'ouvrir et toucher **+**.
2. Coller le texte de [`autonome/chargeur.js`](autonome/chargeur.js), puis toucher **▶** et accepter les notifications.
3. Ajouter un widget Scriptable à l'écran d'accueil. Le toucher longuement, choisir **Modifier le widget**, puis **Script** et « Global Deal Hunter ».

Le widget prend ensuite tout seul ses nouvelles versions et ses nouvelles offres.

## Comment une offre est notée

Aucune intelligence artificielle : des règles fixes choisissent les offres. Le score sur 100 additionne six contrôles : annonce active (25), vue dans plusieurs pays ou sites (20), très bien notée par les utilisateurs (20), vendeur connu (15), prix normal indiqué (10), lien ouvert (10). Il s'arrête à 95. « Très bien notée » s'appuie sur la popularité donnée par les votes des membres (en degrés, ou en votes sur OzBargain, Cheapies et Slickdeals) ; une app sous 3,5/5 sur l'App Store perd ces points. Le texte des commentaires est montré, mais il ne compte pas : des règles fixes le comprennent mal. YouTube n'est pas lu : [ses règles](https://developers.google.com/youtube/terms/developer-policies-guide) interdisent de calculer une note à partir de ses données. Si moins de six sites répondent, rien n'est changé.

Un voyage dont le prix normal n'est pas connu n'est gardé que dans deux cas : les membres d'un site français l'ont plébiscité, ou deux sites annoncent le même tarif. Un vol annoncé bien moins cher ailleurs pour la même période laisse sa place. Une offre vue seulement à l'étranger doit pouvoir servir depuis la France.

PartirOù donne le prix moyen de ses vols au départ de France. Un de ces vols est gardé s'il coûte au plus la moitié de ce prix et s'il est proche du plus bas prix relevé pour ce mois. Il reste « non vérifié » tant qu'un second site n'annonce pas le même tarif.

Certains sites ne servent qu'à confirmer les offres des autres : ceux dont le traducteur ne connaît pas la langue (Pologne, Pays-Bas), et les simples listes de logiciels offerts. Deux sites de la même maison comptent pour un seul.

Les règles que chaque site donne aux robots (`robots.txt`) sont relues à chaque recherche : si un site ne veut plus être lu, il ne l'est plus.

Les textes sont de courts extraits des annonces, avec leur lien. La traduction est automatique : l'annonce d'origine fait foi. La ligne « Bourse » est une information, pas un conseil.

## Si les offres ne se renouvellent plus

Il n'y a rien à surveiller : l'iPhone prévient si la recherche est arrêtée depuis 3 jours. Dans ce cas :

1. Ouvrir la page [Veille des bons plans](https://github.com/pedro432143219-prog/global-deal-hunter-public/actions/workflows/veille.yml), connecté au compte GitHub de ce projet.
2. Si un bandeau dit que la veille est désactivée, toucher **Enable workflow**.
3. Toucher **Run workflow**, puis le bouton vert. Les offres reviennent en quelques minutes.
4. Si une croix rouge s'affiche, un site a sans doute changé ses pages. Toute personne qui programme peut corriger `autonome/veille.py` : les contrôles ci-dessous disent si tout est juste.

Un site illisible est ignoré, et la recherche continue avec les autres. Un passage manqué est sans effet : le suivant le remplace.

## Fichiers

| Fichier | Rôle |
|---|---|
| `autonome/offres.json` | Les offres, réécrites à chaque passage |
| `autonome/veille.py` | La recherche : lecture, tri, contrôles, rédaction |
| `autonome/widget.js`, `autonome/chargeur.js` | Le widget et sa fiche, puis le texte à coller une fois dans Scriptable : il installe le widget sous son nom |
| `autonome/traducteur/` | La traduction : le moteur Bergamot de Firefox et les modèles de Mozilla (licence MPL 2.0), téléchargés et contrôlés par `installer.sh`, jamais gardés ici |
| `autonome/essais.py`, `autonome/essai_widget.mjs`, `autonome/essai_chargeur.mjs` | Les contrôles |
| `.github/workflows/veille.yml` | L'horaire |

```sh
python3 autonome/essais.py                                         # « Tout est juste »
sh autonome/traducteur/installer.sh                                # une fois, pour traduire
python3 -I autonome/veille.py --profond 3 --sortie /tmp/o.json     # une vraie recherche
node autonome/essai_widget.mjs autonome/offres.json /tmp/images    # dessine le widget et signale ce qui dépasse
node autonome/essai_chargeur.mjs                                   # « Installation juste »
```
