<div align="center">

<img src="reelcortex/web/logo-256.png" alt="Logo de ReelCortex" width="120">

# ReelCortex

**Le deuxième cerveau libre (open source) pour les vidéos courtes.** ReelCortex transforme les Reels Instagram,
TikTok et Shorts YouTube que tu gardes « pour plus tard » en fiches Markdown cherchables, affichées dans un graphe
de connaissances 3D lumineux à explorer.

Recettes avec quantités, techniques pas à pas avec images, astuces avec les commandes exactes : plus besoin de revoir
la vidéo. Local d'abord, privé, compatible Obsidian, propulsé par Whisper et l'IA de ton choix (Ollama, Claude, Codex).

[![CI](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml/badge.svg)](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml)
[![Licence : MIT](https://img.shields.io/badge/licence-MIT-9b7bff.svg)](LICENSE)

[Site](https://sd-tech-sol.github.io/reelcortex/?lang=fr) ·
[Installation](#installation) ·
[Fonctions](#fonctions) ·
[FAQ](#faq) ·
[English](README.md) · **Français**

![ReelCortex : tes vidéos courtes en graphe de connaissances 3D lumineux qui tourne](docs/images/demo.webp)

</div>

## Pourquoi

Tu t'envoies une recette, un nœud de camping, un truc de sécurité informatique ou un nouvel outil d'IA « pour plus
tard »… et tu ne le retrouves jamais. ReelCortex regarde ces vidéos pour toi, écrit une fiche claire pour chacune,
la range au bon endroit et efface la vidéo. Une fiche pèse de 5 à 200 Ko au lieu de 5 à 30 Mo : mille vidéos
tiennent dans environ 100 Mo.

Tout reste sur ton ordi, en fichiers Markdown avec de petites images WebP : lisibles dans n'importe quel éditeur,
dans [Obsidian](https://obsidian.md), sur ton téléphone ou par un agent IA de programmation.

## Captures

| | |
|---|---|
| ![Le cerveau en 3D : chaque point lumineux est une fiche](docs/images/brain_3d.png) | ![Le même cerveau en 2D](docs/images/brain_2d.png) |
| **Le cerveau.** Chaque neurone est une fiche, les régions sont les catégories, les synapses relient les fiches proches. | **Vue 2D.** Plus légère et plus claire, idéale sur un petit ordi. |
| ![Une fiche : ingrédients avec quantités et étapes](docs/images/note.png) | ![L'atlas spatial : une étoile par catégorie](docs/images/atlas.png) |
| **Une fiche.** Ingrédients avec quantités, étapes, source; valeurs estimées marquées ≈. | **L'atlas spatial.** Tes catégories en étoiles dans un ciel profond, autour de l'étoile de ton cerveau. |
| ![Une catégorie en système solaire](docs/images/atlas_system.png) | ![Pose-toi sur une planète : un monde à blocs avec l'arbre de la connaissance](docs/images/atlas_planet.png) |
| **Une catégorie = un système solaire.** Chaque planète est une sous-catégorie. | **Pose-toi sur une planète.** Un monde à blocs : entre dans une bâtisse pour aller dans son monde; l'arbre de la connaissance ouvre des portails vers tes autres catégories. |
| ![L'ouverture : ton cerveau, une étoile au loin](docs/images/opening.png) | ![50 styles de ciel pour l'atlas](docs/images/atlas_styles.png) |
| **L'ouverture.** Ton cerveau, une étoile au loin : clique ou zoome pour plonger dans l'atlas. | **50 styles de ciel.** Réaliste, nébuleuse, galaxie, constellation ou cerveau, en 10 palettes. |
| ![Le monde cuisine](docs/images/world_kitchen.png) | ![Le monde Forêt](docs/images/world_forest.png) |
| **Monde cuisine.** Les postes se débloquent au fil des recettes. | **Forêt.** Feu, abri, eau, nœuds : tes savoirs de plein air. |
| ![La salle des serveurs](docs/images/world_server_room.png) | ![Le labo](docs/images/world_lab.png) |
| **Salle des serveurs.** Tes fiches de cybersécurité prennent vie. | **Labo.** IA et techno, chaque fiche à son poste. |
| ![Ambiances et scènes](docs/images/appearance.png) | ![Appareils reliés : jumeler un téléphone ou un autre ordi](docs/images/devices.png) |
| **Plus de 50 ambiances et scènes.** Un cerveau à ton image. | **Appareils reliés.** Jumelle un téléphone ou un autre PC sur ton Wi-Fi. |
| ![Réglages](docs/images/settings.png) | <img src="docs/images/phone.png" alt="Le compagnon téléphone" width="260"> |
| **Réglages.** Moteur d'IA, langue, mises à jour. | **Compagnon téléphone.** Parcours ton cerveau, envoie des vidéos depuis ton téléphone. |

## Fonctions

- **Des fiches à l'image de la vidéo.** Les *recettes* ont leurs ingrédients avec quantités (celles estimées sont
  marquées **≈**). Les *techniques* (nœud, abri, réparation) ont des étapes numérotées, chacune avec son image. Les
  *astuces, outils et informations* ont l'essentiel, les commandes et noms exacts, et un encadré **« À vérifier »**
  quand une affirmation est douteuse.
- **Une recherche qui te comprend.** Elle ignore les accents et les pluriels simples, et fouille titres, mots-clés,
  synonymes (« bâche » trouve « tarp »), questions types et texte complet.
- **Un cerveau qui grandit.** Il commence par une cellule et grandit à chaque vidéo : régions, synapses, stades,
  ligne du temps de l'évolution, et neurones qui naissent en direct pendant le traitement.
- **Mondes et atlas.** Chaque catégorie a sa pièce en 3D (cuisine, forêt, salle de serveurs, labo, atelier, jardin…)
  et sa planète dans l'atlas spatial.
- **Veille.** Un cerveau plein écran qui danse au son de la musique de ton ordi.
- **File d'apprentissage facile.** Colle des liens ou glisse des vidéos et des exports Messenger n'importe où sur la
  page. Voies parallèles, tri rapide, doublons détectés, messages d'erreur clairs avec un bouton *Réessayer*.
- **Cerveaux reliés.** Affiche un autre cerveau ou un dossier comme *lobe* du tien, en lecture seule.
- **Compagnon téléphone.** Jumelle ton téléphone par code QR sur le réseau de la maison.
- **Ton IA, ton choix.** Claude Code, Codex, l'API Anthropic ou un modèle Ollama 100 % local.
- **S'améliorer, en sécurité.** Quand une vidéo montre un outil ou une idée utile, le cerveau peut proposer une
  *mutation*. Dépôts et paquets cités passent d'abord par un *système immunitaire*. Une mutation d'apparence
  s'essaie et s'annule; une mutation d'outil passe au **labo** : ton agent d'IA (Claude Code, Codex) la code dans une
  copie du programme, les changements sont contrôlés et les tests roulent dans un conteneur isolé (Docker Desktop ou
  Podman, sans réseau). Tu lis le diff avant de l'intégrer (ou de l'annuler plus tard), dans une copie git, un dossier
  source ou une version installée (uv, pipx, pip). Rien n'est jamais installé ni lancé sur ton ordi sans toi.
- **Anglais et français**, selon la langue de ton système.

## Comment ça marche

```mermaid
flowchart LR
    A["Lien ou fichier vidéo"] --> B["yt-dlp<br/>téléchargement temporaire"]
    B --> C["Whisper<br/>voix → texte, sur ton ordi"]
    B --> D["Images clés<br/>1 par seconde, doublons retirés"]
    C --> E["Moteur IA de ton choix<br/>Claude Code · Codex · API · Ollama"]
    D --> E
    E --> F["Fiche Markdown + images WebP"]
    F --> G[("Dossier de ton cerveau")]
    G --> H["Index de recherche"]
    G --> I["Cerveau 3D · atlas · mondes"]
```

La vidéo est effacée une fois la fiche écrite. Chaque fiche garde le lien vers la vidéo d'origine et son créateur.

## Installation

ReelCortex est une application complète sur **Windows, macOS et Linux**. Les téléphones sont des compagnons d'un
ordinateur (voir [Téléphones](#téléphones)).

Il faut : un ordinateur 64 bits, environ **2 Go** d'espace libre (le modèle de reconnaissance vocale se télécharge une
fois, environ 500 Mo) et idéalement 8 Go de mémoire vive. Python et ffmpeg sont gérés pour toi.

### Windows

**Option 1 : installeur.** Télécharge `ReelCortex-<version>-setup.exe` depuis la
[dernière version](https://github.com/Sd-tech-Sol/reelcortex/releases/latest) et lance-le (pas besoin d'être
administrateur).

**Option 2 : une commande.** Ouvre **PowerShell** et colle :

```powershell
irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex
```

> Le programme n'est pas encore signé. Si Windows affiche « Windows a protégé votre ordinateur », clique sur
> **Informations complémentaires → Exécuter quand même**. Tu peux comparer le fichier avec `SHA256SUMS.txt` de la
> version.

### macOS

Ouvre **Terminal** et colle :

```bash
curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh
```

> Pas encore signé : si macOS bloque le lanceur, fais un clic droit → **Ouvrir**, ou autorise-le dans
> *Réglages Système → Confidentialité et sécurité*.

### Linux

```bash
curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh
```

Testé sous Ubuntu. Les autres distributions avec une glibc récente devraient fonctionner.

<details>
<summary><b>Tu préfères lire un script avant de le lancer ?</b> (bonne habitude)</summary>

```bash
curl -fsSLO https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh
less install.sh
sh install.sh
```

Sous Windows : `irm …/install.ps1 -OutFile install.ps1`, lis-le, puis `powershell -ExecutionPolicy Bypass -File install.ps1`.
</details>

<details>
<summary><b>Depuis le code</b> (développeurs)</summary>

```bash
git clone https://github.com/Sd-tech-Sol/reelcortex.git
cd reelcortex
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -e ".[dev]"
s2b demo ./cerveau-demo && s2b --cerveau ./cerveau-demo ouvrir
```

Voir [CONTRIBUTING.md](CONTRIBUTING.md) (en anglais).
</details>

### Mises à jour

L'application affiche sa version et peut vérifier la dernière version publiée sur ce dépôt. Clique sur
**Mettre à jour** quand il y en a une. Une mise à jour ne remplace que le programme : **ton cerveau et tes réglages
ne sont jamais touchés**. La vérification se désactive dans les Réglages.

## Premiers pas

1. Ouvre **ReelCortex** (raccourci du Bureau ou menu Démarrer, ou `s2b ouvrir` dans un terminal). Ton navigateur
   s'ouvre sur `http://127.0.0.1:8765`.
2. La première fois, un petit assistant te demande où ranger ton cerveau et quel moteur IA utiliser (avec un bouton
   **Tester**).
3. Clique sur **+ Apprendre**, colle des liens (ou glisse des vidéos) et regarde la file avancer : chaque vidéo
   devient une fiche et un nouveau neurone.
4. Cherche depuis la barre du haut, clique sur un neurone pour lire sa fiche, explore l'atlas et les mondes.

Simple curiosité ? `s2b demo` crée un cerveau de 60 fiches synthétiques (en anglais) à explorer.

<details>
<summary><b>Ligne de commande</b></summary>

```text
s2b ouvrir                  ouvrir le cerveau visuel dans le navigateur
s2b ajouter <lien|fichier>  ajouter des vidéos à la file
s2b traiter [--limite 5]    traiter ce qui attend
s2b chercher noeud bache    chercher dans tes fiches
s2b importer <export.zip>   importer les liens d'un export Facebook/Messenger
s2b demo [dossier]          créer un cerveau de démonstration synthétique
s2b --help                  toutes les commandes
```
</details>

<details>
<summary><b>Veille : son de l’ordi et plein écran sur tous les écrans</b></summary>

La veille peut suivre la musique qui joue sur l’ordi : sous Windows (WASAPI) et Linux (PulseAudio/PipeWire). Sur
Mac, utilise le micro ou le son d’un onglet. Pour un vrai plein écran sur tous tes écrans d’un coup, applique la
politique Chrome/Edge de ton système dans `outils/chrome/` (`.reg` sous Windows, `linux/`, `macos/`).
</details>

## Téléphones

Les téléphones (iPhone et Android) sont des **compagnons** d'un ordinateur de la maison. Le gros du travail
(téléchargement, transcription, IA) demande un ordinateur.

1. Sur l'ordinateur : **Réglages → Appareils**, active **Appareils reliés**.
2. Scanne le **code QR** avec ton téléphone, sur le même Wi-Fi.
3. Ajoute la page à ton écran d'accueil : elle s'utilise comme une appli.

Depuis le téléphone, tu parcours et cherches ton cerveau, lis tes fiches et envoies des vidéos à l'ordinateur
(Android : menu *Partager*; iPhone : un Raccourci iOS). Les appareils reliés sont **désactivés par défaut**, limités au
réseau local et aux appareils jumelés, et un jumelage se révoque à tout moment.

## Moteurs IA et coût

ReelCortex est gratuit. Il utilise **ton** abonnement ou **ta** clé d'IA, ou un modèle entièrement local. Tu
choisis dans les Réglages.

| Moteur | Ce qu'il te faut | Coût | Où vont tes données |
|---|---|---|---|
| **Claude Code** (par défaut) | Un forfait Claude qui inclut Claude Code, et Claude Code installé | Compris dans l'usage de ton forfait | Images choisies, transcription et métadonnées envoyées à Anthropic |
| **Codex** | Un forfait ChatGPT qui inclut Codex, et Codex installé | Compris dans l'usage de ton forfait | Pareil, vers OpenAI |
| **API Anthropic** | Une clé API | À l'usage (facturé par Anthropic) | Pareil, vers Anthropic |
| **Ollama** | [Ollama](https://ollama.com) et un modèle de vision | Gratuit | **Rien ne quitte ton ordi** |

La transcription (Whisper) se fait toujours sur ton ordi. Quand un abonnement atteint sa limite d'usage, la file peut
se mettre en pause et reprendre plus tard d'elle-même.

## Confidentialité

- **Local d'abord.** Tes fiches sont des fichiers sur ton ordi. Pas de compte, pas de nuage, aucun serveur à nous.
- **Aucune télémétrie, aucune statistique.** La seule requête automatique est la vérification des mises à jour,
  désactivable.
- **Seul le moteur IA que tu choisis** reçoit ce qu'il faut pour écrire une fiche. Avec Ollama, rien ne sort de ta
  machine.
- **Tes secrets restent à toi.** Clés API et cookies sont rangés dans tes réglages personnels, jamais dans le cerveau.
- **Fermé par défaut.** L'application n'écoute que `127.0.0.1`, sauf si tu actives les appareils reliés.

Détails et modèle de menace : [SECURITY.md](SECURITY.md) (en anglais).

## Plateformes

| Fonction | Windows | Linux | macOS | Téléphone |
|---|---|---|---|---|
| Cerveau 3D/2D, atlas, mondes, recherche | ✅ | ✅ | ✅ | ✅ 2D par défaut, 3D si l'appareil suit |
| Ajouter des vidéos | ✅ | ✅ | ✅ | Partager → envoyé à l'ordi jumelé |
| Moteur IA (Claude Code, Codex, API, Ollama) | ✅ | ✅ | ✅ | Par l'ordi jumelé |
| Veille au son de l'ordi | ✅ (WASAPI) | ✅ (PulseAudio/PipeWire) | Micro ou onglet seulement, sauf outil en plus (BlackHole) | Micro seulement |
| Veille plein écran multi-écrans | ✅ (politique `.reg`) | ✅ (politique Chrome JSON, `sudo`) | ✅ (profil / `defaults`), non testé | Un écran |
| Partage direct depuis l'appli vidéo | — | — | — | Android : menu *Partager* · iPhone : Raccourci iOS |
| Installation | Installeur `.exe` ou une commande | Une commande | Une commande | Lien ou QR depuis l'ordi |

macOS et iPhone n'ont pas encore été testés par les mainteneurs sur de vrais appareils (les tests tournent sur macOS
dans l'intégration continue). Tes retours sont les bienvenus.

## Langue

ReelCortex parle **anglais** et **français**. Par défaut, il suit la langue de ton système (sinon l'anglais);
change-la quand tu veux dans **Réglages → Langue**. Les fiches s'écrivent dans la langue que tu choisis, séparément de
l'interface. Les fiches existantes ne sont jamais traduites ni modifiées sans ta demande.

## FAQ

<details>
<summary><b>C'est vraiment gratuit ?</b></summary>

Oui, l'application est gratuite et libre (MIT). La partie IA utilise ton propre abonnement ou ta clé, ou Ollama,
gratuit, sur ton ordi.
</details>

<details>
<summary><b>De quelles plateformes puis-je apprendre ?</b></summary>

Tout ce que [yt-dlp](https://github.com/yt-dlp/yt-dlp) peut télécharger pour ton compte : reels Facebook et
Instagram, shorts YouTube, TikTok… Tu peux aussi déposer des fichiers vidéo que tu as déjà. Les plateformes changent
souvent : si les téléchargements échouent, mets à jour le téléchargeur avec `s2b maj` (ou l'application).
</details>

<details>
<summary><b>Certaines vidéos disent « connectez-vous pour voir ».</b></summary>

Dans les Réglages, yt-dlp peut utiliser la session de ton navigateur (Firefox marche le mieux sous Windows) ou un
fichier `cookies.txt`. Les cookies restent dans tes réglages personnels, jamais dans le cerveau.
</details>

<details>
<summary><b>Puis-je récupérer les reels que je me suis envoyés sur Messenger ?</b></summary>

Oui. Télécharge tes données Facebook (Messages, format JSON), puis glisse le ZIP dans l'application ou lance
`s2b importer export.zip`. Tous les liens de vidéos sont ajoutés à la file, sans doublons.
</details>

<details>
<summary><b>Ça marche avec Obsidian ?</b></summary>

Oui. Un cerveau est un dossier de fiches Markdown avec entête et liens d'images relatifs. Ouvre-le comme coffre
Obsidian, synchronise-le avec Syncthing ou un nuage, ou pose tes questions à Claude Code / Codex dans le dossier (il
contient un `AGENTS.md` qui leur explique comment chercher).
</details>

<details>
<summary><b>Ça prend combien de place ?</b></summary>

Une fiche pèse de 5 à 200 Ko. L'application, son environnement Python et le modèle de voix prennent environ 2 Go.
</details>

<details>
<summary><b>Ça marche sur un vieil ordi ?</b></summary>

Oui : la transcription est plus lente, et tu peux utiliser la vue 2D (`?2d`) ou couper la lueur (`?sanslueur`). Le
modèle Whisper `base` est plus rapide que `small` (par défaut).
</details>

<details>
<summary><b>Une mise à jour peut-elle effacer mes fiches ?</b></summary>

Non. Le programme et le cerveau sont séparés : les mises à jour et la désinstallation ne touchent jamais au dossier
de ton cerveau ni à tes réglages.
</details>

## Avis juridique

ReelCortex est un outil personnel pour **te souvenir de ce que tu as appris**. Tu es responsable de l'usage que tu
en fais :

- **Respecte les conditions d'utilisation** des plateformes. Certaines interdisent le téléchargement de leurs vidéos.
- **Respecte les droits des créateurs.** Chaque fiche garde le lien et le nom du créateur d'origine. Ne republie pas
  les fiches, transcriptions ou images comme ton propre contenu.
- **Usage personnel.** L'application sert à prendre des notes pour soi.
- ReelCortex est un projet indépendant, **sans lien, approbation ni commandite** de Meta (Facebook, Instagram,
  Messenger), TikTok, YouTube ou Google, Anthropic, OpenAI ou Ollama. Les noms de produits appartiennent à leurs
  propriétaires.
- Une fiche écrite par une IA peut se tromper. Vérifie à la source tout ce qui compte (santé, sécurité, droit, argent).
- Rien ici ne constitue un avis juridique.

Le logiciel est fourni « tel quel », sans garantie d'aucune sorte (voir la [licence](LICENSE)).

## Contribuer

Signalements de bogues, traductions, idées et pull requests sont les bienvenus : voir
[CONTRIBUTING.md](CONTRIBUTING.md) et notre [code de conduite](CODE_OF_CONDUCT.md). Une faille de sécurité ? Suis
[SECURITY.md](SECURITY.md).

Les changements sont listés dans le [CHANGELOG](CHANGELOG.md).

## Licence

[MIT](LICENSE) © 2026 Sd-tech-Sol
