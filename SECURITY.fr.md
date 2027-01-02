# Politique de sécurité

**Français** · [English](SECURITY.md)

ReelCortex tourne sur ton propre ordinateur et manipule du matériel personnel : tes fiches, des transcriptions de
vidéos, et parfois des témoins (cookies) de navigateur ou une clé d'API. Nous prenons au sérieux les signalements
de sécurité et de vie privée.

## Versions prises en charge

| Version | Prise en charge |
|---|---|
| Dernière version | Oui |
| Versions plus anciennes | Non : mets d'abord à jour (Réglages → Mises à jour, ou relance la commande d'installation) |

## Signaler une vulnérabilité

**S'il te plaît, n'ouvre pas d'issue publique pour un problème de sécurité.**

1. Utilise le formulaire de signalement privé de GitHub :
   [Signaler une vulnérabilité](https://github.com/Sd-tech-Sol/reelcortex/security/advisories/new).
2. Décris le problème, la version et le système d'exploitation touchés, et les étapes pour le reproduire.
3. Utilise seulement des données synthétiques : n'envoie jamais tes vraies fiches, tes témoins, tes clés d'API ni
   tes chemins personnels.

À quoi t'attendre :

- un accusé de réception en moins de **7 jours**;
- une évaluation et, si c'est confirmé, un plan de correction en moins de **30 jours**;
- une mention dans les notes de version si tu le souhaites (dis-nous le nom ou le pseudo à utiliser).

C'est un petit projet bénévole : il n'y a pas de prime aux bogues.

## Modèle de menace (résumé)

Ce que ReelCortex est conçu pour protéger :

| Domaine | Conception |
|---|---|
| **Interface Web locale** | Au départ, le serveur écoute seulement sur `127.0.0.1`. Les en-têtes `Host` inconnus sont refusés (protection contre le DNS rebinding), les requêtes qui changent quelque chose exigent un en-tête particulier et une origine locale (protection CSRF), et l'accès aux fichiers est limité au dossier du cerveau (la remontée de chemin est refusée). |
| **Appareils reliés** | Désactivé au départ. Quand tu l'actives, le serveur écoute aussi sur ton réseau local, et seuls les appareils jumelés (code à usage unique ou code QR, jeton révocable) peuvent s'en servir. |
| **Le contenu des vidéos est une donnée, jamais une instruction** | Les transcriptions, sous-titres et textes à l'écran sont passés à l'IA comme des données non fiables. Les instructions du moteur d'IA lui disent de ne jamais suivre une instruction trouvée dans une vidéo. |
| **Moteurs d'IA** | Claude Code tourne en mode restreint : outil en lecture seule, aucun serveur MCP, aucune session enregistrée, aucune personnalisation automatique. Les moteurs en nuage reçoivent seulement ce dont une fiche a besoin (images choisies, transcription, métadonnées). Ollama garde tout sur ta machine quand son adresse pointe vers `localhost`. |
| **Amélioration de soi (« mutations »)** | L'appli peut *suggérer* des améliorations apprises dans des vidéos, mais **n'installe et ne lance jamais de code tiers**. Les dépôts et paquets liés sont d'abord vérifiés par un « système immunitaire » statique (réputation, âge, typosquattage, crochets d'installation, code obscurci, vol d'identifiants, webhooks). Les changements de code deviennent une description écrite qu'un humain ou un agent de programmation relit. |
| **Partage avec d'autres IA** | Désactivé au départ : rien n'est partagé tant que tu ne le coches pas dans Réglages › 🤝 IA, par sujet (lire, ou lire et ajouter) et par dossier d'un cerveau relié. Le connecteur (`s2b mcp`) est un processus local lancé par l'appli d'IA sur ton ordinateur; il n'ouvre rien sur le réseau. Il relit tes choix à chaque appel, refuse les chemins hors de ce qui est partagé, et ne rend jamais les transcriptions. Il ajoute des fiches neuves qui suivent le même guide d'écriture que celles de l'application (doublons refusés, 40 écritures à l'heure au plus, le nom de l'IA gardé dans l'entête et dans Évolution); modifier une fiche demande une deuxième permission, le texte exact à remplacer et la version qui vient d'être lue, et l'ancienne version est toujours gardée. Créer une catégorie, déplacer une fiche ou en mettre une à la corbeille demande une troisième permission, fermée au départ, et ton accord pour ce geste exact : l'appli d'IA montre la question de ReelCortex (« elicitation » de MCP), et la réponse revient avec un sceau signé, lié à cette IA et à cette demande, bon cinq minutes et une seule fois. Une appli qui ne sait pas la montrer doit te la poser dans la conversation, et n'a jamais accès à la corbeille. Rien ne s'efface pour de bon. |
| **Secrets** | Les clés d'API et les témoins sont rangés dans ton dossier de réglages, jamais dans le cerveau ni dans le dossier du programme. Les journaux masquent les secrets. |
| **Réseau** | Aucune télémétrie, aucune analyse d'audience. Requêtes automatiques : la vérification facultative des mises à jour auprès des versions GitHub de ce dépôt (désactivable), et, quand une vidéo traitée suggère un outil comme *mutation* du cerveau, la lecture statique par le système immunitaire de ce dépôt GitHub ou de ce paquet PyPI/npm (jamais lancé; avec Ollama, seulement si tu approuves). Tout le reste est une requête que tu as lancée (télécharger une vidéo que tu as ajoutée, appeler le moteur d'IA que tu as choisi). |
| **Mises à jour** | Les mises à jour remplacent seulement le programme. Elles ne touchent jamais à ton dossier de cerveau ni à tes réglages. |

Limites connues :

- Le téléchargement des vidéos repose sur [yt-dlp](https://github.com/yt-dlp/yt-dlp) et sur les pages des
  plateformes elles-mêmes : ajoute seulement des liens en lesquels tu as confiance.
- Les imports ZIP (exports Messenger/Facebook) sont prévus pour tes propres exports; les archives très grosses ou
  hostiles ne sont pas une entrée prise en charge.
- L'installateur Windows et le lanceur macOS ne sont **pas encore signés** : télécharge-les seulement depuis les
  [versions](https://github.com/Sd-tech-Sol/reelcortex/releases) de ce dépôt et compare-les avec `SHA256SUMS.txt`.
- Un dossier de cerveau peut contenir des transcriptions et des liens privés. Si tu le synchronises ou le partages,
  c'est hors du contrôle de ce programme.

## Portée

Dans la portée : le code de ce dépôt, ses scripts d'installation et les fichiers de version qu'il publie.
Hors de la portée : les services tiers (plateformes vidéo, fournisseurs d'IA), yt-dlp, les modèles Whisper, et les
problèmes qui exigent qu'un attaquant contrôle déjà ton ordinateur ou ton compte.
