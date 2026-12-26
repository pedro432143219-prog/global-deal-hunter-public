# Global Deal Hunter

Une veille mondiale des bons plans, en français, qui tourne seule. Elle ne demande ni clé, ni compte, ni abonnement.

- **La recherche** : GitHub lance `autonome/veille.py` matin et soir, vers 6 h 23 et 17 h 37 (heure de Paris), avec parfois du retard. Le programme lit 11 sites de bons plans, garde les offres fortes des 30 derniers jours, rouvre leurs pages, traduit et réécrit `autonome/offres.json`.
- **Le widget** : l'app gratuite [Scriptable](https://apps.apple.com/fr/app/scriptable/id1405459188) l'affiche sur l'iPhone. Un appui ouvre la fiche complète d'une offre. Une notification signale chaque nouvelle offre exceptionnelle.

## Installer le widget

1. Installer [Scriptable](https://apps.apple.com/fr/app/scriptable/id1405459188), puis l'ouvrir et toucher **+**.
2. Coller le texte de [`autonome/chargeur.js`](autonome/chargeur.js), puis toucher **▶** et accepter les notifications.
3. Ajouter un widget Scriptable à l'écran d'accueil. Le toucher longuement, choisir **Modifier le widget**, puis **Script** et « Global Deal Hunter ».

Le widget prend ensuite tout seul ses nouvelles versions et ses nouvelles offres.

## Comment une offre est notée

Aucune intelligence artificielle : des règles fixes choisissent les offres. Le score sur 100 additionne six contrôles : annonce active (25), vue dans plusieurs pays ou sites (20), très bien notée (20), vendeur connu (15), prix normal indiqué (10), lien ouvert (10). Il s'arrête à 95. Si moins de quatre sites répondent, rien n'est changé.

Les textes sont de courts extraits des annonces, avec leur lien. La traduction est automatique : l'annonce d'origine fait foi. La ligne « Bourse » est une information, pas un conseil.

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
