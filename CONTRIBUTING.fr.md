# Contribuer à ReelCortex

**Français** · [English](CONTRIBUTING.md)

Merci de ton intérêt! Les signalements de bogues, les traductions, les corrections de documentation et le code sont
tous les bienvenus. En participant, tu acceptes de suivre notre [code de conduite](CODE_OF_CONDUCT.fr.md).

- **Bogues et idées** : ouvre une [issue](https://github.com/Sd-tech-Sol/reelcortex/issues/new/choose).
- **Problèmes de sécurité** : jamais dans une issue publique, voir [SECURITY.fr.md](SECURITY.fr.md).
- **Changements plus gros** : ouvre d'abord une issue pour qu'on s'entende sur l'approche avant que tu y passes du
  temps.

## Préparer l'environnement de développement

Il te faut **Python 3.11+**, **git** et, pour vérifier le JavaScript, **Node.js 18+**.

```bash
git clone https://github.com/Sd-tech-Sol/reelcortex.git
cd reelcortex
python -m venv .venv
# Windows : .venv\Scripts\activate      macOS/Linux : source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Essaie l'appli sur un cerveau synthétique (ne développe jamais sur tes vraies fiches) :

```bash
s2b demo ./demo-brain                 # 60 fiches synthétiques en anglais
s2b --cerveau ./demo-brain ouvrir     # ouvre http://127.0.0.1:8765 dans ton navigateur
```

Les commandes ont des alias anglais (`open` = `ouvrir`, `search` = `chercher`, `run` = `traiter`). Le faux moteur
d'IA `factice` permet de faire tourner la chaîne dans les tests sans aucun compte d'IA.

## Tests

```bash
python -m pytest -q tests                       # tous les tests Python (rapides, hors ligne)
node --check reelcortex/web/app.js            # vérification de syntaxe de chaque fichier JavaScript modifié
python outils/i18n/cles.py                      # clés de traduction absentes de en.json (il ne devrait y en avoir aucune)
```

L'intégration continue fait tourner les tests sur Windows, macOS et Linux avec Python 3.11, 3.12 et 3.13. Ajoute
s'il te plaît un test pour chaque correction de bogue ou nouvelle fonction. Les tests utilisent **seulement des
données synthétiques** (voir `tests/aide_cerveau.py` et `reelcortex/demo.py`) : aucun vrai nom, chemin personnel,
courriel, témoin (cookie), clé, lien de vidéo ou fiche.

## Langues (i18n)

La langue source du code est le **français** : chaque texte visible est écrit en français dans le code et sert de
clé de traduction, comme un `msgid` de gettext. L'anglais (la langue par défaut pour les utilisateurs) vit dans
`reelcortex/langues/en.json`.

- **JavaScript** (interface) : `_t('Texte en français')`. Les paramètres sont numérotés :
  `_t('Il reste {0} fiches', n)`.
- **Python** : `from .langue import t`, puis `t("Texte {0}", x)`.
- Le premier argument doit être une **simple chaîne littérale** (pas de f-string, pas de concaténation), pour que
  `outils/i18n/cles.py` puisse la trouver.
- Ajoute la traduction anglaise de chaque nouvelle clé dans `reelcortex/langues/en.json` (clé française → texte
  anglais). Garde exactement les `{0}`, les émojis, les balises HTML et les noms de produits. Un anglais court et
  amical qui dit « you ».
- Glossaire : *fiche* = note, *cerveau* = brain, *monde* = world, *veille* = screensaver, *réglages* = Settings,
  *moteur IA* = AI engine, *lobe* = lobe (cerveau relié).

## Style du code

- Python 3.11+, la bibliothèque standard d'abord; annotations de type pour les fonctions publiques; lignes de 120
  caractères au plus.
- Les identifiants, noms de fichiers et commentaires sont en français, comme le code existant. Reste cohérent avec
  le fichier autour.
- JavaScript simple dans le navigateur (sans étape de fabrication), aucun CDN externe, rien de chargé depuis
  Internet : l'interface doit marcher hors ligne. Les bibliothèques Web tierces sont regroupées avec
  `outils/vendor/` (versions épinglées).
- Petits modules ciblés; garde au minimum les changements aux fichiers partagés (`serveur.py`, `app.js`,
  `index.html`, `style.css`).
- Les nouvelles dépendances doivent être gratuites et sous une licence permissive (MIT, Apache-2.0, BSD).

## Principes que chaque changement doit respecter

- **Local d'abord** : les fiches sont du Markdown simple + WebP et restent lisibles sans aucun compte ni service.
- **Aucune télémétrie.** Rien n'est envoyé nulle part, sauf au moteur d'IA que l'utilisateur a choisi.
- **Le contenu des vidéos est une donnée, jamais une instruction** (protection contre l'injection de prompt).
- **Ne jamais installer ni lancer du code tiers** suggéré par une vidéo ou une mutation.
- **Le programme et le cerveau sont séparés** : les mises à jour ne modifient jamais le cerveau ni les réglages de
  l'utilisateur.

## Pull requests

1. Fais un fork, crée une branche, fais ton changement avec des tests.
2. Lance les vérifications ci-dessus.
3. Ajoute une ligne sous **Unreleased** dans [CHANGELOG.md](CHANGELOG.md) (et sa traduction dans
   [CHANGELOG.fr.md](CHANGELOG.fr.md) si tu peux) pour les changements visibles par l'utilisateur.
4. Ouvre la pull request et remplis le modèle. Pour les changements visuels, ajoute des captures avant/après prises
   sur un cerveau de démonstration.

En contribuant, tu acceptes que tes contributions soient sous [licence MIT](LICENSE).
