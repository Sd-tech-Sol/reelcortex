<div align="center">

<img src="reelcortex/web/logo-256.png" alt="Logo de ReelCortex" width="96">

# ReelCortex

### Tout ce que tu voulais apprendre, sans avoir à trouver le temps.

Le deuxième cerveau libre (open source) qui regarde et lit pour toi. Garde un Reel, un cours de deux heures ou un PDF
« pour plus tard » : ReelCortex en fait une fiche claire et cherchable, et l'allume comme un point dans un cerveau 3D
que tu peux explorer. Local d'abord et privé : des fichiers Markdown, sur ton ordinateur.

[![Télécharger](https://img.shields.io/github/v/release/Sd-tech-Sol/reelcortex?label=T%C3%A9l%C3%A9charger&style=for-the-badge&color=7c5cff&logo=github)](https://github.com/Sd-tech-Sol/reelcortex/releases/latest)
[![Démo en direct](https://img.shields.io/badge/D%C3%A9mo_en_direct-rien_%C3%A0_installer-2dd4bf?style=for-the-badge&logo=googlechrome&logoColor=white)](https://sd-tech-sol.github.io/reelcortex/demo/?lang=fr)
[![Bande-annonce](https://img.shields.io/badge/Bande--annonce-1:36-ec4899?style=for-the-badge&logo=youtube&logoColor=white)](https://sd-tech-sol.github.io/reelcortex/tutorials/fr/#ep-trailer)

[![CI](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml/badge.svg)](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml)
![Python 3.11–3.13](https://img.shields.io/badge/python-3.11_|_3.12_|_3.13-3776ab?logo=python&logoColor=white)
![Windows · macOS · Linux](https://img.shields.io/badge/Windows_·_macOS_·_Linux-555)
[![Licence : MIT](https://img.shields.io/badge/licence-MIT-9b7bff.svg)](LICENSE)
![Français · English](https://img.shields.io/badge/FR_·_EN-555)

<img src="docs/images/brain_preview.webp" alt="L'ouverture de ReelCortex : le cerveau 3D naît point par point, un point par fiche, puis tourne pour montrer ses régions" width="100%">

[Site](https://sd-tech-sol.github.io/reelcortex/?lang=fr) ·
[Tutoriels](https://sd-tech-sol.github.io/reelcortex/tutorials/fr/) ·
[Installation](#installation) ·
[Fonctions](#fonctions) ·
[Sous le capot](#sous-le-capot) ·
[FAQ](#faq) ·
[English](README.md) · **Français**

</div>

<table>
<tr>
<td width="33%" valign="top"><b>🎬 Toute vidéo, toute durée</b><br>Reels, TikTok, Shorts, YouTube, documentaires, cours, ou le MP4 que tu as déjà. Les longues sont lues au complet, partie par partie.</td>
<td width="33%" valign="top"><b>📄 Les documents aussi</b><br>PDF, Word et OpenDocument, page par page, avec les images utiles et les numéros de page.</td>
<td width="33%" valign="top"><b>🧠 Un cerveau à explorer</b><br>Chaque fiche est un point lumineux dans un vrai cerveau humain en 3D, une région par sujet. Un tableau, un graphe et un atlas sont à un clic.</td>
</tr>
<tr>
<td valign="top"><b>🔒 À toi, et privé</b><br>Du Markdown sur ton disque, sans compte ni télémétrie. La transcription se fait sur ton ordinateur; l'IA, tu la choisis, jusqu'au 100 % hors ligne.</td>
<td valign="top"><b>🔗 Tes autres seconds cerveaux</b><br>Relie un coffre Obsidian ou n'importe quel dossier : lu sur place, jamais modifié, cherché avec le reste.</td>
<td valign="top"><b>☁️ Téléphone, portable, nuage</b><br>Un compagnon téléphone qui marche hors ligne, un 2e ordinateur tenu à jour, et une sauvegarde chiffrée dans ton propre nuage.</td>
</tr>
</table>

**Nouveau ici?** Regarde la [bande-annonce de 1:36 et 18 courts guides](https://sd-tech-sol.github.io/reelcortex/tutorials/fr/)
(sous-titres français et anglais), essaie la [démo en direct](https://sd-tech-sol.github.io/reelcortex/demo/?lang=fr)
dans ton navigateur, ou fais la [visite guidée de l'Atlas](https://sd-tech-sol.github.io/reelcortex/atlas-immersif.html).

## Pourquoi

Tu gardes une recette, un nœud de camping, un truc de sécurité informatique, un documentaire de deux heures, un cours
ou un PDF « pour plus tard »… et tu ne le retrouves jamais. ReelCortex les regarde et les lit pour toi, écrit une fiche
claire pour chacun, la range au bon endroit et te la fait retrouver en quelques secondes. Une fiche pèse en général
moins de 200 Ko au lieu de 5 à 30 Mo pour une vidéo courte (ou des centaines de Mo pour un documentaire) : mille fiches
tiennent dans environ 100 Mo.

## Ce que tu peux lui donner

| Tu lui donnes | Ce que fait ReelCortex | Ce que la fiche garde |
|---|---|---|
| Un lien de vidéo courte (Reel, TikTok, Short) | La télécharge un moment, transcrit la voix sur ton ordinateur, choisit des images clés, fait écrire la fiche par ton IA | Le lien bien visible, le créateur, la durée |
| Un lien de vidéo longue (YouTube, documentaire, cours, conférence) | Pareil, en 480p au plus après 20 minutes; une longue transcription est lue par parties, puis une seule fiche est écrite à partir de toutes, avec plus d'images | Le lien, le créateur, la durée, la date de publication; des sections avec des repères comme `[12:30]` |
| Un fichier vidéo (MP4, AVI, MKV, MOV…) | Pareil, sans rien télécharger | Le nom du fichier, sa durée et son poids, la date d'ajout |
| Un document (PDF, Word, OpenDocument) | Lit le texte page par page et les images contenues dans un PDF; un long document est lu par parties | Le nom du fichier, le nombre de pages, la date; des repères comme `[p. 4]` |
| Un prompt ou un skill à toi (texte collé, `.md`, `.prompt`, un `SKILL.md`, un paquet `.skill`) | Ton IA choisit son genre et son domaine dans la boîte à outils IA (un existant ou un nouveau) et écrit un court mode d'emploi; le texte lui-même n'est jamais réécrit, installé ni exécuté | À quoi il sert, quand et comment t'en servir, ce qu'il faut remplir avant, un exemple, et le texte exact |
| Un export Messenger ou Facebook | Trouve tous les liens de vidéo qu'il contient et les met dans la file | (chaque lien devient sa propre fiche) |
| Un dossier que tu as déjà (coffre Obsidian, notes, documents) | Le relie en lecture seule : indexé et cherchable, jamais déplacé ni modifié | (tes fichiers restent tels quels) |

## Tout reste sur ton ordinateur

- **Tes fiches sont de simples fichiers, dans un dossier que tu choisis.** Du Markdown avec de petites images WebP, un
  dossier par domaine. Ouvre-les dans n'importe quel éditeur ou dans [Obsidian](https://obsidian.md), sauvegarde-les en
  copiant le dossier, synchronise-les comme tu veux. Désinstaller ReelCortex les laisse où elles sont.
- **Une copie dans ton propre nuage, si tu veux.** Réglages › Essentiel › *Sauvegarde dans le nuage* : choisis ton
  dossier OneDrive, Google Drive, Dropbox ou iCloud Drive (ou une clé USB). Seul ce qui a changé est recopié, rien
  n'est jamais effacé de la sauvegarde, et elle peut être chiffrée avec un mot de passe pour que le nuage ne puisse pas
  la lire. *Restaurer une sauvegarde* refait le cerveau sur un nouvel ordinateur. C'est ton service de nuage qui envoie les
  fichiers : rien ne passe par un serveur à nous.
- **Lire, chercher et parcourir marchent hors ligne.** L'application tourne sur ton propre ordinateur (`127.0.0.1`); le
  tableau, la recherche, le graphe et l'atlas n'ont pas besoin d'Internet.
- **Apprendre peut aussi être 100 % local.** La voix est transcrite sur ton ordinateur par Whisper. Avec le moteur gratuit
  [Ollama](https://ollama.com), la fiche est écrite sur ton ordinateur aussi : dépose des fichiers vidéo ou des PDF et rien ne
  sort de la machine. Un lien a besoin d'Internet seulement pour télécharger sa vidéo; Claude et Codex sont des services
  en ligne que tu choisis d'utiliser.
- **Pas de compte, pas de serveur à nous, pas de télémétrie.** De lui-même, le programme cherche seulement une mise à
  jour une fois par jour (tu peux l'éteindre) et, quand une vidéo propose un outil, lit ce dépôt ou ce paquet sans
  jamais l'exécuter. La liste complète est dans la [FAQ](#faq).
- **Ton téléphone et tes invités n'accèdent à ton cerveau que si tu actives les appareils reliés**, sur le Wi-Fi de
  la maison après jumelage (ou par Tailscale si tu le mets en place toi-même). C'est ton ordinateur qui sert tout; rien n'est
  copié dans un nuage.

## Tes autres seconds cerveaux

Tu gardes déjà des notes ailleurs ? Dans Réglages › Cerveaux, relie n'importe quel dossier : un coffre
Obsidian, un dossier de notes Markdown ou texte, des PDF, des documents Word, des courriels (`.eml`) ou des pages web.
ReelCortex le lit **sur place** : rien n'est déplacé, renommé ni modifié, et les nouveaux fichiers sont repris tout
seuls. Ses documents sont cherchés avec tes fiches vidéo, listés sous *Cerveaux reliés* dans Fiches et montrés dans le
graphe. Délier retire seulement l'index : ton dossier reste intact.

## Tes autres IA peuvent se servir de ton cerveau

Dans Réglages › 🤝 IA, coche ce qu'une autre IA peut voir : sujet par sujet (**Lire**, ou **Lire** et
**Ajouter**), et tes cerveaux reliés en entier ou dossier par dossier. Rien n'est coché au départ. Clique ensuite
**Brancher à Claude Desktop**, ou copie la commande affichée pour Claude Code. Claude peut alors chercher dans ton
cerveau avant d'aller ailleurs, lire ce que tu as partagé, et ajouter des fiches neuves quand tu le demandes. Elles suivent
le même guide d'écriture que celles de ReelCortex, un doublon est refusé, et *Évolution* dit quelle IA l'a ajoutée. Décocher coupe l'accès tout de suite. Ce connecteur tourne seulement sur ton ordinateur
(`s2b mcp`) : rien n'est ouvert sur le réseau.

Une case de plus lui permet de **modifier** des fiches quand tu le demandes, dans les sujets que tu as ouverts à l'ajout.
L'ancienne version est toujours gardée : ouvre la fiche, regarde en bas, compare, et remets-la. Une IA ne peut jamais
effacer une fiche. Toi seul le peux : au bas d'une fiche, **Mettre à la corbeille** l'envoie avec ses images dans la corbeille de
ton ordinateur, où tu peux les reprendre.

**Claude sur le Web et au téléphone, ou ChatGPT :** la même page peut ouvrir un accès à distance, fermé au départ. Il passe
par [Tailscale](https://tailscale.com) Funnel (gratuit), qui donne une adresse sûre à ton ordinateur. Colle cette adresse
dans ton IA, puis écris le code affiché sur ton ordinateur : sans lui, connaître l'adresse ne sert à rien. Ton IA voit
seulement les sujets cochés; tu peux la retirer, ou tout fermer, à tout moment. Ton ordinateur doit être allumé, et les
fiches qu'une IA lit passent par les serveurs de son fabricant. Ce que ChatGPT peut modifier dépend de ton forfait ChatGPT.

## Du lien à la fiche

Colle le lien d’un Short de cuisine. ReelCortex en fait une fiche avec les ingrédients, les quantités et les étapes,
et le lien de la vidéo en haut. Plus tard, tape « nouilles » pour la retrouver au lieu de revoir la vidéo. Un
documentaire de deux heures ou un PDF de 60 pages marche de la même façon et donne une seule fiche structurée, partie
par partie.

## Ton cerveau, d’un coup d’œil

ReelCortex s’ouvre sur **Cerveau** : un vrai cerveau humain en 3D, vu de face, translucide et doucement lumineux.
Chaque domaine vit dans sa région et chaque fiche y est un point de lumière. Les noms n’apparaissent qu’au survol;
clique une fiche pour l’ouvrir, ou une région pour y plonger et voir la liste de ses fiches. Pendant qu’une vidéo
s’apprend, l’activité voyage en direct d’une région à l’autre, étape par étape. Tout le reste est dans sept options
autour du cerveau : **Apprendre**, Fiches, Boîte à outils, Évolution, Auto-amélioration, Réglages et **Plus** (cerveaux reliés,
appareils, apparence, autres vues).

| | |
|---|---|
| ![L’ouverture : les fiches sortent d’un seul point de lumière](docs/images/brain_opening.webp) | ![Apprendre : les fiches apprises en tête, avec Ouvrir la fiche](docs/images/learn_recent.webp) |
| **L’ouverture.** Un point de lumière, puis les fiches s’allument et se relient. | **Apprendre.** Colle un lien; une fois appris, ouvre la fiche directement en haut de la liste. |
| ![Apparence : couleurs, décor, lueur et rotation](docs/images/appearance.webp) | ![Le cerveau qui bat avec la musique](docs/images/music.webp) |
| **Apparence.** Méduse, abysse ou corail, décor, détails, lueur, rotation, noms. | **Musique.** Le cerveau suit le rythme; rien n’est enregistré. |

Réglages du cerveau (Plus › Apparence) : couleurs méduse, abysse ou corail, détails légers ou riches, lueur, rotation
douce, l’ouverture animée (un seul point de lumière, puis les fiches s’allument une à une et se relient), noms des
régions au survol ou toujours, activité au repos, suivi de la musique, et options affichées ou masquées.

**Fiches** montre ce que tu as appris par domaine et sous-domaine, les plus récentes d’abord, avec une recherche qui
lit dans chaque fiche et un tableau complet avec filtres et lexique A–Z. Le bouton micro écrit ta recherche quand tu
parles; ta voix reste sur ton ordinateur. Les autres vues sont sous **Plus** : le
graphe des fiches et l’Atlas spatial.

![Fiches : toutes les fiches par domaine, avec la recherche](docs/images/notes.webp)

<details>
<summary>En mouvement : le cerveau se forme, une fiche s’ouvre, une recherche, l’Atlas (sans son)</summary>

![En mouvement : le cerveau se forme, une fiche s’ouvre, une recherche, l’Atlas](docs/images/demo.webp)

</details>

## Galerie

*Captures faites dans ReelCortex avec des fiches fictives. Aucun faux visuel. Les 18 guides vidéo montrent tout en
mouvement : [regarde les tutoriels](https://sd-tech-sol.github.io/reelcortex/tutorials/fr/).*

| | |
|---|---|
| ![Une fiche recette avec quantités estimées et étapes](docs/images/note.webp) | <img src="docs/images/phone_offline.webp" alt="L’application du téléphone, hors ligne, avec sa copie du cerveau" width="230"> |
| **Une fiche recette.** Les quantités estimées sont marquées ≈. | **Téléphone.** Parcours, cherche et envoie des vidéos; il garde une copie lisible hors ligne. |
| ![Tri rapide : décide une vidéo à la fois](docs/images/quick_sort.webp) | ![Réglages d’apprentissage : plusieurs moteurs d’IA en parallèle](docs/images/learn_night.webp) |
| **Tri rapide.** Des centaines de liens? Décide avant d’apprendre. | **Toute la nuit.** Plusieurs moteurs d’IA côte à côte; il reprend automatiquement. |
| ![Un sujet : de nouvelles vidéos proposées chaque jour](docs/images/learn_topic.webp) | ![La boîte à outils IA : prompts et skills de tes vidéos](docs/images/toolbox.webp) |
| **Apprendre un sujet.** Il propose de nouvelles vidéos chaque jour; tu les approuves. | **Boîte à outils IA.** Les prompts et skills de tes vidéos, à essayer et adopter. |
| ![Cerveaux reliés : d’autres dossiers de notes à côté de ton cerveau](docs/images/linked_brains.webp) | ![La recherche trouve une fiche à partir d’un mot qu’elle contient](docs/images/search.webp) |
| **Cerveaux reliés.** Un coffre Obsidian ou n’importe quel dossier, lu sur place. | **Recherche.** Trouve une fiche à partir de n’importe quel mot qu’elle contient. |
| ![Un 2e ordinateur relié au ReelCortex principal](docs/images/second_computer.webp) | ![Appareils : jumeler un téléphone ou un ordinateur avec un code QR](docs/images/devices.webp) |
| **Un 2e ordinateur.** Sa propre copie, mise à jour aux quelques minutes. | **Appareils.** Jumelage par code QR ou code à six chiffres. |
| ![L’Atlas : une étoile par domaine](docs/images/atlas.webp) | ![Un domaine en système solaire de sous-domaines](docs/images/atlas_system.webp) |
| **L’Atlas.** Tes domaines en étoiles. | **Un domaine, un système solaire.** Chaque planète est un sous-domaine. |
| ![Auto-amélioration : des idées pour améliorer l’application](docs/images/mutations.webp) | ![Nouveau cerveau : un cerveau de fiches ou un projet de code](docs/images/new_project.webp) |
| **Auto-amélioration.** Des idées pour améliorer l’application; rien ne change sans ton accord. | **Autres cerveaux et projets.** À partir de tes modèles. |

## Fonctions

- **Un vrai cerveau 3D comme accueil.** Un cerveau humain translucide où chaque domaine a sa région et chaque fiche
  est un point de lumière. Survole pour les noms, clique pour ouvrir une fiche ou plonger dans un domaine; activité en
  direct pendant l’apprentissage.
- **Tes fiches d’un coup d’œil.** La vue Fiches range tout ce que tu as appris par domaine et sous-catégorie, en cartes
  ou en lexique A–Z, les récentes d’abord, avec des filtres par type et sa propre recherche.
- **Des fiches à l'image de la vidéo.** Les *recettes* ont leurs ingrédients avec quantités (celles estimées sont
  marquées **≈**). Les *techniques* (nœud, abri, réparation) ont des étapes numérotées, chacune avec son image. Les
  *astuces, outils et informations* ont l'essentiel, les commandes et noms exacts, et un encadré **« À vérifier »**
  quand une affirmation est douteuse.
- **Une recherche qui te comprend.** Elle ignore les accents et les pluriels simples, et fouille titres, mots-clés,
  synonymes (« bâche » trouve « tarp »), questions types et texte complet. Coche une case dans les Réglages et
  elle cherche aussi **par le sens** : « me préparer pour un employeur » trouve tes fiches sur l'entrevue d'embauche. Le
  modèle gratuit (environ 235 Mo) se télécharge une seule fois et tourne sur ton ordinateur.
- **Un cerveau qui grandit, pendant des années.** Il commence par une cellule et grandit à chaque vidéo : il y a toujours un
  prochain niveau, et des jalons suivent ce que tu apprends (sujets, profondeur, mois d'apprentissage…). Une pause ne
  fait rien perdre.
- **D’autres vues, si tu veux.** Sous **Plus**, les mêmes fiches en graphe de neurones (2D ou 3D) ou en Atlas spatial (étoiles et planètes).
- **Veille.** Le cerveau 3D en plein écran, qui s’illumine au son de la musique de ton ordinateur.
- **File d'apprentissage facile.** Colle des liens ou glisse des vidéos, des documents et des exports Messenger
  n'importe où sur la page. Voies parallèles, tri rapide, doublons détectés, messages d'erreur clairs avec un bouton
  *Réessayer*.
- **Vidéos longues et documents, lus au complet.** Au-delà d'environ 20 minutes de parole ou de quelques pages de
  texte, le contenu est lu partie par partie et une seule fiche est écrite à partir de toutes, avec des repères de
  temps ou de page.
- **La source, toujours.** Chaque fiche montre d'où elle vient : le lien de la vidéo bien visible, ou le nom, la
  durée, le poids et la date du fichier.
- **Cerveaux reliés.** Affiche un autre cerveau, un coffre Obsidian ou n'importe quel dossier dans le tien,
  en lecture seule. Le texte de ses photos, captures d'écran et PDF numérisés est lu sur ton ordinateur, pour pouvoir le chercher aussi.
- **Ouvre tout de suite ce que tu viens d’apprendre.** Les fiches arrivent en haut d’Apprendre dès qu’elles sont
  écrites, avec *Ouvrir la fiche*.
- **Il apprend toute la nuit, automatiquement.** Plusieurs moteurs d’IA côte à côte, qui reprennent d’eux-mêmes après une
  limite d’utilisation ou un redémarrage; donne-lui un sujet et il te propose de nouvelles vidéos chaque jour, à
  approuver.
- **Boîte à outils IA.** Les prompts et skills que tes vidéos enseignent, gardés pour les essayer et les adopter;
  ajoute les tiens en les collant dans Apprendre.
- **Compagnon téléphone.** Jumelle ton téléphone par code QR; il parcourt, cherche, envoie des vidéos et garde une
  copie à lire et à fouiller en mode avion.
- **Sauvegarde dans le nuage.** Une copie automatique dans ton dossier OneDrive, Google Drive, Dropbox ou iCloud
  Drive, chiffrée si tu veux, et restaurée d'un coup sur un nouvel ordinateur.
- **Un 2e ordinateur.** Relie un portable à ton ReelCortex principal : sa propre copie, mise à jour aux quelques
  minutes.
- **Ton IA, ton choix.** Claude Code, Codex, l'API Anthropic ou un modèle Ollama 100 % local.
- **S'améliorer, en sécurité.** Quand une vidéo montre un outil ou une idée utile, le cerveau peut proposer une
  amélioration. Dépôts et paquets cités passent d'abord par un *contrôle de sécurité*. Une amélioration d'apparence
  s'essaie et s'annule; une amélioration d'outil passe au **labo** : ton agent d'IA (Claude Code, Codex) la code dans une
  copie du programme, les changements sont contrôlés et les tests roulent dans un conteneur isolé (Docker Desktop ou
  Podman, sans réseau). Tu lis le diff avant de l'intégrer (ou de l'annuler plus tard), dans une copie git, un dossier
  source ou une version installée (uv, pipx, pip). Rien n'est jamais installé ni lancé sur ton ordinateur sans toi.
- **Anglais et français**, selon la langue de ton système.

## Sous le capot

ReelCortex est une application web locale : un serveur Python sur `127.0.0.1` et une interface dans le navigateur, emballée
pour Windows, macOS et Linux.

```mermaid
flowchart LR
    subgraph In["Ce que tu lui donnes"]
        A["Lien ou fichier vidéo"]
        P["PDF, Word, OpenDocument"]
    end
    subgraph Local["Sur ton ordinateur"]
        B["yt-dlp<br/>téléchargement temporaire"]
        C["Whisper<br/>voix → texte"]
        D["Images clés<br/>doublons retirés"]
        Q["Texte page par page<br/>+ images"]
        F["Fiche Markdown<br/>+ images WebP"]
        G[("Dossier de ton cerveau")]
        H["Index de recherche<br/>SQLite"]
        I["Cerveau 3D · graphe · atlas<br/>WebGL"]
    end
    E["Moteur IA de ton choix<br/>Ollama (local) · Claude · Codex · API"]
    A --> B --> C & D
    P --> Q
    C & D & Q --> E --> F --> G
    G --> H & I
    G -. "facultatif, chiffré" .-> K["Ton dossier de nuage"]
    G -. "appareils jumelés, réseau local" .-> L["Téléphone · 2e ordinateur"]
```

Une vidéo téléchargée est effacée une fois la fiche écrite (les vidéos et les documents déposés vont dans un dossier
« traitées »). Une fiche faite à partir d'un lien montre ce lien en clair et, quand la plateforme le donne, le nom du
créateur; une fiche faite à partir d'un fichier montre son nom, sa durée ou son nombre de pages, son poids et sa date
d'ajout. Quand une transcription ou un document est trop long pour être lu d'un coup, l'IA prend d'abord des notes de
lecture sur chaque partie, puis écrit la fiche à partir de toutes.

| | |
|---|---|
| **Technologies** | Python 3.11+ · FastAPI · SQLite · faster-whisper · yt-dlp · ffmpeg · three.js (WebGL) · JavaScript sans framework ni compilation |
| **Qualité** | Plus de 500 tests automatiques, lancés à chaque envoi sur Windows, macOS et Linux avec Python 3.11, 3.12 et 3.13; vérification de la syntaxe JavaScript; essai de la ligne de commande |
| **Sécurité** | N'écoute que `127.0.0.1` par défaut; protections contre le DNS rebinding et le CSRF; accès aux fichiers limité au dossier du cerveau; le contenu des vidéos est une donnée, jamais une consigne; secrets gardés hors du cerveau; aucune télémétrie. Voir le [modèle de menace](SECURITY.fr.md#modèle-de-menace-résumé) |
| **Appareils** | Téléphone et 2e ordinateur jumelés par code à usage unique ou QR, sur le réseau local ou Tailscale, avec jetons révocables; le téléphone garde une copie hors ligne |
| **Sauvegarde** | Copie incrémentale vers un dossier synchronisé; chiffrement AES-256-GCM facultatif avec une clé tirée par scrypt, noms de fichiers cachés aussi; n'efface jamais |
| **Auto-amélioration** | Les améliorations proposées passent par un *contrôle de sécurité* statique, puis sont codées et testées dans un conteneur isolé avant que tu lises le diff |
| **Langues** | Français et anglais, interface et fiches |
| **Versions** | Installateur Windows, scripts d'installation et paquets Python fabriqués par la CI, avec `SHA256SUMS.txt`; les mises à jour ne touchent jamais tes fiches |

## Installation

ReelCortex est une application complète sur **Windows, macOS et Linux**. Les téléphones sont des compagnons d'un
ordinateur (voir [Téléphones](#téléphones)).

Il faut : un ordinateur 64 bits, environ **2 Go** d'espace libre (le modèle de reconnaissance vocale se télécharge une
fois, environ 500 Mo) et idéalement 8 Go de mémoire vive. Python et ffmpeg sont gérés pour toi.

### Pas à l'aise avec l'informatique ? Laisse une IA l'installer avec toi

Copie un de ces prompts dans ton assistant IA. Il marche pareil sous Windows, macOS et Linux : l'assistant
commence par trouver quel système tu as.

<details>
<summary><b>Prompt 1 : pour un assistant qui peut agir sur ton ordinateur</b> (Claude Code, Codex, Claude avec accès à l'ordinateur…)</summary>

```text
Installe ReelCortex sur cet ordinateur pour moi, s'il te plaît. Je ne suis pas à l'aise avec l'informatique :
avant chaque étape, dis-moi en une phrase simple ce que tu vas faire.

Règles :
- Utilise SEULEMENT le projet officiel : https://github.com/Sd-tech-Sol/reelcortex (section « Installation »
  de son README français, README.fr.md). Ne le télécharge jamais d'ailleurs.
- Ne me demande jamais mes mots de passe et n'utilise jamais sudo ni les droits d'administrateur :
  l'installation va dans mon dossier personnel.
- Ne désactive jamais un réglage de sécurité de mon ordinateur.
- Si quelque chose échoue, montre-moi le message exact et explique-le simplement avant d'essayer autre chose.

Étapes :
1. Trouve mon système (Windows, macOS ou Linux) et vérifie qu'il est en 64 bits.
2. Télécharge le script d'installation officiel pour mon système dans un dossier temporaire :
   - Windows : https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1
   - macOS ou Linux : https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh
   Lis-le et dis-moi en mots simples ce qu'il va faire. Attends mon accord.
3. Lance-le :
   - Windows : powershell -ExecutionPolicy Bypass -File install.ps1   (l'exception vaut pour ce seul script)
   - macOS ou Linux : sh install.sh
   S'il dit qu'un paquet doit d'abord être installé avec sudo (sous Linux), arrête-toi et dis-le-moi : je
   déciderai.
4. Vérifie l'installation avec « s2b verifier ». Si « s2b » est introuvable, ouvre un nouveau terminal et
   réessaie. « cerveau — pas encore créé » est normal à ce moment : l'étape suivante le crée.
5. Démarre ReelCortex avec « s2b ouvrir ». Mon navigateur s'ouvre sur http://127.0.0.1:8765 et un petit
   assistant demande où ranger mon cerveau et quel moteur d'IA utiliser. Explique-moi les choix simplement
   (Claude Code ou Codex si j'ai ce forfait, une clé d'API Anthropic, ou Ollama : gratuit et 100 % sur mon
   ordinateur) et aide-moi à cliquer sur « Tester le moteur choisi ».
6. Pour finir, dis-moi comment rouvrir ReelCortex la prochaine fois (le raccourci « ReelCortex ») et comment
   le mettre à jour plus tard (« s2b maj »).
```
</details>

<details>
<summary><b>Prompt 2 : pour un assistant de clavardage qui te guide pas à pas</b> (ChatGPT, Claude, Gemini, Copilot…)</summary>

```text
Je veux installer ReelCortex (https://github.com/Sd-tech-Sol/reelcortex) sur mon ordinateur, et je ne suis pas
à l'aise avec l'informatique. Sois mon guide patient, s'il te plaît.

Comment me guider :
- Demande-moi d'abord quel ordinateur j'ai : Windows, Mac ou Linux. Si je ne sais pas, explique-moi comment
  le trouver.
- Donne-moi UNE étape à la fois, puis attends que je dise que ça a marché ou que je colle ce que je vois.
- Dis-moi exactement quel programme ouvrir, où cliquer, et comment copier et coller.
- Ne me demande jamais mes mots de passe, et ne me dis jamais de désactiver un réglage de sécurité.

Utilise seulement ces méthodes officielles (tirées du README du projet) :
- Windows, le plus simple : télécharge « ReelCortex-<version>-setup.exe » depuis
  https://github.com/Sd-tech-Sol/reelcortex/releases/latest et lance-le (pas besoin d'être administrateur).
  Autre façon : ouvre PowerShell et colle
  irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex
- macOS ou Linux : ouvre le Terminal et colle
  curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh

Préviens-moi AVANT que ces messages apparaissent : l'application n'est pas encore signée.
- Windows « Windows a protégé votre ordinateur » : clique sur « Informations complémentaires », puis
  « Exécuter quand même ».
- macOS, s'il refuse d'ouvrir l'application : clic droit dessus, puis « Ouvrir » (ou autorise-la dans
  Réglages Système > Confidentialité et sécurité).
Si je veux être très prudent, montre-moi comment comparer le fichier téléchargé avec SHA256SUMS.txt sur la
page de la version.

À la fin, aide-moi à ouvrir ReelCortex. Il y a deux cas :
- Si j'ai pris l'installateur Windows (.exe) : le raccourci « ReelCortex » l'ouvre dans sa propre fenêtre
  (ou dans mon navigateur si cette fenêtre ne peut pas s'ouvrir).
- Si j'ai pris la commande en une ligne (tout système) : le raccourci « ReelCortex », ou « s2b ouvrir » dans
  un nouveau terminal, ouvre mon navigateur sur http://127.0.0.1:8765.
Dans les deux cas, un petit assistant demande où ranger mon cerveau et quel moteur d'IA utiliser. Explique-moi les choix simplement (Claude Code ou Codex si j'ai ce
forfait, une clé d'API Anthropic, ou Ollama : gratuit et 100 % sur mon ordinateur).
```
</details>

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

Voir [CONTRIBUTING.fr.md](CONTRIBUTING.fr.md).
</details>

### Mises à jour

L'application affiche sa version et peut vérifier la dernière version publiée sur ce dépôt. Clique sur
**Mettre à jour** quand il y en a une. Une mise à jour ne remplace que le programme : **ton cerveau et tes réglages
ne sont jamais touchés**. La vérification se désactive dans les Réglages.

**Revenir à la version précédente.** Ferme ReelCortex, puis réinstalle la version voulue depuis la
[page des versions](https://github.com/Sd-tech-Sol/reelcortex/releases) : son `ReelCortex-X.Y.Z-setup.exe` sous Windows,
ou, si tu as utilisé la commande en une ligne, la même commande avec le numéro voulu (le fichier est vérifié avant d'être installé) :

```powershell
# Windows (PowerShell)
$env:S2B_VERSION="X.Y.Z"; irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex; Remove-Item Env:S2B_VERSION
```

```bash
# Linux et macOS
curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | S2B_VERSION=X.Y.Z sh
```

Ton cerveau et tes réglages restent tels quels : une ancienne version ouvre un cerveau fait avec une plus récente.

## Premiers pas

1. Ouvre **ReelCortex** (raccourci du Bureau ou menu Démarrer, ou `s2b ouvrir` dans un terminal). Installé avec
   l'installateur Windows, il s'ouvre dans sa propre fenêtre (ou dans ton navigateur si cette fenêtre ne peut pas
   s'ouvrir); installé avec la commande en une ligne, ton navigateur s'ouvre sur `http://127.0.0.1:8765`.
2. La première fois, un petit assistant te demande où ranger ton cerveau et quel moteur IA utiliser (avec un bouton
   **Tester le moteur choisi**).
3. Clique sur **+ Apprendre**, colle des liens (ou glisse des vidéos ou des documents) et regarde la file avancer :
   chaque vidéo ou document devient une fiche dans **Fiches** (et un nouveau neurone dans le **Graphe**).
4. Parcours **Fiches** par domaine ou en lexique A–Z, cherche, et clique sur une fiche pour la lire. **Graphe** et
   **Atlas** montrent les mêmes fiches en cerveau et en étoiles et planètes.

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
<summary><b>Veille : son de l’ordinateur et plein écran sur tous les écrans</b></summary>

La veille peut suivre la musique qui joue sur l’ordinateur : sous Windows (WASAPI) et Linux (PulseAudio/PipeWire). Sur
Mac, utilise le micro ou le son d’un onglet. Pour un vrai plein écran sur tous tes écrans d’un coup, applique la
politique Chrome/Edge de ton système dans `outils/chrome/` (`.reg` sous Windows, `linux/`, `macos/`).
</details>

## Téléphones

Les téléphones (iPhone et Android) sont des **compagnons** d'un ordinateur de la maison. Le gros du travail
(téléchargement, transcription, IA) demande un ordinateur.

1. Sur l'ordinateur : **Réglages → Appareils**, active **Relier mes appareils**, puis clique sur **Jumeler un appareil**.
2. Scanne le **code QR** avec ton téléphone, sur le même Wi-Fi (loin de la maison : Tailscale).
3. Ajoute la page à ton écran d'accueil : elle s'utilise comme une application.

Depuis le téléphone, tu parcours et cherches ton cerveau, lis tes fiches et envoies des vidéos à l'ordinateur
(Android : menu *Partager*; iPhone : un Raccourci iOS).

**En mode avion aussi.** Android et l'iPhone refusent d'ouvrir sans réseau la page d'un ordinateur qu'ils ne reconnaissent
pas : il y a donc une étape d'abord. Sur l'ordinateur, **Réglages → Appareils → Lire en mode avion** lui donne une adresse que
les téléphones reconnaissent, grâce à Tailscale : tu acceptes que le nom Tailscale de l'ordinateur soit inscrit au registre public
des certificats (le nom seulement, jamais tes fiches), et rien n'est ouvert sur Internet. Ensuite, sur le téléphone, touche la
pastille du haut puis **Ouvrir la nouvelle adresse** : aucun code à taper. Sans Tailscale, tu peux encore installer le
certificat de ton ordinateur à la main. ReelCortex montre
ensuite la place que la copie va prendre, avec une image par fiche ou avec toutes, et ne copie rien tant que tu n'as pas
dit oui. Ensuite, sans
connexion, tu parcours, ouvres et cherches dans le texte complet de tes fiches, et les liens envoyés attendent sur le
téléphone le retour de l'ordinateur. Pour environ 1200 fiches, compte de 40 à 60 Mo avec une image chacune. Le
navigateur nous cache l'espace libre du téléphone : regarde-le dans ses réglages, sous *Stockage*. La copie est liée à l'adresse
que tu as ouverte : prends toujours la même.

Les appareils reliés sont **désactivés par défaut**, limités au réseau local
(ou à ton réseau Tailscale) et aux appareils jumelés, et un jumelage se révoque à tout moment.

**Un 2e ordinateur** (un portable, par exemple) se relie de la même façon : à son premier lancement, choisis *J'ai
déjà un ReelCortex sur un autre appareil*. Il garde sa propre copie du cerveau, mise à jour aux quelques minutes et
lisible hors ligne; les liens collés là sont appris par l'ordinateur principal.

## Moteurs IA et coût

ReelCortex est gratuit. Il utilise **ton** abonnement ou **ta** clé d'IA, ou un modèle entièrement local. Tu
choisis dans les Réglages.

| Moteur | Ce qu'il te faut | Coût | Où vont tes données |
|---|---|---|---|
| **Claude Code** (par défaut) | Un forfait Claude qui inclut Claude Code, et Claude Code installé | Compris dans l'usage de ton forfait | Images choisies, transcription et métadonnées envoyées à Anthropic |
| **Codex** | Un forfait ChatGPT qui inclut Codex, et Codex installé | Compris dans l'usage de ton forfait | Pareil, vers OpenAI |
| **API Anthropic** | Une clé API | À l'usage (facturé par Anthropic) | Pareil, vers Anthropic |
| **Ollama** | [Ollama](https://ollama.com) et un modèle de vision | Gratuit | **Rien ne quitte ton ordinateur** (tant qu'Ollama tourne dessus) |

La transcription (Whisper) se fait toujours sur ton ordinateur. Quand un abonnement atteint sa limite d'usage, la file peut
se mettre en pause et reprendre plus tard d'elle-même.

**Ollama sans terminal :** choisis Ollama dans les Réglages. S'il n'est pas installé, un bouton ouvre sa page de
téléchargement officielle; une fois lancé, un autre bouton télécharge le modèle de vision (environ 6 Go) avec une barre
de progression. Les fiches sont moins bonnes qu'avec Claude ou Codex, et une carte NVIDIA de 8 Go est idéale
(**Tester mon ordinateur** te le dit).

## Confidentialité

- **Local d'abord.** Tes fiches sont des fichiers sur ton ordinateur. Pas de compte, pas de nuage, aucun serveur à nous.
- **Aucune télémétrie, aucune statistique.** À part ton moteur IA et les plateformes vidéo, l'application ne contacte
  GitHub que pour les mises à jour (désactivable) et pour lire un outil qu'une vidéo suggère, sans l'exécuter. Voir la
  [FAQ](#faq) pour la liste complète.
- **Seul le moteur IA que tu choisis** reçoit ce qu'il faut pour écrire une fiche. Avec Ollama, rien ne sort de ta
  machine.
- **Tes secrets restent à toi.** Clés API et cookies sont rangés dans tes réglages personnels, jamais dans le cerveau.
- **Fermé par défaut.** L'application n'écoute que `127.0.0.1`, sauf si tu actives les appareils reliés.

Détails et modèle de menace : [SECURITY.fr.md](SECURITY.fr.md).

## Plateformes

| Fonction | Windows | Linux | macOS | Téléphone |
|---|---|---|---|---|
| Cerveau 3D, graphe, atlas, recherche | ✅ | ✅ | ✅ | ✅ 2D par défaut, 3D si l'appareil suit |
| Ajouter des vidéos | ✅ | ✅ | ✅ | Partager → envoyé à l'ordinateur jumelé |
| Moteur IA (Claude Code, Codex, API, Ollama) | ✅ | ✅ | ✅ | Par l'ordinateur jumelé |
| Veille au son de l'ordinateur | ✅ (WASAPI) | ✅ (PulseAudio/PipeWire) | Micro ou onglet seulement, sauf outil en plus (BlackHole) | Micro seulement |
| Veille plein écran multi-écrans | ✅ (politique `.reg`) | ✅ (politique Chrome JSON, `sudo`) | ✅ (profil / `defaults`), non testé | Un écran |
| Partage direct depuis l'application vidéo | — | — | — | Android : menu *Partager* · iPhone : Raccourci iOS |
| Installation | Installeur `.exe` ou une commande | Une commande | Une commande | Lien ou QR depuis l'ordinateur |

macOS et iPhone n'ont pas encore été testés par les mainteneurs sur de vrais appareils (les tests tournent sur macOS
dans l'intégration continue). Tes retours sont les bienvenus.

## Langue

ReelCortex parle **anglais** et **français**. Par défaut, il suit la langue de ton système (sinon l'anglais);
change-la quand tu veux dans **Réglages → Langue**. Les fiches s'écrivent dans la langue que tu choisis, séparément de
l'interface. Les fiches existantes ne sont jamais traduites ni modifiées sans ta demande.

## FAQ

Chaque réponse ci-dessous décrit ce que fait réellement la version actuelle. Si tu vois un écart entre cette FAQ et
l'application, [ouvre un ticket](https://github.com/Sd-tech-Sol/reelcortex/issues).

### L'essentiel

<details>
<summary><b>Qu'arrive-t-il exactement à une vidéo ?</b></summary>

1. [yt-dlp](https://github.com/yt-dlp/yt-dlp) la télécharge dans un dossier temporaire (720p au plus, 480p pour une
   vidéo de plus de 20 minutes).
2. Whisper transforme la parole en texte **sur ton ordinateur**. Il reconnaît la langue automatiquement.
3. Environ une image par seconde est prise (moins sur une vidéo longue), les quasi-doublons sont retirés, et jusqu'à
   16 images sont gardées pour l'IA (environ une toutes les 3 minutes sur une vidéo longue, jusqu'à 32).
4. Ton moteur d'IA reçoit la transcription, le titre, l'auteur, la description et le lien, ces images et la liste de
   tes catégories. Il renvoie la fiche. Une transcription de plus d'environ 20 minutes de parole est d'abord lue par
   parties : l'IA prend des notes de lecture sur chacune, puis écrit la fiche à partir de toutes.
5. La fiche est enregistrée en Markdown dans le bon dossier de catégorie, avec jusqu'à 8 images (12 pour une vidéo
   longue ou un document; WebP, 480 px de large). Si aucune catégorie ne convient, l'IA en crée une (tu peux l'en empêcher).
6. Le téléchargement temporaire est effacé.
</details>

<details>
<summary><b>Et un PDF ou un document Word ?</b></summary>

Glisse-le sur la page (ou dans le dossier de dépôt). ReelCortex lit son texte page par page et, pour un PDF, les
images qu'il contient (schémas, photos; les petites icônes et les logos répétés sont ignorés), tout sur ton ordinateur. Ton
moteur d'IA reçoit ce texte, avec des repères de page `[p. N]`, et jusqu'à 16 de ces images, et écrit une seule fiche
(par parties quand le document est long). Le document n'est pas recopié dans la fiche : celui que tu glisses sur la
page est ensuite rangé dans le dossier des traités, comme une vidéo, et la fiche dit de quel fichier et de combien de
pages elle vient. Un PDF numérisé sans vrai texte ne peut pas encore être lu.
</details>

<details>
<summary><b>Chaque fiche garde-t-elle le lien de sa vidéo ?</b></summary>

Oui. Le lien apparaît en clair en haut de la fiche dans l'application et en bas du fichier Markdown, avec le créateur,
la durée et la date de publication quand la plateforme les donne. Pour un fichier que tu as donné, la fiche montre son
nom, sa durée ou son nombre de pages, son poids et sa date d'ajout.
</details>

<details>
<summary><b>C'est vraiment gratuit ?</b></summary>

Oui, l'application est gratuite et libre ([licence MIT](LICENSE)). L'écriture des fiches passe par ton IA à toi : un
forfait Claude ou ChatGPT que tu as déjà (Claude Code, Codex), une clé d'API Anthropic (payée à l'usage), ou
[Ollama](https://ollama.com) sur ton ordinateur, qui ne coûte rien. Voir [Moteurs IA et coût](#moteurs-ia-et-coût).
</details>

<details>
<summary><b>Faut-il un compte ?</b></summary>

Pas chez nous : il n'y a ni compte ReelCortex ni serveur ReelCortex. Il te faut seulement ce que ton moteur d'IA
demande (rien pour Ollama) et, pour les vidéos privées, être connecté à la plateforme dans ton navigateur.
</details>

<details>
<summary><b>De quelles plateformes peut-on apprendre ?</b></summary>

Tout ce que [yt-dlp](https://github.com/yt-dlp/yt-dlp) peut télécharger pour ton compte : reels Facebook et
Instagram, Shorts et vidéos YouTube complètes, TikTok, Vimeo… courtes ou longues. Tu peux aussi déposer des fichiers
vidéo que tu as déjà (MP4, AVI, MKV, MOV, WebM…) et des documents (PDF, Word, OpenDocument). Les plateformes changent
souvent : quand les téléchargements échouent, mets à jour le téléchargeur avec `s2b maj` (ou mets l'application à
jour).
</details>

<details>
<summary><b>Combien de temps prend une vidéo ?</b></summary>

Ça dépend de ton ordinateur, de la longueur de la vidéo et de ton moteur d'IA. Sur le PC Windows du mainteneur, avec
Claude Code et Codex en parallèle, les 218 dernières vraies vidéos ont donné une nouvelle fiche toutes les 58 secondes
(médiane; la moitié entre 48 et 71 secondes). Ollama sur un ordinateur sans carte graphique est plus lent.
</details>

### Vie privée et sécurité

<details>
<summary><b>Qu'est-ce qui sort de mon ordinateur ?</b></summary>

- **Vers le moteur d'IA que tu as choisi :** pour chaque vidéo, la transcription, le titre, l'auteur, la
  description, le lien, jusqu'à 16 images (32 pour une vidéo longue) et les noms de tes catégories; pour un document,
  son texte, son nom et jusqu'à 16 de ses images. Avec Ollama, tout reste sur ton ordinateur.
- **Vers les plateformes vidéo :** le téléchargement lui-même, et les informations et la miniature de la vidéo pour
  le tri rapide.
- **Vers Hugging Face :** le téléchargement des modèles de voix et de recherche, une fois chacun. Ta voix au micro est
  transcrite sur ton ordinateur puis effacée : elle ne sort jamais.
- **Vers GitHub :** la recherche de mise à jour, au plus une fois par jour. Elle demande seulement la dernière
  version publiée. Tu peux l'éteindre dans les Réglages.
- **Vers GitHub, PyPI ou npm :** quand une vidéo montre un outil et que l'IA le propose comme amélioration pour
  ton cerveau, le contrôle de sécurité télécharge ce dépôt ou ce paquet pour le lire. Il n'est jamais exécuté ni
  installé. Avec Ollama comme moteur, ce contrôle attend que tu approuves l'amélioration.

Rien d'autre ne sort sans que tu l'actives : appareils reliés, sujets en mode autodidacte (une recherche YouTube
quotidienne sur un sujet que tu choisis), ou récupération de la source complète d'un élément de la boîte à outils
(désactivée par défaut, un clic par élément). Aucune télémétrie, aucune statistique d'usage. L'interface ne charge
rien d'Internet.
</details>

<details>
<summary><b>Peut-il fonctionner complètement hors ligne ?</b></summary>

Oui, pour les fichiers vidéo et les documents que tu déposes, avec le moteur Ollama : une fois le modèle de voix (environ 480 Mo) et
ton modèle Ollama téléchargés, une fiche peut s'écrire sans connexion Internet. Les liens, eux, ont évidemment besoin
d'Internet pour télécharger la vidéo.
</details>

<details>
<summary><b>Mes vidéos et mes fiches serviront-elles à entraîner des IA ?</b></summary>

ReelCortex n'a pas de serveur et ne recueille rien. Ce que ton fournisseur d'IA fait de ce qu'il reçoit dépend de ses
propres conditions et des réglages de ton compte (Anthropic pour Claude Code et l'API, OpenAI pour Codex). Si tu ne
veux aucun fournisseur, prends Ollama : rien ne quitte ton ordinateur.
</details>

<details>
<summary><b>L'IA peut-elle modifier des fichiers ou lancer des commandes sur mon ordinateur ?</b></summary>

Pas pendant l'écriture des fiches. Claude Code est lancé avec le seul outil **Read** (lecture), Codex dans son bac à
sable **en lecture seule**, et l'API et Ollama ne reçoivent que du texte et des images. Ils renvoient la fiche sous
forme de texte, et c'est ReelCortex qui écrit le fichier.

Les améliorations que le cerveau propose ne s'appliquent jamais sans ton clic. Les améliorations
d'outil sont codées dans une copie du programme, et leurs tests tournent dans un conteneur sans réseau. Tu lis les
changements avant de les intégrer, et tu peux les annuler.
</details>

<details>
<summary><b>Que deviennent les vidéos ?</b></summary>

- **Liens :** le téléchargement est temporaire et effacé une fois la fiche écrite. Pour garder une copie, mets
  `garder_video = true` dans les réglages du cerveau (`s2b config --ouvrir`); les copies vont dans `.s2b/videos`.
- **Fichiers déposés dans la boîte de dépôt du cerveau :** rangés dans `00_BOITE_DEPOT/03_VIDEOS_TRAITEES` une fois traités, jamais
  effacés sauf si tu mets `supprimer_videos_deposees = true`.
- **Fichiers ajoutés depuis n'importe quel autre endroit :** laissés exactement où ils sont.

Une fiche faite à partir d'un lien garde ce lien et, quand la plateforme le donne, le nom du créateur. Une fiche faite
à partir d'un fichier vidéo garde le nom du fichier comme source.
</details>

<details>
<summary><b>Où sont gardés ma clé d'API et mes témoins (cookies) ?</b></summary>

Dans ton dossier de réglages personnels (`%APPDATA%\reelcortex` sous Windows, `~/.config/reelcortex` sous Linux,
`~/Library/Application Support/reelcortex` sous macOS), jamais dans le cerveau. L'application ne les renvoie jamais à
la page du navigateur : elle indique seulement s'ils sont enregistrés.
</details>

### À l'usage

<details>
<summary><b>Certaines vidéos disent « connecte-toi pour voir ceci ».</b></summary>

Dans les Réglages, tu peux laisser yt-dlp utiliser la session de ton navigateur (Firefox marche le mieux sous
Windows) ou un fichier `cookies.txt`. Les témoins restent dans tes réglages personnels, jamais dans le cerveau.
</details>

<details>
<summary><b>Puis-je récupérer les reels que je me suis envoyés sur Messenger ?</b></summary>

Oui. Télécharge tes données Facebook (Messages, format JSON ou HTML), puis dépose le ZIP dans l'application ou lance
`s2b importer export.zip`. Chaque lien vidéo est ajouté à la file, sans doublons.
</details>

<details>
<summary><b>Et si j'ajoute deux fois la même vidéo ?</b></summary>

Un lien déjà traité n'est jamais retraité, même écrit autrement (lien de partage, lien mobile…). Si une *autre*
vidéo enseigne la même chose, l'IA compare les deux fiches :

- rien de nouveau : pas de nouvelle fiche, et la vidéo est ajoutée comme deuxième source de la fiche existante;
- du nouveau : les deux fiches sont gardées et reliées;
- plus complète : la nouvelle fiche remplace l'ancienne, qui est déplacée dans un dossier d'archive.
</details>

<details>
<summary><b>L'IA s'est trompée. Puis-je corriger une fiche ?</b></summary>

Oui, et vérifie à la source tout ce qui est important (santé, sécurité, droit, argent). Les affirmations douteuses
vont dans un encadré **« À vérifier »**, et les quantités estimées sont marquées **≈**. Les fiches sont de simples
fichiers Markdown : modifie-les ou déplace-les dans n'importe quel éditeur, puis lance `s2b reindexer` pour que la
recherche voie le changement.
</details>

<details>
<summary><b>Ça marche avec Obsidian ?</b></summary>

Oui. Un cerveau est un dossier de fiches Markdown avec en-tête et liens d'images relatifs. Ouvre-le comme coffre
Obsidian, synchronise-le avec Syncthing ou un nuage, ou pose des questions à Claude Code / Codex dans le dossier (il
contient un `AGENTS.md` qui explique comment chercher).
</details>

<details>
<summary><b>Quelles langues comprend-il ?</b></summary>

L'interface est en français et en anglais. Les vidéos peuvent être dans toute langue que Whisper comprend; il la
reconnaît automatiquement. Les fiches sont écrites dans la langue des fiches du cerveau (la langue de l'interface au moment
de sa création); tu peux la changer avec `langue_fiches` dans les réglages du cerveau (`s2b config --ouvrir`).
</details>

<details>
<summary><b>Puis-je avoir plusieurs cerveaux ?</b></summary>

Oui. Change dans **Réglages → Cerveau → Changer de dossier…**, ou ouvre-en un directement avec
`s2b --cerveau <dossier> ouvrir`. Tu peux aussi afficher un autre cerveau ou dossier dans le tien, en
lecture seule.
</details>

<details>
<summary><b>Puis-je l'utiliser sur mon téléphone ?</b></summary>

Comme compagnon de ton ordinateur : parcourir, chercher et lire ton cerveau, et envoyer des vidéos à l'ordinateur,
sur le Wi-Fi de la maison après un jumelage par code QR. Le téléchargement, la transcription et l'IA ont besoin de
l'ordinateur. Voir [Téléphones](#téléphones).
</details>

### Installation et ordinateurs

<details>
<summary><b>Je ne suis pas à l'aise avec l'informatique. Comment l'installer ?</b></summary>

Prends un des prompts tout prêts au début de la section [Installation](#installation) : copie-le dans ton assistant
IA (ChatGPT, Claude, Gemini, Copilot, Claude Code, Codex…). Il trouve si tu as Windows, macOS ou Linux et te guide,
une étape à la fois, avec les seules commandes officielles.
</details>

<details>
<summary><b>Combien d'espace disque faut-il ?</b></summary>

Mesuré sur une vraie installation : le programme et son environnement Python prennent environ 475 Mo, et le modèle de
voix environ 480 Mo, téléchargé une fois. Dans un vrai cerveau de 210 fiches, une fiche avec ses images pèse 68 Ko en
médiane, 95 % des fiches font moins de 190 Ko, et la plus grosse fait 530 Ko.
</details>

<details>
<summary><b>Faut-il une carte graphique ?</b></summary>

Non. Whisper tourne sur le processeur; si une carte NVIDIA avec CUDA est disponible, elle est utilisée
automatiquement. Les vues 3D demandent WebGL dans ton navigateur; sans lui, le cerveau s'affiche en 2D.
</details>

<details>
<summary><b>Ça marche sur un vieil ordinateur ?</b></summary>

Oui : la transcription est plus lente, et tu peux prendre la vue 2D (`?2d`) ou couper la lueur (`?sanslueur`). Le
modèle Whisper `base` (Réglages) est plus rapide que le `small` par défaut.
</details>

<details>
<summary><b>Ça marche sur Mac et Linux ?</b></summary>

Oui, avec les mêmes fonctions sauf une : sous macOS, l'écran de veille ne peut pas suivre le son de l'ordinateur sans un
périphérique audio virtuel comme BlackHole; il utilise alors le micro ou le son d'un onglet (voir
[Plateformes](#plateformes)). Les tests automatiques tournent sous Windows, macOS
et Linux, mais les mainteneurs ne l'ont pas encore essayé sur un vrai Mac. Tes retours sont les bienvenus.
</details>

<details>
<summary><b>Une mise à jour peut-elle effacer mes fiches ?</b></summary>

Non. Le programme et le cerveau sont séparés : les mises à jour et la désinstallation ne touchent jamais au dossier
de ton cerveau ni à tes réglages.
</details>

<details>
<summary><b>Comment le désinstaller ?</b></summary>

- **Installateur Windows :** Paramètres → Applications → ReelCortex → Désinstaller.
- **Installation en une commande :** ferme ReelCortex, puis relance la même commande avec `S2B_DESINSTALLER=1`. Elle retire
  seulement ce qu'elle avait posé (programme, raccourci, démarrage avec Windows) :
  - Windows : `$env:S2B_DESINSTALLER=1; irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex; Remove-Item Env:S2B_DESINSTALLER`
  - Linux et macOS : `curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | S2B_DESINSTALLER=1 sh`
- Avant de supprimer un dossier à la main, vérifie dans Réglages › Essentiel où est ton cerveau : il ne doit pas être dedans.

Le dossier de ton cerveau reste où il est : supprime-le toi-même seulement si tu ne veux plus de tes fiches.
</details>

## Conçu par

Conçu, construit et maintenu par [@Sd-tech-Sol](https://github.com/Sd-tech-Sol), avec des IA programmeuses (Claude et
Codex) qui travaillent à partir de tâches écrites, de tests automatiques et de revues. Idées, bogues et contributions
bienvenus.

## Avis juridique

ReelCortex est un outil personnel pour **te souvenir de ce que tu as appris**. Tu es responsable de l'usage que tu
en fais :

- **Respecte les conditions d'utilisation** des plateformes. Certaines interdisent le téléchargement de leurs vidéos.
- **Respecte les droits des créateurs.** Les fiches faites à partir d'un lien gardent ce lien et, quand la plateforme le donne, le nom du créateur. Ne republie pas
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
[CONTRIBUTING.fr.md](CONTRIBUTING.fr.md) et notre [code de conduite](CODE_OF_CONDUCT.fr.md). Une faille de sécurité ? Suis
[SECURITY.fr.md](SECURITY.fr.md).

Les changements sont listés dans le [journal des changements](CHANGELOG.fr.md).

## Licence

[MIT](LICENSE) © 2026 Sd-tech-Sol

**Crédits.** Le modèle 3D du cerveau vient du [Human Reference Atlas](https://humanatlas.io/) (HuBMAP, bibliothèque
d’objets de référence 3D, cerveau VH Male, d’après l’atlas du cerveau Allen), sous licence
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr). Il a été allégé pour le navigateur; le crédit est
aussi affiché dans les réglages du cerveau de l’application.
